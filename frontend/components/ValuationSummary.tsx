import React from 'react';

interface ValuationProps {
  valuation: {
    dcf?: {
      intrinsic_value?: number;
      intrinsic_value_market_ccy?: number;
      status?: string;
      message?: string;
      assumptions?: any;
    };
    reverse_dcf?: {
      implied_growth_rate?: number;
      status?: string;
      message?: string;
    };
    pe_ratio?: number;
    fcf_yield?: number;
  };
  currentPrice: number;
}

export default function ValuationSummary({ valuation, currentPrice }: ValuationProps) {
  const dcf = valuation.dcf || {};
  const revDcf = valuation.reverse_dcf || {};

  return (
    <div className="card">
      <div className="card-title">
        <span>Intrinsic Valuation & Implied Growth</span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
        <div style={{ backgroundColor: '#1f293d', padding: '16px', borderRadius: '8px', border: '1px solid #2d3b55' }}>
          <div style={{ fontSize: '0.8rem', color: '#9ca3af', textTransform: 'uppercase' }}>10-Year DCF Intrinsic Value</div>
          {dcf.status === 'NOT_APPLICABLE' ? (
            <div style={{ fontSize: '0.9rem', color: '#f59e0b', marginTop: '8px', fontWeight: 600 }}>
              NOT APPLICABLE (Financial/REIT)
            </div>
          ) : (
            <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#3b82f6', marginTop: '4px' }}>
              ${dcf.intrinsic_value_market_ccy || dcf.intrinsic_value || '-'}
            </div>
          )}
          <div style={{ fontSize: '0.75rem', color: '#6b7280', marginTop: '4px' }}>
            {dcf.status === 'NOT_APPLICABLE' ? dcf.message : `Entry Price: $${currentPrice}`}
          </div>
        </div>

        <div style={{ backgroundColor: '#1f293d', padding: '16px', borderRadius: '8px', border: '1px solid #2d3b55' }}>
          <div style={{ fontSize: '0.8rem', color: '#9ca3af', textTransform: 'uppercase' }}>Reverse DCF Implied Growth</div>
          {revDcf.status === 'NOT_APPLICABLE' ? (
            <div style={{ fontSize: '0.9rem', color: '#f59e0b', marginTop: '8px', fontWeight: 600 }}>
              NOT APPLICABLE (Financial/REIT)
            </div>
          ) : (
            <div style={{ fontSize: '1.6rem', fontWeight: 700, color: '#10b981', marginTop: '4px' }}>
              {revDcf.implied_growth_rate !== undefined && revDcf.implied_growth_rate !== null ? `${revDcf.implied_growth_rate}%` : '-'}
            </div>
          )}
          <div style={{ fontSize: '0.75rem', color: '#6b7280', marginTop: '4px' }}>
            {revDcf.status === 'NOT_APPLICABLE' ? revDcf.message : 'Required annual FCF growth over 10 yrs'}
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', fontSize: '0.85rem', color: '#cbd5e1' }}>
        <div>P/E Ratio: <strong>{valuation.pe_ratio ? `${valuation.pe_ratio}x` : '-'}</strong></div>
        <div>FCF Yield: <strong>{valuation.fcf_yield ? `${valuation.fcf_yield}%` : '-'}</strong></div>
      </div>
    </div>
  );
}
