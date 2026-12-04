"""Second layer for eligibility: ask Jev about the postings the rules left undecided.

The rules in details.py read titles and keyword patterns. Half of the student postings say nothing
matchable about who may apply, and a few say "Co-Op" while requiring a Master's. For those only, this
sends Jev (TypeSafe's decision model) the eligibility sentences of the posting and one yes/no question:
is a Master's student in a co-op program eligible?

Cost: $0.042 per million input tokens with free output, and the excerpt is ~4x smaller than the
description, so a few hundred postings cost a cent or two. Off unless TYPESAFE_API_KEY is set.
"""
import json
import os
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

TYPESAFE_API = "https://api.typesafe.ai/v1/systemone"
OPENROUTER_API = "https://openrouter.ai/api/v1/systemone"
COSTS: list[float] = []  # usage.cost reported by the API, summed for the run log


def provider() -> tuple[str, str, str] | None:
    """(endpoint, key, model) for whichever key is configured. Read at call time: .env loads after import."""
    if key := os.getenv("TYPESAFE_API_KEY"):
        return TYPESAFE_API, key, os.getenv("JEV_MODEL", "jev-1.14.0")
    if key := os.getenv("OPENROUTER_API_KEY"):
        return OPENROUTER_API, key, os.getenv("JEV_MODEL", "typesafe/jev-1.14")
    return None


def settings() -> tuple[float, int]:
    """Read at call time, not import time: .env is loaded after this module is imported."""
    return (float(os.getenv("JEV_MIN_P", "0.85")),  # below this the answer is shown as nothing
            int(os.getenv("JEV_MAX", "200")))  # bounds the cost of one run
STUDENT_KINDS = ("Co-op", "Internship")
DEGREE_TAGS = ("Undergrad only", "Grad students only")  # the rules already decided these
QUESTION = (
    "Is a Master's student enrolled in a co-op program at a Canadian university eligible to apply "
    "for this posting?"
)
MAX_EXCERPT = 1200  # characters, about 300 tokens
SENTENCE = re.compile(r"[^.\n]+\.?")
APPLY_WORDS = re.compile(
    r"student|enrol|registered|pursu|degree|diploma|bachelor|undergrad|master|mba|ph\.?d|graduate|"
    r"co-?op|intern|program|programme|eligible|eligibility|requirement|must|only|accredit|semester|term",
    re.I,
)


def excerpt(text: str, limit: int = MAX_EXCERPT) -> str:
    """Only the sentences about who may apply: smaller and less noise than the whole description."""
    parts, size = [], 0
    for sentence in SENTENCE.findall(text or ""):
        sentence = sentence.strip()
        if sentence and APPLY_WORDS.search(sentence):
            parts.append(sentence)
            size += len(sentence)
            if size >= limit:
                break
    return "\n".join(parts)[:limit]


def label(p: float, min_confident: float = 0.85) -> str:
    if p >= min_confident:
        return "open"
    if p <= 1 - min_confident:
        return "no"
    return "unclear"


def needs_asking(row, known: dict) -> bool:
    """Only student postings the rules could not decide on, that we have not asked about before."""
    if row.get("kind") not in STUDENT_KINDS or row.get("job_url") in known:
        return False
    tags = row.get("reqs")
    tags = tags if isinstance(tags, (list, tuple)) else []  # pandas turns a missing list into NaN
    return not any(tag in tags for tag in DEGREE_TAGS)


def _ask(state: str, key: str, model: str | None = None, endpoint: str = TYPESAFE_API) -> float:
    body = {"model": model, "state": state,
            "questions": {"masters": {"type": "noul", "instructions": QUESTION}}}
    req = urllib.request.Request(endpoint, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    COSTS.append(float((data.get("usage") or {}).get("cost") or 0))
    answer = (data.get("answers") or {}).get("masters") or {}
    if answer.get("type") != "noul" or answer.get("noul") is None:  # refusal: treat as unanswered
        raise ValueError(f"no noul answer ({answer.get('type')})")
    return float(answer["noul"])


def add_eligibility(df: pd.DataFrame, known: dict, api_key: str | None = None, ask=_ask) -> pd.DataFrame:
    """Adds `elig` (open / no / unclear) and `elig_p` (probability) where the rules were silent."""
    df = df.assign(elig=None, elig_p=None)
    conf = provider()
    if api_key:  # tests and callers can pass a key without env
        conf = (TYPESAFE_API, api_key, os.getenv("JEV_MODEL", "jev-1.14.0"))
    if not conf:
        print("  eligibility layer off (no TYPESAFE_API_KEY or OPENROUTER_API_KEY)")
        return df
    endpoint, key, model = conf
    min_confident, max_per_run = settings()

    known = {u: v for u, v in known.items() if v and v[0]}
    for url, (shared, p) in known.items():  # reuse labels from previous runs (the cache)
        rows = df.index[df["job_url"] == url]
        if len(rows):
            df.loc[rows, ["elig", "elig_p"]] = [shared, p]

    todo = [i for i, row in df.iterrows() if needs_asking(row, known) and excerpt(str(row.get("description") or ""))]
    if not todo:
        print("  eligibility layer: nothing new to ask")
        return df
    todo = todo[:max_per_run]
    print(f"  eligibility layer: asking about {len(todo)} postings")

    def work(i):
        try:
            return i, ask(excerpt(str(df.at[i, "description"])), key, model, endpoint)
        except Exception as e:  # a throttled or malformed answer leaves the row unclassified
            print(f"  eligibility: failed ({type(e).__name__}: {e})")
            return i, None

    COSTS.clear()
    with ThreadPoolExecutor(8) as pool:
        for i, p in pool.map(work, todo):
            if p is not None:
                df.at[i, "elig"] = label(p, min_confident)
                df.at[i, "elig_p"] = round(p, 3)
    if COSTS:
        print(f"  eligibility layer: spent ${sum(COSTS):.4f}")
    return df
