"""LinkedIn jobs from the guest endpoints, fetched inside a camoufox (camoucat) browser.

jobspy's LinkedIn path uses plain HTTP, and LinkedIn answers that with a 429 and a JS challenge. A real
browser solves the challenge on its first navigation and keeps the cookies, so everything here runs as
in-page fetch() calls from one warmed page:

- Search: jobs-guest/.../seeMoreJobPostings/search, 10 cards a page, up to start=1000.
- Description, pay and criteria: jobs-guest/.../jobPosting/<id>, one request per posting.

Even warmed, about 30% of requests still get a fresh 429. Navigating the page to that URL runs the
challenge again (it may bounce through the authwall, which is fine), and the next fetch then succeeds, so
a 429 is healed by a goto and a retry. A navigation that dies outright takes the page's JS context with it;
such a request is re-run once on a re-warmed page. A run that stays blocked returns what it has instead of
raising.

Card, location, salary and criteria parsing are all ours — jobspy's own LinkedIn HTTP path is what
gets 429'd, so this source never calls it. jobspy contributes only its generic description-to-
markdown and job-type enum helpers (jobspy.util/model), not the scraper. camoucat is imported
inside scrape_linkedin: main.py imports this module even when SITE_NAMES has no linkedin.
"""
import os
import random
import re
import time
from datetime import date
from urllib.parse import urlencode

import pandas as pd
from bs4 import BeautifulSoup
from jobspy.model import DescriptionFormat
from jobspy.util import description_fields, get_enum_from_job_type

SEARCH_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETAIL_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting"
HEAL_PASSES = 4  # goto-and-refetch attempts for one 429; two is the most a probe ever needed
MAX_FAILED = 3  # consecutive failed requests (after healing) before a run stops asking
PAGE_SIZE = 10
MAX_START = 1000  # LinkedIn serves no results past this offset
REMOTE_KEYWORDS = ("remote", "work from home", "wfh")
CURRENCIES = {"$": "USD", "CA$": "CAD", "£": "GBP", "€": "EUR", "₹": "INR"}
PAY_INTERVALS = {"/hr": "hourly", "/mo": "monthly", "/yr": "yearly"}
SALARY_RE = re.compile(r"([^\d\s]+) ?([\d,]+\.\d\d)(/\w+) - [^\d\s]+ ?([\d,]+\.\d\d)/\w+")

COLUMNS = [
    "site", "source", "job_url", "title", "company", "company_url", "direct_link", "location", "date_posted",
    "is_remote", "description", "min_amount", "max_amount", "interval", "currency", "salary_source", "job_type",
    "job_level",
]
FETCH_JS = """async (url) => {
  const r = await fetch(url, {credentials: 'include'});
  const t = await r.text();
  return {status: r.status, text: t};
}"""


def parse_proxy(proxies: list[str] | None) -> dict | None:
    """The first of 'user:pass@host:port' / 'host:port' as a browser proxy setting; None without any."""
    if not proxies:
        return None
    scheme, _, rest = proxies[0].strip().rpartition("://")
    auth, _, host = rest.rpartition("@")
    proxy = {"server": f"{scheme or 'http'}://{host}"}
    if auth:
        proxy["username"], _, proxy["password"] = auth.partition(":")
    return proxy


class Location:
    """A parsed place name. display_location() is the single string the pipeline stores."""

    def __init__(self, city=None, state=None, country=None):
        self.city, self.state, self.country = city, state, country

    def display_location(self) -> str:
        return ", ".join(p for p in (self.city, self.state, self.country) if p and p.strip())


def parse_location(text: str) -> Location:
    """'City, State, Country', 'City, ST' (US jobs), 'City, Country', or one name."""
    parts = text.split(", ")
    if len(parts) == 3:
        return Location(*parts)
    if len(parts) == 2:
        city, last = parts
        return (Location(city=city, state=last, country="USA") if re.fullmatch(r"[A-Z]{2}", last)
                else Location(city=city, country=last))
    return Location(country=text)


def is_job_remote(title: str, location: Location) -> bool:
    """A remote keyword in the title or the displayed location."""
    text = f"{title} {location.display_location()}".lower()
    return any(keyword in text for keyword in REMOTE_KEYWORDS)


def criteria(soup, heading: str) -> str | None:
    """The value under a heading of the job page's criteria list ('Seniority level', 'Employment type')."""
    h3 = soup.find("h3", class_="description__job-criteria-subheader",
                   string=lambda t: t is not None and heading in t)
    span = h3.find_next_sibling("span", class_="description__job-criteria-text") if h3 else None
    return span.get_text(strip=True) if span else None


def parse_salary(text: str) -> dict:
    """'$117,000.00/yr - $234,000.00/yr' -> {min_amount, max_amount, interval, currency}; {} when unparseable."""
    match = SALARY_RE.fullmatch(" ".join(text.split()))
    if not match:
        return {}
    currency, low, interval, high = match.groups()
    return {"min_amount": float(low.replace(",", "")), "max_amount": float(high.replace(",", "")),
            "interval": PAY_INTERVALS.get(interval), "currency": CURRENCIES.get(currency, currency)}


def parse_card(card) -> dict | None:
    """One search-result card as a row; None when it lacks the id, title, company or location."""
    job_id = str(card.get("data-entity-urn", "")).split(":")[-1]
    title = card.find("h3", class_="base-search-card__title")
    company = card.find("h4", class_="base-search-card__subtitle")
    place = card.find("span", class_="job-search-card__location")
    if not (job_id and title and company and place):
        return None
    link = company.find("a", href=True)
    time_tag = card.find("time")
    try:
        posted = date.fromisoformat(str(time_tag["datetime"])[:10])
    except (TypeError, KeyError, ValueError):  # no <time>, or no parseable datetime on it
        posted = None
    where = parse_location(place.get_text(strip=True))
    title_text = title.get_text(strip=True)
    return {
        "job_id": job_id,
        "site": "linkedin",
        "source": "linkedin",
        "job_url": f"https://www.linkedin.com/jobs/view/{job_id}",
        "title": title_text,
        "company": company.get_text(strip=True),
        "company_url": str(link["href"]).split("?")[0] if link else None,
        "location": where.display_location(),
        "date_posted": posted,
        "is_remote": is_job_remote(title_text, where),
        "description": None,
    }


def parse_cards(html: str) -> tuple[list[dict], int]:
    """(rows, cards on the page). The count includes skipped cards: it is what says the page was full."""
    cards = BeautifulSoup(html, "html.parser").find_all(class_="base-search-card")
    return [row for card in cards if (row := parse_card(card))], len(cards)


def parse_details(html: str) -> dict:
    """Description, pay and criteria from a jobPosting fragment. Only what the fragment has comes back.

    LinkedIn omits the criteria list (Employment type, Seniority level...) from some fragments.
    """
    soup = BeautifulSoup(html, "html.parser")
    out: dict = {}
    markup = soup.find("div", class_="show-more-less-html__markup")
    if markup:
        markup.attrs.clear()
        out["description"] = description_fields(markup.prettify(formatter="html"), DescriptionFormat.MARKDOWN)["description"]
    salary = soup.find("div", class_="compensation__salary")
    pay = parse_salary(salary.get_text() if salary else "")
    if pay.get("min_amount") is not None:
        out |= {"min_amount": pay["min_amount"], "max_amount": pay["max_amount"],
                "interval": pay["interval"], "currency": pay["currency"],
                "salary_source": "direct_data"}  # the employer's own figure, which details.pay() requires
    employment = criteria(soup, "Employment type")
    job_type = get_enum_from_job_type(employment.lower().replace("-", "")) if employment else None
    if job_type:
        out["job_type"] = job_type.value
    if level := criteria(soup, "Seniority level"):
        out["job_level"] = level.lower()
    return out


def to_frame(rows: list[dict]) -> pd.DataFrame:
    """Rows as a jobspy-shaped frame: COLUMNS, missing values None, internal keys (job_id) dropped.

    None rather than an absent key keeps a column no row filled (job_type without criteria) an object
    column, which is what details.enrich() expects; an all-NaN float column makes its fillna("") warn.
    """
    return pd.DataFrame([dict.fromkeys(COLUMNS) | row for row in rows], columns=COLUMNS)


def settle(page) -> None:
    """The challenge chain redirects the page a few times; wait until the URL stops changing."""
    last = None
    for _ in range(20):
        page.wait_for_timeout(500)
        if page.url == last:
            return
        last = page.url


def fetch(page, url: str) -> dict:
    """In-page fetch -> {status, text}. A pending challenge redirect can destroy the JS context
    mid-call: settle, then retry once."""
    try:
        return page.evaluate(FETCH_JS, url)
    except Exception as e:
        print(f"  linkedin: context lost ({type(e).__name__}); settling")
        settle(page)
        return page.evaluate(FETCH_JS, url)


def _fetch_and_heal(page, url: str) -> tuple[dict, int]:
    res = fetch(page, url)
    heals = 0
    while res["status"] == 429 and heals < HEAL_PASSES:
        heals += 1
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(2_500)
        res = fetch(page, url)
    return res, heals


def fetch_healed(page, url: str) -> dict:
    """fetch(), healing a 429 by navigating to the URL and fetching again, up to HEAL_PASSES times.

    A navigation that dies outright takes the page's JS context with it and settle() cannot bring it
    back, so the whole request is re-run once on a freshly warmed page.

    Returns the last response plus `heals`, the passes it took. Never raises: a browser failure comes
    back as status 0, so a blocked run degrades instead of sinking.
    """
    try:
        res, heals = _fetch_and_heal(page, url)
    except Exception as e:
        print(f"  linkedin: page lost ({type(e).__name__}); re-warming")
        try:
            warm(page)
            res, heals = _fetch_and_heal(page, url)
        except Exception as e:
            print(f"  linkedin: re-warm failed ({type(e).__name__}); request lost")
            res, heals = {"status": 0, "text": ""}, 0
    return {**res, "heals": heals}


def warm(page) -> None:
    """Open the jobs page so the challenge runs and the session cookies (bcookie...) land."""
    page.goto("https://www.linkedin.com/jobs/", wait_until="domcontentloaded", timeout=60_000)
    for _ in range(10):
        page.wait_for_timeout(1_000)
        try:
            if "bcookie" in (page.evaluate("document.cookie") or ""):
                break
        except Exception:  # the challenge navigated mid-call; look again next tick
            pass
    settle(page)


def search(page, term: str, location: str, results_wanted: int, hours_old: int, offset: int = 0) -> list[dict]:
    """Page through the results until enough rows, the end of them, or too many failed requests."""
    query = {"keywords": term, "location": location}
    if hours_old:
        query["f_TPR"] = f"r{hours_old * 3600}"
    rows: list[dict] = []
    seen: set[str] = set()
    start, failed, asked, heals = offset, 0, 0, 0
    while len(rows) < results_wanted and start < MAX_START:
        if asked:
            time.sleep(random.uniform(2.5, 4.0))
        asked += 1
        res = fetch_healed(page, f"{SEARCH_URL}?{urlencode({**query, 'start': start})}")
        heals += res["heals"]
        if res["status"] != 200:  # retry the same page; a run that stays blocked gives up below
            failed += 1
            print(f"  linkedin: search start={start} answered {res['status']} after {res['heals']} heals")
            if failed >= MAX_FAILED:
                break
            continue
        failed = 0
        found, total = parse_cards(res["text"])
        for row in found:
            if row["job_id"] not in seen:
                seen.add(row["job_id"])
                rows.append(row)
        if total < PAGE_SIZE:  # the last page, or an empty one
            break
        start += PAGE_SIZE
    print(f"  linkedin: {len(rows)} postings from {asked} search requests, {heals} heal passes")
    return rows[:results_wanted]


APPLY_JS = """
(() => {
  const a = document.querySelector('a.jobs-apply-button, a.topbar__apply-button, a.apply-button');
  return a && a.href ? a.href : null;
})()
"""


def apply_link(page, job_url: str) -> str | None:
    """The company's own apply page behind the job's Apply button, or None when the view only offers
    the sign-in modal — which is every row when no LinkedIn session cookie is set."""
    try:
        page.goto(job_url, wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(1_500)
        href = page.evaluate(APPLY_JS)
        if isinstance(href, str) and href.startswith("http") and "linkedin.com" not in href:
            return href
        return None
    except Exception as e:
        print(f"  linkedin: apply link for {job_url.rsplit('/', 1)[-1]} unreadable ({type(e).__name__})")
        return None


def add_details(page, rows: list[dict], apply_links: bool = False) -> None:
    """Merge each posting's description, pay and criteria into its row, in place. A row whose fragment
    can't be fetched keeps no description; a run that stays blocked stops asking. With apply_links,
    each row's company apply page is read from its job page too."""
    failed = 0
    for i, row in enumerate(rows):
        if i:
            time.sleep(random.uniform(1.5, 2.5))
        res = fetch_healed(page, f"{DETAIL_URL}/{row['job_id']}")
        if res["status"] != 200:
            failed += 1
            print(f"  linkedin: posting {row['job_id']} answered {res['status']} after {res['heals']} heals")
            if failed >= MAX_FAILED:
                print(f"  linkedin: {MAX_FAILED} failed in a row, skipping descriptions for the rest")
                return
            continue
        failed = 0
        row.update(parse_details(res["text"]))
        if apply_links:
            row["direct_link"] = apply_link(page, row["job_url"])


def scrape_linkedin(term: str, location: str, results_wanted: int, hours_old: int, offset: int = 0,
                    proxies: list[str] | None = None) -> pd.DataFrame:
    """Search LinkedIn for `term` and return up to `results_wanted` postings as a frame (empty if
    blocked). With LI_AT_COOKIE set, each row also carries the company's apply page in `direct_link`."""
    from camoucat.sync_api import Camoucat  # lazy: main.py imports this module even without linkedin

    proxy = parse_proxy(proxies)
    li_at = os.getenv("LI_AT_COOKIE", "").strip()
    with Camoucat(headless=True, **({"proxy": proxy} if proxy else {})) as browser:
        page = browser.new_page()
        if li_at:
            page.context.add_cookies([{"name": "li_at", "value": li_at, "domain": ".linkedin.com", "path": "/"}])
        warm(page)
        rows = search(page, term, location, results_wanted, hours_old, offset)
        add_details(page, rows, apply_links=bool(li_at))
    return to_frame(rows)
