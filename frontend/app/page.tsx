'use client';

import React, { useState, useEffect } from 'react';
import Header from '../components/Header';
import ExpectedReturnCard from '../components/ExpectedReturnCard';
import FundamentalsTable from '../components/FundamentalsTable';
import ValuationSummary from '../components/ValuationSummary';

export default function Home() {
  const [searchInput, setSearchInput] = useState('AAPL:NASDAQ');
  const [activeSecurity, setActiveSecurity] = useState('AAPL:NASDAQ');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalysis = async (secId: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/v1/securities/${encodeURIComponent(secId)}/analysis`);
      if (!res.ok) {
        throw new Error(`Failed to load security analysis for ${secId}`);
      }
      const json = await res.json();
      setData(json);
    } catch (err: any) {
      console.error(err);
      setError(err.message || 'An error occurred fetching security analysis');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalysis(activeSecurity);
  }, [activeSecurity]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchInput.trim()) {
      setActiveSecurity(searchInput.trim().toUpperCase());
    }
  };

  return (
    <div className="container">
      <Header />

      <form onSubmit={handleSearchSubmit} className="search-section">
        <input
          type="text"
          className="search-input"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          placeholder="Enter security e.g. AAPL:NASDAQ or SHOP:TSX..."
        />
        <button type="submit" className="btn-primary">
          Analyze Investment
        </button>
      </form>

      {loading && (
        <div style={{ textAlign: 'center', padding: '48px', color: '#9ca3af' }}>
          Retrieving authoritative SEC filings and computing deterministic investment metrics...
        </div>
      )}

      {error && (
        <div className="card" style={{ border: '1px solid #ef4444' }}>
          <div style={{ color: '#ef4444', fontWeight: 600 }}>Error: {error}</div>
        </div>
      )}

      {!loading && data && (
        <>
          {/* Company Banner */}
          <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <h1 style={{ fontSize: '1.8rem', fontWeight: 700, color: '#fff' }}>
                {data.company.name} <span style={{ color: '#9ca3af', fontSize: '1.2rem' }}>({data.company.ticker})</span>
              </h1>
              <div style={{ fontSize: '0.9rem', color: '#9ca3af', marginTop: '4px' }}>
                Exchange: <strong>{data.company.exchange}</strong> | Currency: <strong>{data.company.currency}</strong>
              </div>
            </div>

            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#fff' }}>
                ${data.company.benchmark_price}
              </div>
              <div style={{ fontSize: '0.75rem', color: '#f59e0b', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                {data.company.price_status}
              </div>
            </div>
          </div>

          {/* Central Expected Annualized Return Card */}
          <ExpectedReturnCard
            expectedAnnualizedReturn={data.expected_return.expected_annualized_return}
            marginOfSafety={data.expected_return.margin_of_safety}
            currentPrice={data.company.benchmark_price}
            expectedFuturePrice={data.expected_return.expected_future_price}
            probabilityOfNegativeReturn={data.expected_return.probability_of_negative_return_percent}
            scenarios={data.expected_return.scenarios}
          />

          {/* Dashboard Grid */}
          <div className="dashboard-grid">
            <div>
              <FundamentalsTable
                metrics={data.fundamentals}
                qualityStatus={data.quality.overall_status}
              />
            </div>

            <div>
              <ValuationSummary
                valuation={data.valuation}
                currentPrice={data.company.benchmark_price}
              />

              {/* Data Confidence Summary Card */}
              <div className="card">
                <div className="card-title">Data Confidence & Provenance</div>
                <div style={{ fontSize: '0.85rem', color: '#cbd5e1', lineHeight: 1.8 }}>
                  <div>Financial Statements: <span className="badge badge-verified">VERIFIED</span></div>
                  <div>Market Price: <span className="badge badge-reported" style={{ backgroundColor: 'rgba(245, 158, 11, 0.15)', color: '#f59e0b', border: '1px solid rgba(245, 158, 11, 0.3)' }}>DEV BENCHMARK ONLY</span></div>
                  <div>Free Cash Flow: <span className="badge badge-verified">{data.data_confidence.free_cash_flow}</span></div>
                  <div>Operating ROIC: <span className="badge badge-verified">DERIVED</span></div>
                  <div>Valuation Models: <span className="badge badge-verified">MODELLED</span></div>
                  <div>Expected Return: <span className="badge badge-verified">MODELLED</span></div>
                  <div style={{ marginTop: '8px', fontSize: '0.75rem', color: '#9ca3af', fontStyle: 'italic' }}>
                    SHA-256 Hash: {data.statements[0]?.payload_hash.substring(0, 20)}...
                  </div>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
