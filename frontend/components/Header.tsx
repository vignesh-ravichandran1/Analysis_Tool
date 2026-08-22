import React from 'react';

export default function Header() {
  return (
    <header>
      <div className="logo">
        Investment Analysis Tool
        <span className="logo-tag">US & CA Equities</span>
      </div>
      <div style={{ fontSize: '0.85rem', color: '#9ca3af' }}>
        Logged in as <strong style={{ color: '#fff' }}>me@domain.com</strong>
      </div>
    </header>
  );
}
