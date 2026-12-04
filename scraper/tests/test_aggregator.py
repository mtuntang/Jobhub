import io
import os
import sys
import unittest
from datetime import date

import pandas as pd
from botocore.exceptions import ClientError

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main  # noqa: E402
from src.processors.aggregator import COLUMNS, clean, merge  # noqa: E402

TODAY = date(2026, 12, 3)


def job(url, title="SWE", company="Acme", location="Toronto, ON, Canada", posted="2026-12-01"):
    return {"job_url": url, "title": title, "company": company, "location": location, "date_posted": posted}


class CleanTest(unittest.TestCase):
    def test_dedupes_by_url_and_cross_site_and_projects_columns(self):
        df = pd.DataFrame([
            job("a", "SWE Intern", "Acme"),
            job("a", "SWE Intern", "Acme"),
            job("b", "swe intern ", "ACME"),
            job("c", "Data Intern", None),
            job("d", "Co-op", "Coke Bottling Limited"),
            job("e", "Co-op", "Coke Bottling"),
            job("f", "Embedded Intern", "L3Harris"),
            job("g", "Embedded Intern", "L3Harris Technologies Canada Inc."),
            # same posting, employer spelled differently on the two boards
            {**job("h", "AI & Technology Co-op", "ARYZE Development and Construction Services"), "pay": "$22–27/hr"},
            {**job("i", "AI & Technology Co-op", "Aryze Developments Inc."), "pay": "$22–27/hr"},
            job(None, "No URL", "Z"),
        ])
        out = clean(df)
        self.assertEqual(list(out["job_url"]), ["a", "c", "d", "f", "h"])
        self.assertEqual(list(out.columns), COLUMNS)


class MergeTest(unittest.TestCase):
    def test_new_copy_wins_old_and_foreign_dropped_newest_first(self):
        new = pd.DataFrame([
            {**job("a", posted=date(2026, 12, 2)), "site": "indeed"},  # jobspy gives date objects
            job("us", company="Beta", location="Austin, TX, US"),
        ])
        old = [
            job("a", posted="2026-11-01"),
            job("b", "Data", "Gamma", "Vancouver, BC, Canada", "2026-12-03"),
            job("c", "Stale", "Delta", posted="2026-10-01"),
            job("d", "No date", "Eps", posted=None),
        ]
        rows = merge(new, old, TODAY)
        self.assertEqual([(r["job_url"], r["date_posted"]) for r in rows], [("b", "2026-12-03"), ("a", "2026-12-02")])
        self.assertEqual(list(rows[0]), COLUMNS)

    def test_prunes_jobs_older_than_max_age(self):
        old = [job("week", title="Week", posted="2026-11-26"), job("eight", title="Old", posted="2026-11-25")]
        self.assertEqual([r["job_url"] for r in merge(pd.DataFrame([job("new")]), old, TODAY)], ["new", "week"])
        self.assertEqual(len(merge(pd.DataFrame([job("new")]), old, TODAY, max_age_days=30)), 3)

    def test_company_rows_age_by_last_seen_not_posted(self):
        old = [
            {**job("open", title="Intern", posted="2025-12-18"), "source": "company", "scraped": "2026-12-01"},
            {**job("closed", title="Gone", posted="2026-11-01"), "source": "company", "scraped": "2026-11-20"},
            {**job("board", title="Board", posted="2025-12-18"), "scraped": "2026-12-01"},
        ]
        rows = merge(pd.DataFrame([job("new")]), old, TODAY)
        self.assertEqual([r["job_url"] for r in rows], ["new", "open"])
        self.assertEqual(rows[1]["date_posted"], "2025-12-18")  # posting date is still shown as-is

    def test_posted_date_never_after_today(self):
        rows = merge(pd.DataFrame([job("a", posted="2026-12-04")]), [], TODAY)
        self.assertEqual(rows[0]["date_posted"], "2026-12-03")

    def test_first_run_with_no_published_file(self):
        self.assertEqual(len(merge(pd.DataFrame([job("a")]), [], TODAY)), 1)


class FakeS3:
    def __init__(self, error=None, body=b"[]"):
        self.error, self.body, self.put = error, body, None

    def get_object(self, **_):
        if self.error:
            raise ClientError({"Error": {"Code": self.error}}, "GetObject")
        return {"Body": io.BytesIO(self.body), "ETag": '"etag1"'}

    def put_object(self, **kwargs):
        self.put = kwargs


class PublishTest(unittest.TestCase):
    def test_missing_file_is_first_run_and_write_requires_no_file(self):
        s3 = FakeS3(error="NoSuchKey")
        self.assertEqual(main.load(s3), ([], None))
        main.save(s3, [], None)
        self.assertEqual(s3.put["IfNoneMatch"], "*")

    def test_unreadable_file_aborts_instead_of_overwriting(self):
        with self.assertRaises(ClientError):
            main.load(FakeS3(error="AccessDenied"))

    def test_write_is_conditional_on_the_etag_we_read(self):
        s3 = FakeS3(body=b'[{"job_url": "a"}]')
        rows, etag = main.load(s3)
        main.save(s3, rows, etag)
        self.assertEqual(s3.put["IfMatch"], '"etag1"')
        self.assertEqual(s3.put["ContentType"], "application/json")


if __name__ == "__main__":
    unittest.main()
