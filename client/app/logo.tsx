type LogoProps = { className?: string; tone?: 'light' | 'dark' };

export default function Logo({ className = '', tone = 'dark' }: LogoProps) {
  return (
    <span className={`inline-flex items-center gap-2 font-bold tracking-tight ${className}`}>
      <svg viewBox="0 0 32 32" aria-hidden="true" className="h-[1.4em] w-[1.4em] shrink-0">
        <rect width="32" height="32" rx="8" fill="#ffa31a" />
        <path d="M18 8v10.5a5 5 0 0 1-10 0" fill="none" stroke="#1b1b1b" strokeWidth="3.5" strokeLinecap="round" />
        <circle cx="23.5" cy="9" r="2.5" fill="#1b1b1b" />
      </svg>
      <span className={tone === 'light' ? 'text-white' : 'text-custom-black'}>
        Job<span className={tone === 'light' ? 'text-custom-orange' : 'text-custom-orange-ink'}>Hub</span>
      </span>
    </span>
  );
}
