'use client';

import { useEffect, useMemo, useState, type ChangeEvent } from 'react';
import SiteHeader from '../site-header';
import {
  DATE_RANGES,
  EMPTY_FILTERS,
  filterJobs,
  filtersFromSearch,
  OTHER_HALL,
  parseFilters,
  PROVINCES,
  ROLES,
  shortDate,
  STUDENT_KINDS,
  TYPES,
  type Filters,
  type Job,
} from '@/lib/jobs';
import { useStored, useStoredSet } from '@/lib/storage';
import { useJobs } from '@/lib/use-jobs';

const PAGE = 20;

export default function JobListings() {
  const { jobs, state, reload: onRetry } = useJobs();
  const [filters, saveFilters] = useStored('jobhub:filters', parseFilters);
  const [visible, setVisible] = useState(PAGE);
  const filtered = useMemo(() => filterJobs(jobs, filters), [jobs, filters]);
  const active = Object.values(filters).some(Boolean);
  const [clicked, markClicked] = useStoredSet('jobhub:clicked');
  const [applied, markApplied] = useStoredSet('jobhub:applied');

  const setFilters = (next: Filters) => {
    saveFilters(next, JSON.stringify(next));
    setVisible(PAGE);
  };
  const update = (key: keyof Filters) => (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setFilters({ ...filters, [key]: e.target.value });
  const clear = () => setFilters(EMPTY_FILTERS);
  const updated = useMemo(
    () => jobs.reduce<string | null>((a, j) => (j.scraped && (!a || j.scraped > a) ? j.scraped : a), null),
    [jobs],
  );

  // A link from the plan (/jobs/?role=Data) replaces the saved filters once, then the URL goes back to plain.
  useEffect(() => {
    const fromLink = filtersFromSearch(window.location.search);
    if (!fromLink) return;
    saveFilters(fromLink, JSON.stringify(fromLink));
    window.history.replaceState(null, '', window.location.pathname);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on arrival
  }, []);

  return (
    <div className="min-h-screen text-custom-black">
      <SiteHeader current="directory" updated={updated} />

      <main className="mx-auto max-w-6xl px-4 pb-16 pt-8 md:px-8">
        <h1 className="font-signage text-3xl">Directory</h1>
        <p className="mt-1 text-stone-600">
          Co-op, internship and full-time tech roles across Canada from the past week.
        </p>
        <p className="mt-1 max-w-prose text-sm text-stone-600">
          Pay, stack and requirements are read from each posting automatically. Check the listing before you apply.
        </p>

        <div className="mt-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <label className="relative col-span-2 block lg:col-span-4">
            <span className="sr-only">Search</span>
            <svg
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
              className="pointer-events-none absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-500"
            >
              <path
                fillRule="evenodd"
                d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.45 4.39l3.08 3.08a.75.75 0 1 1-1.06 1.06l-3.08-3.08A7 7 0 0 1 2 9Z"
                clipRule="evenodd"
              />
            </svg>
            <input
              type="search"
              value={filters.q}
              onChange={update('q')}
              placeholder="Search title, company, city or skill"
              className={`${fieldClass} pl-10`}
            />
          </label>
          <Select label="Job type" value={filters.type} onChange={update('type')} all="All job types" options={TYPES} />
          <Select
            label="Province"
            value={filters.province}
            onChange={update('province')}
            all="All provinces"
            options={Object.entries(PROVINCES)}
          />
          <Select
            label="Role"
            value={filters.role}
            onChange={update('role')}
            all="All roles"
            options={[...Object.keys(ROLES), OTHER_HALL].map((r) => [r, r])}
          />
          <Select
            label="Date posted"
            value={filters.days}
            onChange={update('days')}
            all="Any date"
            options={DATE_RANGES}
          />
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-stone-600">Shortlist</span>
          <Toggle
            active={filters.masters === '1'}
            tone="emerald"
            onClick={() => setFilters({ ...filters, masters: filters.masters === '1' ? '' : '1' })}
          >
            Master’s welcome
          </Toggle>
          <Toggle
            active={filters.coop === '1'}
            tone="amber"
            onClick={() => setFilters({ ...filters, coop: filters.coop === '1' ? '' : '1' })}
          >
            Co-op program required
          </Toggle>
        </div>

        <div className="mt-6 flex min-h-6 items-center justify-between text-sm text-stone-600">
          <p aria-live="polite">{state === 'ready' && `${filtered.length} of ${jobs.length} jobs`}</p>
          {active && (
            <button onClick={clear} className="font-medium text-custom-orange-ink hover:underline">
              Clear filters
            </button>
          )}
        </div>

        {state === 'loading' && <Notice>Loading jobs…</Notice>}
        {state === 'error' && (
          <Notice title="Couldn’t load jobs">
            The job list couldn’t be downloaded.{' '}
            <button onClick={onRetry} className="font-medium text-custom-orange-ink hover:underline">
              Try again
            </button>
          </Notice>
        )}
        {state === 'ready' && jobs.length === 0 && (
          <Notice title="No jobs yet">No listings have been published yet.</Notice>
        )}
        {state === 'ready' && jobs.length > 0 && filtered.length === 0 && (
          <Notice title="No jobs match these filters">
            <button onClick={clear} className="font-medium text-custom-orange-ink hover:underline">
              Clear filters
            </button>{' '}
            to see all {jobs.length} jobs.
          </Notice>
        )}

        {state === 'ready' && filtered.length > 0 && (
          <ul className="mt-3 divide-y divide-stone-200 overflow-hidden rounded-xl border border-stone-200 bg-white">
            {filtered.slice(0, visible).map((job) => (
              <li key={job.job_url} className="flex items-start">
                <a
                  href={job.job_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => markClicked(job.job_url, true)}
                  onAuxClick={(e) => e.button === 1 && markClicked(job.job_url, true)}
                  className="group min-w-0 flex-1 py-4 pl-4 pr-2 transition-colors hover:bg-orange-50/60 focus-visible:bg-orange-50/60"
                >
                  <h2
                    className={`font-semibold group-hover:text-custom-orange-ink ${clicked.has(job.job_url) ? 'text-stone-600' : ''}`}
                  >
                    {job.title}
                    {clicked.has(job.job_url) && (
                      <span className="ml-2 rounded bg-stone-100 px-1.5 py-0.5 align-middle text-xs font-medium text-stone-600">
                        Viewed
                      </span>
                    )}
                    <span className="sr-only"> (opens in a new tab)</span>
                  </h2>
                  <p className="text-stone-600">{[job.company, job.location].filter(Boolean).join(' · ')}</p>
                  <JobDetails job={job} />
                </a>
                <button
                  onClick={() => markApplied(job.job_url, !applied.has(job.job_url))}
                  className={`mr-3 mt-4 inline-flex shrink-0 items-center gap-1 rounded-full border px-3 py-1.5 text-sm font-medium transition-colors ${
                    applied.has(job.job_url)
                      ? 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                      : 'border-stone-300 text-stone-700 hover:border-stone-400 hover:bg-stone-50'
                  }`}
                >
                  {applied.has(job.job_url) ? (
                    <>
                      <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className="h-4 w-4">
                        <path
                          fillRule="evenodd"
                          d="M16.7 5.3a1 1 0 0 1 0 1.4l-8 8a1 1 0 0 1-1.4 0l-4-4a1 1 0 1 1 1.4-1.4L8 12.58l7.3-7.3a1 1 0 0 1 1.4 0Z"
                          clipRule="evenodd"
                        />
                      </svg>
                      Applied
                    </>
                  ) : (
                    'Mark applied'
                  )}
                  <span className="sr-only">: {job.title}</span>
                </button>
              </li>
            ))}
          </ul>
        )}

        {state === 'ready' && visible < filtered.length && (
          <div className="mt-6 flex justify-center">
            <button
              onClick={() => setVisible((v) => v + PAGE)}
              className="rounded-full bg-custom-black px-6 py-2.5 font-medium text-white transition-colors hover:bg-black"
            >
              Show more ({filtered.length - visible} left)
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

const fieldClass =
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2.5 text-custom-black placeholder:text-stone-600 focus:border-custom-orange-ink focus:outline-none focus:ring-2 focus:ring-custom-orange/40';

type SelectProps = {
  label: string;
  value: string;
  onChange: (e: ChangeEvent<HTMLSelectElement>) => void;
  all: string;
  options: [string, string][];
};

function Select({ label, value, onChange, all, options }: SelectProps) {
  return (
    <label className="block">
      <span className="sr-only">{label}</span>
      <select value={value} onChange={onChange} className={fieldClass}>
        <option value="">{all}</option>
        {options.map(([v, text]) => (
          <option key={v} value={v}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
}

type ToggleProps = { active: boolean; tone: 'emerald' | 'amber'; onClick: () => void; children: React.ReactNode };

// A filter that reads as a state, not a control: the chip itself is the verdict it filters on.
function Toggle({ active, tone, onClick, children }: ToggleProps) {
  const on = {
    emerald: 'bg-emerald-50 text-emerald-900 ring-emerald-300',
    amber: 'bg-amber-50 text-amber-900 ring-amber-300',
  }[tone];
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-sm font-medium ring-1 ring-inset transition-colors ${
        active ? on : 'bg-white text-stone-600 ring-stone-300 hover:bg-stone-50 hover:text-stone-900'
      }`}
    >
      <svg
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
        className={`h-3.5 w-3.5 ${active ? '' : 'opacity-0'}`}
      >
        <path
          fillRule="evenodd"
          d="M16.7 5.3a1 1 0 0 1 0 1.4l-8 8a1 1 0 0 1-1.4 0l-4-4a1 1 0 1 1 1.4-1.4L8 12.58l7.3-7.3a1 1 0 0 1 1.4 0Z"
          clipRule="evenodd"
        />
      </svg>
      {children}
    </button>
  );
}

function Notice({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <div className="mt-3 rounded-xl border border-stone-200 bg-white px-6 py-10 text-center text-stone-600">
      {title && <p className="mb-1 font-semibold text-custom-black">{title}</p>}
      <p>{children}</p>
    </div>
  );
}

const chip = 'rounded-md px-2 py-0.5 text-xs font-medium';

// Facts first (kind, mode, pay, term), then the stack, then eligibility notes that can rule a job out.
function JobDetails({ job }: { job: Job }) {
  const term = [job.season, job.months && `${job.months} mo`].filter(Boolean).join(' · ');
  const facts = [job.mode, job.pay, term].filter(Boolean) as string[];
  const posted = shortDate(job.date_posted);
  const scraped = shortDate(job.scraped);
  return (
    <>
      {(job.kind || facts.length > 0) && (
        <ul className="mt-2.5 flex flex-wrap gap-1.5" aria-label="Job details">
          {job.kind && (
            <li
              className={`${chip} ring-1 ring-inset ${
                STUDENT_KINDS.includes(job.kind)
                  ? 'bg-orange-50 text-custom-orange-ink ring-orange-200'
                  : 'bg-white text-stone-700 ring-stone-300'
              }`}
            >
              {job.kind}
            </li>
          )}
          {facts.map((fact) => (
            <li key={fact} className={`${chip} bg-stone-100 tabular-nums text-stone-700`}>
              {fact}
            </li>
          ))}
        </ul>
      )}
      {job.stack?.length ? (
        <p className="mt-2 text-sm text-stone-600">
          <span className="sr-only">Tech stack: </span>
          {job.stack.join(' · ')}
        </p>
      ) : null}
      {(job.elig === 'open' || job.elig === 'no' || job.coop === 'yes') && (
        <ul className="mt-2 flex flex-wrap items-center gap-1.5" aria-label="Eligibility">
          {job.elig === 'open' && (
            <li className={`${chip} bg-emerald-50 text-emerald-900 ring-1 ring-inset ring-emerald-200`}>
              Master’s welcome
              {typeof job.elig_p === 'number' && (
                <span className="ml-1 font-normal tabular-nums text-emerald-700">{Math.round(job.elig_p * 100)}%</span>
              )}
            </li>
          )}
          {job.elig === 'no' && (
            <li className={`${chip} bg-stone-100 text-stone-700 ring-1 ring-inset ring-stone-300`}>
              Not for Master’s
              {typeof job.elig_p === 'number' && (
                <span className="ml-1 font-normal tabular-nums text-stone-600">{Math.round(job.elig_p * 100)}%</span>
              )}
            </li>
          )}
          {job.coop === 'yes' && (
            <li className={`${chip} bg-amber-50 text-amber-900 ring-1 ring-inset ring-amber-200`}>
              Co-op program required
            </li>
          )}
        </ul>
      )}
      {job.reqs?.length ? (
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          <span className="text-xs font-semibold text-stone-600">Requires</span>
          <ul className="contents">
            {job.reqs
              .filter((req) => !(job.coop === 'yes' && req === 'School co-op program required'))
              .map((req) => (
                <li key={req} className={`${chip} bg-white text-stone-700 ring-1 ring-inset ring-stone-300`}>
                  {req}
                </li>
              ))}
          </ul>
        </div>
      ) : null}
      {(posted || scraped) && (
        <p className="mt-2 text-xs text-stone-600">
          {posted && (
            <>
              Posted <time dateTime={job.date_posted!.slice(0, 10)}>{posted}</time>
            </>
          )}
          {posted && scraped && ' · '}
          {scraped && (
            <>
              Scraped <time dateTime={job.scraped!}>{scraped}</time>
            </>
          )}
        </p>
      )}
    </>
  );
}
