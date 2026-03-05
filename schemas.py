from typing import Optional, List
from pydantic import BaseModel, Field


class IBDataPoint(BaseModel):
    year_month: str  # "YYYY-MM"
    build_qty: float


class ShipDataPoint(BaseModel):
    year_month: str  # "YYYY-MM"
    ship_qty: float


class InputPayload(BaseModel):
    # Path selection: "A", "B", or "both"
    path: str = Field(default="both", pattern="^(A|B|both)$")

    # Install Base (required for Path A)
    install_base: Optional[List[IBDataPoint]] = None

    # Spare Parts Ship History (required for Path B)
    ship_history: Optional[List[ShipDataPoint]] = None

    # Reliability inputs (Path A)
    mtbf_hours: Optional[float] = Field(default=None, gt=0)
    hours_per_year: float = Field(default=8760, gt=0)
    nff_pct: float = Field(default=0.0, ge=0, le=1)      # 0.0 ~ 1.0
    safety_factor: float = Field(default=1.0, ge=1.0, le=3.0)

    # Economic inputs
    co: float = Field(gt=0)   # Shortage cost
    cu: float = Field(gt=0)   # Overage/scrap cost

    # Date / time parameters
    remaining_months: int = Field(gt=0, le=240)
    history_window: int = Field(default=36, ge=6, le=60)

    # Path B model selection (default: tsb)
    path_b_model: str = Field(
        default="tsb",
        pattern="^(avg|croston|sba|tsb|p95)$"
    )

    # Monte Carlo iterations (Path A)
    mc_iterations: int = Field(default=10000, ge=1000, le=50000)


class PathAResult(BaseModel):
    available: bool
    ltb_qty: Optional[float] = None
    gross_requirement: Optional[float] = None
    monthly_forecast: Optional[List[float]] = None
    warning: Optional[str] = None


class PathBResult(BaseModel):
    available: bool
    ltb_qty: Optional[float] = None
    model_used: Optional[str] = None
    monthly_forecast: Optional[List[float]] = None
    monthly_history: Optional[List[float]] = None
    warning: Optional[str] = None


class NewsvendorResult(BaseModel):
    critical_fractile: float
    optimal_qty: float
    safety_stock: float
    gross_requirement: float
    expected_total_cost: float


class SensitivityRow(BaseModel):
    scenario: str
    ltb_qty: float
    delta_qty: float
    total_cost: float
    delta_cost: float


class CalculationResult(BaseModel):
    path_a: PathAResult
    path_b: PathBResult
    newsvendor: NewsvendorResult
    recommended_qty: float
    recommended_path: str
    sensitivity: List[SensitivityRow]
    warnings: List[str]
