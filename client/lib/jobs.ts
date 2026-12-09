// Row shape of jobs.json: scraper/src/processors/aggregator.py (COLUMNS) plus eligibility.py's answers.
// Detail fields are parsed from the posting by scraper/src/processors/details.py and may be missing.
export type Job = {
  title: string;
  company: string | null;
  location: string | null;
  date_posted: string | null;
  job_url: string;
  kind?: Kind | null;
  mode?: 'Remote' | 'Hybrid' | 'On-site' | null;
  pay?: string | null;
  season?: string | null;
  months?: string | null;
  stack?: string[] | null;
  reqs?: string[] | null;
  scraped?: string | null;
  // Second layer (Jev), on every posting that isn't full-time. `level` is the degree level it read;
  // `elig` says whether a Master's student may apply (open / no / unclear), with elig_p its probability.
  level?: 'masters' | 'undergrad' | 'phd' | 'unstated' | null;
  elig?: 'open' | 'no' | 'unclear' | null;
  elig_p?: number | null;
  // Separate question: must the applicant be in a school co-op program?
  coop?: 'yes' | 'no' | 'unclear' | null;
  coop_p?: number | null;
};

export type LoadState = 'loading' | 'ready' | 'error';

export type Kind = 'Co-op' | 'Internship' | 'Co-op / Internship' | 'Full-time' | 'Part-time' | 'Contract';
export const STUDENT_KINDS: Kind[] = ['Co-op', 'Internship', 'Co-op / Internship'];
// "Co-op or Intern" postings take either kind of student, so they count as both (and show both tags).
export const kindsOf = (kind: Kind | null | undefined): Kind[] =>
  kind === 'Co-op / Internship' ? ['Co-op', 'Internship'] : kind ? [kind] : [];

// The site's two halves: student roles (everything that isn't full-time) and full-time roles.
export type Audience = 'students' | 'fulltime';
export const AUDIENCES: [Audience, string][] = [
  ['students', 'Students'],
  ['fulltime', 'Full-time'],
];
export const parseAudience = (raw: string | null): Audience => (raw === 'fulltime' ? 'fulltime' : 'students');
export function forAudience(jobs: Job[], audience: Audience): Job[] {
  return jobs.filter((j) => (j.kind === 'Full-time') === (audience === 'fulltime'));
}

export type Filters = {
  q: string;
  type: string; // students only
  province: string;
  role: string;
  days: string;
  mode: string; // Remote / Hybrid / On-site
  degree: string; // students only: masters / undergrad / phd
  coop: string; // students only: 'no' = no co-op program needed, 'yes' = co-op program required
};
export const EMPTY_FILTERS: Filters = {
  q: '',
  type: '',
  province: '',
  role: '',
  days: '',
  mode: '',
  degree: '',
  coop: '',
};

export const MODES: [string, string][] = [
  ['Remote', 'Remote'],
  ['Hybrid', 'Hybrid'],
  ['On-site', 'On-site'],
];
export const DEGREES: [string, string][] = [
  ['masters', 'Master’s welcome'],
  ['undergrad', 'Undergrad only'],
  ['phd', 'PhD only'],
];
export const COOP_OPTIONS: [string, string][] = [
  ['no', 'No co-op program needed'],
  ['yes', 'Co-op program required'],
];

// The one degree verdict a card shows: Jev's level when it was sure, or that the posting names no level, else
// nothing (the rules' tag, if any, stays under Requires).
export function degreeVerdict(job: Job): { text: string; tone: 'open' | 'closed' | 'unstated' } | null {
  if (job.level === 'masters') return { text: 'Master’s welcome', tone: 'open' };
  if (job.level === 'undergrad') return { text: 'Undergrad only', tone: 'closed' };
  if (job.level === 'phd') return { text: 'PhD only', tone: 'closed' };
  // Sure the posting names no level (the same 0.9 bar the scraper uses to say undergrad or PhD only), and no rule
  // tag says otherwise: nothing here rules a Master's or any other student out.
  const ruled = (job.reqs ?? []).some((t) => t === 'Undergrad only' || t === "Grad students only (Master's/PhD)");
  if (job.level === 'unstated' && (job.elig_p ?? 0) >= 0.9 && !ruled)
    return { text: 'No degree level stated', tone: 'unstated' };
  return null;
}

export function parseJobs(data: unknown): Job[] {
  if (!Array.isArray(data)) throw new Error('jobs.json is not an array');
  return data as Job[];
}

export const PROVINCES: Record<string, string> = {
  AB: 'Alberta',
  BC: 'British Columbia',
  MB: 'Manitoba',
  NB: 'New Brunswick',
  NL: 'Newfoundland and Labrador',
  NS: 'Nova Scotia',
  ON: 'Ontario',
  PE: 'Prince Edward Island',
  QC: 'Quebec',
  SK: 'Saskatchewan',
  NT: 'Northwest Territories',
  NU: 'Nunavut',
  YT: 'Yukon',
};

// Glassdoor often gives "Toronto, Canada" with no province.
// shortcut: major cities only, extend if listings from smaller cities go unmatched.
const CITY_PROVINCE: Record<string, string> = {
  toronto: 'ON',
  ottawa: 'ON',
  mississauga: 'ON',
  brampton: 'ON',
  markham: 'ON',
  vaughan: 'ON',
  waterloo: 'ON',
  kitchener: 'ON',
  hamilton: 'ON',
  london: 'ON',
  oakville: 'ON',
  burlington: 'ON',
  guelph: 'ON',
  vancouver: 'BC',
  burnaby: 'BC',
  richmond: 'BC',
  surrey: 'BC',
  victoria: 'BC',
  kelowna: 'BC',
  calgary: 'AB',
  edmonton: 'AB',
  montreal: 'QC',
  laval: 'QC',
  gatineau: 'QC',
  'quebec city': 'QC',
  winnipeg: 'MB',
  regina: 'SK',
  saskatoon: 'SK',
  halifax: 'NS',
  fredericton: 'NB',
  moncton: 'NB',
};

const norm = (s: string) =>
  s
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toLowerCase();

export function provinceOf(location: string | null): string | null {
  if (!location) return null;
  const parts = location.split(',').map(norm);
  for (const [code, name] of Object.entries(PROVINCES)) {
    if (parts.includes(code.toLowerCase()) || parts.includes(norm(name))) return code;
  }
  return CITY_PROVINCE[parts[0]] ?? null;
}

// Keyword groups mirroring the scraper's SEARCH_TERMS; titles vary too much for exact matches.
export const ROLES: Record<string, RegExp> = {
  'Software / Web':
    /software|developer|programmer|full[- ]?stack|front[- ]?end|back[- ]?end|\bweb\b|mobile|\bios\b|android/i,
  Data: /\bdata\b|analyst|analytics|database|\bbi\b/i,
  'ML / AI': /machine learning|\bml\b|\bai\b|artificial intelligence|deep learning|computer vision|\bnlp\b/i,
  'Cloud / DevOps': /cloud|devops|site reliability|\bsre\b|platform|infrastructure/i,
  'QA / Test': /\bqa\b|quality|\btest/i,
  Security: /secur|cyber/i,
  'IT / Network': /\bIT\b|[Ss]upport|[Nn]etwork|[Hh]elp ?[Dd]esk/,
  // The seasonal {year} searches also bring in the rest of a big employer's student program.
  'Hardware / Engineering':
    /electrical|electronic|mechanical|mechatronic|robotic|embedded|firmware|hardware|fpga|asic|civil|chemical|manufactur|metallurg|(?<!software |data |security |cloud |test |quality )engineering/i,
  'Business / Product':
    /product|project|business|marketing|sales|operations|financ|accounting|human resources|consult|strategy/i,
};

// Halls on the landing plan: the first role a title matches, else everything else.
export const OTHER_HALL = 'Other roles';
export function roleOf(title: string | null | undefined): string {
  for (const [role, re] of Object.entries(ROLES)) if (re.test(title ?? '')) return role;
  return OTHER_HALL;
}

// One booth square stands for this many postings.
export const PER_BOOTH = 10;

export type Hall = {
  role: string;
  count: number;
  // One entry per booth, newest first: 2 = posted in the last 2 days, 1 = in the last week, 0 = older.
  booths: (0 | 1 | 2)[];
};

// Split rooms into `rows` lines with similar posting totals (largest first into the lightest row), so widths
// set by count stay comparable across rows: a small hall never ends up alone on a wide row.
export function balanceRows<T extends { count: number }>(rooms: T[], rows: number): T[][] {
  const lines = Array.from({ length: Math.max(1, rows) }, () => ({ total: 0, items: [] as T[] }));
  const cap = Math.ceil(rooms.length / lines.length);
  for (const room of [...rooms].sort((a, b) => b.count - a.count)) {
    const open = lines.filter((l) => l.items.length < cap);
    const lightest = open.reduce((a, b) => (b.total < a.total ? b : a));
    lightest.items.push(room);
    lightest.total += room.count;
  }
  return lines.map((l) => l.items).filter((l) => l.length);
}

export type Summary = {
  total: number;
  student: number;
  masters: number;
  employers: [string, number][]; // company -> open postings, most first
  halls: Hall[]; // largest first, the catch-all hall last
};

// The latest scrape date in the file.
export const latestScrape = (jobs: Job[]): string | null =>
  jobs.reduce<string | null>((a, j) => (j.scraped && (!a || j.scraped > a) ? j.scraped : a), null);

export function summarize(jobs: Job[], now = new Date()): Summary {
  const byHall = new Map<string, Job[]>();
  const byCompany = new Map<string, number>();
  for (const job of jobs) {
    const hall = roleOf(job.title);
    byHall.set(hall, [...(byHall.get(hall) ?? []), job]);
    if (job.company) byCompany.set(job.company, (byCompany.get(job.company) ?? 0) + 1);
  }
  const freshness = (job: Job): 0 | 1 | 2 => {
    const age = daysAgo(job.date_posted, now);
    return age === null ? 0 : age <= 2 ? 2 : age <= 7 ? 1 : 0;
  };
  const halls = Array.from(byHall, ([role, list]) => {
    const newest = [...list].sort((a, b) => (b.date_posted ?? '').localeCompare(a.date_posted ?? ''));
    const booths: Hall['booths'] = [];
    for (let i = 0; i < newest.length; i += PER_BOOTH) {
      const chunk = newest.slice(i, i + PER_BOOTH);
      booths.push(freshness(chunk[Math.floor(chunk.length / 2)])); // the booth's middle posting
    }
    return { role, count: list.length, booths };
  }).sort((a, b) => Number(a.role === OTHER_HALL) - Number(b.role === OTHER_HALL) || b.count - a.count); // overflow hall last
  return {
    total: jobs.length,
    student: jobs.filter((j) => STUDENT_KINDS.includes(j.kind as Kind)).length,
    masters: jobs.filter((j) => matchesDegree(j, 'masters')).length, // same count the directory's filter shows
    employers: Array.from(byCompany).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])),
    halls,
  };
}

// Student half only: full-time roles have their own half of the site.
export const TYPES: [string, string][] = [
  ['student', 'Co-op & internship'],
  ['Co-op', 'Co-op only'],
  ['Internship', 'Internship only'],
  ['other', 'Part-time & contract'],
];

function matchesType(kind: Kind | null | undefined, type: string): boolean {
  if (type === 'student') return STUDENT_KINDS.includes(kind as Kind);
  if (type === 'other') return kind === 'Part-time' || kind === 'Contract';
  return kindsOf(kind).includes(type as Kind);
}

// Jev's level first; the rules' tag counts where Jev wasn't sure (the scraper drops it when Jev was).
function matchesDegree(job: Job, degree: string): boolean {
  const tags = job.reqs ?? [];
  if (degree === 'masters') return job.elig === 'open' || tags.includes("Grad students only (Master's/PhD)");
  if (degree === 'undergrad') return job.level === 'undergrad' || tags.includes('Undergrad only');
  if (degree === 'phd') return job.level === 'phd';
  return true;
}

// The scraper keeps one week of postings (MAX_AGE_DAYS), so "past week" would be everything.
export const DATE_RANGES: [string, string][] = [
  ['1', 'Past 2 days'],
  ['3', 'Past 3 days'],
  ['5', 'Past 5 days'],
];

// Saved filters come from localStorage: keep only values the current options still offer.
export function parseFilters(raw: string | null): Filters {
  let saved: Record<string, unknown> = {};
  try {
    const value = JSON.parse(raw ?? '{}');
    if (value && typeof value === 'object' && !Array.isArray(value)) saved = value;
  } catch {}
  const pick = (key: keyof Filters, allowed: string[]) =>
    typeof saved[key] === 'string' && allowed.includes(saved[key] as string) ? (saved[key] as string) : '';
  return {
    q: typeof saved.q === 'string' ? saved.q.slice(0, 100) : '',
    type: pick(
      'type',
      TYPES.map(([v]) => v),
    ),
    province: pick('province', Object.keys(PROVINCES)),
    role: pick('role', [...Object.keys(ROLES), OTHER_HALL]),
    days: pick(
      'days',
      DATE_RANGES.map(([v]) => v),
    ),
    mode: pick(
      'mode',
      MODES.map(([v]) => v),
    ),
    degree: pick('degree', ['masters', 'undergrad', 'phd']),
    coop: pick('coop', ['no', 'yes']),
  };
}

// Filters from a link (/jobs?role=Data&degree=masters), validated like saved ones. Null when the URL sets none,
// so a plain visit keeps the visitor's saved filters.
export function filtersFromSearch(search: string): Filters | null {
  const params = new URLSearchParams(search);
  const keys = Object.keys(EMPTY_FILTERS).filter((k) => params.has(k));
  if (!keys.length) return null;
  return parseFilters(JSON.stringify(Object.fromEntries(keys.map((k) => [k, params.get(k)]))));
}

// The page boxes to show: `slots` numbered pages (every page when there are no more than that), always the
// first and last, and a run around the current page that slides at the ends so the block keeps its size.
// A gap marks skipped pages; it never stands in for a single page (that page is shown instead).
export function pageWindow(current: number, total: number, slots = 11): (number | 'gap')[] {
  if (total <= slots) return Array.from({ length: total }, (_, i) => i + 1);
  const inner = Math.max(1, slots - 2);
  const start = Math.max(2, Math.min(current - Math.floor(inner / 2), total - inner));
  const end = start + inner - 1;
  const out: (number | 'gap')[] = [1];
  if (start === 3) out.push(2);
  else if (start > 3) out.push('gap');
  for (let p = start; p <= end; p++) out.push(p);
  if (end === total - 2) out.push(total - 1);
  else if (end < total - 2) out.push('gap');
  out.push(total);
  return out;
}

// Calendar-day diff in local time. `new Date('YYYY-MM-DD')` parses as UTC and lands a day early west of Greenwich.
export function daysAgo(date: string | null, now = new Date()): number | null {
  if (!date) return null;
  const [y, m, d] = date.slice(0, 10).split('-').map(Number);
  if (!y || !m || !d) return null;
  const posted = new Date(y, m - 1, d);
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((today.getTime() - posted.getTime()) / 86_400_000);
}

// "Dec 2", or "Dec 2, 2025" outside the current year. Parsed as a local date (see daysAgo).
// Every row is in Canada, so the country is noise on a card: "Waterloo, ON, Canada" reads "Waterloo, ON".
export function place(location: string | null | undefined): string {
  const loc = (location ?? '').trim();
  return loc.replace(/,\s*Canada$/i, '') || loc;
}

// The last scrape that saw a posting, shown only when it is a week or more after the posting date. It says when we
// last saw the posting, not that it is still open; a closer gap is just the next run seeing it again.
export function lateScrape(job: Pick<Job, 'date_posted' | 'scraped'>): string | null {
  const [y, m, d] = (job.scraped ?? '').slice(0, 10).split('-').map(Number);
  if (!y || !m || !d) return null;
  const gap = daysAgo(job.date_posted ?? null, new Date(y, m - 1, d));
  return gap === null || gap >= 7 ? shortDate(job.scraped) : null;
}

export function shortDate(date: string | null | undefined, now = new Date()): string | null {
  const [y, m, d] = (date ?? '').slice(0, 10).split('-').map(Number);
  if (!y || !m || !d) return null;
  const opts: Intl.DateTimeFormatOptions = { month: 'short', day: 'numeric' };
  if (y !== now.getFullYear()) opts.year = 'numeric';
  return new Date(y, m - 1, d).toLocaleDateString('en-CA', opts);
}

export function filterJobs(jobs: Job[], f: Filters, now = new Date()): Job[] {
  const terms = f.q.toLowerCase().split(/\s+/).filter(Boolean);
  const role = f.role && f.role !== OTHER_HALL ? ROLES[f.role] : null;
  const maxDays = f.days ? Number(f.days) : null;
  return jobs.filter((job) => {
    if (terms.length) {
      const hay = [job.title, job.company, job.location, job.kind, job.mode, ...(job.stack ?? []), ...(job.reqs ?? [])]
        .join(' ')
        .toLowerCase();
      if (!terms.every((t) => hay.includes(t))) return false;
    }
    if (f.degree && !matchesDegree(job, f.degree)) return false;
    if (f.coop === 'yes' && !(job.coop === 'yes' || job.reqs?.includes('School co-op program required'))) return false;
    if (f.coop === 'no' && job.coop !== 'no') return false;
    if (f.mode && job.mode !== f.mode) return false;
    if (f.type && !matchesType(job.kind, f.type)) return false;
    if (f.province && provinceOf(job.location) !== f.province) return false;
    if (role && !role.test(job.title ?? '')) return false;
    if (f.role === OTHER_HALL && roleOf(job.title) !== OTHER_HALL) return false;
    if (maxDays !== null) {
      const age = daysAgo(job.date_posted, now);
      if (age === null || age > maxDays) return false;
    }
    return true;
  });
}
