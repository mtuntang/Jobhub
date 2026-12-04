'use client';

import { useMemo, useState, type ChangeEvent } from 'react';
import Logo from '../logo';
import {
  DATE_RANGES,
  EMPTY_FILTERS,
  filterJobs,
  PROVINCES,
  ROLES,
  type Filters,
  type Job,
  type LoadState,
} from '@/lib/jobs';
import { useStoredSet } from '@/lib/marks';

const PAGE = 20;

type JobListingsProps = { jobs: Job[]; state: LoadState; onRetry: () => void; onBack: () => void };

export default function JobListings({ jobs, state, onRetry, onBack }: JobListingsProps) {
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [visible, setVisible] = useState(PAGE);
  const filtered = useMemo(() => filterJobs(jobs, filters), [jobs, filters]);
  const active = Object.values(filters).some(Boolean);
  const [clicked, markClicked] = useStoredSet('jobhub:clicked');
  const [applied, markApplied] = useStoredSet('jobhub:applied');

  const update = (key: keyof Filters) => (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setFilters((f) => ({ ...f, [key]: e.target.value }));
    setVisible(PAGE);
  };
  const clear = () => {
    setFilters(EMPTY_FILTERS);
    setVisible(PAGE);
  };

  return (
    <div className="min-h-screen bg-stone-50 text-custom-black">
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center px-4 py-3">
          <button onClick={onBack} aria-label="JobHub home" className="rounded-md">
            <Logo className="text-xl" />
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 pb-16 pt-8">
        <h1 className="text-3xl font-bold tracking-tight">Job listings</h1>
        <p className="mt-1 text-stone-600">Co-op and internship roles across Canada, newest first.</p>

        <div className="mt-6 grid gap-3 md:grid-cols-[2fr_1fr_1fr_1fr]">
          <label className="relative block">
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
              placeholder="Search title, company or city"
              className={`${fieldClass} pl-10`}
            />
          </label>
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
            options={Object.keys(ROLES).map((r) => [r, r])}
          />
          <Select
            label="Date posted"
            value={filters.days}
            onChange={update('days')}
            all="Any date"
            options={DATE_RANGES}
          />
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
        {state === 'unconfigured' && (
          <Notice title="No API configured">
            Set <code className="font-mono">NEXT_PUBLIC_API_URL</code> in{' '}
            <code className="font-mono">client/.env.local</code> and restart the dev server.
          </Notice>
        )}
        {state === 'error' && (
          <Notice title="Couldn’t load jobs">
            The jobs API didn’t respond with listings.{' '}
            <button onClick={onRetry} className="font-medium text-custom-orange-ink hover:underline">
              Try again
            </button>
          </Notice>
        )}
        {state === 'ready' && jobs.length === 0 && (
          <Notice title="No jobs yet">The scraper hasn’t loaded any listings into the database.</Notice>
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
              <li key={job.id ?? job.job_url} className="flex items-center">
                <a
                  href={job.job_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => markClicked(job.job_url, true)}
                  onAuxClick={() => markClicked(job.job_url, true)}
                  className="group flex min-w-0 flex-1 items-center gap-4 py-4 pl-4 pr-2 transition-colors hover:bg-orange-50 focus-visible:bg-orange-50"
                >
                  <DateBadge date={job.date_posted} />
                  <div className="min-w-0 flex-1">
                    <h2
                      className={`font-semibold group-hover:text-custom-orange-ink ${clicked.has(job.job_url) ? 'text-stone-600' : ''}`}
                    >
                      {job.title}
                      {clicked.has(job.job_url) && (
                        <span className="ml-2 rounded bg-stone-100 px-1.5 py-0.5 align-middle text-xs font-medium text-stone-600">
                          Viewed
                        </span>
                      )}
                    </h2>
                    <p className="truncate text-stone-600">{[job.company, job.location].filter(Boolean).join(' · ')}</p>
                  </div>
                  <svg
                    viewBox="0 0 20 20"
                    fill="currentColor"
                    aria-hidden="true"
                    className="hidden h-4 w-4 shrink-0 text-stone-500 group-hover:text-custom-orange-ink sm:block"
                  >
                    <path d="M11 3a1 1 0 1 0 0 2h2.59l-6.3 6.29a1 1 0 1 0 1.42 1.42L15 6.41V9a1 1 0 1 0 2 0V4a1 1 0 0 0-1-1h-5Z" />
                    <path d="M5 5a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2v-3a1 1 0 1 0-2 0v3H5V7h3a1 1 0 0 0 0-2H5Z" />
                  </svg>
                  <span className="sr-only">(opens in a new tab)</span>
                </a>
                <button
                  onClick={() => markApplied(job.job_url, !applied.has(job.job_url))}
                  className={`mr-3 inline-flex shrink-0 items-center gap-1 rounded-full border px-3 py-1.5 text-sm font-medium transition-colors ${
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
  'w-full rounded-lg border border-stone-300 bg-white px-3 py-2.5 text-custom-black placeholder:text-stone-500 focus:border-custom-orange-ink focus:outline-none focus:ring-2 focus:ring-custom-orange/40';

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

function Notice({ title, children }: { title?: string; children: React.ReactNode }) {
  return (
    <div className="mt-3 rounded-xl border border-stone-200 bg-white px-6 py-10 text-center text-stone-600">
      {title && <p className="mb-1 font-semibold text-custom-black">{title}</p>}
      <p>{children}</p>
    </div>
  );
}

function DateBadge({ date }: { date: string | null }) {
  const d = date ? new Date(`${date.slice(0, 10)}T00:00:00`) : null;
  if (!d || Number.isNaN(d.getTime())) return <div className="w-12 shrink-0" />;
  return (
    <time dateTime={date!.slice(0, 10)} className="w-12 shrink-0 text-center tabular-nums leading-tight">
      <span className="block text-xs font-semibold uppercase text-custom-orange-ink">
        {d.toLocaleString('en-CA', { month: 'short' })}
      </span>
      <span className="block text-xl font-bold">{d.getDate()}</span>
    </time>
  );
}
