import { useEffect, useState } from 'react';

// Tolerates missing, corrupt or hand-edited storage: anything that isn't a string array reads as empty.
export function parseStored(raw: string | null): string[] {
  try {
    const value = JSON.parse(raw ?? '[]');
    return Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : [];
  } catch {
    return [];
  }
}

// A Set of job URLs persisted in localStorage (per browser, cleared with site data).
// Keyed by job_url because ids are reassigned when the data is reloaded.
// shortcut: never pruned (~60 bytes per job, 5 MB quota), add pruning if it ever nears that.
export function useStoredSet(key: string) {
  const [items, setItems] = useState<Set<string>>(() => new Set());

  useEffect(() => {
    try {
      setItems(new Set(parseStored(localStorage.getItem(key))));
    } catch {
      // storage disabled (private mode, blocked cookies): marks just won't persist
    }
    // Fires only in the *other* open tabs when one tab writes (key is null on localStorage.clear()).
    const onStorage = (e: StorageEvent) => {
      if (e.key === key || e.key === null) setItems(new Set(parseStored(e.newValue)));
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [key]);

  const update = (url: string, on: boolean) => {
    const next = new Set(items);
    if (on) next.add(url);
    else next.delete(url);
    setItems(next);
    try {
      localStorage.setItem(key, JSON.stringify(Array.from(next)));
    } catch {}
  };

  return [items, update] as const;
}
