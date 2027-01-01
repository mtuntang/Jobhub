import os
import sys
import unittest
import warnings
from datetime import date
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main  # noqa: E402
from src.processors.aggregator import clean  # noqa: E402
from src.processors.details import enrich  # noqa: E402
from src.sources import linkedin as L  # noqa: E402

# Two real cards from the guest search endpoint (LinkedIn's markup as of 2027-01-01).
FIXTURE = (Path(__file__).parent / "fixtures" / "linkedin_search.html").read_text(encoding="utf-8")
# The pay and description sections of one real jobPosting fragment: CA$30-34/hr, an internship.
POSTING = (Path(__file__).parent / "fixtures" / "linkedin_posting.html").read_text(encoding="utf-8")


def card(job_id: int) -> str:
    """The least markup parse_card needs, for pages that must hold a full 10 cards."""
    return (f'<li><div class="base-card base-search-card" data-entity-urn="urn:li:jobPosting:{job_id}">'
            f'<h3 class="base-search-card__title">Co-op {job_id}</h3>'
            '<h4 class="base-search-card__subtitle"><a href="https://www.linkedin.com/company/acme?trk=x">Acme</a></h4>'
            '<span class="job-search-card__location">Toronto, Ontario, Canada</span>'
            '<time datetime="2026-12-30">2 days ago</time></div></li>')


def full_page(start: int) -> str:
    return "".join(card(start + i) for i in range(L.PAGE_SIZE))


class FakePage:
    """Stands in for a Playwright page: evaluate() answers from a script, navigation does nothing."""

    url = "https://www.linkedin.com/jobs/"

    def __init__(self, answer):
        self.answer = answer  # (fetch number, url) -> {status, len, text}, or an exception to raise
        self.fetched: list[str] = []
        self.visited: list[str] = []

    def evaluate(self, js, url=None):
        self.fetched.append(url)
        reply = self.answer(len(self.fetched), url)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def goto(self, url, **kwargs):
        self.visited.append(url)

    def wait_for_timeout(self, ms):
        pass


def reply(status: int, text: str = "") -> dict:
    return {"status": status, "text": text}


def card_rows(n: int) -> list[dict]:
    return L.parse_cards("".join(card(i) for i in range(1, n + 1)))[0]


class ParseCardsTest(unittest.TestCase):
    def test_cards_become_rows(self):
        rows, total = L.parse_cards(FIXTURE)
        self.assertEqual(total, 2)
        self.assertEqual([(r["job_id"], r["title"], r["company"], r["location"], r["date_posted"]) for r in rows], [
            ("4507388882", "Co-op Engineer - Compiler", "Huawei Canada", "Markham, Ontario, Canada", date(2026, 12, 30)),
            ("4192183195", "Software Developer (Co-op)", "Corpay", "Vancouver, British Columbia, Canada", date(2026, 12, 31)),
        ])
        self.assertEqual(rows[0]["job_url"], "https://www.linkedin.com/jobs/view/4507388882")
        # tracking query stripped from the company link
        self.assertEqual(rows[0]["company_url"], "https://ca.linkedin.com/company/huawei-technologies-canada-co-ltd")

    def test_card_without_location_is_skipped_not_fatal(self):
        rows, total = L.parse_cards(FIXTURE.replace("job-search-card__location", "gone", 1))
        self.assertEqual([r["job_id"] for r in rows], ["4192183195"])
        self.assertEqual(total, 2)  # a skipped card still counts toward "the page was full"

    def test_card_without_urn_is_skipped_not_fatal(self):
        rows, total = L.parse_cards(FIXTURE.replace("data-entity-urn", "data-gone", 1))
        self.assertEqual([r["job_id"] for r in rows], ["4192183195"])
        self.assertEqual(total, 2)

    def test_unreadable_date_leaves_the_row_undated(self):
        rows, _ = L.parse_cards(FIXTURE.replace('datetime="2026-12-30"', 'datetime="soon"'))
        self.assertIsNone(rows[0]["date_posted"])
        self.assertEqual(rows[1]["date_posted"], date(2026, 12, 31))

    def test_remote_in_the_title_or_location_flags_the_row(self):
        rows, _ = L.parse_cards(FIXTURE.replace("Co-op Engineer - Compiler", "Remote Co-op Engineer"))
        self.assertEqual([r["is_remote"] for r in rows], [True, False])

    def test_page_with_no_cards(self):
        self.assertEqual(L.parse_cards("<!DOCTYPE html>\n\n<!---->"), ([], 0))


class FetchHealedTest(unittest.TestCase):
    def test_a_429_is_healed_by_navigating_and_fetching_again(self):
        script = [reply(429), reply(429), reply(200, "cards")]
        page = FakePage(lambda n, url: script[n - 1])
        res = L.fetch_healed(page, "https://x/search?start=0")
        self.assertEqual((res["status"], res["text"], res["heals"]), (200, "cards", 2))
        self.assertEqual(page.visited, ["https://x/search?start=0"] * 2)

    def test_a_clean_200_needs_no_navigation(self):
        page = FakePage(lambda n, url: reply(200, "cards"))
        self.assertEqual(L.fetch_healed(page, "https://x/")["heals"], 0)
        self.assertEqual(page.visited, [])

    def test_gives_up_after_four_heal_passes(self):
        page = FakePage(lambda n, url: reply(429))
        res = L.fetch_healed(page, "https://x/")
        self.assertEqual((res["status"], res["heals"]), (429, 4))
        self.assertEqual(len(page.visited), 4)
        self.assertEqual(len(page.fetched), 5)  # the first try, then one per pass

    def test_a_non_429_failure_is_not_healed(self):
        page = FakePage(lambda n, url: reply(403))
        self.assertEqual(L.fetch_healed(page, "https://x/")["status"], 403)
        self.assertEqual(page.visited, [])

    def test_destroyed_context_is_settled_then_retried_once(self):
        script = [RuntimeError("Execution context was destroyed"), reply(200, "cards")]
        page = FakePage(lambda n, url: script[n - 1])
        res = L.fetch_healed(page, "https://x/")
        self.assertEqual((res["status"], res["text"]), (200, "cards"))

    def test_a_browser_failure_comes_back_as_status_zero(self):
        page = FakePage(lambda n, url: RuntimeError("target closed"))
        res = L.fetch_healed(page, "https://x/")
        self.assertEqual(res["status"], 0)
        self.assertIn("https://www.linkedin.com/jobs/", page.visited)  # it re-warmed before giving up

    def test_a_dead_page_is_rewarmed_and_the_request_tried_again(self):
        """A goto that dies mid-flight (an empty network response) takes the context with it and
        settle cannot bring it back, so the request is re-run once on a re-warmed page."""
        script = [reply(429), RuntimeError("context destroyed"), RuntimeError("context destroyed"), reply(200, "cards")]

        def answer(n, url):
            if url is None:  # warm()'s bcookie probe on the re-warmed page
                return "bcookie=1"
            return script[n - 1] if n <= len(script) else reply(200, "cards")

        page = FakePage(answer)
        res = L.fetch_healed(page, "https://x/")
        self.assertEqual((res["status"], res["text"]), (200, "cards"))
        self.assertIn("https://www.linkedin.com/jobs/", page.visited)


class ApplyPage(FakePage):
    """A page whose apply-button query answers with a href (or raises); everything else behaves default."""

    def __init__(self, href, fail=False):
        super().__init__(lambda n, url: reply(200))
        self.href = href
        self.fail = fail

    def evaluate(self, js, url=None):
        if js == L.APPLY_JS:
            if self.fail:
                raise RuntimeError("dead page")
            return self.href
        return super().evaluate(js, url)


class ApplyLinkTest(unittest.TestCase):
    def test_the_company_apply_page_is_captured(self):
        page = ApplyPage("https://jobs.lever.co/acme/123")
        self.assertEqual(L.apply_link(page, "https://www.linkedin.com/jobs/view/1"),
                         "https://jobs.lever.co/acme/123")
        self.assertEqual(page.visited, ["https://www.linkedin.com/jobs/view/1"])

    def test_a_linkedin_href_is_not_a_company_page(self):
        self.assertIsNone(L.apply_link(ApplyPage("https://www.linkedin.com/jobs/view/1"), "u"))

    def test_the_sign_in_modal_button_has_no_href(self):
        self.assertIsNone(L.apply_link(ApplyPage(None), "u"))

    def test_a_dead_page_leaves_the_row_without_a_link(self):
        self.assertIsNone(L.apply_link(ApplyPage(None, fail=True), "u"))


@mock.patch.object(L.time, "sleep")
class ApplyWiringTest(unittest.TestCase):
    def rows(self):
        return card_rows(2)

    def test_without_a_cookie_no_job_page_is_opened(self, _sleep):
        rows = self.rows()
        page = ApplyPage("https://x.example")
        L.add_details(page, rows)
        self.assertEqual(page.visited, [])
        self.assertTrue(all(r.get("direct_link") is None for r in rows))

    def test_with_a_cookie_every_row_gets_its_company_page(self, _sleep):
        rows = self.rows()
        page = ApplyPage("https://x.example")
        L.add_details(page, rows, apply_links=True)
        self.assertEqual([r["direct_link"] for r in rows], ["https://x.example", "https://x.example"])


@mock.patch.object(L.time, "sleep")
class SearchTest(unittest.TestCase):
    def test_pages_until_enough_rows(self, _sleep):
        page = FakePage(lambda n, url: reply(200, full_page((n - 1) * 10)))
        rows = L.search(page, "Software Engineer Co-op", "Canada", 25, 168)
        self.assertEqual(len(rows), 25)  # 3 pages, trimmed to what was asked
        self.assertEqual(len({r["job_id"] for r in rows}), 25)
        self.assertEqual([u.split("start=")[1] for u in page.fetched], ["0", "10", "20"])
        self.assertIn("f_TPR=r604800", page.fetched[0])
        self.assertIn("keywords=Software+Engineer+Co-op", page.fetched[0])
        self.assertIn("location=Canada", page.fetched[0])

    def test_offset_sets_the_first_page(self, _sleep):
        page = FakePage(lambda n, url: reply(200, FIXTURE))
        L.search(page, "x", "Canada", 5, 24, offset=30)
        self.assertTrue(page.fetched[0].endswith("start=30"))

    def test_a_short_page_is_the_last(self, _sleep):
        page = FakePage(lambda n, url: reply(200, FIXTURE))
        self.assertEqual(len(L.search(page, "x", "Canada", 50, 24)), 2)
        self.assertEqual(len(page.fetched), 1)

    def test_an_empty_page_ends_the_search(self, _sleep):
        script = [reply(200, full_page(0)), reply(200, "<!DOCTYPE html>\n\n<!---->")]
        page = FakePage(lambda n, url: script[n - 1])
        self.assertEqual(len(L.search(page, "x", "Canada", 50, 24)), 10)

    def test_a_repeated_posting_is_kept_once(self, _sleep):
        script = [reply(200, full_page(0)), reply(200, full_page(5))]  # ids 5-9 come back on page 2
        page = FakePage(lambda n, url: script[n - 1] if n <= 2 else reply(200, ""))
        self.assertEqual(len(L.search(page, "x", "Canada", 50, 24)), 15)

    def test_a_blocked_run_returns_what_it_has(self, _sleep):
        page = FakePage(lambda n, url: reply(200, full_page(0)) if n == 1 else reply(429))
        rows = L.search(page, "x", "Canada", 50, 24)
        self.assertEqual(len(rows), 10)
        # three failed requests at the same offset, each after its four heal passes
        self.assertEqual(len(page.fetched), 1 + 3 * 5)

    def test_it_stops_at_linkedins_result_limit(self, _sleep):
        page = FakePage(lambda n, url: reply(200, full_page(int(url.split("start=")[1]))))
        self.assertEqual(len(L.search(page, "x", "Canada", 5000, 24)), 1000)


class ParseDetailsTest(unittest.TestCase):
    def test_description_pay_and_criteria(self):
        out = L.parse_details(POSTING)
        self.assertTrue(out["description"].startswith("**About Us**"))  # markdown, not HTML
        self.assertIn("is a joint venture between two industry leaders", out["description"])
        self.assertNotIn("<", out["description"])
        self.assertEqual((out["min_amount"], out["max_amount"], out["interval"], out["currency"], out["salary_source"]),
                         (30.0, 34.0, "hourly", "CAD", "direct_data"))
        self.assertEqual((out["job_type"], out["job_level"]), ("internship", "not applicable"))

    def test_a_fragment_without_the_criteria_list_leaves_them_out(self):
        out = L.parse_details(POSTING.replace("description__job-criteria-subheader", "other"))
        self.assertIn("description", out)
        self.assertNotIn("job_type", out)
        self.assertNotIn("job_level", out)

    def test_a_fragment_without_pay_leaves_it_out(self):
        for html in (POSTING.replace("compensation__salary", "other"),
                     POSTING.replace("CA$30.00/hr - CA$34.00/hr", "Competitive")):
            out = L.parse_details(html)
            self.assertIn("description", out)
            self.assertFalse({"min_amount", "max_amount", "interval", "currency", "salary_source"} & set(out))

    def test_a_fragment_without_a_description_has_none(self):
        out = L.parse_details(POSTING.replace("show-more-less-html__markup", "other"))
        self.assertNotIn("description", out)
        self.assertEqual(out["min_amount"], 30.0)


@mock.patch.object(L.time, "sleep")
class AddDetailsTest(unittest.TestCase):
    def rows(self) -> list[dict]:
        return card_rows(5)

    def test_fields_are_merged_into_each_row(self, _sleep):
        rows = L.parse_cards(FIXTURE)[0]
        page = FakePage(lambda n, url: reply(200, POSTING))
        L.add_details(page, rows)
        self.assertEqual([u.rsplit("/", 1)[1] for u in page.fetched], ["4507388882", "4192183195"])
        df = L.to_frame(rows)
        self.assertTrue(df["description"].str.contains("joint venture").all())
        self.assertEqual(df["min_amount"].tolist(), [30.0, 30.0])
        self.assertEqual(df["job_type"].tolist(), ["internship", "internship"])

    def test_one_failed_fragment_leaves_that_row_without_a_description(self, _sleep):
        rows = self.rows()
        page = FakePage(lambda n, url: reply(429) if url.endswith("/2") else reply(200, POSTING))
        L.add_details(page, rows)
        self.assertEqual([isinstance(r["description"], str) for r in rows], [True, False, True, True, True])

    def test_three_failures_in_a_row_stop_the_fetching(self, _sleep):
        rows = self.rows()
        page = FakePage(lambda n, url: reply(429))
        L.add_details(page, rows)
        self.assertEqual(len(page.fetched), 3 * 5)  # postings 1-3, each tried and healed four times; 4-5 never asked
        self.assertTrue(all(r["description"] is None for r in rows))

    def test_a_fragment_that_does_not_parse_is_not_a_block(self, _sleep):
        rows = self.rows()
        page = FakePage(lambda n, url: reply(200, "<html></html>"))
        L.add_details(page, rows)
        self.assertEqual(len(page.fetched), 5)
        self.assertTrue(all(r["description"] is None for r in rows))


class ProxyTest(unittest.TestCase):
    def test_user_pass_host_port(self):
        self.assertEqual(L.parse_proxy(["user:pass@proxy.example:8080", "other:1"]),
                         {"server": "http://proxy.example:8080", "username": "user", "password": "pass"})

    def test_bare_host_port(self):
        self.assertEqual(L.parse_proxy(["proxy.example:8080"]), {"server": "http://proxy.example:8080"})

    def test_password_may_contain_colons_and_at_signs(self):
        self.assertEqual(L.parse_proxy(["u:p:w@d@h:1"]),
                         {"server": "http://h:1", "username": "u", "password": "p:w@d"})

    def test_no_proxy(self):
        self.assertIsNone(L.parse_proxy(None))
        self.assertIsNone(L.parse_proxy([]))


class FrameTest(unittest.TestCase):
    def frame(self) -> pd.DataFrame:
        return L.to_frame(L.parse_cards(FIXTURE)[0])

    def test_columns_and_values(self):
        df = self.frame()
        self.assertEqual(list(df.columns), L.COLUMNS)
        self.assertEqual(set(df["site"]), {"linkedin"})
        self.assertEqual(set(df["source"]), {"linkedin"})
        self.assertEqual(df["job_url"].tolist(), ["https://www.linkedin.com/jobs/view/4507388882",
                                                  "https://www.linkedin.com/jobs/view/4192183195"])
        self.assertIsInstance(df["date_posted"].iloc[0], date)
        self.assertEqual(df["is_remote"].dtype, bool)
        self.assertTrue(df["description"].isna().all())  # until add_details fills it

    def test_no_rows_is_an_empty_frame_with_the_columns(self):
        df = L.to_frame([])
        self.assertEqual((len(df), list(df.columns)), (0, L.COLUMNS))

    def test_internal_keys_are_not_columns(self):
        self.assertNotIn("job_id", self.frame().columns)

    def test_the_frame_goes_through_enrich_and_clean(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # a column no row filled must not trip pandas' fillna warning
            out = clean(enrich(self.frame(), "2027-01-01"))
        self.assertEqual(out["kind"].tolist(), ["Co-op", "Co-op"])
        self.assertEqual(out["source"].tolist(), ["linkedin", "linkedin"])
        self.assertEqual(len(out), 2)


class RoutingTest(unittest.TestCase):
    """main.scrape_term sends linkedin to the camoufox source and every other site to jobspy."""

    def scrape(self, sites, linkedin):
        with mock.patch.object(main, "SITE_NAMES", sites), \
                mock.patch.object(main, "scrape_linkedin", linkedin) as li, \
                mock.patch.object(main, "scrape_jobs", return_value=pd.DataFrame({"job_url": ["u"]})) as jobspy:
            return main.scrape_term("Data Co-op"), li, jobspy

    def test_linkedin_uses_its_own_source_and_the_rest_use_jobspy(self):
        frames, li, jobspy = self.scrape(["linkedin", "indeed"], mock.Mock(return_value=pd.DataFrame({"job_url": ["v"]})))
        li.assert_called_once_with("Data Co-op", main.LOCATION, main.RESULTS_WANTED, main.HOURS_OLD, main.OFFSET,
                                  main.PROXIES)
        self.assertEqual([c.kwargs["site_name"] for c in jobspy.call_args_list], [["indeed"]])
        self.assertEqual([f["job_url"].tolist() for f in frames], [["v"], ["u"]])

    def test_a_failed_linkedin_run_does_not_sink_the_other_sites(self):
        frames, _, jobspy = self.scrape(["linkedin", "indeed"], mock.Mock(side_effect=RuntimeError("no browser")))
        self.assertEqual(len(jobspy.call_args_list), 1)
        self.assertEqual([f["job_url"].tolist() for f in frames], [["u"]])

    def test_the_browser_library_loads_only_when_linkedin_runs(self):
        self.assertNotIn("camoucat", sys.modules)  # main imported the source above without it


if __name__ == "__main__":
    unittest.main()
