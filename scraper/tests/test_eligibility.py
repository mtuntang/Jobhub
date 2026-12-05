import os
import sys
import unittest

import pandas as pd

os.environ.setdefault("JEV_RPM", "60000")  # settings() reads at call time; tests need no pacing

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.processors.eligibility import (  # noqa: E402
    add_eligibility, coop, excerpt, label_rows, level, needs_asking, previous_answers,
)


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
        self.assertEqual(level({"open_to_masters": 0.93})[0], "masters")
        self.assertEqual(level({"open_to_masters": 0.05, "undergrad_only": 0.94})[0], "undergrad")
        self.assertEqual(level({"open_to_masters": 0.45, "undergrad_only": 0.5})[0], "unstated")
        self.assertEqual(level({"no_statement": 1.0})[0], "unstated")  # says nothing: no claim either way


class NeedsAskingTest(unittest.TestCase):
    def test_every_posting_not_yet_answered(self):
        row = {"kind": "Co-op", "job_url": "u1", "reqs": None}
        self.assertTrue(needs_asking(row, {}))
        self.assertFalse(needs_asking(row, {"u1": {"level": "masters"}}))  # already answered
        self.assertFalse(needs_asking({**row, "kind": "Full-time"}, {}))  # full-time roles aren't asked
        self.assertTrue(needs_asking({**row, "kind": None}, {}))  # unknown kind is asked
        self.assertTrue(needs_asking({**row, "reqs": ["Undergrad only"]}, {}))  # rule tags are cross-checked


class ApplyTest(unittest.TestCase):
    def df(self):
        return pd.DataFrame([
            {"kind": "Co-op", "job_url": "a", "reqs": None,
             "description": "You must be a Master's student in a co-op program."},
            {"kind": "Co-op", "job_url": "b", "reqs": None,
             "description": "Undergraduate students only, no graduate students."},
            {"kind": "Full-time", "job_url": "c", "reqs": None, "description": "5 years experience"},
            {"kind": "Co-op", "job_url": "d", "reqs": ["Undergrad only"], "description": "undergrad"},
            {"kind": "Internship", "job_url": "e", "reqs": None, "description": "Interns join our platform team."},
        ])

    def test_asks_about_every_posting_and_applies_labels(self):
        asked = []

        def fake(state, key, *rest):
            asked.append(state)
            return ({"open_to_masters": 0.93, "coop_required": 0.9} if "Master" in state
                    else {"undergrad_only": 0.95, "coop_required": 0.1})

        out = add_eligibility(self.df(), {}, api_key="k", ask=fake)
        self.assertEqual(len(asked), 4)  # everything but the Full-time "c"; rule-tagged "d" is cross-checked
        self.assertEqual(list(out["elig"]), ["open", "no", None, "no", "no"])
        self.assertEqual(list(out["level"]), ["masters", "undergrad", None, "undergrad", "undergrad"])
        self.assertEqual(out.at[0, "elig_p"], 0.93)
        self.assertEqual(list(out["coop"]), ["yes", "no", None, "no", "no"])  # asked in the same request
        self.assertIsNone(out.at[3, "reqs"])  # Jev settled the level, so the rule's degree tag goes

    def test_jev_overrides_a_rule_tag_it_contradicts(self):
        # Capital One: "an undergraduate degree or higher" was tagged Undergrad only; Jev read it as open (0.99).
        df = pd.DataFrame([{"kind": "Internship", "job_url": "cap1", "reqs": ["Undergrad only", "Background check"],
                            "description": "Currently enrolled in an undergraduate degree or higher."}])
        out = add_eligibility(df, {}, api_key="k", ask=lambda *a: {"open_to_masters": 0.99, "coop_required": 0.1})
        self.assertEqual(out.at[0, "level"], "masters")
        self.assertEqual(out.at[0, "reqs"], ["Background check"])

    def test_unsure_answers_keep_the_rule_tag(self):
        df = pd.DataFrame([{"kind": "Co-op", "job_url": "x", "reqs": ["Undergrad only"],
                            "description": "Students in an undergraduate program."}])
        out = add_eligibility(df, {}, api_key="k", ask=lambda *a: {"undergrad_only": 0.7, "no_statement": 0.3})
        self.assertEqual(out.at[0, "level"], "unstated")
        self.assertEqual(out.at[0, "reqs"], ["Undergrad only"])

    def test_phd_only_is_its_own_level(self):
        df = pd.DataFrame([{"kind": "Internship", "job_url": "p", "reqs": None, "description": "PhD students only."}])
        out = add_eligibility(df, {}, api_key="k", ask=lambda *a: {"phd_only": 0.95})
        self.assertEqual((out.at[0, "level"], out.at[0, "elig"]), ("phd", "no"))

    def test_refresh_asks_again(self):
        known = {"a": {"level": "masters", "elig": "open", "elig_p": 0.9, "coop": "yes", "coop_p": 0.96}}
        asked = []
        os.environ["JEV_REFRESH"] = "1"
        try:
            add_eligibility(self.df(), known, api_key="k",
                            ask=lambda s, k, *rest: asked.append(s) or {"open_to_masters": 0.8})
        finally:
            os.environ.pop("JEV_REFRESH")
        self.assertEqual(len(asked), 4)  # "a" too, despite its cached answer (Full-time "c" never)

    def test_max_zero_means_no_cap(self):
        rows = [{"kind": "Co-op", "job_url": f"u{i}", "reqs": None, "description": "Master's students welcome"}
                for i in range(5)]
        os.environ["JEV_MAX"] = "0"
        os.environ["JEV_RPM"] = "60000"  # no real pacing in tests
        try:
            seen = []
            add_eligibility(pd.DataFrame(rows), {}, api_key="k",
                            ask=lambda s, k, *rest: seen.append(s) or {"open_to_masters": 0.9})
            self.assertEqual(len(seen), 5)  # all five, not the default cap
        finally:
            os.environ.pop("JEV_MAX", None)
            os.environ.pop("JEV_RPM", None)

    def test_reuses_previous_answers(self):
        asked = []
        old = [{"job_url": "a", "level": "masters", "elig": "open", "elig_p": 0.9, "coop": "yes", "coop_p": 0.96},
               {"job_url": "y", "elig": "open", "elig_p": 0.9},  # old three-class answer: asked again
               {"job_url": "z", "elig": None}]  # never asked: not part of the cache
        known = previous_answers(old)
        self.assertEqual(list(known), ["a"])
        out = add_eligibility(self.df(), known, api_key="k",
                              ask=lambda s, k, *rest: asked.append(s) or {"open_to_masters": 0.8})
        self.assertEqual(out.at[0, "elig"], "open")
        self.assertEqual(out.at[0, "coop"], "yes")  # the co-op answer survives a re-run too
        self.assertEqual(len(asked), 3)  # everything except the cached "a" and the Full-time "c"

    def test_label_rows_reads_text_from_the_store(self):
        # An older row this run did not scrape: its text comes from the private store, keyed by URL.
        rows = [{"job_url": "old", "kind": "Co-op", "reqs": None, "stack": ["Python"], "elig": None},
                {"job_url": "gone", "kind": "Co-op", "reqs": None, "stack": None, "elig": None}]
        texts = {"old": "Open to Master's students in any program."}
        asked = []
        out = label_rows(rows, {}, texts, api_key="k",
                         ask=lambda s, k, *rest: asked.append(s) or {"open_to_masters": 0.9, "coop_required": 0.1})
        self.assertEqual(len(asked), 1)  # "gone" has no stored text, so it isn't asked
        self.assertEqual(out[0]["elig"], "open")
        self.assertEqual(out[0]["coop"], "no")
        self.assertEqual(out[0]["stack"], ["Python"])  # list fields survive the round trip
        self.assertIsNone(out[1]["elig"])
        self.assertNotIn("description", out[0])  # never published

    def test_off_without_a_key(self):
        out = add_eligibility(self.df(), {}, api_key="", ask=lambda s, k, *rest: {"open_to_masters": 0.9})
        self.assertTrue(out["elig"].isna().all())

    def test_off_keeps_previous_answers(self):
        known = {"a": {"level": "masters", "elig": "open", "elig_p": 0.9, "coop": "yes", "coop_p": 0.96}}
        out = add_eligibility(self.df(), known, api_key="", ask=lambda *a: self.fail("asked with no key"))
        self.assertEqual((out.at[0, "level"], out.at[0, "elig"], out.at[0, "coop"]), ("masters", "open", "yes"))

    def test_a_failed_call_leaves_the_row_unclassified(self):
        def boom(state, key, *rest):
            raise OSError("429")

        out = add_eligibility(self.df(), {}, api_key="k", ask=boom)
        self.assertTrue(out["elig"].isna().all())


if __name__ == "__main__":
    unittest.main()
