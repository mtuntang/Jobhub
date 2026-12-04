import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.sources import ats  # noqa: E402


class AtsTest(unittest.TestCase):
    def test_text_handles_double_escaped_greenhouse_html(self):
        self.assertEqual(ats.text("&lt;p&gt;Python &amp;amp; SQL&lt;/p&gt;&lt;li&gt;C++&lt;/li&gt;"), "Python & SQL\n C++")

    def test_canadian_places(self):
        self.assertEqual(ats._canadian("London", "Toronto"), "Toronto, Canada")
        self.assertEqual(ats._canadian("Montréal, QC"), "Montréal, QC, Canada")
        self.assertEqual(ats._canadian("Remote - Canada"), "Remote - Canada")
        self.assertEqual(ats._in_country("Canada", "Canada"), "Canada")  # not "Canada, Canada"
        self.assertEqual(ats._in_country("Toronto", "CA"), "Toronto, Canada")
        self.assertIsNone(ats._canadian("San Francisco, CA", "Remote on site in Paris"))  # "on" isn't Ontario

    def test_greenhouse(self):
        payload = {"jobs": [
            {"title": "Software Developer Co-op", "location": {"name": "Toronto, Ontario, Canada"},
             "first_published": "2026-11-26T10:18:07-05:00", "absolute_url": "https://gh/1",
             "content": "&lt;p&gt;8-month co-op term&lt;/p&gt;", "offices": []},
            {"title": "Engineer", "location": {"name": "New York, NY"}, "absolute_url": "https://gh/2", "offices": []},
        ]}
        with mock.patch.object(ats, "_get", return_value=payload):
            rows = ats.greenhouse("Questrade", "questrade")
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["date_posted"], rows[0]["description"]), ("2026-11-26", "8-month co-op term"))

    def test_lever_uses_commitment_workplace_and_salary(self):
        payload = [{"text": "2027 Intern, Research", "country": "CA", "createdAt": 1764000000000,
                    "hostedUrl": "https://lever/1", "workplaceType": "onsite", "descriptionPlain": "Research",
                    "categories": {"commitment": "Intern", "location": "Toronto, ON", "allLocations": ["Toronto, ON"]},
                    "salaryRange": {"min": 30, "max": 40, "currency": "CAD", "interval": "per-hour-wage"}}]
        with mock.patch.object(ats, "_get", return_value=payload):
            row = ats.lever("Waabi", "waabi")[0]
        self.assertEqual((row["job_type"], row["workplace"], row["location"]), ("internship", "On-site", "Toronto, ON, Canada"))
        self.assertEqual((row["min_amount"], row["interval"], row["salary_source"]), (30, "hourly", "direct_data"))
        self.assertEqual(row["date_posted"], "2025-11-24")

    def test_ashby_finds_canada_in_secondary_locations(self):
        payload = {"jobs": [{
            "title": "Member of Technical Staff", "location": "London", "employmentType": "FullTime",
            "workplaceType": "Hybrid", "publishedAt": "2026-11-01T16:06:43+00:00", "jobUrl": "https://ashby/1",
            "descriptionPlain": "Build models", "address": {"postalAddress": {"addressCountry": "United Kingdom"}},
            "secondaryLocations": [{"location": "Toronto", "address": {"postalAddress": {"addressCountry": "Canada"}}}],
            "compensation": {"summaryComponents": [{"compensationType": "Salary", "interval": "1 YEAR",
                                                    "currencyCode": "CAD", "minValue": 150000, "maxValue": 200000}]},
        }]}
        with mock.patch.object(ats, "_get", return_value=payload):
            row = ats.ashby("Cohere", "cohere")[0]
        self.assertEqual((row["location"], row["job_type"], row["workplace"]), ("Toronto, Canada", "fulltime", "Hybrid"))
        self.assertEqual((row["min_amount"], row["max_amount"], row["interval"]), (150000, 200000, "yearly"))

    def test_relevance_filter_and_failed_feed(self):
        rows = [ats._row("X", "Account Specialist", "Toronto, Canada", None, "u1", ""),
                ats._row("X", "Data Analyst Intern", "Toronto, Canada", None, "u2", "")]
        with mock.patch.dict(ats.FEEDS, {"greenhouse": lambda *_: rows}):
            self.assertEqual([r["title"] for r in ats.fetch_company({"name": "X", "ats": "greenhouse", "slug": "x"})],
                             ["Data Analyst Intern"])
        with mock.patch.dict(ats.FEEDS, {"lever": mock.Mock(side_effect=OSError("timeout"))}):
            self.assertEqual(ats.fetch_company({"name": "Y", "ats": "lever", "slug": "y"}), [])


if __name__ == "__main__":
    unittest.main()
