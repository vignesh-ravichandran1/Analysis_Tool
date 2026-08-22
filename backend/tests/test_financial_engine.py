import pytest
from app.services.financial_engine import FinancialEngine

def test_financial_metrics_calculation():
    sample_statements = [
        {
            "fiscal_year": 2021,
            "currency": "USD",
            "quality_status": "VERIFIED",
            "facts": {
                "Revenues": {"amount": 1000.0},
                "SharesOutstanding": {"amount": 100.0}
            }
        },
        {
            "fiscal_year": 2023,
            "currency": "USD",
            "quality_status": "VERIFIED",
            "facts": {
                "Revenues": {"amount": 1440.0},
                "GrossProfit": {"amount": 720.0},
                "OperatingIncomeLoss": {"amount": 360.0},
                "NetIncomeLoss": {"amount": 288.0},
                "EarningsPerShareDiluted": {"amount": 2.88},
                "OperatingCashFlow": {"amount": 400.0},
                "CapitalExpenditure": {"amount": 100.0},
                "StockholdersEquity": {"amount": 800.0},
                "TotalDebt": {"amount": 200.0},
                "CashAndEquivalents": {"amount": 50.0},
                "SharesOutstanding": {"amount": 95.0}
            }
        }
    ]

    metrics = FinancialEngine.compute_metrics(sample_statements)

    assert metrics["revenue"] == 1440.0
    assert metrics["gross_margin"] == 50.0 # 720/1440
    assert metrics["operating_margin"] == 25.0 # 360/1440
    assert metrics["net_margin"] == 20.0 # 288/1440
    assert metrics["free_cash_flow"] == 300.0 # 400 - 100
    assert metrics["fcf_margin"] == pytest.approx(20.833, 0.01)
    assert metrics["fcf_status"] == "VERIFIED"
    assert metrics["net_debt"] == 150.0 # 200 - 50

def test_missing_fcf_safeguard():
    sample_statements = [
        {
            "fiscal_year": 2023,
            "currency": "USD",
            "quality_status": "PROVIDER_REPORTED",
            "facts": {
                "Revenues": {"amount": 1000.0},
                "NetIncomeLoss": {"amount": 100.0}
                # Cash flows omitted
            }
        }
    ]

    metrics = FinancialEngine.compute_metrics(sample_statements)
    assert metrics["free_cash_flow"] is None
    assert metrics["fcf_status"] == "MISSING"
    assert metrics["fcf_message"] == "FCF unavailable — insufficient source data"
