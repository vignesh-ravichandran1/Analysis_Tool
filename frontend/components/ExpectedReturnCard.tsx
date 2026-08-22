import React from 'react';

interface Scenario {
  name: string;
  weight: number;
  cagr_5yr: number;
  exit_multiple: number;
  scenario_cagr: number;
  future_share_price?: number;
}

interface ExpectedReturnProps {
  expectedAnnualizedReturn?: number;
  marginOfSafety?: number;
  currentPrice?: number;
  expectedFuturePrice?: number;
  probabilityOfNegativeReturn?: number;
  scenarios?: {
    bear: Scenario;
    base: Scenario;
    bull: Scenario;
  };
  status?: string;
  message?: string;
}

export default function ExpectedReturnCard({
  expectedAnnualizedReturn,
  marginOfSafety,
  currentPrice,
  expectedFuturePrice,
  probabilityOfNegativeReturn,
  scenarios,
  status,
  message
}: ExpectedReturnProps) {
  if (status === 'NOT_APPLICABLE') {
    return (
      <div className="card">
        <div className="card-title">
          <span>Expected Annualized Return (10-Year Horizon)</span>
          <span className="badge badge-reported" style={{ backgroundColor: 'rgba(245, 158, 11, 0.15)', color: '#f59e0b' }}>NOT APPLICABLE</span>
        </div>
        <div style={{ padding: '24px', color: '#9ca3af', textAlign: 'center' }}>
          {message || 'Operating-company expected return model is not applicable for financial institutions/REITs. Evaluate Return on Equity (ROE) and Price/Book ratio.'}
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-title">
        <span>Expected Annualized Return (10-Year Horizon)</span>
        <span className="badge badge-verified">Central Analysis Output</span>
      </div>

      <div className="irr-hero">
        <div style={{ fontSize: '0.85rem', color: '#9ca3af', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
          Probability-Weighted Expected Annualized Return
        </div>
        <div className="irr-value">{expectedAnnualizedReturn !== undefined && expectedAnnualizedReturn !== null ? `${expectedAnnualizedReturn}%` : '-'}</div>
        <div style={{ fontSize: '0.9rem', color: '#cbd5e1' }}>
          Benchmark Entry Price: <strong>${currentPrice}</strong> | Expected 10-Yr Price: <strong>${expectedFuturePrice}</strong> | Margin of Safety: <strong style={{ color: (marginOfSafety || 0) >= 0 ? '#10b981' : '#f87171' }}>{marginOfSafety}%</strong>
        </div>
        <div style={{ fontSize: '0.8rem', color: (probabilityOfNegativeReturn || 0) > 0 ? '#f87171' : '#10b981', marginTop: '6px' }}>
          Scenario Weight With Negative Return (&lt; 0% CAGR): <strong>{probabilityOfNegativeReturn}%</strong>
          <span style={{ fontSize: '0.75rem', color: '#9ca3af', display: 'block', fontStyle: 'italic', marginTop: '2px' }}>
            Scenario-based weight, not a statistical probability estimate.
          </span>
        </div>
      </div>

      {scenarios && (
        <div className="scenarios-matrix">
          <div className="scenario-box bear">
            <div className="scenario-name">Bear Case ({scenarios.bear.weight * 100}%)</div>
            <div className="scenario-irr" style={{ color: '#ef4444' }}>{scenarios.bear.scenario_cagr}%</div>
            <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>
              Future Price: ${scenarios.bear.future_share_price || '-'} | Exit: {scenarios.bear.exit_multiple}x
            </div>
          </div>

          <div className="scenario-box base">
            <div className="scenario-name">Base Case ({scenarios.base.weight * 100}%)</div>
            <div className="scenario-irr" style={{ color: '#10b981' }}>{scenarios.base.scenario_cagr}%</div>
            <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>
              Future Price: ${scenarios.base.future_share_price || '-'} | Exit: {scenarios.base.exit_multiple}x
            </div>
          </div>

          <div className="scenario-box bull">
            <div className="scenario-name">Bull Case ({scenarios.bull.weight * 100}%)</div>
            <div className="scenario-irr" style={{ color: '#3b82f6' }}>{scenarios.bull.scenario_cagr}%</div>
            <div style={{ fontSize: '0.8rem', color: '#9ca3af' }}>
              Future Price: ${scenarios.bull.future_share_price || '-'} | Exit: {scenarios.bull.exit_multiple}x
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
