"""Jobs straight from company career feeds (Greenhouse, Lever, Ashby, SmartRecruiters).

These are the public JSON feeds the companies' own career pages use, so they don't block and they carry
full descriptions, exact posting dates and direct apply links. Output matches jobspy's columns, so it goes
through the same details.enrich() and aggregator.merge().
"""
import html
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pandas as pd

# Words case-insensitive; province codes case-sensitive so "on" / "ab" in prose don't count.
CANADA = re.compile(
    r"(?i:\bcanada\b|\bontario\b|british columbia|\balberta\b|\bqu[eé]bec\b|\bmanitoba\b|saskatchewan|nova scotia|"
    r"new brunswick|newfoundland|\btoronto\b|\bvancouver\b|\bmontr[eé]al\b|\bottawa\b|\bwaterloo\b|\bcalgary\b|"
    r"\bedmonton\b|\bwinnipeg\b|\bhalifax\b|\bkitchener\b|\bmississauga\b|\boakville\b|\bburnaby\b|\bvictoria\b)|"
    r"\b(ON|BC|AB|QC|MB|SK|NS|NB|NL|PE)\b")
# Keep student roles of any kind, plus tech roles. Big employers also post sales, finance, retail...
# shortcut: title keywords only, widen if relevant postings go missing.
RELEVANT = re.compile(
    r"\bco-?\s?op\b|\bcoop\b|\bintern(ship)?s?\b|\bstagiaire\b|\bstudent\b|\bnew grad|"
    r"software|developer|engineer|engineering|\bdata\b|machine learning|\bml\b|\bai\b|research|scientist|devops|"
    r"cloud|secur|cyber|\bIT\b|network|\bqa\b|quality assurance|\btest|analyst|analytics|product manager|"
    r"\bux\b|designer|programmer|firmware|embedded|hardware|infrastructure|platform|sre\b|d[eé]veloppeu", re.I)
JOB_TYPE = {  # ATS employment type -> jobspy job_type, which details.kind() understands
    "intern": "internship", "internship": "internship", "co-op": "internship", "full-time": "fulltime",
    "fulltime": "fulltime", "permanent": "fulltime", "part-time": "parttime", "parttime": "parttime",
    "contract": "contract", "temporary": "temporary", "contractor": "contract",
}
INTERVAL = {"1 YEAR": "yearly", "1 HOUR": "hourly", "1 MONTH": "monthly", "per-year-salary": "yearly",
            "per-hour-wage": "hourly", "per-month-salary": "monthly"}
WORKPLACE = {"remote": "Remote", "hybrid": "Hybrid", "onsite": "On-site", "on-site": "On-site", "inperson": "On-site"}


def _get(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (JobHub; +https://github.com/mtuntang/Jobhub)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def text(markup: str | None) -> str:
    """HTML (possibly entity-escaped twice, as Greenhouse sends it) -> plain text."""
    s = html.unescape(markup or "")
    s = re.sub(r"<(br|/p|/li|/div|/h\d)[^>]*>", "\n", s, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()


def _canadian(*places: str | None) -> str | None:
    """The first Canadian place, made to end in ', Canada' so the merge's Canada filter keeps it."""
    for p in places:
        if p and CANADA.search(p):
            return p if re.search(r"canada", p, re.I) else f"{p}, Canada"
    return None


def _in_country(place: str | None, country: str | None) -> str | None:
    """'Toronto' + country Canada -> 'Toronto, Canada' (but 'Canada' stays 'Canada')."""
    if place and country in ("Canada", "CA") and "canada" not in place.lower():
        return f"{place}, Canada"
    return place


def _day(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):  # Lever: epoch milliseconds
        return datetime.fromtimestamp(value / 1000, timezone.utc).date().isoformat()
    return str(value)[:10]


def _row(company, title, location, posted, url, description, job_type=None, workplace=None, pay=None):
    lo, hi, interval, currency = pay or (None, None, None, None)
    return {
        "site": "company", "source": "company", "company": company, "title": title, "location": location, "date_posted": posted,
        "job_url": url, "description": description, "job_type": JOB_TYPE.get((job_type or "").strip().lower()),
        "workplace": WORKPLACE.get((workplace or "").replace(" ", "").lower()), "is_remote": workplace == "remote",
        "min_amount": lo, "max_amount": hi, "interval": interval, "currency": currency,
        "salary_source": "direct_data" if lo is not None else None,
    }


def greenhouse(company: str, slug: str) -> list[dict]:
    jobs = _get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")["jobs"]
    rows = []
    for j in jobs:
        offices = [o.get("name") for o in j.get("offices") or []]
        loc = _canadian((j.get("location") or {}).get("name"), *offices)
        if loc:
            rows.append(_row(company, j["title"], loc, _day(j.get("first_published") or j.get("updated_at")),
                             j["absolute_url"], text(j.get("content"))))
    return rows


def lever_text(j: dict) -> str:
    """A Lever posting as plain text: intro, list sections, closing. Also used by refetch."""
    # Some postings leave descriptionPlain empty and only fill the HTML (PointClickCare): fall back to it.
    intro = (j.get("descriptionPlain") or "").strip() or text(j.get("description"))
    return "\n".join(filter(None, [intro, *(text(x.get("content")) for x in j.get("lists") or []),
                                   (j.get("additionalPlain") or "").strip() or text(j.get("additional"))]))


def lever(company: str, slug: str) -> list[dict]:
    rows = []
    for j in _get(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
        cat = j.get("categories") or {}
        places = [cat.get("location"), *(cat.get("allLocations") or [])]
        loc = _canadian(*places) or _canadian(_in_country(cat.get("location"), j.get("country")))
        if not loc:
            continue
        sal = j.get("salaryRange") or {}
        pay = (sal.get("min"), sal.get("max"), INTERVAL.get(sal.get("interval")), sal.get("currency")) if sal else None
        rows.append(_row(company, j["text"], loc, _day(j.get("createdAt")), j["hostedUrl"], lever_text(j),
                         cat.get("commitment"), j.get("workplaceType"), pay))
    return rows


def ashby(company: str, slug: str) -> list[dict]:
    rows = []
    for j in _get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")["jobs"]:
        if j.get("isListed") is False:
            continue
        secondary = j.get("secondaryLocations") or []
        country = ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry")
        places = [_in_country(j.get("location"), country)]
        for s in secondary:
            c = ((s.get("address") or {}).get("postalAddress") or {}).get("addressCountry")
            places.append(_in_country(s.get("location"), c))
        loc = _canadian(*places)
        if not loc:
            continue
        pay = None
        for c in (j.get("compensation") or {}).get("summaryComponents") or []:
            if c.get("compensationType") == "Salary" and c.get("minValue") is not None:
                pay = (c["minValue"], c.get("maxValue"), INTERVAL.get(c.get("interval")), c.get("currencyCode"))
                break
        employment = {"FullTime": "full-time", "PartTime": "part-time", "Intern": "intern",
                      "Contract": "contract", "Temporary": "temporary"}.get(j.get("employmentType"))
        rows.append(_row(company, j["title"], loc, _day(j.get("publishedAt")), j["jobUrl"],
                         j.get("descriptionPlain") or text(j.get("descriptionHtml")), employment,
                         j.get("workplaceType"), pay))
    return rows


def smartrecruiters(company: str, slug: str) -> list[dict]:
    listing = _get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&country=ca")["content"]
    rows = []
    for j in listing:
        if not RELEVANT.search(j.get("name", "")):
            continue  # the description is one extra request per job; skip irrelevant ones before paying it
        d = _get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings/{j['id']}")
        loc = j.get("location") or {}
        sections = (d.get("jobAd") or {}).get("sections") or {}
        body = "\n".join(text(s.get("text")) for s in sections.values() if isinstance(s, dict))
        level = (j.get("experienceLevel") or {}).get("label", "")
        employment = "intern" if "intern" in level.lower() else (j.get("typeOfEmployment") or {}).get("label")
        workplace = "remote" if loc.get("remote") else "hybrid" if loc.get("hybrid") else None
        rows.append(_row(company, j["name"], _canadian(loc.get("fullLocation")) or "Canada", _day(j.get("releasedDate")),
                         d.get("postingUrl") or d.get("applyUrl"), body, employment, workplace))
    return rows


FEEDS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters}


def fetch_company(c: dict) -> list[dict]:
    try:
        rows = [r for r in FEEDS[c["ats"]](c["name"], c["slug"]) if RELEVANT.search(r["title"])]
    except Exception as e:  # one broken feed must not sink the run
        print(f"  {c['name']}: failed ({type(e).__name__}: {e})")
        return []
    print(f"  {c['name']}: {len(rows)} jobs")
    return rows


def scrape_companies(path: str) -> pd.DataFrame | None:
    """All relevant Canadian postings from the companies listed in `path` (a JSON list of {name, ats, slug})."""
    with open(path, encoding="utf-8") as f:
        companies = json.load(f)
    with ThreadPoolExecutor(8) as pool:
        rows = [r for batch in pool.map(fetch_company, companies) for r in batch]
    return pd.DataFrame(rows) if rows else None
