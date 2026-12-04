import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.sources import refetch as R  # noqa: E402


class RouteTest(unittest.TestCase):
    def test_each_url_goes_to_its_board_by_id(self):
        urls = [
            "https://ca.indeed.com/viewjob?jk=9f3034ea3ba539ad",
            "https://www.glassdoor.ca/job-listing/j?jl=1010343150338",
            "https://jobs.lever.co/acme/0b4c1a2e-1111-2222-3333-444455556666",
            "https://example.com/job/1",  # unknown site: skipped, not an error
        ]
        with mock.patch.object(R, "_indeed", return_value={"9f3034ea3ba539ad": "indeed text"}) as ind, \
                mock.patch.object(R, "_glassdoor", return_value={"gd-1010343150338": "gd text"}) as gd, \
                mock.patch.object(R, "_lever", return_value={urls[2]: "lever text"}):
            out = R.refetch(urls)
        self.assertEqual(list(ind.call_args[0][0]), ["9f3034ea3ba539ad"])
        self.assertEqual(gd.call_args[0][0], ["gd-1010343150338"])
        self.assertEqual(out, {urls[0]: "indeed text", urls[1]: "gd text", urls[2]: "lever text"})

    def test_lever_falls_back_to_the_html_description(self):
        url = "https://jobs.lever.co/acme/0b4c1a2e-1111-2222-3333-444455556666"
        reply = mock.Mock(ok=True)
        reply.json.return_value = {"descriptionPlain": "", "description": "<p>Master&#39;s students welcome</p>",
                                   "lists": [], "additionalPlain": ""}
        with mock.patch.object(R.requests, "get", return_value=reply):
            self.assertIn("students welcome", R._lever([url])[url])
        reply.json.return_value = {"descriptionPlain": "", "description": "", "lists": []}
        with mock.patch.object(R.requests, "get", return_value=reply):
            self.assertEqual(R._lever([url]), {})  # blank stays missing, not stored as ""

    def test_nothing_to_fetch_makes_no_requests(self):
        with mock.patch.object(R, "_indeed") as ind, mock.patch.object(R, "_glassdoor") as gd:
            self.assertEqual(R.refetch(["https://example.com/x"]), {})
        ind.assert_not_called()
        gd.assert_not_called()


if __name__ == "__main__":
    unittest.main()
