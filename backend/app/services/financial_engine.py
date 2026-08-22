from typing import Dict, Any, List, Optional
import math

class FinancialEngine:
    """Deterministic financial metrics calculation engine."""

    @staticmethod
    def compute_metrics(statements: List[Dict[str, Any]], sector: str = "OPERATING") -> Dict[str, Any]:
        if not statements:
            return {
                "error": "No financial statements available",
                "data_quality": "MISSING"
            }

        sorted_stmts = sorted(statements, key=lambda x: x["fiscal_year"])
        latest = sorted_stmts[-1]
        latest_facts = latest.get("facts", {})

        revenue = latest_facts.get("Revenues", {}).get("amount")
        gross_profit = latest_facts.get("GrossProfit", {}).get("amount")
        operating_income = latest_facts.get("OperatingIncomeLoss", {}).get("amount")
        net_income = latest_facts.get("NetIncomeLoss", {}).get("amount")
        tax_expense = latest_facts.get("IncomeTaxExpenseBenefit", {}).get("amount")
        eps = latest_facts.get("EarningsPerShareDiluted", {}).get("amount")
        op_cash_flow = latest_facts.get("OperatingCashFlow", {}).get("amount")
        capex = latest_facts.get("CapitalExpenditure", {}).get("amount")
        total_assets = latest_facts.get("Assets", {}).get("amount")
        total_liab = latest_facts.get("Liabilities", {}).get("amount")
        equity = latest_facts.get("StockholdersEquity", {}).get("amount")
        cash = latest_facts.get("CashAndEquivalents", {}).get("amount", 0.0)
        debt = latest_facts.get("TotalDebt", {}).get("amount", 0.0)
        shares = latest_facts.get("SharesOutstanding", {}).get("amount")

        # Explicit NIBCL Components
        ap = latest_facts.get("AccountsPayable", {}).get("amount", 0.0)
        accrued = latest_facts.get("AccruedLiabilities", {}).get("amount", 0.0)
        def_rev = latest_facts.get("DeferredRevenue", {}).get("amount", 0.0)
        other_current_liab = latest_facts.get("OtherOperatingCurrentLiabilities", {}).get("amount", 0.0)

        # Calculate NIBCL explicitly if components present, fallback to Total Liabilities - Debt
        explicit_nibcl_sum = ap + accrued + def_rev + other_current_liab
        if explicit_nibcl_sum > 0:
            nibcl = explicit_nibcl_sum
            nibcl_method = "EXPLICIT_XBRL_COMPONENTS"
        elif total_liab and debt:
            nibcl = max(0.0, total_liab - debt)
            nibcl_method = "TOTAL_LIABILITIES_MINUS_DEBT_FALLBACK"
        else:
            nibcl = 0.0
            nibcl_method = "UNAVAILABLE"

        is_financial_or_reit = sector.upper() in ["FINANCIAL", "BANK", "REIT", "INSURANCE"]

        # FCF Calculation & Safeguard
        fcf = None
        fcf_margin = None
        fcf_status = "VERIFIED" if latest.get("quality_status") == "VERIFIED" else "PROVIDER_REPORTED"

        if is_financial_or_reit:
            fcf_status = "NOT_APPLICABLE"
            fcf_message = "FCF not applicable for financial institutions/REITs"
        elif op_cash_flow is not None and capex is not None:
            fcf = op_cash_flow - abs(capex)
            if revenue and revenue > 0:
                fcf_margin = (fcf / revenue) * 100.0
            fcf_message = "OK"
        else:
            fcf_status = "MISSING"
            fcf_message = "FCF unavailable — insufficient source data"

        # Margins
        gross_margin = (gross_profit / revenue * 100.0) if (gross_profit and revenue and not is_financial_or_reit) else None
        operating_margin = (operating_income / revenue * 100.0) if (operating_income and revenue and not is_financial_or_reit) else None
        net_margin = (net_income / revenue * 100.0) if (net_income and revenue) else None

        # Net Debt
        net_debt = (debt - cash) if (debt is not None and cash is not None and not is_financial_or_reit) else None

        # ROIC Bridge & Calculation
        roic_bridge = {}
        operating_roic = None
        simple_capital_roic = None

        if not is_financial_or_reit and operating_income:
            # Calculate Effective Tax Rate
            ebt = net_income + tax_expense if (net_income and tax_expense) else None
            effective_tax_rate = (tax_expense / ebt) if (tax_expense and ebt and ebt > 0) else 0.21
            nopat = operating_income * (1.0 - effective_tax_rate)

            # Operating Cash (2% of Revenue) & Excess Cash
            operating_cash = min(cash, 0.02 * (revenue or 0.0))
            excess_cash = max(0.0, cash - operating_cash)

            # Operating Invested Capital
            if total_assets:
                operating_invested_capital = total_assets - excess_cash - nibcl
                if operating_invested_capital > 0:
                    operating_roic = (nopat / operating_invested_capital) * 100.0

            # Simple Capital ROIC
            if equity is not None and debt is not None:
                invested_capital_simple = debt + equity - cash
                if invested_capital_simple > 0:
                    simple_capital_roic = (nopat / invested_capital_simple) * 100.0

            roic_bridge = {
                "ebit": operating_income,
                "effective_tax_rate": round(effective_tax_rate * 100.0, 2),
                "nopat": nopat,
                "total_assets": total_assets,
                "operating_cash": operating_cash,
                "excess_cash": excess_cash,
                "accounts_payable": ap,
                "accrued_liabilities": accrued,
                "deferred_revenue": def_rev,
                "other_operating_current_liabilities": other_current_liab,
                "nibcl": nibcl,
                "nibcl_method": nibcl_method,
                "operating_invested_capital": total_assets - excess_cash - nibcl if total_assets else None,
                "operating_roic": round(operating_roic, 2) if operating_roic else None,
                "simple_capital_roic": round(simple_capital_roic, 2) if simple_capital_roic else None
            }

        # ROE
        roe = (net_income / equity * 100.0) if (net_income and equity and equity > 0) else None

        # Revenue CAGRs
        rev_cagr_3yr = None
        rev_cagr_5yr = None
        if len(sorted_stmts) >= 3:
            rev_past = sorted_stmts[-3].get("facts", {}).get("Revenues", {}).get("amount")
            if revenue and rev_past and rev_past > 0:
                rev_cagr_3yr = (math.pow(revenue / rev_past, 1.0 / 2.0) - 1.0) * 100.0

        if len(sorted_stmts) >= 5:
            rev_past5 = sorted_stmts[0].get("facts", {}).get("Revenues", {}).get("amount")
            if revenue and rev_past5 and rev_past5 > 0:
                rev_cagr_5yr = (math.pow(revenue / rev_past5, 1.0 / 4.0) - 1.0) * 100.0

        # Share Dilution / Buyback rate
        share_change_rate = None
        if len(sorted_stmts) >= 3:
            past_shares = sorted_stmts[-3].get("facts", {}).get("SharesOutstanding", {}).get("amount")
            if shares and past_shares and past_shares > 0:
                share_change_rate = ((shares - past_shares) / past_shares) * 100.0

        return {
            "latest_fiscal_year": latest.get("fiscal_year"),
            "currency": latest.get("currency", "USD"),
            "data_quality_status": latest.get("quality_status", "PROVIDER_REPORTED"),
            "revenue": revenue,
            "revenue_cagr_3yr": rev_cagr_3yr,
            "revenue_cagr_5yr": rev_cagr_5yr,
            "gross_margin": gross_margin,
            "operating_margin": operating_margin,
            "net_margin": net_margin,
            "eps": eps,
            "free_cash_flow": fcf,
            "fcf_margin": fcf_margin,
            "fcf_status": fcf_status,
            "fcf_message": fcf_message,
            "roic": operating_roic if operating_roic is not None else simple_capital_roic,
            "operating_roic": operating_roic,
            "simple_capital_roic": simple_capital_roic,
            "roic_bridge": roic_bridge,
            "roe": roe,
            "cash": cash,
            "debt": debt,
            "net_debt": net_debt,
            "shares_outstanding": shares,
            "share_change_rate_3yr": share_change_rate
        }
