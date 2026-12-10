# JobHub

Co-op and internship listings from Indeed, Glassdoor and (with proxies) LinkedIn, scraped on a schedule into one searchable public list. One click opens the original posting. No accounts, no backend: the site is static files and one `jobs.json`.

## How it works

```
scraper (scheduled) ──read, merge, write──▶ s3://<bucket>/data/jobs.json ─┐
next build (static) ──aws s3 sync────────▶ s3://<bucket>/ (index.html…) ─┴▶ CloudFront ▶ browser
```

Each scraper run downloads the published `jobs.json`, adds the new jobs, dedupes them (same URL, or same title and company), keeps Canadian jobs posted in the last 7 days (`MAX_AGE_DAYS`; older ones are pruned), sorts newest first and uploads it again. The browser downloads that one file and filters it locally.

Job boards age out fast: a posting drops out of the search results within days, so board rows are pruned by **posted** date. A company's own feed lists every open role, internships posted months ago and still hiring included, so company rows are pruned by **when a run last saw them** instead.

| Path | What it is |
|---|---|
| `scraper/main.py` | Runs [python-jobspy](https://github.com/speedyapply/JobSpy) per search term and site, then loads, merges and publishes `jobs.json`. |
| `scraper/src/processors/aggregator.py` | The dedupe, the 7-day prune and the merge (`clean`, `merge`). |
| `scraper/companies.json` | The companies read straight from their own career feeds: `[{"name", "ats", "slug"}]`, where `ats` is `greenhouse`, `lever`, `ashby` or `smartrecruiters`. Unset `COMPANIES_FILE` to skip them. |
| `scraper/src/sources/ats.py` | Reads those public feeds (the same JSON the companies' career pages use): no blocking, full descriptions, exact dates, direct apply links. Keeps Canadian jobs with a co-op/intern or tech title. |
| `scraper/src/processors/eligibility.py` | Optional second layer using LM Studio locally or Jev via TypeSafe or OpenRouter. It reads eligibility excerpts, checks degree level and school co-op enrollment separately, and caches answers by job URL. |
| `scraper/src/processors/details.py` | Reads each posting's title and description into short fields: Co-op / Internship, Remote / Hybrid / On-site, employer-posted pay, term, tech stack, and eligibility notes (security clearance, citizens/PR only, school co-op program, year of study, GPA, French...). Descriptions themselves are not published. |
| `client/` | Next.js 16 + Tailwind, exported as static files (`output: 'export'`). Landing page and job list, split into Students and Full-time halves, with search, job type, province, role, date, work mode, degree level and co-op filters. Filters persist per half in `localStorage`. |
| `client/lib/jobs.ts` | `jobs.json` row type and the filter logic. |
| `client/lib/storage.ts` | Per-browser state (saved filters, the chosen half, Viewed / Applied marks), kept in `localStorage` and synced across open tabs. |

## Run locally

Scraper (Python 3.12):

```bash
cd scraper
cp .env.example .env          # leave S3_BUCKET_NAME empty: merges into data/jobs.json instead
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
.venv/bin/python -m unittest discover -s tests
```

With Docker, run `./run.sh` from Bash (Git Bash on Windows). With `S3_BUCKET_NAME` empty in
`scraper/.env`, the script keeps `jobs.json` and the private `descriptions.json.gz` in `scraper/data/`
between runs. A configured bucket selects S3 storage.

To enable local eligibility in LM Studio, load [Bonsai 27B](https://lmstudio.ai/models/prism-ml/bonsai-27b)
with a 4,096-token context and **Enable Thinking** off, then start the local server on port 1234.
Set `LM_STUDIO_MODEL` in `scraper/.env` to the exact ID returned by `/v1/models`
(for example, `prism-ml/bonsai-27b`). `run.sh` defaults to `http://host.docker.internal:1234/v1` for
Docker Desktop. Native Python defaults to `http://127.0.0.1:1234/v1`. Set `LM_STUDIO_BASE_URL` if
the container needs a different address, and `LM_STUDIO_API_TOKEN` if the server requires authentication.
LM Studio writes Bonsai's estimated scores to the same `elig_p` and `coop_p` fields as Jev.
`elig_p` is confidence in the degree label. `coop_p` estimates whether school co-op is required.
If the local server is unavailable, the run saves the jobs using the existing rules and retries the pending
classifications on a later run.

Client (Node 22.18+, Yarn 1):

```bash
cd client
mkdir -p public/data && cp ../scraper/data/jobs.json public/data/   # gitignored
yarn install
yarn dev                      # http://localhost:3000
yarn test                     # filter + storage logic
yarn lint && yarn build       # static site in out/
yarn format                   # prettier
```

## AWS setup

1. **S3 bucket**, private (Block Public Access on). Turn on **versioning**: it is the undo button if a bad run ever publishes a broken `jobs.json`. Add a lifecycle rule on prefix `data/` that expires **noncurrent versions after 7 days**, otherwise every run's old copy is kept forever.
2. **CloudFront distribution** with the bucket as origin through Origin Access Control (OAC), default root object `index.html`. Optionally map 403/404 to `/404.html`. The directory lives at `/jobs/`, exported as `jobs/index.html`, and S3 does not resolve folders on its own, so attach this CloudFront Function to the default behaviour (viewer request):
   ```js
   function handler(event) {
     var r = event.request;
     if (r.uri.endsWith('/')) r.uri += 'index.html';
     else if (!r.uri.split('/').pop().includes('.')) r.uri += '/index.html';
     return r;
   }
   ```
3. **Deploy the site**:
   ```bash
   cd client && yarn build
   aws s3 sync out s3://<bucket> --delete --exclude "data/*" --exclude "private/*"
   ```
   The `--exclude`s matter: without them `--delete` removes the scraper's `jobs.json` and its stored descriptions. Give `_next/static/*` a long cache (the file names change each build) and `index.html` a short one.
4. **Scraper schedule**: an EventBridge schedule running `scraper/Dockerfile` as an ECS Fargate task (or a GitHub Actions cron, free for public repos). Env vars come from `scraper/.env.example`. IAM: `s3:GetObject` and `s3:PutObject` on `arn:aws:s3:::<bucket>/data/jobs.json` and on the descriptions file (`private/descriptions.json.gz` by default: job descriptions, gzipped, never published, so a posting can be labelled in a later run that doesn't scrape it again), plus `s3:ListBucket` on `arn:aws:s3:::<bucket>` (each bucket used): without it S3 answers a missing file with 403 instead of 404, and the first run, which has no file yet, aborts instead of starting fresh. CloudFront can read the whole bucket, so keep that file out of reach: scope the OAC bucket policy to everything except `private/*`, or set `DESCRIPTIONS_BUCKET` to a second private bucket. Don't let runs overlap: an overlapping run fails its upload instead of losing data, but it wastes the scrape.
5. **Interval**: every 6 hours is a sensible floor. `MAX_AGE_DAYS` (default 7) controls the prune. Optionally set `HOURS_OLD` to about twice the interval so each run only fetches new postings, and keep `CACHE_SECONDS` (Cache-Control on `jobs.json`, default 300) below it.

`NEXT_PUBLIC_API_URL` is only needed if `jobs.json` lives on a different origin. It defaults to `/data/jobs.json`.

## Scraper settings

See `scraper/.env.example`. Defaults to `SITE_NAMES=indeed,glassdoor`. LinkedIn rate-limits (HTTP 429) without `PROXIES`; ZipRecruiter is US-only.

## Safety rails in the publish step

- A run that scrapes nothing, or ends with zero rows, exits 1 and leaves the published file alone.
- If the existing `jobs.json` can't be read (anything but "not found"), the run aborts instead of overwriting it.
- The upload is conditional on the ETag it read (`If-Match`), so two overlapping runs can't silently drop each other's rows.

## Known limits

- Filtering happens in the browser over the whole file (about 200 bytes per job). Fine for a few thousand jobs.
- Glassdoor often omits the province ("Toronto, Canada"); the province filter falls back to a table of major cities in `client/lib/jobs.ts`.
- Detail fields are keyword heuristics, not AI: expect some gaps and the odd wrong tag. The page tells visitors to check the posting.
- About 370 bytes per job with details; a few thousand jobs is roughly 1–2 MB (a few hundred KB gzipped).
- Viewed / Applied marks belong to one browser. They don't follow you to another device and are cleared with site data.

## License

Apache 2.0. Originally built by [jobless-devs](https://github.com/jobless-devs/Jobhub). Scraping by [JobSpy](https://github.com/speedyapply/JobSpy).
