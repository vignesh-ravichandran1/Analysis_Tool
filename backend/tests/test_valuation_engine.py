import pytest
from app.services.valuation_engine import ValuationEngine

def test_dcf_calculation():
    res = ValuationEngine.calculate_dcf(
        current_fcf=100.0,
        shares_outstanding=10.0,
        net_debt=50.0,
        growth_rate_5yr=0.08,
        discount_rate=0.10,
        exit_multiple=15.0
    )
    assert res["status"] == "CALCULATED"
    assert res["intrinsic_value"] is not None
    assert res["intrinsic_value"] > 0

def test_reverse_dcf_solver():
    res = ValuationEngine.calculate_reverse_dcf(
        current_price=150.0,
        current_fcf=10.0,
        shares_outstanding=1.0,
        net_debt=0.0,
        discount_rate=0.10,
        exit_multiple=20.0
    )
    assert res["status"] == "CALCULATED"
    assert "implied_growth_rate" in res
    assert isinstance(res["implied_growth_rate"], float)
