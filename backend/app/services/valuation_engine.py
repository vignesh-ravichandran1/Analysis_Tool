from typing import Dict, Any, Optional

class ValuationEngine:
    """Deterministic DCF and Reverse DCF valuation engine."""

    @staticmethod
    def calculate_dcf(
        current_fcf: float,
        shares_outstanding: float,
        net_debt: float,
        growth_rate_5yr: float = 0.08,
        growth_rate_terminal: float = 0.025,
        discount_rate: float = 0.10,
        exit_multiple: float = 20.0
    ) -> Dict[str, Any]:
        """Calculates DCF intrinsic value per share."""
        if not current_fcf or current_fcf <= 0 or not shares_outstanding or shares_outstanding <= 0:
            return {
                "intrinsic_value": None,
                "status": "UNAVAILABLE",
                "message": "FCF or shares outstanding invalid for DCF calculation"
            }

        pv_cash_flows = 0.0
        fcf_t = current_fcf

        # 10-year explicit projection period
        for t in range(1, 11):
            g = growth_rate_5yr if t <= 5 else (growth_rate_5yr * 0.6) # Slower growth years 6-10
            fcf_t = fcf_t * (1.0 + g)
            pv_cash_flows += fcf_t / ((1.0 + discount_rate) ** t)

        # Terminal Value via Exit Multiple
        terminal_value = fcf_t * exit_multiple
        pv_terminal_value = terminal_value / ((1.0 + discount_rate) ** 10)

        # Enterprise Value to Equity Value
        total_pv = pv_cash_flows + pv_terminal_value
        equity_value = total_pv - net_debt
        intrinsic_value_per_share = equity_value / shares_outstanding

        return {
            "intrinsic_value": round(intrinsic_value_per_share, 2),
            "pv_cash_flows": round(pv_cash_flows, 2),
            "pv_terminal_value": round(pv_terminal_value, 2),
            "equity_value": round(equity_value, 2),
            "assumptions": {
                "growth_rate_5yr": growth_rate_5yr,
                "discount_rate": discount_rate,
                "exit_multiple": exit_multiple,
                "growth_rate_terminal": growth_rate_terminal
            },
            "status": "CALCULATED"
        }

    @staticmethod
    def calculate_reverse_dcf(
        current_price: float,
        current_fcf: float,
        shares_outstanding: float,
        net_debt: float,
        discount_rate: float = 0.10,
        exit_multiple: float = 20.0
    ) -> Dict[str, Any]:
        """Solves for implied 10-year FCF growth rate needed to justify current stock price."""
        if not current_price or current_price <= 0 or not current_fcf or current_fcf <= 0 or not shares_outstanding:
            return {"implied_growth_rate": None, "status": "UNAVAILABLE"}

        target_equity_val = (current_price * shares_outstanding) + net_debt

        # Binary search solver for growth rate g between -20% and +50%
        low_g = -0.20
        high_g = 0.50
        implied_g = 0.05

        for _ in range(30): # 30 iterations for high precision
            mid_g = (low_g + high_g) / 2.0
            # Run simplified DCF with mid_g
            pv_total = 0.0
            fcf_t = current_fcf
            for t in range(1, 11):
                g = mid_g if t <= 5 else (mid_g * 0.6)
                fcf_t = fcf_t * (1.0 + g)
                pv_total += fcf_t / ((1.0 + discount_rate) ** t)
            pv_total += (fcf_t * exit_multiple) / ((1.0 + discount_rate) ** 10)

            if pv_total < target_equity_val:
                low_g = mid_g
            else:
                high_g = mid_g

        implied_g = (low_g + high_g) / 2.0
        return {
            "implied_growth_rate": round(implied_g * 100.0, 2),
            "current_price": current_price,
            "status": "CALCULATED"
        }
