import math
from typing import Dict, Any, List, Optional

class ExpectedReturnEngine:
    """Calculates Bear, Base, Bull scenarios and transparent Expected Annualized Return metrics."""

    @staticmethod
    def calculate_scenario_payoff(
        current_price: float,
        current_revenue: float,
        shares_outstanding: float,
        revenue_cagr_5yr: float,
        revenue_cagr_10yr: float,
        target_fcf_margin: float,
        exit_multiple: float,
        annual_dividend_per_share: float = 0.0,
        holding_period_years: int = 10
    ) -> Dict[str, Any]:
        """Calculates 10-year projected terminal share price and scenario annualized return %."""
        if not current_price or current_price <= 0 or not current_revenue or not shares_outstanding:
            return {"scenario_cagr": None, "future_share_price": None, "status": "UNAVAILABLE"}

        # 1. Project Future Revenue at Year 10
        rev_year5 = current_revenue * ((1.0 + revenue_cagr_5yr) ** 5)
        rev_year10 = rev_year5 * ((1.0 + revenue_cagr_10yr) ** (holding_period_years - 5))

        # 2. Project Future FCF and Market Cap
        future_fcf_10 = rev_year10 * target_fcf_margin
        future_market_cap = future_fcf_10 * exit_multiple
        future_share_price = future_market_cap / shares_outstanding

        # 3. Cumulative Cash Dividends (Uninvested cash distribution assumption)
        total_dividends = annual_dividend_per_share * holding_period_years

        # 4. Calculate Scenario Annualized Return
        total_payoff_per_share = future_share_price + total_dividends
        cagr = ((total_payoff_per_share / current_price) ** (1.0 / holding_period_years) - 1.0) * 100.0 if (current_price > 0 and total_payoff_per_share > 0) else -100.0

        return {
            "future_revenue_10yr": round(rev_year10, 2),
            "future_fcf_10yr": round(future_fcf_10, 2),
            "future_share_price": round(future_share_price, 2),
            "total_dividends_10yr": round(total_dividends, 2),
            "scenario_cagr": round(cagr, 2),
            "status": "CALCULATED"
        }

    @classmethod
    def calculate_expected_return_matrix(
        cls,
        current_price: float,
        current_revenue: float,
        shares_outstanding: float,
        base_fcf_margin: float = 0.20,
        custom_params: Optional[Dict[str, Any]] = None,
        annual_dividend_per_share: float = 0.0,
        holding_period_years: int = 10
    ) -> Dict[str, Any]:
        """
        Calculates 3-scenario matrix (Bear, Base, Bull) and transparent Expected Annualized Return metrics.
        """
        params = custom_params or {}

        bear_w = params.get("bear_weight", 0.25)
        base_w = params.get("base_weight", 0.50)
        bull_w = params.get("bull_weight", 0.25)
        total_w = bear_w + base_w + bull_w

        # Normalize weights if custom params passed
        if abs(total_w - 1.0) > 0.001 and total_w > 0:
            bear_w /= total_w
            base_w /= total_w
            bull_w /= total_w

        scenarios = {
            "bear": {
                "name": "Bear Case",
                "weight": bear_w,
                "cagr_5yr": params.get("bear_cagr_5yr", 0.04),
                "cagr_10yr": params.get("bear_cagr_10yr", 0.02),
                "fcf_margin": params.get("bear_fcf_margin", base_fcf_margin * 0.75),
                "exit_multiple": params.get("bear_exit_multiple", 15.0)
            },
            "base": {
                "name": "Base Case",
                "weight": base_w,
                "cagr_5yr": params.get("base_cagr_5yr", 0.08),
                "cagr_10yr": params.get("base_cagr_10yr", 0.05),
                "fcf_margin": params.get("base_fcf_margin", base_fcf_margin),
                "exit_multiple": params.get("base_exit_multiple", 20.0)
            },
            "bull": {
                "name": "Bull Case",
                "weight": bull_w,
                "cagr_5yr": params.get("bull_cagr_5yr", 0.12),
                "cagr_10yr": params.get("bull_cagr_10yr", 0.08),
                "fcf_margin": params.get("bull_fcf_margin", base_fcf_margin * 1.20),
                "exit_multiple": params.get("bull_exit_multiple", 25.0)
            }
        }

        results = {}
        expected_future_price = 0.0
        expected_dividends = 0.0
        probability_of_negative_return = 0.0

        for key, sc in scenarios.items():
            sc_res = cls.calculate_scenario_payoff(
                current_price=current_price,
                current_revenue=current_revenue,
                shares_outstanding=shares_outstanding,
                revenue_cagr_5yr=sc["cagr_5yr"],
                revenue_cagr_10yr=sc["cagr_10yr"],
                target_fcf_margin=sc["fcf_margin"],
                exit_multiple=sc["exit_multiple"],
                annual_dividend_per_share=annual_dividend_per_share,
                holding_period_years=holding_period_years
            )
            fut_price = sc_res.get("future_share_price") or 0.0
            tot_div = sc_res.get("total_dividends_10yr") or 0.0
            cagr_val = sc_res.get("scenario_cagr") or 0.0

            expected_future_price += fut_price * sc["weight"]
            expected_dividends += tot_div * sc["weight"]

            if cagr_val < 0.0:
                probability_of_negative_return += sc["weight"] * 100.0

            results[key] = {
                **sc,
                "scenario_cagr": cagr_val,
                "future_share_price": fut_price,
                "future_revenue": sc_res.get("future_revenue_10yr"),
                "future_fcf": sc_res.get("future_fcf_10yr")
            }

        # Expected Annualized Return derived from Expected Payoff E[P_N]
        expected_total_payoff = expected_future_price + expected_dividends
        expected_annualized_return = ((expected_total_payoff / current_price) ** (1.0 / holding_period_years) - 1.0) * 100.0 if (current_price > 0 and expected_total_payoff > 0) else -100.0
        expected_total_return_pct = ((expected_total_payoff - current_price) / current_price) * 100.0 if current_price > 0 else 0.0

        # Margin of Safety relative to Base Case discounted at 10% hurdle rate
        base_future_price = results["base"].get("future_share_price", current_price)
        base_pv = base_future_price / ((1.10) ** holding_period_years)
        margin_of_safety = ((base_pv - current_price) / base_pv * 100.0) if base_pv > 0 else 0.0

        return {
            "status": "CALCULATED",
            "current_price": current_price,
            "expected_annualized_return": round(expected_annualized_return, 2),
            "expected_future_price": round(expected_future_price, 2),
            "expected_dividends": round(expected_dividends, 2),
            "expected_total_return_percent": round(expected_total_return_pct, 2),
            "probability_of_negative_return_percent": round(probability_of_negative_return, 1),
            "margin_of_safety": round(margin_of_safety, 2),
            "scenarios": results
        }
