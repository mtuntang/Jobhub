import { test } from 'node:test';
import assert from 'node:assert/strict';
import { daysAgo, EMPTY_FILTERS, filterJobs, parseJobs, provinceOf, type Job } from '../lib/jobs.ts';

const now = new Date(2026, 11, 3, 23, 30); // Dec 3, late evening local
const job = (o: Partial<Job>): Job => ({
  id: 1,
  title: 'Software Engineer Co-op',
  company: 'Acme',
  location: 'Toronto, ON, Canada',
  date_posted: '2026-12-01',
  job_url: 'https://x',
  ...o,
});

test('parseJobs handles proxy and non-proxy API Gateway shapes', () => {
  const rows = [job({})];
  assert.deepEqual(parseJobs(rows), rows);
  assert.deepEqual(parseJobs({ statusCode: 200, body: JSON.stringify(rows) }), rows);
  assert.throws(() => parseJobs({ errorMessage: 'SSL connection has been closed' }));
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

test('filterJobs combines search, province, role and date', () => {
  const jobs = [
    job({ id: 1 }),
    job({ id: 2, title: 'Data Analyst Intern', location: 'Vancouver, BC, Canada', date_posted: '2026-11-01' }),
    job({ id: 3, title: 'IT Support Co-op', company: 'Shopify', location: 'Ottawa, Canada' }),
  ];
  const ids = (f: Partial<typeof EMPTY_FILTERS>) => filterJobs(jobs, { ...EMPTY_FILTERS, ...f }, now).map((j) => j.id);
  assert.deepEqual(ids({}), [1, 2, 3]);
  assert.deepEqual(ids({ q: 'shopify ottawa' }), [3]);
  assert.deepEqual(ids({ province: 'ON' }), [1, 3]);
  assert.deepEqual(ids({ role: 'Data' }), [2]);
  assert.deepEqual(ids({ role: 'IT / Network' }), [3]);
  assert.deepEqual(ids({ days: '7' }), [1, 3]);
  assert.deepEqual(ids({ province: 'BC', days: '7' }), []);
});
