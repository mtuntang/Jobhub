"""Refetch descriptions by job id for listed postings that have none stored.

A posting stays listed after the search that found it stops returning it, and before the private
description store existed its text was thrown away. Without text the eligibility layer can't read it.
Both boards answer by id, so the gap is filled directly instead of hoping a search turns it up again:

- Indeed: the same GraphQL API jobspy searches with, `jobData(jobKeys: [...])`, 25 keys per request.
- Glassdoor: jobspy's JobDetails query by listing id, 25 per request. It answers 403 on a cold session,
  so one search page runs first to get the cookies a real search would have.
- Lever: the public posting API, one request per posting.
"""
import json
import re

import requests
from jobspy.glassdoor import Glassdoor
from jobspy.glassdoor.constant import headers as glassdoor_headers
from jobspy.glassdoor.constant import search_query
from jobspy.indeed.constant import headers as indeed_headers
from jobspy.model import Country, DescriptionFormat, ScraperInput, Site
from jobspy.util import RequestsRotating, TLSRotating, create_session, description_fields

BATCH = 25
INDEED_API = "https://apis.indeed.com/graphql"
INDEED_QUERY = "query J { jobData(jobKeys: %s) { results { job { key description { html } } } } }"


def _markdown(html: str | None) -> str | None:
    return description_fields(html, DescriptionFormat.MARKDOWN).get("description") if html else None


def _indeed(keys: dict[str, str], proxies) -> dict[str, str]:
    """job key -> description."""
    inp = ScraperInput(site_type=[Site.INDEED], country_indeed=Country.CANADA)
    session = create_session(RequestsRotating(proxies), inp,
                             indeed_headers | {"indeed-co": "CA", "indeed-locale": "en-CA"})
    out = {}
    ids = list(keys)
    for start in range(0, len(ids), BATCH):
        batch = ids[start:start + BATCH]
        try:
            r = session.post(INDEED_API, json={"query": INDEED_QUERY % json.dumps(batch)}, timeout=30)
            r.raise_for_status()
            for result in ((r.json().get("data") or {}).get("jobData") or {}).get("results") or []:
                job = result.get("job") or {}
                if text := _markdown((job.get("description") or {}).get("html")):
                    out[job["key"]] = text
        except Exception as e:  # one failed batch leaves those rows for the next run
            print(f"  refetch indeed: batch failed ({type(e).__name__}: {e})")
    return out


def _glassdoor(ids: list[str], proxies) -> dict[str, str]:
    """'gd-<listing id>' -> description."""
    inp = ScraperInput(site_type=[Site.GLASSDOOR], country_indeed=Country.CANADA, search_term="co-op",
                       location="Canada", description_format=DescriptionFormat.MARKDOWN,
                       **({"proxies": proxies} if proxies else {}))  # the model rejects proxies=None
    g = Glassdoor()
    g.scraper_input = inp
    g.base_url = "https://www.glassdoor.ca"
    g.session = create_session(TLSRotating(proxies), inp, glassdoor_headers)
    try:  # warm the session: JobDetails is 403 until a search has run
        variables = g._search_variables() or {}
        g._graph("JobSearchResultsQuery", search_query, {**variables, "pageNumber": 1, "pageCursor": None})
    except Exception as e:
        print(f"  refetch glassdoor: warm-up failed ({type(e).__name__}: {e})")
        return {}
    details = g._fetch_details(ids)  # batches of 25 internally; logs and returns what it got on failure
    return {i: d["description"] for i, d in details.items() if d.get("description")}


def _lever(urls: list[str]) -> dict[str, str]:
    out = {}
    for url in urls:
        m = re.search(r"jobs\.lever\.co/([^/]+)/([0-9a-f-]{36})", url)
        if not m:
            continue
        try:
            r = requests.get(f"https://api.lever.co/v0/postings/{m[1]}/{m[2]}", timeout=20)
            if r.ok:
                p = r.json()
                intro = (p.get("descriptionPlain") or "").strip() or re.sub("<[^>]+>", " ", p.get("description") or "")
                parts = [intro] + [
                    f"{x.get('text', '')}\n{re.sub('<[^>]+>', ' ', x.get('content', ''))}" for x in p.get("lists") or []
                ] + [p.get("additionalPlain")]
                body = "\n\n".join(s.strip() for s in parts if s and s.strip())
                if body:
                    out[url] = body
        except Exception as e:
            print(f"  refetch lever: {url} failed ({type(e).__name__})")
    return out


def refetch(urls: list[str], proxies=None) -> dict[str, str]:
    """job_url -> description, for whichever of `urls` a board still serves. Unknown sites are skipped."""
    indeed = {m[1]: u for u in urls if (m := re.search(r"indeed\.com/viewjob\?jk=([0-9a-f]+)", u))}
    glassdoor = {f"gd-{m[1]}": u for u in urls if (m := re.search(r"glassdoor\.[a-z.]+/.*[?&]jl=(\d+)", u))}
    lever = [u for u in urls if "jobs.lever.co" in u]
    out: dict[str, str] = {}
    if indeed:
        out |= {indeed[k]: t for k, t in _indeed(indeed, proxies).items() if k in indeed}
    if glassdoor:
        out |= {glassdoor[i]: t for i, t in _glassdoor(list(glassdoor), proxies).items() if i in glassdoor}
    if lever:
        out |= _lever(lever)
    return out
