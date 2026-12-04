// Row shape of jobs.json, written by scraper/src/processors/aggregator.py (COLUMNS).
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
  // Second layer (Jev): is a Master's student in a co-op program eligible? Set only where the rules were silent.
  elig?: 'open' | 'no' | 'unclear' | null;
  elig_p?: number | null;
  // Separate question: must the applicant be in a school co-op program?
  coop?: 'yes' | 'no' | 'unclear' | null;
  coop_p?: number | null;
};

export type LoadState = 'loading' | 'ready' | 'error';

export type Kind = 'Co-op' | 'Internship' | 'Full-time' | 'Part-time' | 'Contract';
export const STUDENT_KINDS: Kind[] = ['Co-op', 'Internship'];

export type Filters = {
  q: string;
  type: string;
  province: string;
  role: string;
  days: string;
  masters: string; // '1' = only postings a Master's student may apply to
  coop: string; // '1' = only postings that require a school co-op program
};
export const EMPTY_FILTERS: Filters = { q: '', type: '', province: '', role: '', days: '', masters: '', coop: '' };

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
};

export const TYPES: [string, string][] = [
  ['student', 'Co-op & internship'],
  ['Co-op', 'Co-op only'],
  ['Internship', 'Internship only'],
  ['Full-time', 'Full-time'],
  ['other', 'Part-time & contract'],
];

function matchesType(kind: Kind | null | undefined, type: string): boolean {
  if (type === 'student') return STUDENT_KINDS.includes(kind as Kind);
  if (type === 'other') return kind === 'Part-time' || kind === 'Contract';
  return kind === type;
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
    role: pick('role', Object.keys(ROLES)),
    days: pick(
      'days',
      DATE_RANGES.map(([v]) => v),
    ),
    masters: pick('masters', ['1']),
    coop: pick('coop', ['1']),
  };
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
export function shortDate(date: string | null | undefined, now = new Date()): string | null {
  const [y, m, d] = (date ?? '').slice(0, 10).split('-').map(Number);
  if (!y || !m || !d) return null;
  const opts: Intl.DateTimeFormatOptions = { month: 'short', day: 'numeric' };
  if (y !== now.getFullYear()) opts.year = 'numeric';
  return new Date(y, m - 1, d).toLocaleDateString('en-CA', opts);
}

export function filterJobs(jobs: Job[], f: Filters, now = new Date()): Job[] {
  const terms = f.q.toLowerCase().split(/\s+/).filter(Boolean);
  const role = f.role ? ROLES[f.role] : null;
  const maxDays = f.days ? Number(f.days) : null;
  return jobs.filter((job) => {
    if (terms.length) {
      const hay = [job.title, job.company, job.location, job.kind, job.mode, ...(job.stack ?? []), ...(job.reqs ?? [])]
        .join(' ')
        .toLowerCase();
      if (!terms.every((t) => hay.includes(t))) return false;
    }
    if (f.masters === '1' && job.elig !== 'open') return false;
    if (f.coop === '1' && job.coop !== 'yes') return false;
    if (f.type && !matchesType(job.kind, f.type)) return false;
    if (f.province && provinceOf(job.location) !== f.province) return false;
    if (role && !role.test(job.title ?? '')) return false;
    if (maxDays !== null) {
      const age = daysAgo(job.date_posted, now);
      if (age === null || age > maxDays) return false;
    }
    return true;
  });
}
