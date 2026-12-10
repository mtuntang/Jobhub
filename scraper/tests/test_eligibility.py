import io
import json
import os
import sys
import unittest
from unittest.mock import patch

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


class LMStudioTest(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {
            "LM_STUDIO_MODEL": "prism-ml/bonsai-27b",
            "LM_STUDIO_BASE_URL": "",
            "LM_STUDIO_DEFAULT_BASE_URL": "http://host.docker.internal:1234/v1",
            "LM_STUDIO_API_TOKEN": "",
            "OPENROUTER_API_KEY": "unused",
        })
        env.start()
        self.addCleanup(env.stop)
        http = patch("src.processors.eligibility.urllib.request.urlopen")
        self.urlopen = http.start()
        self.addCleanup(http.stop)

    @staticmethod
    def response(level, degree_quote, coop, coop_quote, *, elig_p=0.94, coop_p=0.5):
        content = json.dumps({"level": level, "degree_quote": degree_quote,
                              "elig_p": elig_p, "coop": coop, "coop_quote": coop_quote, "coop_p": coop_p})
        return io.BytesIO(json.dumps({"choices": [{"finish_reason": "stop",
                                                   "message": {"content": content}}]}).encode())

    def test_sends_excerpts_and_applies_independent_grounded_verdicts(self):
        rows = [{"kind": "Co-op", "job_url": "graduate", "reqs": ["Undergrad only"]},
                {"kind": "Internship", "job_url": "phd", "reqs": ["School co-op program required"]},
                {"kind": "Internship", "job_url": "vague", "reqs": ["Background check"]}]
        texts = {
            "graduate": "Great coffee. Applicants must be pursuing a Bachelor's degree or higher. "
                        "Enrollment in a school co-op program is required.",
            "phd": "PhD students only. School co-op enrollment is optional.",
            "vague": "Interns join our team. Co-op students preferred.",
        }
        self.urlopen.side_effect = [
            self.response("masters", '“Bachelor\'s degree or higher”', "yes", "co-op program is required",
                          elig_p=0.9546, coop_p=0.9864),
            self.response("phd", "PhD students only", "no", "School co-op enrollment is optional", coop_p=0.06),
            self.response("undergrad", "undergraduate students only", "unclear", ""),
        ]
        out = label_rows(rows, {}, texts)
        self.assertEqual([(r["level"], r["elig"], r["coop"]) for r in out], [
            ("masters", "open", "yes"), ("phd", "no", "no"), ("unstated", "unclear", "unclear"),
        ])
        self.assertEqual([r["reqs"] for r in out], [None, None, ["Background check"]])
        self.assertEqual([(r["elig_p"], r["coop_p"]) for r in out], [(0.955, 0.986), (0.94, 0.06), (None, 0.5)])
        self.assertTrue(all("description" not in r for r in out))
        request = self.urlopen.call_args_list[0].args[0]
        body = json.loads(request.data)
        self.assertEqual(request.full_url, "http://host.docker.internal:1234/v1/chat/completions")
        self.assertFalse(request.has_header("Authorization"))
        self.assertEqual(body["model"], "prism-ml/bonsai-27b")
        self.assertEqual(body["reasoning_effort"], "none")
        self.assertEqual(body["response_format"]["type"], "json_schema")
        self.assertNotIn("Great coffee", body["messages"][1]["content"])

    def test_reuses_cache_and_retries_malformed_answer_on_next_run(self):
        rows = [{"kind": "Co-op", "job_url": "cached"},
                {"kind": "Co-op", "job_url": "bad"},
                {"kind": "Internship", "job_url": "good"},
                {"kind": "Full-time", "job_url": "full-time"},
                {"kind": "Internship", "job_url": "no-description"}]
        texts = {url: "Undergraduate students only." for url in ("cached", "bad", "good", "full-time")}
        known = previous_answers([
            {"job_url": "cached", "level": "masters", "elig": "open", "elig_p": 0.91, "coop_p": 0},
            {"job_url": "good", "level": "undergrad", "elig": "no", "coop": "unclear"},
        ])
        self.urlopen.side_effect = [io.BytesIO(b"not a JSON response"),
                                    self.response("undergrad", "Undergraduate students only", "unclear", "")]
        with patch.dict(os.environ, {"LM_STUDIO_BASE_URL": "http://127.0.0.1:4321/v1/",
                                    "LM_STUDIO_API_TOKEN": "test-token"}):
            out = label_rows(rows, known, texts)
        self.assertEqual([row["level"] for row in out], ["masters", None, "undergrad", None, None])
        self.assertEqual(self.urlopen.call_count, 2)
        request = self.urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:4321/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
        self.assertEqual(set(previous_answers(out)), {"cached", "good"})
        self.assertEqual([row["elig_p"] for row in out], [0.91, None, 0.94, None, None])

    def test_rejects_invalid_scores_without_overwriting_an_older_verdict(self):
        rows = [{"kind": "Co-op", "job_url": "u1"}]
        texts = {"u1": "Undergraduate students only. Co-op program enrollment is optional."}
        known = previous_answers([{"job_url": "u1", "level": "undergrad", "elig": "no", "coop": "no"}])
        for bad_score in (-0.01, 1.01, True, "0.5", float("nan")):
            with self.subTest(bad_score=bad_score):
                self.urlopen.return_value = self.response(
                    "undergrad", "Undergraduate students only", "no", "Co-op program enrollment is optional",
                    coop_p=bad_score,
                )
                self.assertEqual(previous_answers(label_rows(rows, known, texts)), known)

    def test_unavailable_server_stops_requests_and_preserves_rule_tags(self):
        rows = [{"kind": "Co-op", "job_url": "u1", "reqs": ["Undergrad only"]},
                {"kind": "Co-op", "job_url": "u2", "reqs": ["School co-op program required"]}]
        texts = {"u1": "Undergraduate students only.", "u2": "Co-op program enrollment required."}
        self.urlopen.side_effect = ConnectionRefusedError("server stopped")
        out = label_rows(rows, {}, texts)
        self.assertEqual(self.urlopen.call_count, 1)
        self.assertEqual([row["reqs"] for row in out], [row["reqs"] for row in rows])
        self.assertEqual(previous_answers(out), {})


if __name__ == "__main__":
    unittest.main()
