"""
Path A: Reliability-Based LTB Calculation
Uses Weibull failure model + Install Base attrition + Monte Carlo simulation
"""
import numpy as np
from scipy.stats import weibull_min
from typing import List, Optional


def calculate_path_a(
    install_base: List[dict],         # [{"year_month": "YYYY-MM", "build_qty": N}]
    remaining_months: int,
    mtbf_hours: float,
    hours_per_year: float,
    nff_pct: float,
    safety_factor: float,
    critical_fractile: float,
    mc_iterations: int = 10000,
) -> dict:
    """
    Path A: Weibull + Monte Carlo demand distribution
    Returns LTB_A quantity and monthly forecast
    """
    if not install_base or mtbf_hours is None:
        return {
            "available": False,
            "ltb_qty": None,
            "gross_requirement": None,
            "monthly_forecast": None,
            "warning": "Install Base or MTBF not provided — Path A unavailable",
        }

    try:
        # --- 1. Parse IB data ---
        build_qtys = np.array([pt["build_qty"] for pt in install_base], dtype=float)
        total_ib = float(np.sum(build_qtys))

        if total_ib <= 0:
            return {
                "available": False,
                "ltb_qty": None,
                "gross_requirement": None,
                "monthly_forecast": None,
                "warning": "Install Base total is zero — Path A unavailable",
            }

        # --- 2. Derive Weibull parameters from MTBF ---
        # Assume beta=1 (random failure / exponential) as default
        # eta = MTBF (in years)
        beta = 1.5          # typical wear-out for electronics
        mtbf_years = mtbf_hours / hours_per_year
        # For Weibull: MTBF = eta * Gamma(1 + 1/beta)
        from scipy.special import gamma as gamma_fn
        eta = mtbf_years / gamma_fn(1 + 1 / beta)

        # --- 3. Compute annual failure fraction for remaining period ---
        remaining_years = remaining_months / 12.0

        # Survival function: S(t) = exp(-(t/eta)^beta)
        def survival(t):
            return np.exp(-((t / eta) ** beta))

        # Failure fraction per month (incremental)
        monthly_failure_fractions = []
        for m in range(remaining_months):
            t_start = m / 12.0
            t_end = (m + 1) / 12.0
            delta_f = survival(t_start) - survival(t_end)
            monthly_failure_fractions.append(max(0, delta_f))

        monthly_failure_fractions = np.array(monthly_failure_fractions)

        # --- 4. Monte Carlo simulation ---
        np.random.seed(42)
        # Simulate IB uncertainty: ±10% normal noise
        ib_samples = np.random.normal(total_ib, total_ib * 0.1, mc_iterations)
        ib_samples = np.maximum(ib_samples, 0)

        # Total demand = sum over months (IB_sample * monthly_failure_fraction)
        total_demand_samples = ib_samples[:, np.newaxis] * monthly_failure_fractions[np.newaxis, :]
        total_demand_per_sim = np.sum(total_demand_samples, axis=1)

        # --- 5. Apply NFF and Safety Factor ---
        total_demand_per_sim = total_demand_per_sim * (1 + nff_pct) * safety_factor

        # --- 6. Gross requirement and LTB_A ---
        gross_requirement = float(np.mean(total_demand_per_sim))
        ltb_a = float(np.quantile(total_demand_per_sim, critical_fractile))
        ltb_a = float(np.ceil(ltb_a))

        # Monthly forecast (mean trajectory)
        monthly_forecast = [
            float(np.ceil(total_ib * f * (1 + nff_pct) * safety_factor))
            for f in monthly_failure_fractions
        ]

        return {
            "available": True,
            "ltb_qty": ltb_a,
            "gross_requirement": round(gross_requirement, 1),
            "monthly_forecast": monthly_forecast,
            "warning": None,
        }

    except Exception as e:
        return {
            "available": False,
            "ltb_qty": None,
            "gross_requirement": None,
            "monthly_forecast": None,
            "warning": f"Path A calculation error: {str(e)}",
        }
