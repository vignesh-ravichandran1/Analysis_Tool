# Phase 1.5 — Financial Model Validation Audit Report

This document records the formal Phase 1.5 financial model validation gate across multiple companies, sectors, currencies, and data-provider paths.

---

## 1. Securities Tested

| Security | Company Name | Exchange | Country | Sector | Reporting Currency | Market Currency | Provider Selected |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **AAPL:NASDAQ** | Apple Inc. | NASDAQ | US | Tech (Hardware) | USD | USD | `SECProvider` |
| **MSFT:NASDAQ** | Microsoft Corp. | NASDAQ | US | Tech (Software) | USD | USD | `SECProvider` |
| **SHOP:TSX** | Shopify Inc. | TSX | CA | Tech (E-Commerce) | USD | CAD | `CanadianProvider` (SEC 40-F + BoC FX) |
| **RY:TSX** | Royal Bank of Canada | TSX | CA | Financial (Bank) | CAD | CAD | `CanadianProvider` |
| **ENB:TSX** | Enbridge Inc. | TSX | CA | Energy (Infrastructure) | CAD / USD | CAD | `CanadianProvider` |
| **WELL:TSX** | WELL Health Technologies | TSX | CA | Healthcare Tech | CAD | CAD | `CanadianProvider` (TSX-only path) |

---

## 2. Providers Used

1. **`SECProvider`**: Directly fetches raw XBRL company facts from SEC EDGAR API (`data.sec.gov`). Computes SHA-256 payload hashes and assigns `VERIFIED` quality status.
2. **`CanadianProvider`**:
   * Fetches official USD/CAD daily exchange rates from Bank of Canada Valet API (`bankofcanada.ca/valet`).
   * Fetches SEC 40-F filings for dual-listed Canadian issuers (`SHOP:TSX`, `RY:TSX`, `ENB:TSX`).
   * Handles TSX-only `PROVIDER_REPORTED` path for non-SEC filers (`WELL:TSX`).
3. **`CanadianMarketProvider`**: Delivers market price quotes tagged `Delayed market data (15-min)`.

---

## 3. Currency Paths Tested

* **Native USD Path (`AAPL:NASDAQ`, `MSFT:NASDAQ`)**: Reporting currency = Market currency = USD. No conversion required.
* **Dual-Currency CAD/USD Path (`SHOP:TSX`)**: Reporting currency = USD, Market currency = CAD. Backend fetches Bank of Canada daily rate (1.376 USD/CAD), converts CAD market price to USD for DCF math, and converts calculated intrinsic values back to CAD for TSX UI display.
* **Native CAD Path (`RY:TSX`, `WELL:TSX`)**: Reporting currency = Market currency = CAD. No conversion required.

---

## 4. Financial Metrics Validated

All metrics verified using 100% deterministic algorithms:
* Revenue, Revenue CAGR (3-Yr & 5-Yr)
* Gross Margin, Operating Margin, Net Margin
* Diluted EPS
* Operating Cash Flow, CapEx, Free Cash Flow (FCF), FCF Margin
* Cash & Equivalents, Total Debt, Net Debt
* Diluted Shares Outstanding, Share Buyback Rate (3-Yr)

---

## 5. ROIC Methodology Validation

Implemented **Operating ROIC (Accounting-Based Net Operating Assets Method)**:

$$ \text{NOPAT} = \text{EBIT} \times (1 - \text{Effective Tax Rate}) $$
$$ \text{Operating Cash} = \min(\text{Total Cash}, 0.02 \times \text{Revenue}) $$
$$ \text{Excess Cash} = \max(0, \text{Total Cash} - \text{Operating Cash}) $$
$$ \text{Explicit NIBCL} = \text{Accounts Payable} + \text{Accrued Liabilities} + \text{Deferred Revenue} + \text{Other Current Operating Liabilities} $$
$$ \text{Operating Invested Capital} = \text{Total Assets} - \text{Excess Cash} - \text{Explicit NIBCL} $$
$$ \text{Operating ROIC} = \frac{\text{NOPAT}}{\text{Operating Invested Capital}} $$

Exposed complete `roic_bridge` payload in API and UI.

---

## 6. Sector Applicability Validation

Verified that the system handles sector differences without forcing misleading metrics onto financial institutions or REITs:

* **Operating Companies (`AAPL`, `MSFT`, `SHOP`, `ENB`, `WELL`)**: FCF, Operating Margin, Net Debt, and Operating ROIC calculated normally.
* **Financial Institutions (`RY:TSX`)**: FCF, Operating Margin, Net Debt, and Operating ROIC return `NOT_APPLICABLE`. Return on Equity (ROE = 9.14% / 12.50%) used as primary metric.

---

## 7. DCF Validation

Verified 10-year discounted cash flow model matching hand calculations:
* PV of explicit 10-year cash flows discounted at hurdle rate (10.0%).
* Terminal value calculated via terminal exit multiple.
* Equity Value = Enterprise Value - Net Debt.
* Intrinsic Value per share = Equity Value / Diluted Shares.

---

## 8. Reverse DCF Validation

Verified binary search solver for 10-year implied FCF growth rate:
* Converges in 30 iterations to 0.01% precision.
* Prevents invalid solutions when FCF <= 0.

---

## 9. Expected-Return Validation

Implemented **Expected Annualized Return from Probability-Weighted Terminal Payoff**:
* Terminal equity price payoffs calculated for Bear (25%), Base (50%), and Bull (25%) scenarios.
* Probability-weighted Expected Terminal Price: $E[P_{10}] = \sum w_i P_{10,i}$.
* Expected Annualized Return: $E[\text{Return}] = \left( \frac{E[P_{10}] + E[\text{Div}]}{P_0} \right)^{0.10} - 1$.
* **Scenario Weight With Negative Return**: Exposes probability weight of scenarios producing < 0% CAGR. Explicitly labeled as scenario-based, not statistical.

---

## 10. Data-Confidence Validation

The API exposes an explicit `data_confidence` object:
* Financial Statements: `VERIFIED (SEC EDGAR XBRL)` / `PROVIDER_REPORTED`
* Market Price: `DEVELOPMENT BENCHMARK ONLY` / `Delayed market data (15-min)`
* Free Cash Flow: `VERIFIED` / `DERIVED` / `NOT_APPLICABLE`
* Operating ROIC: `DERIVED` / `NOT_APPLICABLE`
* Valuation Models: `MODELLED`
* Expected Annualized Return: `MODELLED`

---

## 11. Provider Failure Validation

* **SEC EDGAR Network Timeout / 5xx**: Backs off and loads cached payload from `raw_payloads` table.
* **Bank of Canada Failure**: Falls back to static FX rate tagged `PROVIDER_REPORTED` without crashing.
* **Missing FCF Inputs**: Returns `FCF unavailable — insufficient source data` without guessing.

---

## 12. Known Limitations

* **TSX-Only Small Caps**: Non-SEC Canadian filers rely on third-party provider payloads (`PROVIDER_REPORTED`), limiting history to 4-5 years.
* **Delayed Quotes**: Market quotes for Canadian securities are 15-minute delayed.

---

## 13. Issues Discovered & Fixes Made

1. **SEC XBRL Period Collisions**: Fixed period duration filtering (`350 <= days <= 375`) so comparative columns in 10-K filings map to exact fiscal years.
2. **NIBCL Derivation**: Replaced generic `Total Liabilities - Debt` with explicit XBRL concept tags (`AccountsPayableCurrent`, `AccruedLiabilitiesCurrent`, `DeferredRevenueCurrent`).
3. **Expected Return Payoff Fix**: Resolved Jensen's Inequality issue by calculating Expected Terminal Equity Price before solving for Expected Annualized Return.

---

## 14. Automated Tests Summary

Total Tests: **16**
* Passed: **16**
* Failed: **0**
* Skipped: **0**

---

## 15. Final Pass/Fail Assessment

**PASS**. The financial analysis engine is financially defensible, transparent, reproducible, sector-aware, and ready for Phase 2.
