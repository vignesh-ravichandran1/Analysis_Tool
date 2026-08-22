import React from 'react';

interface FundamentalsProps {
  metrics: {
    revenue?: number;
    revenue_cagr_3yr?: number;
    revenue_cagr_5yr?: number;
    gross_margin?: number;
    operating_margin?: number;
    net_margin?: number;
    eps?: number;
    free_cash_flow?: number;
    fcf_margin?: number;
    fcf_status?: string;
    fcf_message?: string;
    roic?: number;
    operating_roic?: number;
    simple_capital_roic?: number;
    roic_bridge?: any;
    roe?: number;
    cash?: number;
    debt?: number;
    net_debt?: number;
    shares_outstanding?: number;
    share_change_rate_3yr?: number;
  };
  qualityStatus: string;
}

export default function FundamentalsTable({ metrics, qualityStatus }: FundamentalsProps) {
  const formatCurrency = (val?: number) => {
    if (val === undefined || val === null) return '-';
    if (Math.abs(val) >= 1e9) return `$${(val / 1e9).toFixed(2)} B`;
    if (Math.abs(val) >= 1e6) return `$${(val / 1e6).toFixed(2)} M`;
    return `$${val.toFixed(2)}`;
  };

  const formatPercent = (val?: number) => (val !== undefined && val !== null ? `${val.toFixed(2)}%` : '-');

  const bridge = metrics.roic_bridge || {};

  return (
    <div className="card">
      <div className="card-title">
        <span>Business Fundamentals & Operating ROIC Bridge</span>
        <span className={`badge ${qualityStatus === 'VERIFIED' ? 'badge-verified' : 'badge-reported'}`}>
          {qualityStatus === 'VERIFIED' ? 'VERIFIED (SEC EDGAR XBRL)' : 'PROVIDER REPORTED'}
        </span>
      </div>

      <table className="data-table">
        <thead>
          <tr>
            <th>Metric</th>
            <th>Reported / Derived Value</th>
            <th>Data Status</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Total Revenue</td>
            <td><strong>{formatCurrency(metrics.revenue)}</strong></td>
            <td><span className="badge badge-verified">Reported Fact</span></td>
          </tr>
          <tr>
            <td>Revenue CAGR (5-Year)</td>
            <td><strong>{formatPercent(metrics.revenue_cagr_5yr)}</strong></td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
          <tr>
            <td>Gross Margin</td>
            <td>{formatPercent(metrics.gross_margin)}</td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
          <tr>
            <td>Operating Margin</td>
            <td>{formatPercent(metrics.operating_margin)}</td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
          <tr>
            <td>Net Margin</td>
            <td>{formatPercent(metrics.net_margin)}</td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
          <tr>
            <td>Free Cash Flow (FCF)</td>
            <td>
              {metrics.fcf_status === 'MISSING' ? (
                <span style={{ color: '#ef4444', fontWeight: 600 }}>{metrics.fcf_message}</span>
              ) : (
                <strong>{formatCurrency(metrics.free_cash_flow)}</strong>
              )}
            </td>
            <td>
              <span className={`badge ${metrics.fcf_status === 'MISSING' ? 'badge-missing' : 'badge-verified'}`}>
                {metrics.fcf_status || 'VERIFIED'}
              </span>
            </td>
          </tr>
          <tr>
            <td><strong>Operating ROIC (McKinsey NOA Method)</strong></td>
            <td><strong style={{ color: '#10b981', fontSize: '1.05rem' }}>{formatPercent(metrics.operating_roic)}</strong></td>
            <td><span className="badge badge-verified">Derived Bridge</span></td>
          </tr>
          <tr>
            <td>Simple Total Capital ROIC (Benchmark)</td>
            <td>{formatPercent(metrics.simple_capital_roic)}</td>
            <td><span className="badge badge-reported">Derived Benchmark</span></td>
          </tr>
          <tr>
            <td>Return on Equity (ROE)</td>
            <td>{formatPercent(metrics.roe)}</td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
          <tr>
            <td>Net Debt</td>
            <td>{formatCurrency(metrics.net_debt)}</td>
            <td><span className="badge badge-verified">Derived</span></td>
          </tr>
        </tbody>
      </table>

      {/* ROIC Bridge Details */}
      {bridge.nopat && (
        <div style={{ marginTop: '16px', padding: '16px', backgroundColor: '#1f293d', borderRadius: '8px', border: '1px solid #2d3b55' }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#60a5fa', marginBottom: '8px' }}>
            Operating ROIC Bridge Breakdown
          </div>
          <div style={{ fontSize: '0.8rem', color: '#9ca3af', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
            <div>NOPAT: <strong>{formatCurrency(bridge.nopat)}</strong> (Tax Rate: {bridge.effective_tax_rate}%)</div>
            <div>Total Assets: <strong>{formatCurrency(bridge.total_assets)}</strong></div>
            <div>Operating Cash (2% Rev): <strong>{formatCurrency(bridge.operating_cash)}</strong></div>
            <div>Excess Cash: <strong>{formatCurrency(bridge.excess_cash)}</strong></div>
            <div>Accounts Payable: <strong>{formatCurrency(bridge.accounts_payable)}</strong></div>
            <div>Deferred Revenue: <strong>{formatCurrency(bridge.deferred_revenue)}</strong></div>
            <div>Explicit NIBCL Total: <strong>{formatCurrency(bridge.nibcl)}</strong></div>
            <div>Operating Invested Capital: <strong>{formatCurrency(bridge.operating_invested_capital)}</strong></div>
          </div>
        </div>
      )}
    </div>
  );
}
