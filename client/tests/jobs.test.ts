import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  balanceRows,
  daysAgo,
  degreeVerdict,
  EMPTY_FILTERS,
  filterJobs,
  filtersFromSearch,
  forAudience,
  OTHER_HALL,
  pageWindow,
  parseFilters,
  parseJobs,
  place,
  provinceOf,
  shortDate,
  lateScrape,
  summarize,
  type Job,
} from '../lib/jobs.ts';

const now = new Date(2026, 11, 3, 23, 30); // Dec 3, late evening local
const job = (o: Partial<Job>): Job => ({
  title: 'Software Engineer Co-op',
  company: 'Acme',
  location: 'Toronto, ON, Canada',
  date_posted: '2026-12-01',
  job_url: 'https://x',
  ...o,
});

test('parseJobs accepts the jobs.json array and rejects anything else', () => {
  const rows = [job({})];
  assert.deepEqual(parseJobs(rows), rows);
  assert.throws(() => parseJobs({ message: 'Access Denied' }));
});

test('provinceOf matches codes, names, accents and bare cities, not substrings', () => {
  assert.equal(provinceOf('Vancouver, BC, Canada'), 'BC');
  assert.equal(provinceOf('Calgary, Alberta, Canada'), 'AB');
  assert.equal(provinceOf('Montréal, Québec, Canada'), 'QC');
  assert.equal(provinceOf('Toronto, Canada'), 'ON');
  assert.equal(provinceOf('Canada'), null);
  assert.equal(provinceOf('Moncton, Canada'), 'NB');
});

test('daysAgo counts local calendar days', () => {
  assert.equal(daysAgo('2026-12-03', now), 0);
  assert.equal(daysAgo('2026-11-30', now), 3);
  assert.equal(daysAgo(null, now), null);
});

test('type filter groups co-op/internship and part-time/contract', () => {
  const jobs = (['Co-op', 'Internship', 'Full-time', 'Part-time', 'Contract', null] as const).map((kind, i) =>
    job({ job_url: String(i), kind }),
  );
  const urls = (type: string) => filterJobs(jobs, { ...EMPTY_FILTERS, type }, now).map((j) => j.job_url);
  assert.deepEqual(urls(''), ['0', '1', '2', '3', '4', '5']);
  assert.deepEqual(urls('student'), ['0', '1']);
  assert.deepEqual(urls('Internship'), ['1']);
  assert.deepEqual(urls('Full-time'), ['2']);
  assert.deepEqual(urls('other'), ['3', '4']);
});

test('degree, co-op program and work mode narrow to the read answers', () => {
  const jobs = [
    job({ job_url: '1', level: 'masters', elig: 'open', coop: 'yes', mode: 'Remote' }),
    job({ job_url: '2', level: 'masters', elig: 'open', coop: 'no' }),
    job({ job_url: '3', level: 'undergrad', elig: 'no', coop: 'yes' }),
    job({ job_url: '4', reqs: ['Undergrad only'] }), // Jev unsure: the rule tag counts
    job({ job_url: '5', level: 'phd', elig: 'no' }),
  ];
  const urls = (f: Partial<typeof EMPTY_FILTERS>) =>
    filterJobs(jobs, { ...EMPTY_FILTERS, ...f }, now).map((j) => j.job_url);
  assert.deepEqual(urls({ degree: 'masters' }), ['1', '2']);
  assert.deepEqual(urls({ degree: 'undergrad' }), ['3', '4']);
  assert.deepEqual(urls({ degree: 'phd' }), ['5']);
  assert.deepEqual(urls({ coop: 'yes' }), ['1', '3']);
  assert.deepEqual(urls({ coop: 'no' }), ['2']);
  assert.deepEqual(urls({ degree: 'masters', coop: 'no' }), ['2']);
  assert.deepEqual(urls({ mode: 'Remote' }), ['1']);
});

test('forAudience splits full-time roles from everything else', () => {
  const jobs = [job({ job_url: 'a', kind: 'Full-time' }), job({ job_url: 'b', kind: 'Co-op' }), job({ job_url: 'c' })];
  assert.deepEqual(
    forAudience(jobs, 'fulltime').map((j) => j.job_url),
    ['a'],
  );
  assert.deepEqual(
    forAudience(jobs, 'students').map((j) => j.job_url),
    ['b', 'c'],
  );
});

test('parseFilters keeps only values the current options offer', () => {
  assert.deepEqual(parseFilters(null), EMPTY_FILTERS);
  assert.deepEqual(parseFilters('not json'), EMPTY_FILTERS);
  assert.deepEqual(parseFilters('[1,2]'), EMPTY_FILTERS);
  assert.deepEqual(
    parseFilters(JSON.stringify({ q: 'python', type: 'student', province: 'BC', role: 'Data', days: '3' })),
    { ...EMPTY_FILTERS, q: 'python', type: 'student', province: 'BC', role: 'Data', days: '3' },
  );
  // '30' was a date option before jobs were pruned to a week; 'XX' was never a province
  assert.deepEqual(parseFilters(JSON.stringify({ days: '30', province: 'XX', type: 1, extra: 'x' })), EMPTY_FILTERS);
});

test('shortDate shows the year only outside the current one', () => {
  assert.equal(shortDate('2026-12-02', now), 'Dec 2');
  assert.equal(shortDate('2025-11-30', now), 'Nov 30, 2025');
  assert.equal(shortDate(null, now), null);
});

test('search also matches stack, kind, mode and requirements', () => {
  const jobs = [
    job({ job_url: '1', stack: ['Python', 'AWS'], kind: 'Co-op' }),
    job({ job_url: '2', reqs: ['Security clearance'], mode: 'Hybrid' }),
  ];
  const urls = (q: string) => filterJobs(jobs, { ...EMPTY_FILTERS, q }, now).map((j) => j.job_url);
  assert.deepEqual(urls('python'), ['1']);
  assert.deepEqual(urls('clearance hybrid'), ['2']);
  assert.deepEqual(urls('co-op'), ['1', '2']); // both titles say Co-op
});

test('filterJobs combines search, province, role and date', () => {
  const jobs = [
    job({ job_url: '1' }),
    job({ job_url: '2', title: 'Data Analyst Intern', location: 'Vancouver, BC, Canada', date_posted: '2026-11-01' }),
    job({ job_url: '3', title: 'IT Support Co-op', company: 'Shopify', location: 'Ottawa, Canada' }),
  ];
  const ids = (f: Partial<typeof EMPTY_FILTERS>) =>
    filterJobs(jobs, { ...EMPTY_FILTERS, ...f }, now).map((j) => Number(j.job_url));
  assert.deepEqual(ids({}), [1, 2, 3]);
  assert.deepEqual(ids({ q: 'shopify ottawa' }), [3]);
  assert.deepEqual(ids({ province: 'ON' }), [1, 3]);
  assert.deepEqual(ids({ role: 'Data' }), [2]);
  assert.deepEqual(ids({ role: 'IT / Network' }), [3]);
  assert.deepEqual(ids({ days: '7' }), [1, 3]);
  assert.deepEqual(ids({ province: 'BC', days: '7' }), []);
});

test("summarize's Master's count matches the directory's Master's filter", () => {
  const grad = job({ job_url: 'g', reqs: ["Grad students only (Master's/PhD)"] }); // rules' tag, Jev unsure
  const open = job({ job_url: 'o', level: 'masters', elig: 'open' });
  assert.equal(summarize([grad, open, job({ job_url: 'x' })], now).masters, 2);
});

test('summarize groups halls by role and inks booths by freshness', () => {
  const jobs = [
    ...Array.from({ length: 12 }, (_, i) => job({ job_url: `s${i}`, date_posted: '2026-12-03' })),
    job({ job_url: 'd1', title: 'Data Analyst Intern', company: 'Bank', date_posted: '2026-10-01', elig: 'open' }),
    job({ job_url: 'o1', title: 'Archaeology Co-op Student', company: 'Bank', kind: 'Internship' }),
  ];
  const s = summarize(jobs, now);
  assert.equal(s.total, 14);
  assert.equal(s.masters, 1);
  assert.equal(s.student, 1);
  assert.equal(s.halls[0].role, 'Software / Web');
  assert.equal(s.halls[0].count, 12);
  assert.deepEqual(s.halls[0].booths, [2, 2]); // 12 postings -> two booths, both from the last 2 days
  assert.deepEqual(s.halls.find((h) => h.role === 'Data')!.booths, [0]); // two months old
  assert.equal(s.halls.find((h) => h.role === OTHER_HALL)!.count, 1);
  assert.deepEqual(s.employers[0], ['Acme', 12]);
});

test('engineering halls keep software engineering out', () => {
  const hall = (title: string) => summarize([job({ title })], now).halls[0].role;
  assert.equal(hall('Electrical Engineering Intern-Winter 2027'), 'Hardware / Engineering');
  assert.equal(hall('Engineering Intern- Melt Shop Operations'), 'Hardware / Engineering');
  assert.equal(hall('Software Engineering Intern'), 'Software / Web');
  assert.equal(hall('Summer Intern 2027 - Media & Brand Marketing Coordinator'), 'Business / Product');
  assert.equal(hall('Archaeology Co-op Student'), OTHER_HALL);
});

test('balanceRows keeps row totals close so width tracks count', () => {
  const rooms = [276, 263, 216, 206, 183, 165, 92, 80, 51].map((count, i) => ({ role: `r${i}`, count }));
  const rows = balanceRows(rooms, 2);
  const totals = rows.map((r) => r.reduce((s, x) => s + x.count, 0));
  assert.equal(rows.flat().length, 9);
  assert.ok(Math.abs(totals[0] - totals[1]) <= 51, `totals ${totals}`);
  assert.deepEqual(
    balanceRows(rooms, 5)
      .map((r) => r.length)
      .sort(),
    [1, 2, 2, 2, 2],
  );
});

test('the corridor is a role filter of its own', () => {
  const jobs = [job({ job_url: 'a' }), job({ job_url: 'b', title: 'Archaeology Co-op Student' })];
  const f = parseFilters(JSON.stringify({ role: OTHER_HALL }));
  assert.deepEqual(
    filterJobs(jobs, f, now).map((j) => j.job_url),
    ['b'],
  );
});

test('filtersFromSearch reads link filters and ignores a plain visit', () => {
  assert.equal(filtersFromSearch(''), null);
  assert.equal(filtersFromSearch('?utm=x'), null);
  assert.deepEqual(filtersFromSearch('?role=Data&degree=masters'), {
    ...EMPTY_FILTERS,
    role: 'Data',
    degree: 'masters',
  });
  assert.deepEqual(filtersFromSearch('?role=Nope&q=rust'), { ...EMPTY_FILTERS, q: 'rust' }); // unknown role dropped
});

test('degreeVerdict shows one degree level, Jev first', () => {
  assert.deepEqual(degreeVerdict(job({ level: 'masters', elig: 'open' })), { text: 'Master’s welcome', tone: 'open' });
  assert.deepEqual(degreeVerdict(job({ level: 'undergrad', elig: 'no' })), { text: 'Undergrad only', tone: 'closed' });
  assert.deepEqual(degreeVerdict(job({ level: 'phd', elig: 'no' })), { text: 'PhD only', tone: 'closed' });
  assert.equal(degreeVerdict(job({ level: 'unstated', elig: 'unclear' })), null);
  assert.equal(degreeVerdict(job({})), null);
});

test('pageWindow keeps a fixed-size block that slides with the current page', () => {
  assert.deepEqual(pageWindow(3, 7), [1, 2, 3, 4, 5, 6, 7]); // few pages: all of them
  assert.deepEqual(pageWindow(1, 50), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 'gap', 50]);
  assert.deepEqual(pageWindow(25, 50), [1, 'gap', 21, 22, 23, 24, 25, 26, 27, 28, 29, 'gap', 50]);
  assert.deepEqual(pageWindow(50, 50), [1, 'gap', 41, 42, 43, 44, 45, 46, 47, 48, 49, 50]);
  assert.deepEqual(pageWindow(6, 50, 5), [1, 'gap', 5, 6, 7, 'gap', 50]);
  assert.deepEqual(pageWindow(3, 50, 5), [1, 2, 3, 4, 'gap', 50]); // a gap never hides just one page
});

test('place drops the country every row shares, and keeps a bare Canada', () => {
  assert.equal(place('Waterloo, ON, Canada'), 'Waterloo, ON');
  assert.equal(place('Toronto, Canada'), 'Toronto');
  assert.equal(place('Canada'), 'Canada');
  assert.equal(place('Remote'), 'Remote');
  assert.equal(place(null), '');
});

test('lateScrape gives the last scrape date only for postings a week or more old', () => {
  assert.equal(lateScrape({ date_posted: '2026-12-03', scraped: '2026-12-04' }), null);
  assert.equal(lateScrape({ date_posted: '2026-11-27', scraped: '2026-12-03' }), null);
  assert.equal(lateScrape({ date_posted: '2026-11-26', scraped: '2026-12-03' }), shortDate('2026-12-03'));
  assert.equal(lateScrape({ date_posted: null, scraped: '2026-12-03' }), shortDate('2026-12-03'));
  assert.equal(lateScrape({ date_posted: '2026-11-01', scraped: null }), null);
});

test('a co-op or internship posting matches both the co-op and the internship filter', () => {
  const both = job({ job_url: 'b', kind: 'Co-op / Internship' });
  for (const type of ['student', 'Co-op', 'Internship']) {
    assert.deepEqual(filterJobs([both], { ...EMPTY_FILTERS, type }, now), [both], type);
  }
  assert.deepEqual(filterJobs([both], { ...EMPTY_FILTERS, type: 'other' }, now), []);
});

test('degreeVerdict says no degree level is stated only when the reading is sure and no rule disagrees', () => {
  const unstated = { level: 'unstated', elig: 'unclear' } as const;
  assert.deepEqual(degreeVerdict(job({ ...unstated, elig_p: 0.98 })), {
    text: 'No degree level stated',
    tone: 'unstated',
  });
  assert.equal(degreeVerdict(job({ ...unstated, elig_p: 0.57 })), null);
  assert.equal(degreeVerdict(job({ ...unstated, elig_p: 0.98, reqs: ['Undergrad only'] })), null);
});
