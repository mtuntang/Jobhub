from datetime import date, timedelta

import pandas as pd

# The fields the client reads; keeps jobs.json small (descriptions are not published).
# kind..scraped come from details.enrich(); `scraped` is the last run that saw the job.
COLUMNS = [
    "title", "company", "location", "date_posted", "job_url",
    "kind", "mode", "pay", "season", "months", "stack", "reqs", "scraped", "source",
    "elig", "elig_p", "coop", "coop_p",  # second-layer answers (see eligibility.py)
]
MAX_AGE_DAYS = 7  # default; main.py reads MAX_AGE_DAYS from the env
# Trailing words that vary between boards for one employer ("L3Harris" vs "L3Harris Technologies").
SUFFIX = r"([\s,]+(limited|ltd|inc|corp|corporation|llc|co|company|technologies|technology|group|canada|holdings)\.?)+$"


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Dedupe by URL and across sites (first row wins), project to COLUMNS."""
    df = df.dropna(subset=["job_url"]).drop_duplicates(subset="job_url")
    # Same posting on Indeed and Glassdoor: keep the first copy.
    title = df["title"].fillna("").str.lower().str.strip()
    company = df["company"].fillna("").str.lower().str.replace(SUFFIX, "", regex=True).str.strip(" .,")
    df = df[~(title + "|" + company).duplicated()]
    # Same job, employer spelled differently on each board ("ARYZE Development and Construction Services" vs
    # "Aryze Developments Inc."): same title, city and pay, and the company names still start the same way.
    city = df["location"].fillna("").str.split(",").str[0].str.lower().str.strip()
    first_word = company.str.replace(r"[^a-z0-9 ]", "", regex=True).str.split().str[0]
    loose = title + "|" + city + "|" + df["pay"].fillna("").astype(str) + "|" + first_word
    df = df[~(loose.duplicated() & (first_word.str.len() > 3))]
    return df.reindex(columns=COLUMNS)


def merge(new: pd.DataFrame, old: list[dict], today: date, max_age_days: int = MAX_AGE_DAYS) -> list[dict]:
    """New scrape + the published list -> deduped Canadian jobs posted in the last max_age_days, newest first.

    This is also the prune: anything older is left out of the file that gets uploaded.
    """
    # New rows go first so their copy wins the dedupe.
    df = clean(pd.concat([new, pd.DataFrame(old, columns=COLUMNS)], ignore_index=True))
    posted = pd.to_datetime(df["date_posted"].astype(str).str[:10], format="%Y-%m-%d", errors="coerce")
    # Glassdoor dates are UTC, so a job can look posted "tomorrow"; never later than the scrape.
    posted = posted.clip(upper=pd.Timestamp(today))
    cutoff = pd.Timestamp(today - timedelta(days=max_age_days))
    # Company feeds list only open postings (a Waabi internship can stay up for a year), so age those by when
    # a run last saw them; job-board rows age by posting date.
    seen = pd.to_datetime(df["scraped"].astype(str).str[:10], format="%Y-%m-%d", errors="coerce")
    age = seen.where(df["source"].eq("company"), posted)
    keep = (age >= cutoff) & df["location"].str.contains("Canada", na=False)
    df = df[keep].assign(date_posted=posted[keep].dt.strftime("%Y-%m-%d"))
    df = df.sort_values("date_posted", ascending=False, kind="stable")
    return df.astype(object).where(df.notna(), None).to_dict("records")
