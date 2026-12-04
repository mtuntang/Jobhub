'use client';

import Image from 'next/image';
import { useCallback, useEffect, useState } from 'react';
import JobListings from './pages/job-listings';
import Logo from './logo';
import { parseJobs, type Job, type LoadState } from '@/lib/jobs';

// jobs.json sits next to the site in the same bucket; override only if the data lives elsewhere (build-time).
const API_URL = process.env.NEXT_PUBLIC_API_URL || '/data/jobs.json';

export default function HomePage() {
  const [view, setView] = useState<'home' | 'jobs'>('home');
  const [jobs, setJobs] = useState<Job[]>([]);
  const [state, setState] = useState<LoadState>('loading');

  const load = useCallback(async () => {
    setState('loading');
    try {
      const res = await fetch(API_URL);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setJobs(parseJobs(await res.json()));
      setState('ready');
    } catch (error) {
      console.error('Error fetching jobs:', error);
      setState('error');
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (view === 'jobs') {
    return <JobListings jobs={jobs} state={state} onRetry={load} onBack={() => setView('home')} />;
  }

  const openJobs = () => setView('jobs');
  return (
    <div className="bg-wallpaper flex min-h-screen flex-col overflow-hidden">
      <nav className="mx-auto flex w-full max-w-6xl items-center justify-between px-5 py-5 md:px-8">
        <Logo tone="light" className="text-2xl md:text-3xl" />
        <button
          onClick={openJobs}
          className="rounded-full bg-custom-black px-5 py-2 font-medium text-white transition-colors hover:bg-black"
        >
          Browse jobs
        </button>
      </nav>

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col items-center gap-10 px-5 py-8 md:flex-row md:px-8">
        <div className="w-full md:w-1/2">
          <Image src="/images/Jobhub Landing.svg" alt="" width={1000} height={400} className="h-auto w-full" priority />
        </div>
        <div className="animate-rise w-full text-center md:w-1/2 md:text-left">
          <h1 className="text-4xl font-bold tracking-tight text-custom-black md:text-5xl">Your career starts here</h1>
          <p className="mx-auto mt-4 max-w-prose text-lg text-custom-black/80 md:mx-0">
            Co-op and internship listings from the big job boards, collected daily in one place. One click takes you
            straight to the application.
          </p>
          <button
            onClick={openJobs}
            className="mt-8 inline-flex items-center gap-2 rounded-full bg-custom-black px-6 py-3 font-semibold text-white transition-colors hover:bg-black"
          >
            Find jobs
            <svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" className="h-5 w-5">
              <path
                fillRule="evenodd"
                d="M3 10a.75.75 0 0 1 .75-.75h10.64l-3.22-3.22a.75.75 0 1 1 1.06-1.06l4.5 4.5a.75.75 0 0 1 0 1.06l-4.5 4.5a.75.75 0 1 1-1.06-1.06l3.22-3.22H3.75A.75.75 0 0 1 3 10Z"
                clipRule="evenodd"
              />
            </svg>
          </button>
        </div>
      </main>

      <div className="mx-auto hidden w-4/5 md:block">
        <Image src="/images/Dream Logo.svg" alt="" width={1442} height={281} className="h-auto w-full" />
      </div>
    </div>
  );
}
