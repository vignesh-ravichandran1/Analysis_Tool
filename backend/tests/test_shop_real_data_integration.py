"""
Real-Data Integration Test for SHOP:TSX and Bank of Canada Valet API.
Note: This test connects to external APIs (SEC EDGAR & Bank of Canada).
Run with: PYTHONPATH=backend pytest backend/tests/test_shop_real_data_integration.py
"""

import pytest
from app.providers.canadian_provider import CanadianProvider
from app.services.financial_engine import FinancialEngine
from app.services.valuation_engine import ValuationEngine
from app.services.expected_return_engine import ExpectedReturnEngine

@pytest.mark.asyncio
async def test_bank_of_canada_valet_api_live():
    provider = CanadianProvider()
    fx = await provider.get_fx_rate_usd_cad()

    assert fx["pair"] == "USD/CAD"
    assert fx["rate"] > 1.0 # USD/CAD is typically between 1.20 and 1.45
    assert fx["source"] == "Bank of Canada Valet API"
    assert fx["quality_status"] == "VERIFIED"

@pytest.mark.asyncio
async def test_shop_tsx_security_resolution():
    provider = CanadianProvider()
    identity = await provider.resolve_security("SHOP", "TSX")

    assert identity is not None
    assert identity["ticker"] == "SHOP"
    assert identity["exchange_id"] == "TSX"
    assert identity["name"] == "Shopify Inc."
    assert identity["reporting_currency"] == "USD"
    assert identity["market_currency"] == "CAD"
    assert "fx_conversion" in identity

@pytest.mark.asyncio
async def test_shop_tsx_end_to_end_analysis():
    provider = CanadianProvider()
    identity = await provider.resolve_security("SHOP", "TSX")
    statements = await provider.get_financial_statements("SHOP:TSX", identity.get("cik"))
    quote = await provider.get_latest_quote("SHOP:TSX", "SHOP")

    assert len(statements) > 0
    metrics = FinancialEngine.compute_metrics(statements, sector="OPERATING")

    assert metrics["revenue"] > 0
    assert metrics["free_cash_flow"] is not None
    assert metrics["operating_roic"] is not None

    # Test Valuation and Expected Return
    price_cad = quote["close_price"]
    fx_rate = identity["fx_conversion"]["rate"]
    price_usd = price_cad / fx_rate

    dcf = ValuationEngine.calculate_dcf(
        current_fcf=metrics["free_cash_flow"],
        shares_outstanding=metrics["shares_outstanding"],
        net_debt=metrics["net_debt"]
    )
    assert dcf["status"] == "CALCULATED"

    expected_ret = ExpectedReturnEngine.calculate_expected_return_matrix(
        current_price=price_usd,
        current_revenue=metrics["revenue"],
        shares_outstanding=metrics["shares_outstanding"]
    )

    assert expected_ret["expected_annualized_return"] is not None
