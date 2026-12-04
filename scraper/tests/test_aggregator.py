import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.processors.aggregator import TABLE_COLUMNS, clean  # noqa: E402


class CleanTest(unittest.TestCase):
    def test_dedupes_by_url_and_cross_site_and_projects_columns(self):
        df = pd.DataFrame([
            {"job_url": "a", "site": "indeed", "title": "SWE Intern", "company": "Acme", "skills": "x"},
            {"job_url": "a", "site": "indeed", "title": "SWE Intern", "company": "Acme", "skills": "x"},
            {"job_url": "b", "site": "glassdoor", "title": "swe intern ", "company": "ACME", "skills": "y"},
            {"job_url": "c", "site": "glassdoor", "title": "Data Intern", "company": None, "skills": "z"},
            {"job_url": "d", "site": "indeed", "title": "Co-op", "company": "Coke Bottling Limited", "skills": "z"},
            {"job_url": "e", "site": "glassdoor", "title": "Co-op", "company": "Coke Bottling", "skills": "z"},
            {"job_url": None, "site": "indeed", "title": "No URL", "company": "Z", "skills": "z"},
        ])
        out = clean(df)
        self.assertEqual(list(out["job_url"]), ["a", "c", "d"])
        self.assertEqual(list(out.columns), TABLE_COLUMNS)


if __name__ == "__main__":
    unittest.main()
