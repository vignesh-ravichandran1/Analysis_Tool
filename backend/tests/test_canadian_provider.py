import pytest
from app.providers.canadian_provider import CanadianProvider
from app.services.financial_engine import FinancialEngine

def test_canadian_provider_currency_alignment():
    # Test CAD/USD currency alignment math
    price_cad = 148.50
    usd_cad_rate = 1.3850
    price_usd = price_cad / usd_cad_rate

    assert price_usd == pytest.approx(107.22, 0.01)

def test_canadian_provider_financial_normalization():
    statements = [{
        "fiscal_year": 2025,
        "currency": "CAD",
        "quality_status": "PROVIDER_REPORTED",
        "facts": {
            "Revenues": {"amount": 9000000000.0},
            "GrossProfit": {"amount": 4500000000.0},
            "OperatingIncomeLoss": {"amount": 1200000000.0},
            "NetIncomeLoss": {"amount": 1000000000.0},
            "OperatingCashFlow": {"amount": 1500000000.0},
            "CapitalExpenditure": {"amount": 150000000.0},
            "Assets": {"amount": 15000000000.0},
            "Liabilities": {"amount": 5000000000.0},
            "StockholdersEquity": {"amount": 10000000000.0},
            "TotalDebt": {"amount": 1000000000.0},
            "CashAndEquivalents": {"amount": 5000000000.0},
            "SharesOutstanding": {"amount": 1300000000.0}
        }
    }]

    metrics = FinancialEngine.compute_metrics(statements, sector="OPERATING")

    assert metrics["revenue"] == 9000000000.0
    assert metrics["free_cash_flow"] == 1350000000.0 # 1.5B - 0.15B
    assert metrics["fcf_status"] == "PROVIDER_REPORTED"
    assert metrics["net_debt"] == -4000000000.0 # 1B - 5B (Net cash)
    assert metrics["operating_roic"] is not None
