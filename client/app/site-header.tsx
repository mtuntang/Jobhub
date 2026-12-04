import Link from 'next/link';
import Logo from './logo';
import { shortDate } from '@/lib/jobs';

// The venue's signpost, shared by the plan (/) and the directory (/jobs): the page you are on keeps its orange tag.
const LINKS = [
  { href: '/#plan', label: 'Hall plan', key: 'plan' },
  { href: '/jobs/', label: 'Directory', key: 'directory' },
  { href: '/#exhibitors', label: 'Exhibitors', key: 'exhibitors', wide: true },
] as const;

type SiteHeaderProps = { current: 'plan' | 'directory'; updated?: string | null };

export default function SiteHeader({ current, updated }: SiteHeaderProps) {
  const date = shortDate(updated);
  return (
    <header className="border-b-2 border-custom-black bg-paper">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4 sm:gap-6 md:px-8">
        <Link href="/" aria-label="JobHub home" className="shrink-0 rounded-sm">
          <Logo className="text-lg sm:text-xl" />
        </Link>
        <nav aria-label="Site" className="flex items-center gap-1 text-sm font-semibold sm:gap-2">
          {LINKS.map((link) => {
            const on = link.key === current;
            return (
              <Link
                key={link.key}
                href={link.href}
                aria-current={on ? 'page' : undefined}
                className={`${'wide' in link ? 'hidden sm:inline-block' : 'inline-block'} rounded-sm px-2 py-1 transition-colors ${
                  on ? 'bg-custom-orange text-custom-black' : 'text-custom-black hover:bg-custom-black/[0.06]'
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
        {date && (
          <p className="ml-auto hidden text-sm text-stone-600 md:block">
            Updated <time dateTime={updated!}>{date}</time>
          </p>
        )}
      </div>
    </header>
  );
}
