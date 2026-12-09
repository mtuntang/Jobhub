'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useMemo, useState, type FormEvent } from 'react';
import SiteHeader from './site-header';
import {
  balanceRows,
  degreeVerdict,
  forAudience,
  latestScrape,
  OTHER_HALL,
  PER_BOOTH,
  place,
  roleOf,
  shortDate,
  STUDENT_KINDS,
  summarize,
  type Audience,
  type Hall,
  type Job,
  type Kind,
} from '@/lib/jobs';
import { useAudience } from '@/lib/audience';
import { useStoredSet } from '@/lib/storage';
import { useJobs } from '@/lib/use-jobs';

const HALL_CODES = 'ABCDEFGHJK';
// Rooms get letters in reading order of the wide plan (two balanced rows); the catch-all corridor gets none.
const hallCodes = (halls: Hall[]) =>
  Object.fromEntries(
    balanceRows(
      halls.filter((h) => h.role !== OTHER_HALL),
      2,
    )
      .flat()
      .map((h, i) => [h.role, HALL_CODES[i] ?? '·']),
  );
const INK = ['opacity-25', 'opacity-60', 'opacity-100'] as const; // older, this week, last 2 days
const nf = new Intl.NumberFormat('en-CA');

export default function HomePage() {
  const { jobs: all, state, reload } = useJobs();
  const [audience, setAudience] = useAudience();
  const jobs = useMemo(() => forAudience(all, audience), [all, audience]); // the half of the site that's showing
  const summary = useMemo(() => summarize(jobs), [jobs]);
  const updated = useMemo(() => latestScrape(all), [all]);
  const ready = state === 'ready' && jobs.length > 0;
  // Sections below the plan exist only once jobs.json is in, so a link to /#exhibitors scrolls when they arrive.
  useEffect(() => {
    if (ready && window.location.hash) document.getElementById(window.location.hash.slice(1))?.scrollIntoView();
  }, [ready]);
  const codes = useMemo(() => hallCodes(summary.halls), [summary.halls]);

  return (
    <div className="min-h-screen">
      <SiteHeader current="plan" updated={updated} audience={audience} onAudience={setAudience} />
      <main>
        <Panel jobs={jobs} state={state} reload={reload} summary={summary} codes={codes} audience={audience} />
        {ready && (
          <>
            <Newest jobs={jobs} codes={codes} audience={audience} />
            <HowRead jobs={jobs} audience={audience} />
            <Exhibitors employers={summary.employers} />
          </>
        )}
      </main>
      <Footer />
    </div>
  );
}

type PanelProps = {
  jobs: Job[];
  state: ReturnType<typeof useJobs>['state'];
  reload: () => void;
  summary: ReturnType<typeof summarize>;
  codes: Record<string, string>;
  audience: Audience;
};

// The "you are here" panel: signage, the entrance (search), and the floor plan of halls.
function Panel({ jobs, state, reload, summary, codes, audience }: PanelProps) {
  const students = audience === 'students';
  const rooms = summary.halls.filter((h) => h.role !== OTHER_HALL);
  const corridor = summary.halls.find((h) => h.role === OTHER_HALL);
  const router = useRouter();
  const [q, setQ] = useState('');
  const search = (e: FormEvent) => {
    e.preventDefault();
    router.push(q.trim() ? `/jobs/?q=${encodeURIComponent(q.trim())}` : '/jobs/');
  };
  const total = state === 'ready' ? nf.format(summary.total) : null;

  return (
    <section id="plan" aria-labelledby="plan-title" className="scroll-mt-4 bg-custom-orange">
      <div className="mx-auto max-w-6xl px-4 pb-10 pt-8 md:px-8 md:pb-14 md:pt-12">
        <h1
          id="plan-title"
          className="font-signage max-w-4xl text-balance text-[2.15rem] leading-[1.02] sm:text-5xl lg:text-[3.9rem]"
        >
          {students ? 'Co-op and internship postings, already read.' : 'Full-time roles across Canada, already read.'}
        </h1>
        <p className="mt-4 max-w-2xl text-pretty text-base leading-relaxed text-custom-black/90 sm:text-lg">
          {state === 'ready' ? (
            <>
              <strong className="tabular-nums">{total}</strong> {students ? 'student' : 'full-time'} postings from{' '}
              <strong className="tabular-nums">{nf.format(summary.employers.length)}</strong> employers.
              {students && (
                <>
                  {' '}
                  <strong className="tabular-nums">{nf.format(summary.masters)}</strong> say a Master’s student may
                  apply.
                </>
              )}
            </>
          ) : (
            'Canadian tech postings from the big job boards and employers’ own career pages, each tagged with term, pay, stack and requirements.'
          )}
        </p>

        <div className="relative mt-8 border-2 border-custom-black">
          {/* The entrance, and the one thing to do here. */}
          <form
            onSubmit={search}
            role="search"
            className="flex flex-col gap-2 border-b-2 border-custom-black p-3 sm:flex-row sm:items-center sm:gap-3 sm:p-4"
          >
            <span className="flex items-center gap-2 text-sm font-semibold sm:w-32 sm:shrink-0">
              <span aria-hidden="true" className="relative flex h-3 w-3">
                <span className="absolute inset-0 rounded-full bg-custom-black" />
                <span className="absolute -inset-1 rounded-full border-2 border-custom-black/40" />
              </span>
              You are here
            </span>
            <label className="min-w-0 flex-1">
              <span className="sr-only">Search postings</span>
              <input
                type="search"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Title, company, city or skill"
                className="w-full rounded-sm border-2 border-custom-black bg-paper px-3 py-2.5 text-base text-custom-black placeholder:text-stone-600 focus:bg-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-custom-black"
              />
            </label>
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-2 rounded-sm bg-custom-black px-5 py-3 font-semibold text-white transition-colors hover:bg-black sm:py-2.5"
            >
              {total ? `Search ${total} postings` : 'Search postings'}
              <Arrow />
            </button>
          </form>

          {state === 'loading' && <PlanMessage>Laying out the halls…</PlanMessage>}
          {state === 'error' && (
            <PlanMessage>
              The postings couldn’t be downloaded.{' '}
              <button onClick={reload} className="font-semibold underline">
                Try again
              </button>
            </PlanMessage>
          )}
          {state === 'ready' && jobs.length === 0 && <PlanMessage>No postings have been published yet.</PlanMessage>}
          {state === 'ready' && jobs.length > 0 && (
            <>
              {/* Rooms share walls (each draws a 1px ring, so neighbours meet in 2px), and every row fills: a room
                  grows with its posting count, so the plan never has holes at any width. */}
              <Plan rooms={rooms} rows={Math.ceil(rooms.length / 2)} codes={codes} className="sm:hidden" />
              <Plan rooms={rooms} rows={2} codes={codes} className="hidden sm:block" />
              {corridor && <Corridor hall={corridor} />}
              <Legend />
            </>
          )}
        </div>
      </div>
    </section>
  );
}

// Rooms in balanced rows; within a row each room's width is its share of the postings (with a legible floor).
// Two renders, one per breakpoint, because the row split itself changes; the hidden one is display: none.
function Plan(props: { rooms: Hall[]; rows: number; codes: Record<string, string>; className: string }) {
  const lines = balanceRows(props.rooms, props.rows);
  let n = 0;
  return (
    <ul className={`p-px ${props.className}`} aria-label="Halls by role">
      {lines.map((line) => (
        <li key={line[0].role}>
          <ul className="flex">
            {line.map((hall) => (
              <HallRoom key={hall.role} hall={hall} code={props.codes[hall.role]} offset={n++ * 12} />
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}

type HallRoomProps = { hall: Hall; code: string; offset: number };

function HallRoom({ hall, code, offset }: HallRoomProps) {
  return (
    <li className="min-w-[7rem] ring-1 ring-custom-black" style={{ flex: `${hall.count} 1 0` }}>
      <Link
        href={`/jobs/?role=${encodeURIComponent(hall.role)}`}
        className="group flex h-full flex-col gap-3 p-3 transition-colors hover:bg-custom-black/[0.07] focus-visible:bg-custom-black/[0.07]"
      >
        {/* The code floats so a long name wraps under it at full room width, and the count gets its own line:
            the narrowest rooms are 7rem, too thin for a name column beside the code. */}
        <span className="block">
          <span
            aria-hidden="true"
            className="font-signage float-left mr-2 grid h-6 w-6 place-items-center bg-custom-black text-xs text-custom-orange"
          >
            {code}
          </span>
          <span className="block hyphens-auto font-semibold leading-6 group-hover:underline">
            {hall.role.replace(' / ', '\u00a0/ ') /* the slash stays with the word before it */}
          </span>
          <span className="clear-left block whitespace-nowrap text-sm tabular-nums">
            {nf.format(hall.count)} postings
          </span>
        </span>
        <span aria-hidden="true" className="flex flex-wrap gap-1">
          {hall.booths.map((level, i) => (
            <span
              key={i}
              className={`booth h-2.5 w-2.5 bg-custom-black ${INK[level]}`}
              style={{ ['--i' as string]: offset + i }}
            />
          ))}
        </span>
      </Link>
    </li>
  );
}

// Everything that fits no hall: the corridor between rooms, not a room of its own, so it never dominates the plan.
function Corridor({ hall }: { hall: Hall }) {
  return (
    <Link
      href={`/jobs/?role=${encodeURIComponent(hall.role)}`}
      className="group flex flex-col gap-2 border-t-2 border-dashed border-custom-black px-3 py-3 transition-colors hover:bg-custom-black/[0.07] focus-visible:bg-custom-black/[0.07] sm:flex-row sm:items-center sm:gap-4 sm:px-4"
    >
      <p className="shrink-0 text-sm">
        <span className="font-semibold group-hover:underline">Corridor: {hall.role.toLowerCase()}</span>{' '}
        <span className="tabular-nums">{nf.format(hall.count)} postings</span>
      </p>
      <span aria-hidden="true" className="flex flex-wrap gap-1">
        {hall.booths.map((level, i) => (
          <span key={i} className={`booth h-2.5 w-2.5 bg-custom-black ${INK[level]}`} />
        ))}
      </span>
    </Link>
  );
}

function Legend() {
  return (
    <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t-2 border-custom-black px-3 py-2.5 text-xs font-medium sm:px-4">
      <span className="flex items-center gap-1.5">
        <span aria-hidden="true" className="h-2.5 w-2.5 bg-custom-black" /> {PER_BOOTH} postings
      </span>
      <span className="flex items-center gap-1.5">
        <span aria-hidden="true" className="flex gap-0.5">
          {INK.map((ink) => (
            <span key={ink} className={`h-2.5 w-2.5 bg-custom-black ${ink}`} />
          ))}
        </span>
        Older to newer
      </span>
      <span>Each hall, and the corridor, opens the directory for that role.</span>
    </div>
  );
}

function PlanMessage({ children }: { children: React.ReactNode }) {
  return <p className="px-4 py-16 text-center font-medium">{children}</p>;
}

// The newest student postings, set like the fair booklet's directory pages.
function Newest({ jobs, codes, audience }: { jobs: Job[]; codes: Record<string, string>; audience: Audience }) {
  const [clicked, markClicked] = useStoredSet('jobhub:clicked');
  const rows = jobs
    .filter(
      (j) => (audience === 'fulltime' || STUDENT_KINDS.includes(j.kind as Kind)) && roleOf(j.title) !== OTHER_HALL,
    )
    .slice(0, 8);
  if (!rows.length) return null;
  const date = shortDate(rows[0].date_posted);
  return (
    <section aria-labelledby="newest-title" className="mx-auto max-w-6xl px-4 py-14 md:px-8 md:py-20">
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2 border-b-2 border-custom-black pb-3">
        <h2 id="newest-title" className="font-signage text-2xl sm:text-3xl">
          {audience === 'fulltime' ? 'Newest full-time roles' : 'Newest co-op and internship postings'}
        </h2>
        {date && <p className="text-sm text-stone-600">Latest posted {date}</p>}
      </div>
      <ol className="divide-y divide-custom-black/15">
        {rows.map((job) => (
          <li key={job.job_url}>
            <a
              href={job.job_url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => markClicked(job.job_url, true)}
              className="group grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-3 gap-y-1 py-4 sm:grid-cols-[1.5rem_minmax(0,13rem)_minmax(0,1fr)_auto] sm:items-baseline sm:gap-x-5"
            >
              <span
                title={`Hall ${codes[roleOf(job.title)]}: ${roleOf(job.title)}`}
                className="font-signage grid h-6 w-6 place-items-center self-start bg-custom-black text-xs text-custom-orange"
              >
                {codes[roleOf(job.title)]}
              </span>
              <span className="text-sm font-bold uppercase tracking-wide">{job.company}</span>
              <span className="col-start-2 min-w-0 sm:col-start-auto">
                <span
                  className={`font-semibold group-hover:underline ${clicked.has(job.job_url) ? 'text-stone-600' : ''}`}
                >
                  {job.title}
                </span>
                <span className="sr-only"> (opens in a new tab)</span>
                <span className="mt-1 block text-sm text-stone-600">
                  {[audience === 'students' && job.kind, job.location?.split(',')[0], job.season, job.pay]
                    .filter(Boolean)
                    .join(' · ')}
                </span>
              </span>
              <span className="col-start-2 flex flex-wrap gap-1.5 text-xs font-semibold sm:col-start-auto">
                {degreeVerdict(job) && (
                  <Tag tone={degreeVerdict(job)!.tone === 'open' ? 'open' : 'closed'}>{degreeVerdict(job)!.text}</Tag>
                )}
                {job.coop === 'yes' && <Tag tone="coop">Co-op program required</Tag>}
              </span>
            </a>
          </li>
        ))}
      </ol>
      <Link
        href="/jobs/"
        className="mt-6 inline-flex items-center gap-2 rounded-sm bg-custom-black px-5 py-3 font-semibold text-white transition-colors hover:bg-black"
      >
        Open the full directory <Arrow />
      </Link>
    </section>
  );
}

function Tag({ tone, children }: { tone: 'open' | 'closed' | 'coop'; children: React.ReactNode }) {
  const look = {
    open: 'bg-emerald-50 text-emerald-900 ring-emerald-300',
    closed: 'bg-stone-100 text-stone-800 ring-stone-300',
    coop: 'bg-amber-50 text-amber-900 ring-amber-300',
  }[tone];
  return <span className={`rounded-sm px-2 py-0.5 ring-1 ring-inset ${look}`}>{children}</span>;
}

// What every posting is read for, shown on a real one from today's file.
function HowRead({ jobs, audience }: { jobs: Job[]; audience: Audience }) {
  // A tech posting that exercises most fields, so the example shows what the reading catches.
  const tech = (j: Job) => ![OTHER_HALL, 'Business / Product'].includes(roleOf(j.title)) && (j.stack?.length ?? 0) >= 2;
  const sample =
    jobs.find((j) => tech(j) && j.elig === 'open' && j.pay && (j.season || j.months) && j.mode) ??
    jobs.find((j) => tech(j) && j.pay) ??
    jobs.find((j) => j.pay && j.stack?.length);
  if (!sample) return null;
  const term = [sample.season, sample.months && `${sample.months} months`].filter(Boolean).join(', ');
  // A field keeps its explanation only when it says more than the field's name: how the reading decides.
  const all: [name: string, value: string | null | undefined, how: string | null][] = [
    [
      'Job type',
      sample.kind,
      'From the title and the posting, so a full-time role that mentions past co-ops stays full-time.',
    ],
    ['Work mode', sample.mode, null],
    ['Pay', sample.pay, 'Only pay the employer states. Board estimates are left out.'],
    ['Term', term || null, null],
    ['Stack', sample.stack?.join(', '), null],
    [
      'Who may apply',
      [degreeVerdict(sample)?.text, ...(sample.reqs ?? [])].filter(Boolean).join(', ') || null,
      'Undergrad-only, year of study, clearance or citizenship rules, and whether a Master’s student or only co-op program students may apply. Shown only when the posting is clear.',
    ],
  ];
  const fields = all.filter(([name]) => audience === 'students' || name !== 'Term'); // full-time roles have no term
  return (
    <section aria-labelledby="read-title" className="border-y-2 border-custom-black bg-white">
      <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] md:px-8 md:py-20">
        <div>
          <h2 id="read-title" className="font-signage text-2xl sm:text-3xl">
            What each posting is read for
          </h2>
          <p className="mt-4 max-w-prose text-pretty leading-relaxed text-stone-700">
            Every listing is opened and read before it reaches the directory, so you can rule a posting in or out
            without opening it. Labels are machine-read: check the posting before you apply.
          </p>
          <p className="mt-6 text-sm text-stone-600">Read from a real posting in today’s list:</p>
          <a
            href={sample.job_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-2 block border-2 border-custom-black p-4 transition-colors hover:bg-paper"
          >
            <span className="block text-sm font-bold uppercase tracking-wide">{sample.company}</span>
            <span className="mt-1 block font-semibold underline-offset-4 hover:underline">{sample.title}</span>
            <span className="mt-1 block text-sm text-stone-600">{place(sample.location)}</span>
            <span className="sr-only"> (opens in a new tab)</span>
          </a>
        </div>
        <dl className="divide-y divide-custom-black/15 border-t-2 border-custom-black md:border-t-0">
          {fields.map(([name, value, how]) => (
            <div key={name} className="grid gap-1 py-3.5 sm:grid-cols-[9rem_minmax(0,1fr)] sm:gap-4">
              <dt className="font-semibold">{name}</dt>
              <dd>
                {value ? (
                  <span className="font-medium">{value}</span>
                ) : (
                  <span className="text-stone-600">Not stated in this posting</span>
                )}
                {how && <span className="mt-0.5 block text-sm text-stone-600">{how}</span>}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}

// The billing: every employer with more than one open posting, most first; single-posting employers are counted.
function Exhibitors({ employers }: { employers: [string, number][] }) {
  const billed = employers.filter(([, n]) => n > 1);
  const singles = employers.length - billed.length;
  return (
    <section
      id="exhibitors"
      aria-labelledby="exhibitors-title"
      className="mx-auto max-w-6xl scroll-mt-4 px-4 py-14 md:px-8 md:py-20"
    >
      <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2 border-b-2 border-custom-black pb-3">
        <h2 id="exhibitors-title" className="font-signage text-2xl sm:text-3xl">
          Exhibitors
        </h2>
        <p className="text-sm text-stone-600">
          {nf.format(employers.length)} employers with open postings, most postings first
        </p>
      </div>
      <p className="mt-5 text-pretty text-[0.8125rem] leading-6 text-stone-700">
        {billed.map(([name, n], i) => (
          <span key={name}>
            {i > 0 && <span aria-hidden="true"> · </span>}
            <Link href={`/jobs/?q=${encodeURIComponent(name)}`} className="hover:text-custom-black hover:underline">
              {name}
            </Link>
            <span className="tabular-nums text-stone-600"> {n}</span>
          </span>
        ))}
        {singles > 0 && (
          <>
            <span aria-hidden="true"> · </span>
            <Link href="/jobs/" className="font-semibold text-custom-black underline">
              and {nf.format(singles)} more with one posting each
            </Link>
          </>
        )}
      </p>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t-2 border-custom-black">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-8 text-sm text-stone-600 md:flex-row md:justify-between md:px-8">
        <p>Postings belong to their employers. JobHub links to the original and stores no accounts.</p>
        <p>
          Built on{' '}
          <a href="https://github.com/jobless-devs/Jobhub" className="underline hover:text-custom-black">
            jobless-devs/Jobhub
          </a>{' '}
          (Apache 2.0) ·{' '}
          <a href="https://github.com/mtuntang/Jobhub" className="underline hover:text-custom-black">
            Source
          </a>
        </p>
      </div>
    </footer>
  );
}

function Arrow() {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className="h-4 w-4">
      <path
        fillRule="evenodd"
        d="M3 10a.75.75 0 0 1 .75-.75h10.64l-3.22-3.22a.75.75 0 1 1 1.06-1.06l4.5 4.5a.75.75 0 0 1 0 1.06l-4.5 4.5a.75.75 0 1 1-1.06-1.06l3.22-3.22H3.75A.75.75 0 0 1 3 10Z"
        clipRule="evenodd"
      />
    </svg>
  );
}
