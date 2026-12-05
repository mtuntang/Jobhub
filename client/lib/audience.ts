'use client';

import { parseAudience, type Audience } from './jobs';
import { useStored } from './storage';

const KEY = 'jobhub:audience';

// Which half of the site is showing (students or full-time). Saved per browser and synced across open tabs.
export function useAudience() {
  const [audience, save] = useStored(KEY, parseAudience);
  const set = (next: Audience) => save(next, next);
  return [audience, set] as const;
}

// The saved half, read now: useAudience only has it after its first effect has run.
export function storedAudience(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null; // storage disabled
  }
}
