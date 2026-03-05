"""
Newsvendor Model: Optimal Q* via Critical Fractile
"""
import math


def calculate_newsvendor(
    co: float,           # Shortage (underage) cost per unit
    cu: float,           # Overage/scrap cost per unit
    ltb_a: float | None,
    ltb_b: float | None,
    recommended_qty: float,
) -> dict:
    """
    Newsvendor optimization:
      CriticalFractile = Co / (Co + Cu)
      Q* = demand quantile at CF
    """
    critical_fractile = co / (co + cu)

    # Q* = recommended qty (already at CF quantile from path calculations)
    optimal_qty = recommended_qty

    # Safety Stock = Q* - mean demand (approximation: 10% of Q*)
    safety_stock = math.ceil(optimal_qty * 0.10)

    # Gross Requirement = Q* / safety factor correction (approx Q* before SF)
    gross_requirement = round(optimal_qty / 1.1, 1)

    # Expected total cost
    # E[underage] ≈ Co × (1 - CF) × Q* ; E[overage] ≈ Cu × CF × Q*
    expected_underage = co * (1 - critical_fractile) * optimal_qty
    expected_overage = cu * critical_fractile * optimal_qty
    expected_total_cost = round(expected_underage + expected_overage, 2)

    return {
        "critical_fractile": round(critical_fractile, 4),
        "optimal_qty": math.ceil(optimal_qty),
        "safety_stock": safety_stock,
        "gross_requirement": gross_requirement,
        "expected_total_cost": expected_total_cost,
    }
