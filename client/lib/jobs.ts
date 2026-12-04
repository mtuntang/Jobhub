// Row shape returned by lambdas/functions/FetchJobsDataFiltered.py
export type Job = {
  id: number;
  title: string;
  company: string | null;
  location: string | null;
  city?: string | null;
  job_type?: string | null;
  date_posted: string | null;
  job_url: string;
};

export type LoadState = 'loading' | 'ready' | 'error' | 'unconfigured';

export type Filters = { q: string; province: string; role: string; days: string };
export const EMPTY_FILTERS: Filters = { q: '', province: '', role: '', days: '' };

// Accepts API Gateway non-proxy ({ body: "<json>" }) and proxy (bare array) responses.
export function parseJobs(data: unknown): Job[] {
  const body = (data as { body?: unknown } | null)?.body ?? data;
  const rows = typeof body === 'string' ? JSON.parse(body) : body;
  if (!Array.isArray(rows)) throw new Error('Unexpected API response shape');
  return rows as Job[];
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

export const DATE_RANGES: [string, string][] = [
  ['3', 'Past 3 days'],
  ['7', 'Past week'],
  ['14', 'Past 2 weeks'],
  ['30', 'Past month'],
];

// Calendar-day diff in local time. `new Date('YYYY-MM-DD')` parses as UTC and lands a day early west of Greenwich.
export function daysAgo(date: string | null, now = new Date()): number | null {
  if (!date) return null;
  const [y, m, d] = date.slice(0, 10).split('-').map(Number);
  if (!y || !m || !d) return null;
  const posted = new Date(y, m - 1, d);
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.round((today.getTime() - posted.getTime()) / 86_400_000);
}

export function filterJobs(jobs: Job[], f: Filters, now = new Date()): Job[] {
  const terms = f.q.toLowerCase().split(/\s+/).filter(Boolean);
  const role = f.role ? ROLES[f.role] : null;
  const maxDays = f.days ? Number(f.days) : null;
  return jobs.filter((job) => {
    if (terms.length) {
      const hay = [job.title, job.company, job.location].join(' ').toLowerCase();
      if (!terms.every((t) => hay.includes(t))) return false;
    }
    if (f.province && provinceOf(job.location) !== f.province) return false;
    if (role && !role.test(job.title ?? '')) return false;
    if (maxDays !== null) {
      const age = daysAgo(job.date_posted, now);
      if (age === null || age > maxDays) return false;
    }
    return true;
  });
}
