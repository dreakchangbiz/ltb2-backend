"""
Sensitivity Analysis: What-If scenarios for LTB
"""
import math
from typing import Optional


def run_sensitivity(
    base_ltb: float,
    co: float,
    cu: float,
    remaining_months: int,
    safety_factor: float,
    nff_pct: float,
    path_b_monthly_rate: Optional[float] = None,
) -> list:
    """
    Generate sensitivity table with ±20% demand and other scenarios.
    Returns list of scenario dicts.
    """
    base_cost = _cost(base_ltb, co, cu)
    results = []

    # Helper to add a row
    def add_row(scenario: str, qty: float):
        qty = math.ceil(qty)
        cost = _cost(qty, co, cu)
        results.append({
            "scenario": scenario,
            "ltb_qty": qty,
            "delta_qty": qty - math.ceil(base_ltb),
            "total_cost": round(cost, 0),
            "delta_cost": round(cost - base_cost, 0),
        })

    # Baseline
    add_row("Baseline", base_ltb)

    # Demand shocks (apply to monthly rate if available, otherwise scale LTB)
    add_row("Demand +20%", base_ltb * 1.20)
    add_row("Demand -20%", base_ltb * 0.80)

    # Safety Factor
    add_row("Safety Factor +10%", base_ltb * (safety_factor * 1.10) / safety_factor)
    add_row("Safety Factor -10%", base_ltb * (safety_factor * 0.90) / safety_factor)

    # NFF adjustment (relative to current nff_pct)
    nff_up = base_ltb * (1 + (nff_pct + 0.05)) / max(1 + nff_pct, 0.001)
    nff_down = base_ltb * (1 + (nff_pct - 0.05)) / max(1 + nff_pct, 0.001)
    add_row("NFF +5%", max(nff_up, 0))
    add_row("NFF -5%", max(nff_down, 0))

    # Support Extension
    if path_b_monthly_rate and path_b_monthly_rate > 0:
        add_row("Support +6 months", base_ltb + path_b_monthly_rate * 6)
        add_row("Support +12 months", base_ltb + path_b_monthly_rate * 12)
    else:
        monthly_rate = base_ltb / remaining_months if remaining_months > 0 else 0
        add_row("Support +6 months", base_ltb + monthly_rate * 6)
        add_row("Support +12 months", base_ltb + monthly_rate * 12)

    # Co/Cu ratio shifts
    high_service_cf = (co * 1.5) / (co * 1.5 + cu)
    cost_focus_cf = co / (co + cu * 1.5)
    add_row("High Service (Co×1.5)", base_ltb * (high_service_cf / (co / (co + cu))))
    add_row("Cost Focus (Cu×1.5)", base_ltb * (cost_focus_cf / (co / (co + cu))))

    return results


def _cost(qty: float, co: float, cu: float) -> float:
    """Simplified total cost estimate: unit_cost × quantity"""
    # Since we don't have unit cost separately, use Cu as proxy for holding cost
    cf = co / (co + cu)
    return qty * (cu * cf + co * (1 - cf))
