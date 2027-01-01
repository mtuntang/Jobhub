import gzip
import hashlib
import json
import os
import sys
from datetime import date, datetime

import boto3
import pandas as pd
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from jobspy import scrape_jobs

from src.processors.aggregator import merge
from src.processors.details import enrich
from src.processors.eligibility import label_rows, previous_answers
from src.sources.ats import scrape_companies
from src.sources.linkedin import scrape_linkedin
from src.sources.refetch import refetch

load_dotenv()


def env_list(name: str, default: str = "") -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


def expand_terms(terms: list[str]) -> list[str]:
    """'{year}' becomes this year and next, so seasonal terms don't go stale in January.

    Big employers title student roles "Summer 2027 Internship", not "X Co-op", and those are the terms
    that surface them on Indeed and Glassdoor.
    """
    year = datetime.now().year
    out = []
    for t in terms:
        out += [t.replace("{year}", str(y)) for y in (year, year + 1)] if "{year}" in t else [t]
    return list(dict.fromkeys(out))


# {year} expands to this year and next (see expand_terms), which is how the big employers title student roles.
SEARCH_TERMS = expand_terms(env_list("SEARCH_TERMS", "Software Engineer Co-op"))
# LinkedIn runs through src/sources/linkedin.py (a camoufox browser, no proxies needed); ZipRecruiter is US-only.
SITE_NAMES = env_list("SITE_NAMES", "indeed,glassdoor")
LOCATION = os.getenv("LOCATION", "Canada")
# Per term, per site, per run. The boards rank by relevance, so a low cap drops the same lower-ranked postings
# every run (more frequent runs don't recover them); 200 covers every student term in a week's window.
RESULTS_WANTED = int(os.getenv("RESULTS_WANTED", "200"))
COUNTRY_INDEED = os.getenv("COUNTRY_INDEED", "Canada")
MAX_AGE_DAYS = int(os.getenv("MAX_AGE_DAYS", "7"))  # jobs posted earlier are pruned from jobs.json
HOURS_OLD = int(os.getenv("HOURS_OLD", str(MAX_AGE_DAYS * 24)))  # no point fetching what gets pruned
OFFSET = int(os.getenv("OFFSET", "0"))
PROXIES = env_list("PROXIES") or None
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
JOBS_KEY = os.getenv("JOBS_KEY", "data/jobs.json")
CACHE_SECONDS = int(os.getenv("CACHE_SECONDS", "300"))
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_PATH = os.path.join(HERE, "data", "jobs.json")
# Company career feeds (Greenhouse/Lever/Ashby/SmartRecruiters); set COMPANIES_FILE= (empty) to skip them.
COMPANIES_FILE = os.getenv("COMPANIES_FILE", os.path.join(HERE, "companies.json"))
# Descriptions are kept privately (never in jobs.json) so a posting can be labelled, or re-labelled after a
# rule fix, in a later run that doesn't scrape it again. Set DESCRIPTIONS_KEY= (empty) to keep none.
DESCRIPTIONS_KEY = os.getenv("DESCRIPTIONS_KEY", "private/descriptions.json.gz")
DESCRIPTIONS_BUCKET = os.getenv("DESCRIPTIONS_BUCKET") or S3_BUCKET_NAME
LOCAL_DESCRIPTIONS = os.path.join(HERE, "data", "descriptions.json.gz")
# Listed postings with no stored text get it fetched by job id (Indeed, Glassdoor, Lever). 0 to skip.
REFETCH_MISSING = os.getenv("REFETCH_MISSING", "1") not in ("0", "false", "no", "")


def scrape_term(term: str) -> list[pd.DataFrame]:
    """Scrape one term site by site, so one blocked site doesn't sink the run."""
    frames = []
    for site in SITE_NAMES:
        try:
            if site == "linkedin":  # jobspy's LinkedIn path gets 429s without proxies; this one drives a browser
                jobs = scrape_linkedin(term, LOCATION, RESULTS_WANTED, HOURS_OLD, OFFSET, PROXIES)
            else:
                jobs = scrape_jobs(
                    site_name=[site],
                    search_term=term,
                    location=LOCATION,
                    results_wanted=RESULTS_WANTED,
                    country_indeed=COUNTRY_INDEED,
                    hours_old=HOURS_OLD,
                    offset=OFFSET,
                    proxies=PROXIES,
                    fetch_description=True,  # Glassdoor omits descriptions otherwise; details are parsed from them
                    verbose=0,
                )
        except Exception as e:
            print(f"  {site}: failed ({type(e).__name__}: {e})")
            continue
        print(f"  {site}: {len(jobs)} jobs")
        if len(jobs):
            frames.append(jobs)
    return frames


def load(s3) -> tuple[list[dict], str | None]:
    """The published list and its ETag. A missing file means first run; any other failure aborts."""
    if s3 is None:
        if not os.path.exists(LOCAL_PATH):
            return [], None
        with open(LOCAL_PATH, "rb") as f:
            raw = f.read()
        return json.loads(raw), hashlib.sha256(raw).hexdigest()  # a local "ETag", checked again in save()
    try:
        obj = s3.get_object(Bucket=S3_BUCKET_NAME, Key=JOBS_KEY)
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            return [], None
        raise  # never overwrite a file we couldn't read
    return json.loads(obj["Body"].read()), obj["ETag"]


def save(s3, rows: list[dict], etag: str | None) -> None:
    body = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if s3 is None:
        os.makedirs(os.path.dirname(LOCAL_PATH), exist_ok=True)
        if os.path.exists(LOCAL_PATH):
            with open(LOCAL_PATH, "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() != etag:
                    # Another run wrote the file after we read it: refuse, like the S3 If-Match, instead of
                    # silently dropping its rows.
                    raise RuntimeError(f"{LOCAL_PATH} changed during this run; not overwriting it")
        with open(LOCAL_PATH, "wb") as f:
            f.write(body)
        return
    # Conditional write: if another run published after we read, fail instead of dropping its rows.
    condition = {"IfMatch": etag} if etag else {"IfNoneMatch": "*"}
    s3.put_object(
        Bucket=S3_BUCKET_NAME,
        Key=JOBS_KEY,
        Body=body,
        ContentType="application/json",
        CacheControl=f"public, max-age={CACHE_SECONDS}",
        **condition,
    )


def load_texts(s3) -> dict[str, str]:
    """job_url -> description from earlier runs. Missing means first run; any other failure aborts, since
    saving afterwards would replace the store with this run's texts only."""
    if not DESCRIPTIONS_KEY:
        return {}
    if s3 is None:
        if not os.path.exists(LOCAL_DESCRIPTIONS):
            return {}
        with gzip.open(LOCAL_DESCRIPTIONS, "rt", encoding="utf-8") as f:
            return json.load(f)
    try:
        obj = s3.get_object(Bucket=DESCRIPTIONS_BUCKET, Key=DESCRIPTIONS_KEY)
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            return {}
        raise
    return json.loads(gzip.decompress(obj["Body"].read()))


def save_texts(s3, texts: dict[str, str]) -> None:
    if not DESCRIPTIONS_KEY:
        return
    body = gzip.compress(json.dumps(texts, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    if s3 is None:
        os.makedirs(os.path.dirname(LOCAL_DESCRIPTIONS), exist_ok=True)
        with open(LOCAL_DESCRIPTIONS, "wb") as f:
            f.write(body)
        return
    s3.put_object(Bucket=DESCRIPTIONS_BUCKET, Key=DESCRIPTIONS_KEY, Body=body,
                  ContentType="application/gzip", CacheControl="private, no-store")


def main() -> int:
    frames = []
    if COMPANIES_FILE:
        print(f"Company feeds ({os.path.basename(COMPANIES_FILE)})")
        companies = scrape_companies(COMPANIES_FILE)
        if companies is not None:
            frames.append(companies)  # first, so a company's own posting wins the dedupe over board copies
    for term in SEARCH_TERMS:
        print(f"Scraping '{term}'")
        frames += scrape_term(term)
    if not frames:
        print("No jobs scraped; keeping the published file.")
        return 1  # non-zero so a scheduled run shows up as failed

    s3 = boto3.client("s3") if S3_BUCKET_NAME else None
    old, etag = load(s3)
    texts = load_texts(s3)
    today = date.today()
    data = enrich(pd.concat(frames, ignore_index=True).drop_duplicates("job_url"), today.isoformat())
    texts.update({u: d for u, d in zip(data["job_url"], data["description"]) if isinstance(d, str) and d.strip()})
    rows = merge(data, old, today, MAX_AGE_DAYS)
    if not rows:
        print("Nothing left after filtering; keeping the published file.")
        return 1
    missing = [r["job_url"] for r in rows if not (texts.get(r["job_url"]) or "").strip()]  # blank counts as missing
    if missing and REFETCH_MISSING:
        found = refetch(missing, PROXIES)
        texts.update(found)
        print(f"Refetched {len(found)} of {len(missing)} missing descriptions by job id")
    # Second layer, after merge so nothing pruned or deduped is paid for: ask Jev about every posting that isn't
    # full-time and has no answer yet, this run's and older ones alike, using the stored text (no-op without a key).
    rows = label_rows(rows, previous_answers(old), texts)

    save(s3, rows, etag)
    kept_texts = {r["job_url"]: texts[r["job_url"]] for r in rows if r["job_url"] in texts}
    save_texts(s3, kept_texts)  # only what is still listed, so the store doesn't grow forever
    target = f"s3://{S3_BUCKET_NAME}/{JOBS_KEY}" if s3 else LOCAL_PATH
    kept = {r["job_url"] for r in rows}
    dropped = sum(1 for r in old if r.get("job_url") not in kept)  # stale by date, or collapsed into a duplicate
    print(f"Published {len(rows)} jobs (was {len(old)}, dropped {dropped} stale or duplicate) to {target}")
    print(f"Kept {len(kept_texts)} descriptions privately ({len(rows) - len(kept_texts)} listed jobs have none)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
