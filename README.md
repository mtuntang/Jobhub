# JobHub

Co-op and internship listings from Indeed, Glassdoor and (with proxies) LinkedIn, scraped daily into one searchable list. One click opens the original posting.

## How it works

```
scraper (Docker, scheduled)
  └─ aggregated_jobs.csv ──▶ S3  YYYY/MM/DD/aggregated_jobs.csv
                               └─ put event ──▶ Lambda ProcessAggregatedJobsCsv
                                                 └─ starts Glue job ──▶ RDS Postgres `jobs`
client (Next.js) ──GET──▶ API Gateway /jobs ──▶ Lambda FetchJobsDataFiltered ──▶ RDS
```

| Path | What it is |
|---|---|
| `scraper/` | Python. Runs [python-jobspy](https://github.com/speedyapply/JobSpy) per search term and site, dedupes, writes a CSV shaped for the `jobs` table, uploads to S3. |
| `scripts/glue/jobhub-glue-s3-to-rds.py` | Glue job: keeps the last 30 days of Canadian rows, inserts into Postgres (`ON CONFLICT DO NOTHING` on `job_url`). |
| `lambdas/functions/ProcessAggregatedJobsCsv.py` | S3 trigger that starts the Glue job. |
| `lambdas/functions/FetchJobsDataFiltered.py` | The jobs API. Optional filters: `location`, `postedWithin` (days), `title`. |
| `lambdas/layers/` | Shared DB config/connection and province mapping layers. |
| `database/create_tables.sql` | `jobs` table schema. |
| `client/` | Next.js 14 + Tailwind. Landing page and job list with search, province, role and date filters (filtered in the browser). |

`FetchJobsDataFiltered.py` is the one the client uses. `FetchJobsData.py` and `FetchJobsDataLimited.py` are older variants.

## Run locally

Scraper (Python 3.12):

```bash
cd scraper
cp .env.example .env          # leave S3_BUCKET_NAME empty to skip the upload
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python main.py      # writes data/aggregated/aggregated_jobs.csv
.venv/bin/python -m unittest discover -s tests
```

or with Docker: `./run.sh` (reads `scraper/.env`).

Client (Node 22.18+, Yarn 1):

```bash
cd client
cp .env.example .env.local    # set NEXT_PUBLIC_API_URL
yarn install
yarn dev                      # http://localhost:3000
yarn test                     # filter logic
yarn lint && yarn build
yarn format                   # prettier
```

Without `NEXT_PUBLIC_API_URL` the job list shows a "No API configured" message.

## AWS setup

1. **RDS Postgres**: run `database/create_tables.sql`.
2. **S3 bucket**: set it as `S3_BUCKET_NAME` for the scraper. Add an event notification for `PUT` on suffix `aggregated_jobs.csv` → `ProcessAggregatedJobsCsv`.
3. **Glue Python shell job** `jobhub-glue-s3-to-rds` (or set `GLUE_JOB_NAME` on the trigger Lambda) running `scripts/glue/jobhub-glue-s3-to-rds.py`. Job parameters: `--DB_HOST --DB_PORT --DB_NAME --DB_USER --DB_PASSWORD`, plus `--additional-python-modules psycopg2-binary`. It needs a network connection to the RDS VPC. The trigger passes `--S3_PATH`.
4. **Lambda `ProcessAggregatedJobsCsv`**: role needs `glue:StartJobRun`.
5. **Lambda `FetchJobsDataFiltered`** (Python): env `DB_HOST DB_PORT DB_NAME DB_USER DB_PASSWORD`, optional `CORS_ORIGIN` (default `*`). Layers: the three in `lambdas/layers/` plus a **psycopg2 layer built for Amazon Linux**. `lambdas/packages/` has no compiled `_psycopg` binary, so it won't import as is. Put it in the RDS VPC.
6. **API Gateway** `GET /jobs` → `FetchJobsDataFiltered`. Proxy and non-proxy integrations both work. Enable CORS for the client's origin.
7. **Client**: build with `--build-arg NEXT_PUBLIC_API_URL=https://<api-id>.execute-api.<region>.amazonaws.com/prod/jobs` (`client/Dockerfile`) or set the env var on your host. It is inlined at build time.
8. **Scraper schedule**: e.g. an EventBridge-scheduled ECS task from `scraper/Dockerfile`, with `s3:PutObject` on the bucket and the env vars from `scraper/.env.example`. It exits non-zero when nothing was scraped.

## Scraper settings

See `scraper/.env.example`. Defaults to `SITE_NAMES=indeed,glassdoor`. LinkedIn rate-limits (HTTP 429) without `PROXIES`; ZipRecruiter is US-only.

## Known limits

- Filtering happens in the browser over the full list. Fine for a few thousand rows; beyond that use the Lambda's query params and add pagination.
- Glassdoor often omits the province ("Toronto, Canada"); the province filter falls back to a table of major cities in `client/lib/jobs.ts`.

## License

Apache 2.0. Scraping by [JobSpy](https://github.com/speedyapply/JobSpy).
