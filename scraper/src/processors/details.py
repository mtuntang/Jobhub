"""Derive display fields from a raw jobspy row: kind, work mode, pay, term, tech stack, requirements.

Heuristics over title + description. Wrong guesses show as a missing or off label, never as lost jobs.
"""
import re

import pandas as pd

CO_OP = re.compile(r"\bco-?\s?op\b|\bcoop\b", re.I)
INTERN = re.compile(r"\bintern(ship)?s?\b|\bstagiaire\b|\bstage\b", re.I)
HYBRID = re.compile(r"\bhybrid\b", re.I)
ON_SITE = re.compile(r"\bon-?\s?site\b|\bin[- ]office\b|\bin[- ]person\b", re.I)
REMOTE = re.compile(r"\bremote\b|\bwork from home\b|\bWFH\b", re.I)
SEASON = re.compile(r"\b(winter|summer|fall|autumn|spring)\s+(?:term\s+)?(20\d\d)\b", re.I)
MONTHS = re.compile(r"\b(\d{1,2})(?:\s*(?:-|–|to|or)\s*(\d{1,2}))?[\s-]*months?\b", re.I)
PERIOD = {"hourly": "hr", "daily": "day", "weekly": "wk", "monthly": "mo", "yearly": "yr"}

# (label, pattern). Case-sensitive where the word is also plain English (Excel, Rust, Spring, Unity...).
STACK = [
    (label, re.compile(p, 0 if cs else re.I))
    for label, p, cs in [
        ("Python", r"\bpython\b", False),
        ("Java", r"\bjava\b(?!\s*script)", False),
        ("JavaScript", r"\bjavascript\b", False),
        ("TypeScript", r"\btypescript\b", False),
        ("C++", r"(?<![\w+])c\+\+", False),
        ("C#", r"(?<![\w#])c#", False),
        ("Golang", r"\bgolang\b", False),
        ("Rust", r"\bRust\b", True),
        ("Kotlin", r"\bkotlin\b", False),
        ("Swift", r"\bSwift\b", True),
        ("Ruby", r"\bRuby\b", True),
        ("PHP", r"\bphp\b", False),
        ("Scala", r"\bScala\b", True),
        ("SQL", r"\bsql\b", False),
        ("PostgreSQL", r"\bpostgres(ql)?\b", False),
        ("MongoDB", r"\bmongo(db)?\b", False),
        ("React", r"\breact(\.js|js)?\b(?!\s*native)", False),
        ("React Native", r"\breact\s*native\b", False),
        ("Angular", r"\bangular\b", False),
        ("Vue", r"\bvue(\.js)?\b", False),
        ("Node.js", r"\bnode(\.js|js)\b", False),
        ("Django", r"\bdjango\b", False),
        ("Flask", r"\bflask\b", False),
        ("Spring Boot", r"\bspring\s*boot\b", False),
        (".NET", r"(?<!\w)\.net\b", False),
        ("AWS", r"\bAWS\b|\bamazon web services\b", False),
        ("Azure", r"\bazure\b", False),
        ("GCP", r"\bGCP\b|\bgoogle cloud\b", False),
        ("Docker", r"\bdocker\b", False),
        ("Kubernetes", r"\bkubernetes\b|\bk8s\b", False),
        ("Terraform", r"\bterraform\b", False),
        ("Linux", r"\blinux\b", False),
        ("Git", r"\bgit\b", False),
        ("CI/CD", r"\bci\s*/\s*cd\b", False),
        ("GraphQL", r"\bgraphql\b", False),
        ("Spark", r"\b(apache\s+|py)?spark\b", False),
        ("Kafka", r"\bkafka\b", False),
        ("Airflow", r"\bairflow\b", False),
        ("Snowflake", r"\bSnowflake\b", True),
        ("Databricks", r"\bdatabricks\b", False),
        ("Pandas", r"\bpandas\b", False),
        ("PyTorch", r"\bpytorch\b", False),
        ("TensorFlow", r"\btensorflow\b", False),
        ("scikit-learn", r"\bscikit[- ]learn\b|\bsklearn\b", False),
        ("LLMs", r"\bLLMs?\b", True),
        ("Tableau", r"\btableau\b", False),
        ("Power BI", r"\bpower\s*bi\b", False),
        ("Excel", r"\bExcel\b", True),
        ("MATLAB", r"\bmatlab\b", False),
        ("Figma", r"\bfigma\b", False),
        ("Selenium", r"\bselenium\b", False),
        ("Unity", r"\bUnity\b", True),
        ("Salesforce", r"\bsalesforce\b", False),
        ("ServiceNow", r"\bservicenow\b", False),
        ("Active Directory", r"\bactive directory\b", False),
    ]
]
MAX_STACK = 8

# Eligibility notes, most restrictive first. Phrasing comes from real postings; generic boilerplate
# ("eligible to work in Canada", EEO "citizenship status") is deliberately not matched.
_R = re.I
REQUIREMENTS = [
    ("Security clearance", re.compile(
        r"security clearance|reliability (status|clearance|screening)|secret (level )?clearance|\bITAR\b", _R)),
    ("Controlled Goods (CGP)", re.compile(r"controlled goods", _R)),
    ("Citizens / PR only", re.compile(
        r"must be (a )?canadian citizen|canadian citizens?(hip)? or (a )?permanent resident|"
        r"citizens? (and|or) permanent residents? (only|of canada)", _R)),
    ("No visa sponsorship", re.compile(
        r"(not|unable to|cannot|can't|won't) (\w+ )?(provide |offer |support )?(visa |immigration )?sponsor|"
        r"no (visa )?sponsorship", _R)),
    ("School co-op program required", re.compile(
        r"(enrolled|registered|participating) in an? (recognized |accredited |approved |university |"
        r"post-secondary )?co-?op(erative)?( education)? program|co-op work term through your (school|institution)", _R)),
    ("Must return to school after", re.compile(r"return\w* to (full[- ]time )?(in[- ]person )?(school|studies)", _R)),
    # Not "English or French essential" (either will do), not "English (required) and French (preferred)" (the
    # "required" is English's), not "French translations when required" (if needed).
    ("French required", re.compile(
        r"(?<!english or )\b(french|bilingual\w*)\b(?:(?!\bor english\b|\benglish\s*\((required|essential|mandatory)\))[^.\n]){0,60}?"
        r"\b(is |are )?(?<!not )(?<!when )(?<!where )(?<!if )(required|essential|mandatory)\b|"
        r"\bmust (be able to )?(speak|read|write|communicate)[^.\n]{0,30}\bfrench\b", _R)),
    ("Driver's licence", re.compile(r"driver'?s?'? licen[cs]e", _R)),
    ("Background check", re.compile(r"background (check|screening)|criminal record check|police (clearance|check)", _R)),
]
# Words are case-insensitive; degree abbreviations (BS, BSc, BEng, MS, MSc...) are case-sensitive so "ms" or
# "ba" inside prose don't count, and all of them still need study wording nearby (see requirements()).
UNDERGRAD = re.compile(
    r"(?i:\bundergrad(uate)?\b|\bbachelor'?s?\b)|\b(B\.?Sc?|B\.?A\.?Sc|B\.?Eng|B\.?Comm?|B\.?Math|B\.?Tech|BA)\b")
GRAD = re.compile(
    r"(?i:\bmaster'?s?\b|\bph\.?d\b|(?<!under)\bgraduate (student|program|degree|studies)\b)|"
    r"\b(M\.?Sc?|M\.?Eng|M\.?A\.?Sc|MBA|MMath)\b")
YEAR = re.compile(r"\b(1st|2nd|3rd|4th|first|second|third|fourth|final)(?:\s+or\s+(1st|2nd|3rd|4th|first|second|third|fourth|final))?[- ]year\b", re.I)
ORDINAL = {"first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th"}
# A degree or year only counts as an eligibility note next to study wording:
# "Bachelor's degree in Accounting" (a degree holder) and "the first year in this position" don't.
STUDYING = re.compile(r"pursu|toward|in study|studying|student|enrol|registered|currently", re.I)
STUDY_YEAR = re.compile(r"student|study|studies|program|degree|university|college|engineering|computer|complet", re.I)
# "an undergraduate degree or higher" names a floor, not a cap: a Master's student qualifies (Capital One).
OR_HIGHER = re.compile(r"\bor (higher|above|greater|more advanced|graduate|master'?s?|post-?graduate)\b", re.I)


def _near(text: str, m: re.Match, context: re.Pattern, before: int, after: int = 0) -> bool:
    return bool(context.search(text[max(0, m.start() - before): m.end() + after]))


# A preference is not a requirement: "preference will be given to Canadian citizens", "a driver's licence is an
# asset", "Secret clearance strongly preferred". Soft wording counts before the match back to the sentence start
# (unless a "must"/"required" follows it), and after the match up to the next comma, bracket, " / " or sentence end, so
# "French is essential, English is an asset" and "licence (preferred Class G)" keep their tags.
SOFT = re.compile(
    r"\bprefer(red|ence|ably|ential)?\b|\bideal(ly)?\b|\b(an?|is an?) (asset|plus|bonus)\b|\bnice to have\b|"
    r"\bdesir(ed|able)\b|\bnot (a )?(required|requirement|mandatory|necessary)\b|\boptional\b", re.I)
HARD = re.compile(r"\b(must|required?|requirements?|mandatory|essential|need to|have to)\b", re.I)
SENTENCE_END = re.compile(r"[.;!?\n•]")
# A bracket holding only a preference word belongs to the item before it; "(preferred Class G)" names something else.
PREFERRED_ASIDE = re.compile(r"\s*\((strongly |highly )?(preferred|an asset|asset|a plus|nice to have|optional|desirable)\)", re.I)


def _stated(text: str, m: re.Match) -> bool:
    """True when the sentence around this match states a requirement, False when it only states a preference."""
    start = max((e.end() for e in SENTENCE_END.finditer(text, 0, m.start())), default=0)
    soft_before = list(SOFT.finditer(text, start, m.start()))
    if soft_before and not HARD.search(text, soft_before[-1].end(), m.start()):
        return False
    if PREFERRED_ASIDE.match(text, m.end()):
        return False
    after = re.split(r"[,.;!?\n(•]| / ", text[m.end():], maxsplit=1)[0]
    return not SOFT.search(after)

GPA = re.compile(
    r"\bminimum\b[^.\n]{0,30}?\b(?:GPA|average|grade)\b[^.\n]{0,20}?(\d\.\d{1,2}|\d{2}\s?%)|"
    r"(\d\.\d{1,2})\s*(?:/\s*4(?:\.0)?\s*)?(?:cumulative |overall )?GPA\b", re.I)


def requirements(text: str) -> list[str] | None:
    """Short eligibility notes found in a posting (clearance, citizenship, program, year, GPA...)."""
    found = [label for label, pattern in REQUIREMENTS if any(_stated(text, m) for m in pattern.finditer(text))]
    studying = [m for m in UNDERGRAD.finditer(text) if _near(text, m, STUDYING, 50)]
    floor = any(_near(text, m, OR_HIGHER, 0, 40) for m in studying)  # "undergraduate or higher": every level
    grads = [m for m in GRAD.finditer(text) if _near(text, m, STUDYING, 50)]
    # A level only gets an "only" tag when it is stated and the other level isn't mentioned at all: preferring
    # Master's students still lets undergrads apply.
    if any(_stated(text, m) for m in studying) and not grads and not floor:
        found.append("Undergrad only")
    elif any(_stated(text, m) for m in grads) and not studying:
        found.append("Grad students only (Master's/PhD)")
    years = []
    for m in YEAR.finditer(text):
        if not _near(text, m, STUDY_YEAR, 40, 40) or not _stated(text, m):
            continue
        for y in filter(None, (m[1], m[2])):
            y = ORDINAL.get(y.lower(), y.lower())
            if y not in years:
                years.append(y)
    if years:
        years.sort(key=["1st", "2nd", "3rd", "4th", "final"].index)
        found.append(f"{'/'.join(years)} year")
    if m := next((g for g in GPA.finditer(text) if _stated(text, g)), None):
        value = (m[1] or m[2]).replace(" ", "")
        found.append(f"Min average {value}" if value.endswith("%") else f"Min GPA {value}")
    return found or None


STUDENT_TITLE = re.compile(r"\bstudent\b|\bwork term\b|\bsummer (job|position)\b", re.I)
SENIOR_TITLE = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|manager|director|head of|architect|vp|chief|supervisor)\b|"
    r"\bnew grad(uate)?s?\b|(?<!under)\bgraduate\b|\btrainee\b|\bEIT\b|\bentry[- ]level\b|\bjunior\b|\bjr\.?\b", re.I)
LEVEL_TITLE = re.compile(r"(?<![\w.])(I{1,3}|IV|[1-4])(?=\s*($|[,()\-–|/]))")  # "Data Engineer I", "Analyst II -"
# Signals inside the description. Student: terms, enrolment, returning to school. Full-time: years of experience,
# permanent roles. "permanent resident" and "co-op students welcome" style mentions are excluded.
STUDENT_DESC = re.compile(
    r"\bco-?op (student|term|position|placement|program|programme|work term)s?\b|\bwork terms?\b|"
    r"\binternship (program|programme|term|position)s?\b|\b(4|8|12|16)[- ]month (co-?op|term|internship|placement)\b|"
    r"\bcurrently (enrolled|pursuing|registered)\b|\breturn\w* to (full[- ]time )?(school|studies)\b|"
    r"\bstudents? (currently )?(enrolled|pursuing)\b", re.I)
EXPERIENCE = re.compile(
    r"\b(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*\d{1,2}\s*)?(?:years?|yrs?)\s+(?:of\s+)?(?:\w+\s+){0,3}experience", re.I)
PERMANENT = re.compile(r"\bpermanent\b(?!\s+residen)|\bfull[- ]time,? (permanent|regular)\b", re.I)
# "experience ... through internships, co-op programs, or projects, is an asset" is about the past, not this role.
ASIDE_BEFORE = re.compile(r"\b(through|via|previous|prior|past|former)\b[^.\n]{0,40}$", re.I)
ASIDE_AFTER = re.compile(r"^[^.\n]{0,80}?\b((is|are|would be) (an? )?(asset|plus|bonus)|preferred|nice to have)\b", re.I)
# A finished degree as a requirement means a graduate hire; "pursuing a Bachelor's degree" does not count.
DEGREE = re.compile(r"\b(bachelor'?s?|master'?s?|university|college) (degree|diploma)\b", re.I)


def kind(title: str, description: str, job_type: str, pay_lo=None, interval=None) -> str | None:
    """Co-op, Internship, "Co-op / Internship" (either), Full-time, Part-time or Contract.

    The title decides when it says so (co-op, intern, both as in "Co-op or Intern", student, or senior/level/
    new-grad). Otherwise student signals in the description are weighed against full-time ones; jobspy's job_type is the
    last resort, and only for non-student types since Indeed tags 40 h/week co-ops as "fulltime".
    """
    co_op_title, intern_title = CO_OP.search(title), INTERN.search(title)
    if co_op_title and intern_title:
        return "Co-op / Internship"
    if co_op_title:
        return "Co-op"
    if intern_title:
        return "Internship"
    co, intern = len(CO_OP.findall(description)), len(INTERN.findall(description))
    if STUDENT_TITLE.search(title):
        return "Internship" if intern > co or (intern == co and "internship" in job_type) else "Co-op"
    if SENIOR_TITLE.search(title) or LEVEL_TITLE.search(title):
        return "Full-time"

    student = sum(
        1 for m in STUDENT_DESC.finditer(description)
        if not ASIDE_BEFORE.search(description[max(0, m.start() - 60): m.start()])
        and not ASIDE_AFTER.search(description[m.end(): m.end() + 100])
    )
    full_time = sum(1 for m in EXPERIENCE.finditer(description) if int(m[1]) >= 2)
    full_time += any(not _near(description, m, STUDYING, 50) for m in DEGREE.finditer(description))
    full_time += bool(PERMANENT.search(description))
    full_time += interval == "yearly" and not pd.isna(pay_lo) and pay_lo >= 70000
    if student > full_time:
        return "Internship" if intern > co else "Co-op"

    types = {t.strip() for t in job_type.split(",") if t.strip()}
    if full_time:
        return "Full-time"
    if "internship" in types:  # Indeed tags student roles "fulltime, internship"
        return "Internship" if intern >= co else "Co-op"
    if "fulltime" in types:
        return "Full-time"
    if "parttime" in types:
        return "Part-time"
    if types & {"contract", "temporary"}:
        return "Contract"
    return "Full-time" if interval == "yearly" else None  # an annual salary with no student signals


def mode(text: str, is_remote: bool) -> str | None:
    if HYBRID.search(text):
        return "Hybrid"
    if is_remote:
        return "Remote"
    if ON_SITE.search(text):
        return "On-site"
    return "Remote" if REMOTE.search(text) else None


def pay(lo, hi, interval, currency, source) -> str | None:
    """Employer-posted pay only; Glassdoor's 'estimated' figures are guesses (e.g. $113k/yr for an intern)."""
    if source != "direct_data" or pd.isna(lo) or interval not in PERIOD:
        return None
    hi = lo if pd.isna(hi) else hi
    def fmt(v):
        return f"{v:,.0f}" if v >= 1000 or v == int(v) else f"{v:.2f}"

    sign = "$" if currency in (None, "CAD") or pd.isna(currency) else f"{currency} "
    amount = fmt(lo) if lo == hi else f"{fmt(lo)}–{fmt(hi)}"
    return f"{sign}{amount}/{PERIOD[interval]}"


def season(title: str, description: str) -> str | None:
    m = SEASON.search(title) or SEASON.search(description)
    return f"{m[1].capitalize().replace('Autumn', 'Fall')} {m[2]}" if m else None


def months(title: str, description: str) -> str | None:
    for text in (title, description):
        for m in MONTHS.finditer(text):
            lo, hi = int(m[1]), int(m[2]) if m[2] else None
            if 2 <= lo <= 24 and (hi is None or lo < hi <= 24):
                return f"{lo}–{hi}" if hi else str(lo)
    return None


def stack(text: str) -> list[str] | None:
    found = [label for label, pattern in STACK if pattern.search(text)]
    return found[:MAX_STACK] or None


def enrich(df: pd.DataFrame, scraped: str) -> pd.DataFrame:
    """Add kind/mode/pay/season/months/stack/reqs/scraped columns to a raw jobspy frame."""
    def col(name):
        return df[name] if name in df else pd.Series([None] * len(df), index=df.index)

    title = col("title").fillna("").astype(str)
    desc = col("description").fillna("").astype(str)
    location = col("location").fillna("").astype(str)
    job_type = col("job_type").fillna("").astype(str)
    remote = col("is_remote").fillna(False).astype(bool)
    workplace = col("workplace")  # set by company feeds, which state it outright
    text = title + "\n" + location + "\n" + desc
    return df.assign(
        kind=[kind(t, d, j, lo, iv) for t, d, j, lo, iv in zip(title, desc, job_type, col("min_amount"), col("interval"))],
        mode=[w if isinstance(w, str) else mode(x, r) for w, x, r in zip(workplace, text, remote)],
        pay=[pay(*row) for row in zip(col("min_amount"), col("max_amount"), col("interval"), col("currency"),
                                      col("salary_source"))],
        season=[season(t, d) for t, d in zip(title, desc)],
        months=[months(t, d) for t, d in zip(title, desc)],
        stack=[stack(t + "\n" + d) for t, d in zip(title, desc)],
        reqs=[requirements(t + "\n" + d) for t, d in zip(title, desc)],
        scraped=scraped,
    )
