'use client';

import { useCallback, useEffect, useState } from 'react';
import { parseJobs, type Job, type LoadState } from './jobs';

// jobs.json sits next to the site in the same bucket; override only if the data lives elsewhere (build-time).
const API_URL = process.env.NEXT_PUBLIC_API_URL || '/data/jobs.json';

// One download per page load, shared by the landing page and the directory: moving between them is instant.
let pending: Promise<Job[]> | null = null;

function fetchJobs(): Promise<Job[]> {
  pending ??= fetch(API_URL)
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then(parseJobs)
    .catch((error) => {
      pending = null; // let "Try again" refetch
      throw error;
    });
  return pending;
}

export function useJobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [state, setState] = useState<LoadState>('loading');

  const load = useCallback(() => {
    fetchJobs().then(
      (rows) => {
        setJobs(rows);
        setState('ready');
      },
      (error) => {
        console.error('Error fetching jobs:', error);
        setState('error');
      },
    );
  }, []);

  useEffect(load, [load]);
  const reload = () => {
    setState('loading');
    load();
  };
  return { jobs, state, reload };
}
