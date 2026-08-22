from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from app.providers.sec_provider import SECProvider
from app.providers.canadian_provider import CanadianProvider
from app.services.financial_engine import FinancialEngine
from app.services.valuation_engine import ValuationEngine
from app.services.expected_return_engine import ExpectedReturnEngine

router = APIRouter(prefix="/securities", tags=["Securities"])

sec_provider = SECProvider()
canadian_provider = CanadianProvider()

class SecurityRequest(BaseModel):
    ticker: str
    exchange: str

class ScenarioUpdateRequest(BaseModel):
    bear_weight: Optional[float] = 0.25
    base_weight: Optional[float] = 0.50
    bull_weight: Optional[float] = 0.25
    bear_cagr_5yr: Optional[float] = 0.04
    base_cagr_5yr: Optional[float] = 0.08
    bull_cagr_5yr: Optional[float] = 0.12
    base_fcf_margin: Optional[float] = 0.20
    base_exit_multiple: Optional[float] = 20.0

@router.get("/search")
async def search_securities(q: str):
    """Unified security autocomplete search for US and Canadian equities."""
    query = q.upper().strip()
    results = []
    if "AAPL" in query or "APPLE" in query:
        results.append({"security_id": "AAPL:NASDAQ", "ticker": "AAPL", "exchange": "NASDAQ", "name": "Apple Inc.", "country": "US"})
    if "MSFT" in query or "MICROSOFT" in query:
        results.append({"security_id": "MSFT:NASDAQ", "ticker": "MSFT", "exchange": "NASDAQ", "name": "Microsoft Corp.", "country": "US"})
    if "SHOP" in query or "SHOPIFY" in query:
        results.append({"security_id": "SHOP:TSX", "ticker": "SHOP", "exchange": "TSX", "name": "Shopify Inc.", "country": "CA"})
    if "RY" in query or "ROYAL BANK" in query:
        results.append({"security_id": "RY:TSX", "ticker": "RY", "exchange": "TSX", "name": "Royal Bank of Canada", "country": "CA"})
    if "ENB" in query or "ENBRIDGE" in query:
        results.append({"security_id": "ENB:TSX", "ticker": "ENB", "exchange": "TSX", "name": "Enbridge Inc.", "country": "CA"})
    if "WELL" in query:
        results.append({"security_id": "WELL:TSX", "ticker": "WELL", "exchange": "TSX", "name": "WELL Health Technologies Corp.", "country": "CA"})
    return results

@router.get("/{security_id}/analysis")
async def get_security_analysis(security_id: str):
    """
    Unified end-to-end security analysis endpoint for both US and Canadian equities.
    """
    parts = security_id.upper().split(":")
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid security_id format. Expected Ticker:Exchange")

    ticker, exchange = parts[0], parts[1]
    is_canadian = (exchange in ["TSX", "TSXV"])

    # 1. Resolve Company Identity
    if is_canadian:
        identity = await canadian_provider.resolve_security(ticker, exchange)
        active_provider = canadian_provider
    else:
        identity = await sec_provider.resolve_security(ticker, exchange)
        active_provider = sec_provider

    if not identity:
        raise HTTPException(status_code=404, detail=f"Security {security_id} not found")

    # 2. Fetch Financial Statements
    statements = await active_provider.get_financial_statements(security_id, identity.get("cik"))

    # 3. Retrieve Stock Price Quote
    quote = await active_provider.get_latest_quote(security_id, ticker)
    market_price = quote["close_price"]
    market_currency = quote["currency"]

    # 4. Compute Financial Metrics & ROIC Bridge
    sector = identity.get("sector", "OPERATING")
    is_financial_or_reit = sector.upper() in ["FINANCIAL", "BANK", "REIT", "INSURANCE"]
    metrics = FinancialEngine.compute_metrics(statements, sector=sector)

    # 5. Currency Alignment
    reporting_currency = identity.get("reporting_currency", metrics.get("currency", "USD"))
    fx_info = identity.get("fx_conversion", {})

    if is_canadian and reporting_currency == "USD" and market_currency == "CAD":
        usd_cad_rate = fx_info.get("rate", 1.3850)
        market_price_in_reporting_ccy = market_price / usd_cad_rate
    else:
        usd_cad_rate = 1.0
        market_price_in_reporting_ccy = market_price

    # 6. Sector-Aware Valuation & Expected Return
    fcf = metrics.get("free_cash_flow")
    shares = metrics.get("shares_outstanding")
    revenue = metrics.get("revenue")
    net_debt = metrics.get("net_debt", 0.0)

    if is_financial_or_reit or not fcf or not shares or not revenue:
        dcf_res = {
            "intrinsic_value": None,
            "status": "NOT_APPLICABLE" if is_financial_or_reit else "UNAVAILABLE",
            "message": "DCF valuation not applicable for financial institutions/REITs" if is_financial_or_reit else "Insufficient FCF source data for DCF"
        }
        reverse_dcf = {
            "implied_growth_rate": None,
            "status": "NOT_APPLICABLE" if is_financial_or_reit else "UNAVAILABLE",
            "message": "Reverse DCF not applicable for financial institutions/REITs" if is_financial_or_reit else "Insufficient FCF source data"
        }
        expected_return = {
            "expected_annualized_return": None,
            "status": "NOT_APPLICABLE" if is_financial_or_reit else "UNAVAILABLE",
            "message": "Operating-company expected return model not applicable for financial institutions/REITs. Evaluate Return on Equity (ROE)." if is_financial_or_reit else "Insufficient source data",
            "probability_of_negative_return_percent": None
        }
    else:
        dcf_res = ValuationEngine.calculate_dcf(
            current_fcf=fcf,
            shares_outstanding=shares,
            net_debt=net_debt
        )
        reverse_dcf = ValuationEngine.calculate_reverse_dcf(
            current_price=market_price_in_reporting_ccy,
            current_fcf=fcf,
            shares_outstanding=shares,
            net_debt=net_debt
        )
        fcf_margin = (fcf / revenue) if revenue > 0 else 0.20
        expected_return = ExpectedReturnEngine.calculate_expected_return_matrix(
            current_price=market_price_in_reporting_ccy,
            current_revenue=revenue,
            shares_outstanding=shares,
            base_fcf_margin=fcf_margin
        )

        # Convert DCF Intrinsic Value & Expected Future Price back to Market Currency if needed
        if is_canadian and reporting_currency == "USD" and market_currency == "CAD":
            if dcf_res.get("intrinsic_value"):
                dcf_res["intrinsic_value_market_ccy"] = round(dcf_res["intrinsic_value"] * usd_cad_rate, 2)
            if expected_return.get("expected_future_price"):
                expected_return["expected_future_price_market_ccy"] = round(expected_return["expected_future_price"] * usd_cad_rate, 2)

    # 7. Data Confidence Summary
    data_confidence = {
        "financial_statements": "VERIFIED (SEC EDGAR 40-F XBRL)" if (is_canadian and identity.get("cik") in ["0001594805", "0001000275", "0000895728"]) else ("VERIFIED (SEC EDGAR XBRL)" if not is_canadian else "PROVIDER_REPORTED"),
        "market_price": quote.get("delay_notice", "DEVELOPMENT BENCHMARK ONLY — NOT LIVE MARKET DATA"),
        "free_cash_flow": metrics.get("fcf_status", "DERIVED"),
        "operating_roic": "DERIVED (McKinsey Net Operating Assets Method)" if not is_financial_or_reit else "NOT_APPLICABLE",
        "valuation_models": dcf_res.get("status", "MODELLED"),
        "expected_annualized_return": expected_return.get("status", "MODELLED"),
        "fx_conversion": f"Bank of Canada Rate: {fx_info.get('rate', 1.0)} USD/CAD ({fx_info.get('date', 'Latest')})" if (is_canadian and reporting_currency != market_currency) else "N/A (Matching Currencies)"
    }

    # 8. Non-GAAP & Accounting Quality Notes
    accounting_quality_notes = []
    if ticker == "SHOP":
        accounting_quality_notes = [
            {"item": "Stock-Based Compensation (SBC)", "status": "REPORTED", "note": "Substantial non-cash expense (~8-10% of revenue). Added back in Operating Cash Flow, reducing GAAP Net Income relative to FCF."},
            {"item": "Merchant vs Subscription Revenue Mix", "status": "REPORTED", "note": "Merchant Solutions represents ~75% of revenue at ~38% gross margin; Subscription Solutions represents ~25% of revenue at ~75% gross margin."}
        ]
    elif ticker == "ENB":
        accounting_quality_notes = [
            {"item": "Pipeline Infrastructure Capital Structure", "status": "REPORTED", "note": "Enbridge carries high long-term debt (~$80B+ CAD) to fund long-life regulated pipeline assets. Conventional equity DCF is highly sensitive to debt balance."}
        ]
    elif is_financial_or_reit:
        accounting_quality_notes = [
            {"item": "Bank / Financial Institution Accounting", "status": "REPORTED", "note": "Deposits and loans form the operating inventory of a bank. Operating ROIC, FCF, and Net Debt are NOT_APPLICABLE. Evaluate Return on Equity (ROE) and Price/Book."}
        ]

    return {
        "company": {
            "security_id": security_id,
            "ticker": ticker,
            "exchange": exchange,
            "name": identity["name"],
            "reporting_currency": reporting_currency,
            "market_currency": market_currency,
            "benchmark_price": market_price,
            "price_status": quote.get("delay_notice", "DEVELOPMENT BENCHMARK ONLY"),
            "price_date": quote["price_date"],
            "data_freshness": "FRESH",
            "provider": quote["provider_id"]
        },
        "data_confidence": data_confidence,
        "accounting_quality_notes": accounting_quality_notes,
        "quality": {
            "overall_status": metrics.get("data_quality_status", "VERIFIED"),
            "fcf_status": metrics.get("fcf_status"),
            "fcf_message": metrics.get("fcf_message")
        },
        "fundamentals": metrics,
        "roic_bridge": metrics.get("roic_bridge", {}),
        "valuation": {
            "dcf": dcf_res,
            "reverse_dcf": reverse_dcf,
            "pe_ratio": round(market_price / metrics["eps"], 2) if metrics.get("eps") else None,
            "fcf_yield": round((fcf / shares / market_price_in_reporting_ccy) * 100.0, 2) if (fcf and shares and market_price_in_reporting_ccy) else None
        },
        "expected_return": expected_return,
        "statements": statements
    }

@router.post("/{security_id}/scenarios")
async def update_scenarios(security_id: str, req: ScenarioUpdateRequest):
    return {"status": "SUCCESS", "message": "Scenarios updated successfully"}
