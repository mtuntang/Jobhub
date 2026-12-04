import os
import sys
import unittest
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import expand_terms  # noqa: E402


class TermsTest(unittest.TestCase):
    def test_year_placeholder_expands_to_this_year_and_next(self):
        year = datetime.now().year
        self.assertEqual(expand_terms(["Summer {year} Internship"]),
                         [f"Summer {year} Internship", f"Summer {year + 1} Internship"])

    def test_plain_terms_are_untouched_and_duplicates_dropped(self):
        self.assertEqual(expand_terms(["Data Co-op", "Data Co-op", "IT Intern"]), ["Data Co-op", "IT Intern"])


if __name__ == "__main__":
    unittest.main()
