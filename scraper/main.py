import os
import sys
from datetime import datetime

import boto3
from dotenv import load_dotenv
from jobspy import scrape_jobs

from src.processors.aggregator import aggregate_csv_files

load_dotenv()


def env_list(name: str, default: str = "") -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


SEARCH_TERMS = env_list("SEARCH_TERMS", "Software Engineer Co-op")
# LinkedIn needs PROXIES (429 without them); ZipRecruiter is US-only.
SITE_NAMES = env_list("SITE_NAMES", "indeed,glassdoor")
LOCATION = os.getenv("LOCATION", "Canada")
RESULTS_WANTED = int(os.getenv("RESULTS_WANTED", "15"))
COUNTRY_INDEED = os.getenv("COUNTRY_INDEED", "Canada")
HOURS_OLD = int(os.getenv("HOURS_OLD", "720"))  # Glue drops anything older than 30 days anyway
OFFSET = int(os.getenv("OFFSET", "0"))
PROXIES = env_list("PROXIES") or None
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")


def scrape_term(term: str, out_dir: str) -> int:
    """Scrape one term site by site, so one blocked site doesn't sink the run."""
    total = 0
    slug = term.replace(" ", "_").lower()
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    for site in SITE_NAMES:
        try:
            jobs = scrape_jobs(
                site_name=[site],
                search_term=term,
                location=LOCATION,
                results_wanted=RESULTS_WANTED,
                country_indeed=COUNTRY_INDEED,
                hours_old=HOURS_OLD,
                offset=OFFSET,
                proxies=PROXIES,
                verbose=0,
            )
        except Exception as e:
            print(f"  {site}: failed ({type(e).__name__}: {e})")
            continue
        print(f"  {site}: {len(jobs)} jobs")
        if len(jobs):
            jobs.to_csv(os.path.join(out_dir, f"jobs_{slug}_{site}_{stamp}.csv"), index=False)
            total += len(jobs)
    return total


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    run_dir = os.path.join(here, "data", "individual_run")
    agg_dir = os.path.join(here, "data", "aggregated")
    os.makedirs(run_dir, exist_ok=True)

    for term in SEARCH_TERMS:
        print(f"Scraping '{term}'")
        scrape_term(term, run_dir)

    aggregated = aggregate_csv_files(run_dir, agg_dir)
    if not aggregated:
        print("No jobs scraped; nothing to upload.")
        return 1  # non-zero so a scheduled run shows up as failed

    if not S3_BUCKET_NAME:
        print("S3_BUCKET_NAME not set; skipping upload.")
        return 0
    # The S3 put event triggers ProcessAggregatedJobsCsv -> Glue -> RDS.
    key = f"{datetime.now():%Y/%m/%d}/aggregated_jobs.csv"
    boto3.client("s3").upload_file(aggregated, S3_BUCKET_NAME, key)
    print(f"Uploaded to s3://{S3_BUCKET_NAME}/{key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
