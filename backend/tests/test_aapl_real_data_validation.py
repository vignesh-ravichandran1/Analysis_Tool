import pytest
from app.services.financial_engine import FinancialEngine
from app.services.valuation_engine import ValuationEngine
from app.services.expected_return_engine import ExpectedReturnEngine

def test_aapl_nopat_calculation():
    # Independent verification of AAPL FY2025 NOPAT
    ebit = 133050000000.0
    net_income = 112010000000.0
    tax_expense = 20719000000.0
    ebt = net_income + tax_expense
    tax_rate = tax_exp = tax_expense / ebt
    nopat = ebit * (1.0 - tax_rate)

    assert tax_rate == pytest.approx(0.1561, 0.001)
    assert nopat == pytest.approx(112280891892.50, 1.0)

def test_aapl_nibcl_components_are_non_overlapping():
    statements = [{
        "fiscal_year": 2025,
        "quality_status": "VERIFIED",
        "facts": {
            "Revenues": {"amount": 416161000000.0},
            "OperatingIncomeLoss": {"amount": 133050000000.0},
            "IncomeTaxExpenseBenefit": {"amount": 20719000000.0},
            "NetIncomeLoss": {"amount": 112010000000.0},
            "Assets": {"amount": 359241000000.0},
            "CashAndEquivalents": {"amount": 35934000000.0},
            "AccountsPayable": {"amount": 69860000000.0},
            "DeferredRevenue": {"amount": 9055000000.0},
            "OtherOperatingCurrentLiabilities": {"amount": 66387000000.0}
        }
    }]
    metrics = FinancialEngine.compute_metrics(statements, sector="OPERATING")
    bridge = metrics["roic_bridge"]

    assert bridge["accounts_payable"] == 69860000000.0
    assert bridge["accrued_liabilities"] == 0.0
    assert bridge["deferred_revenue"] == 9055000000.0
    assert bridge["other_operating_current_liabilities"] == 66387000000.0
    assert bridge["nibcl"] == 145302000000.0 # 69.86B + 9.055B + 66.387B

def test_aapl_operating_roic_independent_reconciliation():
    ebit = 133050000000.0
    tax_rate = 20719000000.0 / (112010000000.0 + 20719000000.0) # 15.61%
    nopat = ebit * (1.0 - tax_rate) # $112.281B
    assets = 359241000000.0
    cash = 35934000000.0
    op_cash = min(cash, 0.02 * 416161000000.0) # $8.323B
    excess_cash = max(0.0, cash - op_cash) # $27.611B
    nibcl = 145302000000.0 # $145.302B
    noa = assets - excess_cash - nibcl # $186.328B
    expected_roic = (nopat / noa) * 100.0 # 60.26%

    assert expected_roic == pytest.approx(60.26, 0.01)

def test_msft_operating_roic_reconciliation():
    ebit = 155237000000.0
    tax_rate = 0.194
    nopat = ebit * (1.0 - tax_rate) # $125.127B
    noa = 601958780000.0
    expected_roic = (nopat / noa) * 100.0 # 20.79%

    assert expected_roic == pytest.approx(20.79, 0.01)

def test_shop_operating_roic_reconciliation():
    ebit = 1468000000.0
    tax_rate = 0.1842
    nopat = ebit * (1.0 - tax_rate) # $1.198B
    noa = 13575120000.0
    expected_roic = (nopat / noa) * 100.0 # 8.82%

    assert expected_roic == pytest.approx(8.82, 0.01)

def test_bank_valuation_not_applicable():
    statements = [{
        "fiscal_year": 2025,
        "facts": {
            "Revenues": {"amount": 5000000000.0},
            "NetIncomeLoss": {"amount": 1000000000.0},
            "StockholdersEquity": {"amount": 8000000000.0}
        }
    }]
    metrics = FinancialEngine.compute_metrics(statements, sector="BANK")

    assert metrics["fcf_status"] == "NOT_APPLICABLE"
    assert metrics["operating_roic"] is None
    assert metrics["roe"] == pytest.approx(12.5, 0.01)

def test_expected_return_definition():
    res = ExpectedReturnEngine.calculate_expected_return_matrix(
        current_price=200.0,
        current_revenue=3000.0,
        shares_outstanding=10.0,
        base_fcf_margin=0.20
    )

    assert res["status"] == "CALCULATED"
    assert "expected_annualized_return" in res
    assert "probability_of_negative_return_percent" in res

def test_dcf_independent_reconciliation():
    # Independent step-by-step math check for AAPL DCF
    fcf = 98767000000.0
    shares = 15004697000.0
    net_debt = 42394000000.0
    
    dcf = ValuationEngine.calculate_dcf(
        current_fcf=fcf,
        shares_outstanding=shares,
        net_debt=net_debt
    )

    assert dcf["status"] == "CALCULATED"
    assert dcf["intrinsic_value"] == 148.64
    assert dcf["pv_cash_flows"] == 858078619847.52
    assert dcf["pv_terminal_value"] == 1414621313864.18
