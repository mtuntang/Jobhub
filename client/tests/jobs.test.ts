import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  daysAgo,
  EMPTY_FILTERS,
  filterJobs,
  parseFilters,
  parseJobs,
  provinceOf,
  shortDate,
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

test('masters and coop narrow to the second-layer answers', () => {
  const jobs = [
    job({ job_url: '1', elig: 'open', coop: 'yes' }),
    job({ job_url: '2', elig: 'open', coop: 'no' }),
    job({ job_url: '3', elig: 'no', coop: 'yes' }),
    job({ job_url: '4' }),
  ];
  const urls = (f: Partial<typeof EMPTY_FILTERS>) =>
    filterJobs(jobs, { ...EMPTY_FILTERS, ...f }, now).map((j) => j.job_url);
  assert.deepEqual(urls({ masters: '1' }), ['1', '2']);
  assert.deepEqual(urls({ coop: '1' }), ['1', '3']);
  assert.deepEqual(urls({ masters: '1', coop: '1' }), ['1']);
});

test('parseFilters keeps only values the current options offer', () => {
  assert.deepEqual(parseFilters(null), EMPTY_FILTERS);
  assert.deepEqual(parseFilters('not json'), EMPTY_FILTERS);
  assert.deepEqual(parseFilters('[1,2]'), EMPTY_FILTERS);
  assert.deepEqual(
    parseFilters(JSON.stringify({ q: 'python', type: 'student', province: 'BC', role: 'Data', days: '3' })),
    { q: 'python', type: 'student', province: 'BC', role: 'Data', days: '3', masters: '', coop: '' },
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
