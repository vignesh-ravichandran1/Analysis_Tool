import pytest
from app.services.expected_return_engine import ExpectedReturnEngine

def test_expected_return_matrix():
    res = ExpectedReturnEngine.calculate_expected_return_matrix(
        current_price=200.0,
        current_revenue=3000.0,
        shares_outstanding=10.0,
        base_fcf_margin=0.20
    )

    assert "expected_annualized_return" in res
    assert "scenarios" in res
    assert "bear" in res["scenarios"]
    assert "base" in res["scenarios"]
    assert "bull" in res["scenarios"]

    # Verify probability weights sum to 1.0 (25% + 50% + 25%)
    total_weight = sum(sc["weight"] for sc in res["scenarios"].values())
    assert total_weight == pytest.approx(1.0, 0.01)

    # Bull scenario CAGR should be higher than Bear scenario CAGR
    assert res["scenarios"]["bull"]["scenario_cagr"] > res["scenarios"]["bear"]["scenario_cagr"]
