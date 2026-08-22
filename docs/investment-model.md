# Comprehensive Investment Analysis Model & Valuation Architecture

This document specifies the deterministic financial metrics normalization, Operating ROIC bridge methodology, sector applicability rules, DCF intrinsic value engine, and Expected Annualized Return framework.

---

## 1. Operating ROIC Methodology (Accounting-Based NOA Method)

Operating ROIC measures the post-tax operating profitability generated per dollar of net operating capital tied up in the business.

### NOPAT Calculation
$$\text{Pretax Income (EBT)} = \text{GAAP Net Income} + \text{Income Tax Expense}$$
$$\text{Effective Tax Rate } (t) = \frac{\text{Income Tax Expense}}{\text{Pretax Income}}$$
$$\text{NOPAT} = \text{EBIT} \times (1 - t)$$

### Net Operating Assets (NOA) & NIBCL Bridge
$$\text{Operating Cash} = \min(\text{Total Cash}, 0.02 \times \text{Revenue})$$
$$\text{Excess Cash} = \max(0, \text{Total Cash} - \text{Operating Cash})$$
$$\text{Explicit Current NIBCL} = \text{Accounts Payable} + \text{Accrued Liabilities} + \text{Deferred Revenue} + \text{Other Current Operating Liabilities}$$
$$\text{Operating Invested Capital} = \text{Total Assets} - \text{Excess Cash} - \text{Explicit Current NIBCL}$$
$$\text{Operating ROIC} = \frac{\text{NOPAT}}{\text{Operating Invested Capital}}$$

#### Mutually Exclusive Balance Sheet Component Safeguard
* SEC XBRL balance sheet categories (`AccountsPayableCurrent`, `ContractWithCustomerLiabilityCurrent`, `OtherLiabilitiesCurrent`) are checked for mutual exclusivity.
* Non-current liabilities (long-term leases, deferred tax liabilities) are excluded from working-capital NIBCL.

---

## 2. Sector Applicability Matrix

To prevent misleading calculations on specialized business models, the following rules are strictly enforced:

| Business Sector | Operating ROIC | Free Cash Flow (FCF) | Net Debt | Primary Profitability Metric | Valuation Engine |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Technology / Hardware** | `APPLICABLE` (60.26% AAPL) | `APPLICABLE` ($98.77B AAPL) | `APPLICABLE` ($42.39B AAPL) | Operating ROIC / FCF Margin | DCF & Reverse DCF |
| **Software / SaaS** | `APPLICABLE` (20.79% MSFT) | `APPLICABLE` ($66.99B MSFT) | `APPLICABLE` (-$14.30B MSFT) | Operating ROIC / Rule of 40 | DCF & Reverse DCF |
| **E-Commerce / Platforms** | `APPLICABLE` (8.82% SHOP) | `APPLICABLE` ($2.01B SHOP) | `APPLICABLE` (-$1.55B SHOP) | FCF Margin / Operating ROIC | DCF & Reverse DCF |
| **Banks & Financial Institutions** | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | **Return on Equity (ROE)** | P/B & P/E Multiples |
| **REITs & Real Estate** | `NOT_APPLICABLE` | `NOT_APPLICABLE` | `NOT_APPLICABLE` | **FFO / AFFO Yield** | Price / FFO |
| **Energy & Infrastructure** | `APPLICABLE` (4.07% ENB) | `APPLICABLE` ($3.30B ENB) | `APPLICABLE` ($78.30B ENB) | FCF Yield / Asset ROIC | DCF (Debt Note) |

---

## 3. DCF Intrinsic Valuation Model

$$\text{PV}(\text{FCF}_t) = \frac{\text{FCF}_t}{(1 + r)^t} \quad \text{for } t = 1 \dots 10$$
$$\text{Terminal Value} = \text{FCF}_{10} \times \text{Exit Multiple}$$
$$\text{PV}(\text{Terminal Value}) = \frac{\text{Terminal Value}}{(1 + r)^{10}}$$
$$\text{Enterprise Value} = \sum_{t=1}^{10} \text{PV}(\text{FCF}_t) + \text{PV}(\text{Terminal Value})$$
$$\text{Equity Value} = \text{Enterprise Value} - \text{Net Debt}$$
$$\text{Intrinsic Value per Share} = \frac{\text{Equity Value}}{\text{Diluted Shares Outstanding}}$$

---

## 4. Expected Annualized Return Framework

1. **Scenario Payoffs**: Bear (25% Weight), Base (50% Weight), Bull (25% Weight).
2. **Expected Terminal Share Price**: $E[P_{10}] = \sum w_i P_{10,i}$.
3. **Expected Annualized Return**:
   $$\text{Expected Annualized Return} = \left( \frac{E[P_{10}] + E[\text{Dividends}]}{P_0} \right)^{\frac{1}{10}} - 1$$
4. **Scenario Weight With Negative Return**: Exposes probability weight of scenarios producing < 0% CAGR. Explicitly labeled as scenario-based, not statistical.
