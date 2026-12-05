"""Second layer for eligibility: ask Jev about the postings the rules left undecided.

The rules in details.py read titles and keyword patterns. Half of the student postings say nothing
matchable about who may apply, a few say "Co-Op" while requiring a Master's, and some misread a floor
("an undergraduate degree or higher") as a cap. Every listed posting that isn't full-time is sent to Jev
(TypeSafe's decision model): its eligibility sentences and two questions, which degree level may apply
(Master's welcome / undergrad only / PhD only / not stated) and whether a school co-op program is required.
When Jev is sure of the level, its answer replaces the rules' degree tag.

Cost: $0.042 per million input tokens with free output, and the excerpt is ~4x smaller than the
description, so ~2,000 postings cost about $0.16, once: answers are cached per URL. Set JEV_REFRESH=1 to
ask again about postings that already have an answer. Off unless a key is set.
"""
import json
import os
import re
import threading
import time
import urllib.error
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


def settings() -> tuple[float, float, float, int, int]:
    """Read at call time, not import time: .env is loaded after this module is imported."""
    return (float(os.getenv("JEV_MIN_OPEN", "0.60")),  # p(open to masters) needed to say "Master's welcome"
            float(os.getenv("JEV_MIN_EXCL", "0.90")),  # p(undergrad only / PhD only) needed to say so
            float(os.getenv("JEV_MIN_COOP", "0.75")),  # p(co-op program required) needed to say so
            int(os.getenv("JEV_MAX", "0")),  # bounds the cost of one run; 0 = no cap, every posting
            int(os.getenv("JEV_RPM", "0")))  # 0 = as fast as the workers can go
# A choice, not a yes/no: on 20 real postings the noul never passed 0.85 for 11 of 13 postings that do
# accept Master's, while this picked the right class 14 times out of 16 verifiable ones.
QUESTION = "Which students may apply for this posting?"
CRITERIA = {
    "open_to_masters": "A Master's student is eligible: it names a Master's or graduate degree, accepts any "
                       "post-secondary/university student or any student pursuing a degree, or sets a floor such as "
                       "'an undergraduate degree or higher'.",
    "undergrad_only": "Only undergraduate/bachelor students (or diploma/college students) may apply, or a capped "
                      "year of study such as 2nd or 3rd year: a Master's student is not eligible.",
    "phd_only": "Only PhD/doctoral students may apply: a Master's student is not eligible.",
    "no_statement": "The posting does not say which degree level or program may apply.",
}
# The class Jev chose, as stored in `level`; "unstated" still marks the posting as asked.
LEVELS = {"open_to_masters": "masters", "undergrad_only": "undergrad", "phd_only": "phd"}
ELIG = {"masters": "open", "undergrad": "no", "phd": "no", "unstated": "unclear"}
# The rules' degree tags. When Jev is sure of the level its answer replaces them (rules misread "or higher").
DEGREE_TAGS = ("Undergrad only", "Grad students only (Master's/PhD)")
SKIP_KINDS = ("Full-time",)  # full-time roles aren't for students: Jev only reads the rest
# Second question, free in the same request: two different things. "Open to Master's" says nothing about
# whether the student must be enrolled in a school co-op program, and that is what decides most applications.
COOP_QUESTION = (
    "Does this posting require the applicant to be enrolled in a school co-op program or to be earning "
    "credit for a work term, rather than accepting any student who applies?"
)
MAX_EXCERPT = 1500  # characters, about 350 tokens
SENTENCE = re.compile(r"[^.\n]+\.?")
# Strong: the sentence itself states a requirement. Weak: it merely mentions students or terms.
STRONG = re.compile(
    r"must be|eligib|enrol|registered|pursu(ing|e)|currently (a|an)?\s*(student|enrolled)|"
    r"bachelor|undergrad|master'?s|mba|ph\.?d|diploma|degree in|open to|only|requirement|accredit|"
    r"co-?op (program|student|term|work term)|return\w* to (school|studies)|minimum (gpa|average)|"
    r"you (will )?(have|need)|qualification", re.I)
WEAK = re.compile(r"student|intern|co-?op|program|semester|term", re.I)


def excerpt(text: str, limit: int = MAX_EXCERPT) -> str:
    """The sentences that state who may apply, whole sentences only, strongest first.

    Cutting mid-sentence loses the requirement itself ("To be eligible ... you must be curr|").
    """
    sentences = [s.strip() for s in SENTENCE.findall(text or "") if s.strip()]
    strong = [s for s in sentences if STRONG.search(s)]
    weak = [s for s in sentences if s not in strong and WEAK.search(s)]
    out, size = [], 0
    for s in (strong + weak) or sentences:  # nothing about students at all: send the opening instead
        if size + len(s) > limit and out:
            continue  # skip a long sentence rather than truncating one
        out.append(s)
        size += len(s)
    return "\n".join(out)[:limit]


def level(probabilities: dict, min_open: float = 0.60, min_excl: float = 0.90) -> tuple[str, float]:
    """(level, probability): a level only when the model is clearly one way; anything mixed is "unstated"."""
    p = {k: probabilities.get(k) or 0 for k in CRITERIA}
    if p["open_to_masters"] >= min_open:
        return "masters", p["open_to_masters"]
    for cls in ("undergrad_only", "phd_only"):
        if p[cls] >= min_excl:
            return LEVELS[cls], p[cls]
    return "unstated", p["no_statement"]


def label(probabilities: dict, min_open: float = 0.60, min_excl: float = 0.90) -> str:
    """open / no / unclear: can a Master's student apply."""
    return ELIG[level(probabilities, min_open, min_excl)[0]]


def coop(coop_required: float, min_coop: float = 0.75) -> str:
    """School co-op program required, not required, or not stated clearly enough to say."""
    if coop_required >= min_coop:
        return "yes"
    if coop_required <= 1 - min_coop:
        return "no"
    return "unclear"


def in_scope(row) -> bool:
    """Every posting that isn't full-time, whatever its rule tags (asking is the cross-check)."""
    return bool(row.get("job_url")) and row.get("kind") not in SKIP_KINDS


def needs_asking(row, known: dict) -> bool:
    return in_scope(row) and row.get("job_url") not in known


def model_for(endpoint: str, model: str) -> str:
    """OpenRouter wants typesafe/jev-1.14: no vendor prefix missing, no patch version (jev-1.14.0 -> 400)."""
    if "openrouter" not in endpoint:
        return model
    name = model if "/" in model else f"typesafe/{model}"
    return re.sub(r"^(typesafe/jev-\d+\.\d+)\.\d+$", r"\1", name)


RETRYABLE = (401, 429, 500, 502, 503, 504)  # OpenRouter reports per-minute throttling as 401 too


def limiter(rpm: int):
    """Space requests evenly, only when asked to (rpm > 0).

    Not needed by default: the endpoint takes a burst of at least 8 concurrent calls. The 401 storm that
    first motivated pacing was a bug in this file (the results loop overwrote the API key), not a quota.
    Set JEV_RPM if a 401 ever comes back as something other than an isolated blip.
    """
    interval = 60.0 / max(rpm, 1) if rpm > 0 else 0.0
    lock, last = threading.Lock(), [0.0]

    def wait() -> None:
        with lock:
            now = time.monotonic()
            gap = last[0] + interval - now
            if gap > 0:
                time.sleep(gap)
                now += gap
            last[0] = now

    return wait


def ask_retry(ask, state: str, key: str, model: str, endpoint: str, tries: int = 3) -> dict:
    """Retry a throttled call. A genuinely bad key burns the tries and the row stays unlabelled."""
    for attempt in range(tries):
        try:
            return ask(state, key, model, endpoint)
        except urllib.error.HTTPError as e:
            if e.code not in RETRYABLE or attempt == tries - 1:
                raise
            time.sleep(5 * 2**attempt)
    raise RuntimeError("no attempts made")


def _ask(state: str, key: str, model: str | None = None, endpoint: str = TYPESAFE_API) -> dict:
    model = model_for(endpoint, model or "")
    body = {"model": model, "state": state, "questions": {
        "who": {"type": "choice", "instructions": QUESTION, "criteria": CRITERIA},
        "coop": {"type": "noul", "instructions": COOP_QUESTION}}}
    req = urllib.request.Request(endpoint, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    COSTS.append(float((data.get("usage") or {}).get("cost") or 0))
    answers = data.get("answers") or {}
    answer = answers.get("who") or {}
    if answer.get("type") != "choice" or not answer.get("probabilities"):  # refusal: unanswered
        raise ValueError(f"no choice answer ({answer.get('type')})")
    return {**answer["probabilities"], "coop_required": (answers.get("coop") or {}).get("noul")}


ANSWERS = ("level", "elig", "elig_p", "coop", "coop_p")


def previous_answers(rows: list[dict]) -> dict:
    """job_url -> the answers a previous run stored (the cache). Answers from before `level` existed (the
    old three-class question) don't count, so those postings are asked again with the current question."""
    return {r["job_url"]: {k: r.get(k) for k in ANSWERS} for r in rows if r.get("job_url") and r.get("level")}


def reconcile(df: pd.DataFrame) -> pd.DataFrame:
    """Where Jev settled the level, drop the rules' degree tags: one verdict per posting, not two that disagree."""
    for i in df.index[df["level"].isin(["masters", "undergrad", "phd"])]:
        tags = df.at[i, "reqs"] if "reqs" in df else None
        if isinstance(tags, (list, tuple)):
            kept = [t for t in tags if t not in DEGREE_TAGS]
            df.at[i, "reqs"] = kept or None
    return df


def label_rows(rows: list[dict], known: dict, texts: dict[str, str], **kw) -> list[dict]:
    """add_eligibility over published rows, reading each description from the private store by URL."""
    df = pd.DataFrame(rows)
    df["description"] = df["job_url"].map(texts)
    df = add_eligibility(df, known, **kw).drop(columns="description")
    return df.astype(object).where(df.notna(), None).to_dict("records")


def add_eligibility(df: pd.DataFrame, known: dict, api_key: str | None = None, ask=_ask) -> pd.DataFrame:
    """Adds `level` (masters / undergrad / phd / unstated), `elig` (open / no / unclear: may a Master's student
    apply), `elig_p` (the probability behind it), and `coop` / `coop_p`, for every posting that isn't full-time.
    `known` maps job_url to a previous run's answers (see previous_answers)."""
    df = df.assign(level=None, elig=None, elig_p=None, coop=None, coop_p=None)
    if "reqs" in df:
        df["reqs"] = df["reqs"].astype(object)  # reconcile() writes lists back into it
    known = {u: v for u, v in known.items() if v and v.get("level")}
    # Reused even with the layer off: a run without a key must not wipe the answers already paid for.
    for i in df.index[df["job_url"].isin(known)]:  # reuse answers from previous runs, co-op one included
        if in_scope(df.loc[i]):  # a posting now classed full-time drops its old answer
            for k in ANSWERS:
                df.at[i, k] = known[df.at[i, "job_url"]].get(k)
    if api_key is not None:  # an explicit key (or "" for off) wins over the environment
        conf = (TYPESAFE_API, api_key, os.getenv("JEV_MODEL", "jev-1.14.0")) if api_key else None
    else:
        conf = provider()
    if not conf:
        print("  eligibility layer off (no TYPESAFE_API_KEY or OPENROUTER_API_KEY)")
        return reconcile(df)
    endpoint, key, model = conf
    min_open, min_excl, min_coop, max_per_run, rpm = settings()

    if os.getenv("JEV_REFRESH", "").lower() in ("1", "true", "yes"):
        print("  eligibility layer: JEV_REFRESH set, asking again about postings that already have an answer")
        known = {}

    def text(i) -> str:  # a missing description is NaN, and str(NaN) would send Jev the word "nan"
        d = df.at[i, "description"] if "description" in df else None
        return excerpt(d) if isinstance(d, str) else ""

    todo = [i for i, row in df.iterrows() if needs_asking(row, known) and text(i)]
    if not todo:
        print("  eligibility layer: nothing new to ask")
        return reconcile(df)
    if max_per_run > 0:
        todo = todo[:max_per_run]
    pace = f"at {rpm}/min" if rpm > 0 else "no pacing"
    print(f"  eligibility layer: asking about {len(todo)} postings ({pace})")

    wait = limiter(rpm)

    def work(i):
        wait()
        try:
            return i, ask_retry(ask, text(i), key, model, endpoint)
        except Exception as e:  # a throttled or malformed answer leaves the row unclassified
            read = getattr(e, "read", None)
            detail = f": {read()[:160].decode('utf-8', 'replace')}" if read else ""
            print(f"  eligibility: failed ({type(e).__name__}: {e}){detail}")
            return i, None

    COSTS.clear()
    with ThreadPoolExecutor(8) as pool:
        for i, p in pool.map(work, todo):
            if p:
                lvl, prob = level(p, min_open, min_excl)  # not `key`: that name holds the API key
                df.at[i, "level"] = lvl
                df.at[i, "elig"] = ELIG[lvl]
                df.at[i, "elig_p"] = round(prob, 3)  # the probability behind the label shown
                if p.get("coop_required") is not None:
                    df.at[i, "coop"] = coop(p["coop_required"], min_coop)
                    df.at[i, "coop_p"] = round(p["coop_required"], 3)
    if COSTS:
        print(f"  eligibility layer: spent ${sum(COSTS):.4f}")
    return reconcile(df)
