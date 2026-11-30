import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'AI Reality Ledger',
  description: 'Corporate AI commitments, source evidence and Indian equity event studies.',
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
