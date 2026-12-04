import os
import sys
import unittest

import pandas as pd

os.environ.setdefault("JEV_RPM", "60000")  # settings() reads at call time; tests need no pacing

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.processors.eligibility import add_eligibility, coop, excerpt, label, needs_asking  # noqa: E402


class ExcerptTest(unittest.TestCase):
    def test_keeps_only_the_sentences_about_who_may_apply(self):
        text = ("We build robots. Our office has a gym. You must be enrolled in a co-op program and "
                "returning to studies. Great coffee. Master's students welcome. Apply today.")
        out = excerpt(text)
        self.assertIn("co-op program", out)
        self.assertIn("Master's students welcome", out)
        self.assertNotIn("gym", out)
        self.assertNotIn("coffee", out)

    def test_empty_input_is_empty(self):
        self.assertEqual(excerpt(""), "")


class LabelTest(unittest.TestCase):
    def test_coop_question(self):
        self.assertEqual(coop(0.92), "yes")
        self.assertEqual(coop(0.05), "no")
        self.assertEqual(coop(0.5), "unclear")

    def test_thresholds(self):
        self.assertEqual(label({"open_to_masters": 0.93}), "open")
        self.assertEqual(label({"open_to_masters": 0.05, "undergrad_only": 0.94}), "no")
        self.assertEqual(label({"open_to_masters": 0.45, "undergrad_only": 0.5}), "unclear")
        self.assertEqual(label({"no_statement": 1.0}), "unclear")  # says nothing: no claim either way


class NeedsAskingTest(unittest.TestCase):
    def test_only_undecided_student_postings(self):
        row = {"kind": "Co-op", "job_url": "u1", "reqs": None}
        self.assertTrue(needs_asking(row, {}))
        self.assertFalse(needs_asking(row, {"u1": ("open", 0.9)}))  # already answered
        self.assertFalse(needs_asking({**row, "kind": "Full-time"}, {}))  # not a student role
        self.assertFalse(needs_asking({**row, "reqs": ["Undergrad only"]}, {}))  # rules decided it


class ApplyTest(unittest.TestCase):
    def df(self):
        return pd.DataFrame([
            {"kind": "Co-op", "job_url": "a", "reqs": None,
             "description": "You must be a Master's student in a co-op program."},
            {"kind": "Co-op", "job_url": "b", "reqs": None,
             "description": "Undergraduate students only, no graduate students."},
            {"kind": "Full-time", "job_url": "c", "reqs": None, "description": "5 years experience"},
            {"kind": "Co-op", "job_url": "d", "reqs": ["Undergrad only"], "description": "undergrad"},
            {"kind": "Internship", "job_url": "e", "reqs": None, "description": "..."},
        ])

    def test_asks_only_the_ambiguous_ones_and_applies_labels(self):
        asked = []

        def fake(state, key, *rest):
            asked.append(state)
            return ({"open_to_masters": 0.93, "coop_required": 0.9} if "Master" in state
                    else {"undergrad_only": 0.95, "coop_required": 0.1})

        out = add_eligibility(self.df(), {}, api_key="k", ask=fake)
        self.assertEqual(len(asked), 2)  # a and b only
        self.assertEqual(list(out["elig"]), ["open", "no", None, None, None])
        self.assertEqual(out.at[0, "elig_p"], 0.93)
        self.assertEqual(list(out["coop"]), ["yes", "no", None, None, None])  # asked in the same request

    def test_max_zero_means_no_cap(self):
        rows = [{"kind": "Co-op", "job_url": f"u{i}", "reqs": None, "description": "Master's students welcome"}
                for i in range(5)]
        os.environ["JEV_MAX"] = "0"
        os.environ["JEV_RPM"] = "60000"  # no real pacing in tests
        try:
            seen = []
            add_eligibility(pd.DataFrame(rows), {},
                            ask=lambda s, k, *rest: seen.append(s) or {"open_to_masters": 0.9})
            self.assertEqual(len(seen), 5)  # all five, not the default cap
        finally:
            os.environ.pop("JEV_MAX", None)
            os.environ.pop("JEV_RPM", None)

    def test_reuses_previous_answers(self):
        asked = []
        out = add_eligibility(self.df(), {"a": ("open", 0.9)}, api_key="k",
                              ask=lambda s, k, *rest: asked.append(s) or {"open_to_masters": 0.8})
        self.assertEqual(out.at[0, "elig"], "open")
        self.assertEqual(len(asked), 1)  # only "b" was new

    def test_off_without_a_key(self):
        out = add_eligibility(self.df(), {}, api_key="", ask=lambda s, k, *rest: {"open_to_masters": 0.9})
        self.assertTrue(out["elig"].isna().all())

    def test_a_failed_call_leaves_the_row_unclassified(self):
        def boom(state, key, *rest):
            raise OSError("429")

        out = add_eligibility(self.df(), {}, api_key="k", ask=boom)
        self.assertTrue(out["elig"].isna().all())


if __name__ == "__main__":
    unittest.main()
