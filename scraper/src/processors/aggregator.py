import os
from glob import glob

import pandas as pd

# Exactly the columns the Glue job inserts into the `jobs` table
# (Glue adds `city` itself; `id` is SERIAL). Extra jobspy columns would break the INSERT.
TABLE_COLUMNS = [
    "job_url", "site", "title", "company", "company_url", "location", "job_type",
    "date_posted", "interval", "min_amount", "max_amount", "currency", "is_remote",
    "emails", "description",
]


SUFFIX = r"[\s,]+(limited|ltd|inc|corp|corporation|llc|co)\.?$"


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Dedupe across sites and project to the table's columns."""
    df = df.dropna(subset=["job_url"]).drop_duplicates(subset="job_url")
    # Same posting on Indeed and Glassdoor: keep the first site's copy.
    company = df["company"].fillna("").str.lower().str.replace(SUFFIX, "", regex=True).str.strip(" .,")
    key = df["title"].str.lower().str.strip() + "|" + company
    df = df[~key.duplicated()]
    return df.reindex(columns=TABLE_COLUMNS)


def aggregate_csv_files(source_dir: str, output_dir: str) -> str | None:
    """Merge every CSV in source_dir into output_dir/aggregated_jobs.csv, then delete the inputs."""
    files = glob(os.path.join(source_dir, "*.csv"))
    if not files:
        return None

    combined = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df = clean(combined)
    print(f"Aggregated {len(combined)} rows -> {len(df)} after dedupe")

    os.makedirs(output_dir, exist_ok=True)
    out = os.path.join(output_dir, "aggregated_jobs.csv")
    df.to_csv(out, index=False)
    for f in files:
        os.remove(f)
    return out
