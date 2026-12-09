'use client';

import { useCallback, useEffect, useMemo, useRef, useState, type ChangeEvent } from 'react';
import SiteHeader from '../site-header';
import {
  COOP_OPTIONS,
  DATE_RANGES,
  DEGREES,
  degreeVerdict,
  EMPTY_FILTERS,
  filterJobs,
  filtersFromSearch,
  forAudience,
  kindsOf,
  latestScrape,
  MODES,
  OTHER_HALL,
  pageWindow,
  parseAudience,
  parseFilters,
  place,
  PROVINCES,
  ROLES,
  shortDate,
  lateScrape,
  TYPES,
  type Audience,
  type Filters,
  type Job,
} from '@/lib/jobs';
import { storedAudience, useAudience } from '@/lib/audience';
import { useStored, useStoredSet } from '@/lib/storage';
import { useJobs } from '@/lib/use-jobs';

const PAGE = 20;
const nf = new Intl.NumberFormat('en-CA');

const COPY: Record<Audience, { lede: string; noun: string }> = {
  students: {
    lede: 'Co-op, internship, part-time and contract roles across Canada, each read for term, pay, stack and who may apply.',
    noun: 'student roles',
  },
  fulltime: {
    lede: 'Full-time roles across Canada, each read for pay, work mode, stack and requirements.',
    noun: 'full-time roles',
  },
};

export default function JobListings() {
  const { jobs, state, reload: onRetry } = useJobs();
  const [audience, setAudience] = useAudience();
  // Each half of the site keeps its own saved filters, so switching back finds them as they were.
  const [filters, saveFilters] = useStored(`jobhub:filters:${audience}`, parseFilters);
  const [page, setPage] = useState(1);
  const scoped = useMemo(() => forAudience(jobs, audience), [jobs, audience]);
  const filtered = useMemo(() => filterJobs(scoped, filters), [scoped, filters]);
  const pages = Math.max(1, Math.ceil(filtered.length / PAGE));
  const current = Math.min(page, pages);
  const shown = filtered.slice((current - 1) * PAGE, current * PAGE);
  const active = Object.values(filters).some(Boolean);
  const setCount = Object.entries(filters).filter(([key, value]) => key !== 'q' && value).length;
  const [showFilters, setShowFilters] = useState(false);
  const [clicked, markClicked] = useStoredSet('jobhub:clicked');
  const [applied, markApplied] = useStoredSet('jobhub:applied');
  const listTop = useRef<HTMLDivElement>(null);

  const setFilters = (next: Filters) => {
    saveFilters(next, JSON.stringify(next));
    setPage(1);
  };
  const switchAudience = (next: Audience) => {
    setAudience(next);
    setPage(1);
  };
  const update = (key: keyof Filters) => (e: ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setFilters({ ...filters, [key]: e.target.value });
  const clear = () => setFilters(EMPTY_FILTERS);
  const updated = useMemo(() => latestScrape(jobs), [jobs]);

  const goTo = useCallback(
    (n: number) => {
      const next = Math.min(Math.max(1, n), pages);
      if (next === current) return;
      setPage(next);
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      listTop.current?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    },
    [pages, current],
  );

  // ← and → turn pages, except while typing in a field.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if ((e.target as HTMLElement).closest('input, select, textarea, [contenteditable]')) return;
      if (e.key === 'ArrowLeft') goTo(current - 1);
      if (e.key === 'ArrowRight') goTo(current + 1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [goTo, current]);

  // A link (/jobs/?for=students&role=Data) sets the half and replaces its saved filters once, then the URL goes plain.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    // Not `audience`: on this first render it is still the default, the saved half loads in the same tick.
    const target = parseAudience(params.has('for') ? params.get('for') : storedAudience());
    if (params.has('for')) setAudience(target);
    const fromLink = filtersFromSearch(window.location.search);
    if (fromLink) localStorage.setItem(`jobhub:filters:${target}`, JSON.stringify(fromLink));
    if (fromLink && target === audience) saveFilters(fromLink, JSON.stringify(fromLink));
    if (params.size) window.history.replaceState(null, '', window.location.pathname);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, on arrival
  }, []);

  const students = audience === 'students';
  return (
    <div className="min-h-screen text-custom-black">
      <SiteHeader current="directory" updated={updated} audience={audience} onAudience={switchAudience} />

      <main className="mx-auto max-w-6xl px-4 pb-28 pt-8 md:px-8 xl:pb-16">
        <div className="border-b-2 border-custom-black pb-3">
          <h1 className="font-signage text-3xl">{students ? 'Student roles' : 'Full-time roles'}</h1>
        </div>
        <p className="mt-3 max-w-prose text-pretty text-stone-700">{COPY[audience].lede}</p>
        <p className="mt-1 max-w-prose text-sm text-stone-600">
          Read from each posting automatically. Check the listing before you apply.
        </p>

        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <label className="relative block min-w-0 flex-1">
            <span className="sr-only">Search</span>
            <svg
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
              className="pointer-events-none absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-stone-600"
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
          {/* Phones: seven selects stood between the search and the first result, so they fold away here. The button
              gets its own row: beside the search it left room for no useful placeholder. */}
          <button
            type="button"
            onClick={() => setShowFilters(!showFilters)}
            aria-expanded={showFilters}
            aria-controls="filters"
            className={`flex items-center justify-between gap-1.5 rounded-sm border-2 border-custom-black px-3 py-2 font-semibold transition-colors sm:hidden ${
              setCount ? 'bg-custom-orange' : 'bg-paper hover:bg-custom-black/[0.06]'
            }`}
          >
            <span>Filters{setCount > 0 && <span className="tabular-nums"> ({setCount} set)</span>}</span>
            <svg
              viewBox="0 0 20 20"
              fill="currentColor"
              aria-hidden="true"
              className={`h-5 w-5 transition-transform ${showFilters ? '' : 'rotate-180'}`}
            >
              <path
                fillRule="evenodd"
                d="M14.77 12.79a.75.75 0 0 1-1.06-.02L10 8.83l-3.71 3.94a.75.75 0 1 1-1.08-1.04l4.25-4.5a.75.75 0 0 1 1.08 0l4.25 4.5a.75.75 0 0 1-.02 1.06Z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>

        <div
          id="filters"
          className={`mt-3 gap-3 sm:grid sm:grid-cols-2 xl:grid-cols-4 ${showFilters ? 'grid' : 'hidden'}`}
        >
          {students && (
            <Select
              label="Job type"
              value={filters.type}
              onChange={update('type')}
              all="All job types"
              options={TYPES}
            />
          )}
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
          <Select
            label="Work mode"
            value={filters.mode}
            onChange={update('mode')}
            all="Any work mode"
            options={MODES}
          />
          {students && (
            <>
              <Select
                label="Degree level"
                value={filters.degree}
                onChange={update('degree')}
                all="Any degree level"
                options={DEGREES}
              />
              <Select
                label="Co-op program"
                value={filters.coop}
                onChange={update('coop')}
                all="Co-op program: any"
                options={COOP_OPTIONS}
                wide
              />
            </>
          )}
        </div>

        <div
          ref={listTop}
          className="mt-6 flex min-h-6 scroll-mt-4 flex-wrap items-center justify-between gap-x-4 gap-y-1 text-sm text-stone-700"
        >
          <p aria-live="polite">
            {state === 'ready' &&
              (filtered.length
                ? `${nf.format((current - 1) * PAGE + 1)}–${nf.format((current - 1) * PAGE + shown.length)} of ${nf.format(filtered.length)} ${COPY[audience].noun}` +
                  (filtered.length < scoped.length ? ` (${nf.format(scoped.length)} in all)` : '') +
                  ', newest first' +
                  (pages > 1 ? ` · page ${current} of ${pages}` : '')
                : `0 of ${nf.format(scoped.length)} ${COPY[audience].noun}`)}
          </p>
          {active && (
            <button onClick={clear} className="font-semibold text-custom-black underline hover:no-underline">
              Clear filters
            </button>
          )}
        </div>

        {state === 'loading' && <Notice>Loading jobs…</Notice>}
        {state === 'error' && (
          <Notice title="Couldn’t load jobs">
            The job list couldn’t be downloaded.{' '}
            <button onClick={onRetry} className="font-semibold underline">
              Try again
            </button>
          </Notice>
        )}
        {state === 'ready' && scoped.length === 0 && (
          <Notice title="Nothing here yet">No {COPY[audience].noun} have been published yet.</Notice>
        )}
        {state === 'ready' && scoped.length > 0 && filtered.length === 0 && (
          <Notice title="No roles match these filters">
            <button onClick={clear} className="font-semibold underline">
              Clear filters
            </button>{' '}
            to see all {nf.format(scoped.length)} {COPY[audience].noun}.
          </Notice>
        )}

        {state === 'ready' && shown.length > 0 && (
          <ul className="mt-3 divide-y divide-custom-black/15 border-2 border-custom-black bg-white">
            {shown.map((job) => (
              // Phones: the button goes under the posting, so the title gets the full width instead of ~60% of it.
              <li key={job.job_url} className="flex flex-col sm:flex-row sm:items-start">
                <a
                  href={job.job_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => markClicked(job.job_url, true)}
                  onAuxClick={(e) => e.button === 1 && markClicked(job.job_url, true)}
                  className="group min-w-0 flex-1 pb-2 pl-4 pr-4 pt-4 transition-colors hover:bg-custom-black/[0.04] focus-visible:bg-custom-black/[0.04] sm:pb-4 sm:pr-2"
                >
                  <h2
                    className={`font-semibold group-hover:underline ${clicked.has(job.job_url) ? 'text-stone-600' : ''}`}
                  >
                    {job.title}
                    {clicked.has(job.job_url) && (
                      <span className="ml-2 rounded-sm bg-stone-100 px-1.5 py-0.5 align-middle text-xs font-medium text-stone-700">
                        Viewed
                      </span>
                    )}
                    <span className="sr-only"> (opens in a new tab)</span>
                  </h2>
                  <p className="text-stone-700">{[job.company, place(job.location)].filter(Boolean).join(' · ')}</p>
                  <JobDetails job={job} showKind={students} />
                </a>
                <button
                  onClick={() => markApplied(job.job_url, !applied.has(job.job_url))}
                  aria-pressed={applied.has(job.job_url)}
                  className={`mb-4 ml-4 inline-flex shrink-0 items-center gap-1 self-start rounded-sm border-2 px-3 py-2 text-sm font-semibold transition-colors sm:mb-0 sm:ml-0 sm:mr-3 sm:mt-4 sm:py-1 ${
                    applied.has(job.job_url)
                      ? 'border-custom-black bg-custom-black text-white hover:bg-black'
                      : 'border-custom-black bg-paper text-custom-black hover:bg-custom-black/[0.06]'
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
      </main>

      {state === 'ready' && pages > 1 && <Pager page={current} pages={pages} onPage={goTo} />}
    </div>
  );
}

// Persistent page boxes. Wide screens: a vertical column of numbered boxes pinned to the window's right edge,
// beside the list, with previous/next at its ends. Narrow screens: the same boxes in a row on a bar fixed to the
// bottom edge (a side column would cover the cards). Drawn like the plan: 2px ink walls that share edges, the
// current page in the orange tag fill, no shadow.
function Pager({ page, pages, onPage }: { page: number; pages: number; onPage: (n: number) => void }) {
  return (
    <nav aria-label="Pages">
      <ol className="fixed right-4 top-1/2 z-10 hidden -translate-y-1/2 flex-col xl:flex">
        <li>
          <Step dir="prev" disabled={page <= 1} onClick={() => onPage(page - 1)} />
        </li>
        <PageBoxes page={page} pages={pages} onPage={onPage} slots={11} vertical />
        <li className="-mt-[2px]">
          <Step dir="next" disabled={page >= pages} onClick={() => onPage(page + 1)} />
        </li>
      </ol>
      <div className="fixed inset-x-0 bottom-0 z-10 border-t-2 border-custom-black bg-paper xl:hidden">
        <ol className="mx-auto flex max-w-6xl items-center justify-center px-4 py-2 md:px-8">
          <li>
            <Step dir="prev" disabled={page <= 1} onClick={() => onPage(page - 1)} />
          </li>
          <PageBoxes page={page} pages={pages} onPage={onPage} slots={5} />
          <li className="-ml-[2px]">
            <Step dir="next" disabled={page >= pages} onClick={() => onPage(page + 1)} />
          </li>
        </ol>
      </div>
    </nav>
  );
}

const box =
  'grid h-10 w-10 xl:h-9 place-items-center rounded-none border-2 border-custom-black text-sm font-semibold tabular-nums transition-colors';

type PageBoxesProps = { page: number; pages: number; onPage: (n: number) => void; slots: number; vertical?: boolean };

function PageBoxes({ page, pages, onPage, slots, vertical }: PageBoxesProps) {
  const join = vertical ? '-mt-[2px]' : '-ml-[2px]'; // neighbours share one 2px wall
  return (
    <>
      {pageWindow(page, pages, slots).map((p, i) =>
        p === 'gap' ? (
          <li key={`gap-${i}`} aria-hidden="true" className={`${join} ${box} bg-paper text-stone-600`}>
            <span className={`flex gap-[3px] ${vertical ? 'flex-col' : ''}`}>
              {[0, 1, 2].map((d) => (
                <span key={d} className="h-[3px] w-[3px] bg-current" />
              ))}
            </span>
          </li>
        ) : (
          <li key={p} className={join}>
            <button
              type="button"
              onClick={() => onPage(p)}
              aria-label={`Page ${p}`}
              aria-current={p === page ? 'page' : undefined}
              className={`${box} ${
                p === page
                  ? 'bg-custom-orange text-custom-black'
                  : 'bg-paper text-custom-black hover:bg-custom-black hover:text-white'
              }`}
            >
              {p}
            </button>
          </li>
        ),
      )}
    </>
  );
}

function Step({ dir, disabled, onClick }: { dir: 'prev' | 'next'; disabled: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={dir === 'prev' ? 'Previous page' : 'Next page'}
      title={dir === 'prev' ? 'Previous page (←)' : 'Next page (→)'}
      className={`${box} bg-custom-black text-white hover:bg-black disabled:cursor-not-allowed disabled:bg-paper disabled:text-stone-400`}
    >
      <Chevron dir={dir} />
    </button>
  );
}

function Chevron({ dir }: { dir: 'prev' | 'next' }) {
  // Up/down on the vertical column reads as previous/next; the bar turns the same icon sideways.
  return (
    <svg
      viewBox="0 0 20 20"
      fill="currentColor"
      aria-hidden="true"
      className={`h-5 w-5 ${dir === 'prev' ? '-rotate-90 xl:rotate-0' : 'rotate-90 xl:rotate-180'}`}
    >
      <path
        fillRule="evenodd"
        d="M14.77 12.79a.75.75 0 0 1-1.06-.02L10 8.83l-3.71 3.94a.75.75 0 1 1-1.08-1.04l4.25-4.5a.75.75 0 0 1 1.08 0l4.25 4.5a.75.75 0 0 1-.02 1.06Z"
        clipRule="evenodd"
      />
    </svg>
  );
}

const fieldClass =
  'w-full rounded-sm border-2 border-custom-black bg-paper px-3 py-2 text-custom-black placeholder:text-stone-600 focus:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-custom-black';

type SelectProps = {
  label: string;
  value: string;
  onChange: (e: ChangeEvent<HTMLSelectElement>) => void;
  all: string;
  options: [string, string][];
  wide?: boolean; // the odd one out on the two-column grid spans both, so its label isn't cut off. Phones get one column: half a phone is narrower than "Newfoundland and Labrador".
};

// A set filter reads as set: its field takes the orange tag fill, so the active filters show at a glance.
function Select({ label, value, onChange, all, options, wide }: SelectProps) {
  return (
    <label className={`block ${wide ? 'sm:col-span-2 xl:col-span-1' : ''}`}>
      <span className="sr-only">{label}</span>
      <select
        value={value}
        onChange={onChange}
        className={`${fieldClass} ${value ? 'bg-custom-orange font-semibold' : ''}`}
      >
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
    <div className="mt-3 border-2 border-custom-black bg-white px-6 py-10 text-center text-stone-700">
      {title && <p className="mb-1 font-semibold text-custom-black">{title}</p>}
      <p>{children}</p>
    </div>
  );
}

const chip = 'rounded-sm px-2 py-0.5 text-xs font-medium';

// One colour per question a tag answers, so the eye learns where to look: what kind of job (the venue's own
// orange and ink), where you'd work (sky), what it pays (violet), what can rule you out (rose). Emerald and amber
// stay reserved for the two eligibility verdicts, and the text always says the same thing as the colour.
const TAG = {
  'Co-op': 'bg-custom-orange font-semibold text-custom-black',
  Internship: 'bg-custom-black font-semibold text-white',
  kind: 'bg-white font-semibold text-custom-black ring-1 ring-inset ring-custom-black', // part-time, contract
  mode: 'bg-sky-50 text-sky-900 ring-1 ring-inset ring-sky-300',
  pay: 'bg-violet-50 font-semibold tabular-nums text-violet-900 ring-1 ring-inset ring-violet-300',
  term: 'bg-stone-100 tabular-nums text-stone-800 ring-1 ring-inset ring-stone-300',
  masters: 'bg-emerald-50 text-emerald-900 ring-1 ring-inset ring-emerald-200',
  closed: 'bg-stone-100 text-stone-800 ring-1 ring-inset ring-stone-300',
  unstated: 'bg-white text-stone-700 ring-1 ring-inset ring-stone-300', // no degree level named: nothing rules you out
  coop: 'bg-amber-50 text-amber-900 ring-1 ring-inset ring-amber-200',
  requires: 'bg-rose-50 text-rose-900 ring-1 ring-inset ring-rose-300',
} as const;
// The rules' own degree tags are the same answer as a degree verdict, so they wear its colour, not a requirement's.
const DEGREE_REQS = ['Undergrad only', "Grad students only (Master's/PhD)"];

// Facts first (kind, mode, pay, term), then the stack, then eligibility notes that can rule a job out.
// showKind: off in the full-time half, where every card would say "Full-time".
function JobDetails({ job, showKind }: { job: Job; showKind: boolean }) {
  const term = [job.season, job.months && `${job.months} mo`].filter(Boolean).join(' · ');
  const facts = (
    [
      ['mode', job.mode],
      ['pay', job.pay],
      ['term', term],
    ] as const
  ).filter(([, text]) => text) as [keyof typeof TAG, string][];
  const posted = shortDate(job.date_posted);
  const scraped = lateScrape(job);
  const degree = degreeVerdict(job);
  // The amber tag already says it, so the rule's copy of the co-op requirement is dropped.
  const reqs = (job.reqs ?? []).filter((req) => !(job.coop === 'yes' && req === 'School co-op program required'));
  return (
    <>
      {((showKind && job.kind) || facts.length > 0) && (
        <ul className="mt-2.5 flex flex-wrap gap-1.5" aria-label="Job details">
          {showKind &&
            kindsOf(job.kind).map((k) => (
              <li key={k} className={`${chip} ${k === 'Co-op' || k === 'Internship' ? TAG[k] : TAG.kind}`}>
                {k}
              </li>
            ))}
          {facts.map(([role, text]) => (
            <li key={role} className={`${chip} ${TAG[role]}`}>
              {text}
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
      {/* Who may apply and what the posting requires share one line: both can rule a job out. */}
      {(degree || job.coop === 'yes' || reqs.length > 0) && (
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {(degree || job.coop === 'yes') && (
            <ul className="contents" aria-label="Eligibility">
              {degree && (
                <li
                  className={`${chip} ${{ open: TAG.masters, closed: TAG.closed, unstated: TAG.unstated }[degree.tone]}`}
                >
                  {degree.text}
                  {typeof job.elig_p === 'number' && (
                    // A bare "95%" read like a match score; it is how sure the model is of this label.
                    <span
                      title="How sure the model reading the posting is of this answer"
                      className={`ml-1 cursor-help font-normal tabular-nums ${degree.tone === 'open' ? 'text-emerald-700' : 'text-stone-600'}`}
                    >
                      {Math.round(job.elig_p * 100)}%<span className="sr-only"> sure</span>
                    </span>
                  )}
                </li>
              )}
              {job.coop === 'yes' && <li className={`${chip} ${TAG.coop}`}>Co-op program required</li>}
            </ul>
          )}
          {reqs.length > 0 && (
            // One group, so "Requires" wraps with its tags instead of ending a line on its own.
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-xs font-semibold text-stone-600">Requires</span>
              <ul className="contents">
                {reqs.map((req) => (
                  <li key={req} className={`${chip} ${DEGREE_REQS.includes(req) ? TAG.closed : TAG.requires}`}>
                    {req}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
      {(posted || scraped) && (
        <p className="mt-2 text-xs text-stone-600">
          {posted && (
            <>
              Posted <time dateTime={job.date_posted!.slice(0, 10)}>{posted}</time>
            </>
          )}
          {posted && scraped && ' · scraped '}
          {scraped && (
            <>
              {!posted && 'Scraped '}
              <time dateTime={job.scraped!}>{scraped}</time>
            </>
          )}
        </p>
      )}
    </>
  );
}
