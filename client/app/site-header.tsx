import Link from 'next/link';
import Logo from './logo';
import { AUDIENCES, shortDate, type Audience } from '@/lib/jobs';

// The venue's signpost, shared by the plan (/) and the directory (/jobs): the page you are on keeps its orange tag.
const LINKS = [
  { href: '/#plan', label: 'Hall plan', key: 'plan' },
  { href: '/jobs/', label: 'Directory', key: 'directory' },
  { href: '/#exhibitors', label: 'Exhibitors', key: 'exhibitors', wide: true },
] as const;

type SiteHeaderProps = {
  current: 'plan' | 'directory';
  updated?: string | null;
  audience: Audience;
  onAudience: (next: Audience) => void;
};

export default function SiteHeader({ current, updated, audience, onAudience }: SiteHeaderProps) {
  const date = shortDate(updated);
  return (
    <header className="border-b-2 border-custom-black bg-paper">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-2 px-4 py-2.5 sm:h-14 sm:flex-nowrap sm:gap-x-6 sm:py-0 md:px-8">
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
                className={`${'wide' in link ? 'hidden md:inline-block' : 'inline-block'} rounded-sm px-2 py-1 transition-colors ${
                  on ? 'bg-custom-orange text-custom-black' : 'text-custom-black hover:bg-custom-black/[0.06]'
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </nav>
        {date && (
          <p className="ml-auto hidden text-sm text-stone-600 lg:block">
            Updated <time dateTime={updated!}>{date}</time>
          </p>
        )}
        <AudienceToggle audience={audience} onAudience={onAudience} />
      </div>
    </header>
  );
}

// Splits the whole site: the plan, the newest postings and the directory all follow it.
function AudienceToggle({ audience, onAudience }: { audience: Audience; onAudience: (next: Audience) => void }) {
  return (
    <div
      role="group"
      aria-label="Show roles for"
      className="order-last flex w-full rounded-sm border-2 border-custom-black sm:order-none sm:ml-auto sm:w-auto lg:ml-0"
    >
      {AUDIENCES.map(([value, label]) => {
        const on = value === audience;
        return (
          <button
            key={value}
            type="button"
            aria-pressed={on}
            onClick={() => onAudience(value)}
            className={`flex-1 px-3 py-1 text-sm font-semibold transition-colors first:border-r-2 first:border-custom-black sm:flex-none ${
              on ? 'bg-custom-orange text-custom-black' : 'bg-paper text-custom-black hover:bg-custom-black/[0.06]'
            }`}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}
