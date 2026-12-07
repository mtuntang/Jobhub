import { useEffect, useState } from 'react';

// Per-browser state in localStorage (cleared with site data), synced across open tabs.

// Tolerates missing, corrupt or hand-edited storage: anything that isn't a string array reads as empty.
export function parseStored(raw: string | null): string[] {
  try {
    const value = JSON.parse(raw ?? '[]');
    return Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : [];
  } catch {
    return [];
  }
}

// `parse` must be a stable (module-level) function and must accept null and garbage.
export function useStored<T>(key: string, parse: (raw: string | null) => T) {
  const [value, setValue] = useState<T>(() => parse(null));

  useEffect(() => {
    try {
      // Read after mount, not in useState: the static HTML has no localStorage, and hydration must match it.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setValue(parse(localStorage.getItem(key)));
    } catch {
      // storage disabled (private mode, blocked cookies): state just won't persist
    }
    // Fires only in the *other* open tabs when one tab writes (key is null on localStorage.clear()).
    const onStorage = (e: StorageEvent) => {
      if (e.key === key || e.key === null) setValue(parse(e.newValue));
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [key, parse]);

  const save = (next: T, raw: string) => {
    setValue(next);
    try {
      localStorage.setItem(key, raw);
    } catch {}
  };

  return [value, save] as const;
}

const parseSet = (raw: string | null) => new Set(parseStored(raw));

// A Set of job URLs (Viewed / Applied). Keyed by job_url because that is the only stable id.
// shortcut: never pruned (~60 bytes per job, 5 MB quota), add pruning if it ever nears that.
export function useStoredSet(key: string) {
  const [items, save] = useStored(key, parseSet);
  const update = (url: string, on: boolean) => {
    const next = new Set(items);
    if (on) next.add(url);
    else next.delete(url);
    save(next, JSON.stringify(Array.from(next)));
  };
  return [items, update] as const;
}
