import type { Metadata } from 'next';
import { Archivo } from 'next/font/google';
import './globals.css';

// One family, two voices: Expanded heavy for venue signage, normal width for directory text.
const archivo = Archivo({ subsets: ['latin'], axes: ['wdth'], variable: '--font-archivo' });

export const metadata: Metadata = {
  title: 'JobHub: Canadian co-op and internship postings, already read',
  description:
    'Co-op, internship and early-career tech postings across Canada, each tagged with term, pay, stack and whether a Master’s student may apply.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={archivo.variable}>
      <body className="bg-paper font-sans text-custom-black antialiased">{children}</body>
    </html>
  );
}
