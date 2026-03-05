"""
LTB2 Backend — FastAPI Main Entry Point
Deployed on HuggingFace Spaces: https://dreakchang-ltb2-backend.hf.space
"""
import math
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from schemas import InputPayload, CalculationResult
from models.path_a import calculate_path_a
from models.path_b import calculate_path_b
from models.newsvendor import calculate_newsvendor
from models.sensitivity import run_sensitivity

app = FastAPI(
    title="LTB2 Calculation Engine",
    description="Last Time Buy forecasting API — stateless, no DB",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Vercel frontend
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "version": "2.0.0"}


@app.post("/calculate", response_model=CalculationResult)
def calculate(payload: InputPayload):
    warnings = []

    # --- Critical Fractile ---
    cf = payload.co / (payload.co + payload.cu)

    # --- Path A ---
    run_a = payload.path in ("A", "both")
    path_a_result = {"available": False, "ltb_qty": None, "gross_requirement": None,
                     "monthly_forecast": None, "warning": "Path A not requested"}
    if run_a:
        ib_data = [{"year_month": p.year_month, "build_qty": p.build_qty}
                   for p in payload.install_base] if payload.install_base else []
        path_a_result = calculate_path_a(
            install_base=ib_data,
            remaining_months=payload.remaining_months,
            mtbf_hours=payload.mtbf_hours,
            hours_per_year=payload.hours_per_year,
            nff_pct=payload.nff_pct,
            safety_factor=payload.safety_factor,
            critical_fractile=cf,
            mc_iterations=payload.mc_iterations,
        )
        if path_a_result.get("warning"):
            warnings.append(f"[Path A] {path_a_result['warning']}")

    # --- Path B ---
    run_b = payload.path in ("B", "both")
    path_b_result = {"available": False, "ltb_qty": None, "model_used": None,
                     "monthly_forecast": None, "monthly_history": None,
                     "warning": "Path B not requested"}
    if run_b:
        ship_data = [{"year_month": p.year_month, "ship_qty": p.ship_qty}
                     for p in payload.ship_history] if payload.ship_history else []
        path_b_result = calculate_path_b(
            ship_history=ship_data,
            remaining_months=payload.remaining_months,
            critical_fractile=cf,
            safety_factor=payload.safety_factor,
            model=payload.path_b_model,
            history_window=payload.history_window,
        )
        if path_b_result.get("warning"):
            warnings.append(f"[Path B] {path_b_result['warning']}")

    # --- Recommended Qty ---
    ltb_a = path_a_result.get("ltb_qty")
    ltb_b = path_b_result.get("ltb_qty")

    if ltb_a is not None and ltb_b is not None:
        recommended_qty = max(ltb_a, ltb_b)
        recommended_path = "MAX(A,B)"
    elif ltb_a is not None:
        recommended_qty = ltb_a
        recommended_path = "A"
    elif ltb_b is not None:
        recommended_qty = ltb_b
        recommended_path = "B"
    else:
        raise HTTPException(
            status_code=422,
            detail="Insufficient data: both Path A and Path B unavailable. Please provide Install Base or Ship History."
        )

    # --- Newsvendor ---
    newsvendor = calculate_newsvendor(
        co=payload.co,
        cu=payload.cu,
        ltb_a=ltb_a,
        ltb_b=ltb_b,
        recommended_qty=recommended_qty,
    )

    # --- Sensitivity ---
    monthly_rate_b = None
    if path_b_result.get("monthly_forecast"):
        rates = path_b_result["monthly_forecast"]
        monthly_rate_b = float(sum(rates) / len(rates)) if rates else None

    sensitivity = run_sensitivity(
        base_ltb=recommended_qty,
        co=payload.co,
        cu=payload.cu,
        remaining_months=payload.remaining_months,
        safety_factor=payload.safety_factor,
        nff_pct=payload.nff_pct,
        path_b_monthly_rate=monthly_rate_b,
    )

    # Low-confidence warnings
    if ltb_a is not None and ltb_b is not None:
        ratio = min(ltb_a, ltb_b) / max(ltb_a, ltb_b) if max(ltb_a, ltb_b) > 0 else 1
        if ratio < 0.6:
            warnings.append("Warning: High divergence between Path A and Path B — manual review recommended")

    return CalculationResult(
        path_a=path_a_result,
        path_b=path_b_result,
        newsvendor=newsvendor,
        recommended_qty=math.ceil(recommended_qty),
        recommended_path=recommended_path,
        sensitivity=sensitivity,
        warnings=warnings,
    )
