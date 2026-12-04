'use client';

import { parseAudience, type Audience } from './jobs';
import { useStored } from './storage';

// Which half of the site is showing (students or full-time). Saved per browser and synced across open tabs.
export function useAudience() {
  const [audience, save] = useStored('jobhub:audience', parseAudience);
  const set = (next: Audience) => save(next, next);
  return [audience, set] as const;
}
