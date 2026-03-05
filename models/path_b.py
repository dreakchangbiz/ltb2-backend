"""
Path B: History-Based Intermittent Demand LTB Calculation
Models: Simple Average, Croston, SBA, TSB, P95 Quantile
"""
import numpy as np
from typing import List
import math


def _detect_outliers(data: List[float]) -> List[int]:
    """Return indices of outliers using 3-sigma rule"""
    arr = np.array(data)
    if len(arr) < 4:
        return []
    mean, std = np.mean(arr), np.std(arr)
    if std == 0:
        return []
    return [i for i, v in enumerate(arr) if abs(v - mean) > 3 * std]


def simple_avg(history: List[float], remaining_months: int) -> float:
    arr = np.array(history)
    return float(np.ceil(np.mean(arr) * remaining_months))


def croston(history: List[float], remaining_months: int, alpha: float = 0.1) -> float:
    """
    Croston's method for intermittent demand.
    Tracks demand level and inter-arrival separately.
    """
    nonzero = [(i, v) for i, v in enumerate(history) if v > 0]
    if not nonzero:
        return 0.0

    # Initialize
    z = nonzero[0][1]     # demand level estimate
    p = 1.0               # inter-arrival estimate
    last_idx = nonzero[0][0]

    for idx, val in nonzero[1:]:
        interval = idx - last_idx
        z = alpha * val + (1 - alpha) * z
        p = alpha * interval + (1 - alpha) * p
        last_idx = idx

    # Forecast: z/p per period
    monthly_forecast = z / p if p > 0 else z
    return float(np.ceil(monthly_forecast * remaining_months))


def sba(history: List[float], remaining_months: int, alpha: float = 0.1) -> float:
    """
    Syntetos-Boylan Approximation — bias-corrected Croston.
    Multiplies Croston estimate by (1 - alpha/2).
    """
    raw = croston(history, remaining_months, alpha)
    correction = 1 - alpha / 2
    # Apply correction to monthly rate, then re-scale
    nonzero = [v for v in history if v > 0]
    if not nonzero:
        return 0.0
    return float(np.ceil(raw * correction))


def tsb(history: List[float], remaining_months: int,
        alpha: float = 0.1, beta: float = 0.1) -> float:
    """
    Teunter-Syntetos-Babai (TSB) — preferred for EOL/obsolescence.
    Updates demand probability at every period (not just non-zero).
    """
    if not history:
        return 0.0

    # Initialize
    d = history[0] if history[0] > 0 else (sum(history) / len(history))
    p = 1.0 if history[0] > 0 else 0.5

    for val in history[1:]:
        if val > 0:
            p = (1 - beta) * p + beta * 1
            d = (1 - alpha) * d + alpha * val
        else:
            p = (1 - beta) * p  # probability decays
            # d unchanged

    monthly_rate = p * d
    return float(np.ceil(monthly_rate * remaining_months))


def p95_quantile(history: List[float], remaining_months: int) -> float:
    """P95 shortcut: LTB_B = ROUNDUP(P95_monthly × remaining_months)"""
    arr = np.array(history)
    p95_monthly = float(np.percentile(arr, 95))
    return float(np.ceil(p95_monthly * remaining_months))


def calculate_path_b(
    ship_history: List[dict],         # [{"year_month": "YYYY-MM", "ship_qty": N}]
    remaining_months: int,
    critical_fractile: float,
    safety_factor: float,
    model: str = "tsb",
    history_window: int = 36,
) -> dict:
    """
    Path B: Intermittent demand model → LTB_B
    """
    if not ship_history:
        return {
            "available": False,
            "ltb_qty": None,
            "model_used": None,
            "monthly_forecast": None,
            "monthly_history": None,
            "warning": "No Ship History provided — Path B unavailable",
        }

    # Extract and window the data
    qtys = [pt["ship_qty"] for pt in ship_history]
    if len(qtys) > history_window:
        qtys = qtys[-history_window:]

    warnings = []

    # Outlier detection
    outlier_indices = _detect_outliers(qtys)
    if outlier_indices:
        warnings.append(f"Outlier detected at months: {[i+1 for i in outlier_indices]} (>3σ)")

    if len(qtys) < 12:
        warnings.append("Limited history: fewer than 12 months of data")

    if all(v == 0 for v in qtys):
        return {
            "available": True,
            "ltb_qty": 0,
            "model_used": "p95",
            "monthly_forecast": [0] * remaining_months,
            "monthly_history": qtys,
            "warning": "All demand is zero — forced Manual Review recommended",
        }

    try:
        # Run selected model
        model_map = {
            "avg": simple_avg,
            "croston": croston,
            "sba": sba,
            "tsb": tsb,
            "p95": p95_quantile,
        }
        fn = model_map.get(model, tsb)
        raw_ltb = fn(qtys, remaining_months)

        # Apply safety factor
        ltb_b = float(np.ceil(raw_ltb * safety_factor))

        # Monthly forecast (uniform projection of model rate)
        monthly_rate = ltb_b / remaining_months if remaining_months > 0 else 0
        monthly_forecast = [round(monthly_rate, 1)] * remaining_months

        return {
            "available": True,
            "ltb_qty": ltb_b,
            "model_used": model,
            "monthly_forecast": monthly_forecast,
            "monthly_history": qtys,
            "warning": "; ".join(warnings) if warnings else None,
        }

    except Exception as e:
        return {
            "available": False,
            "ltb_qty": None,
            "model_used": model,
            "monthly_forecast": None,
            "monthly_history": qtys,
            "warning": f"Path B calculation error: {str(e)}",
        }
