import './globals.css';
import React from 'react';

export const metadata = {
  title: 'Investment Analysis Tool | US & Canadian Equities',
  description: 'Personal valuation and expected long-term return calculation tool',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
