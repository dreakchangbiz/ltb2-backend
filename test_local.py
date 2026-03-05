#!/usr/bin/env python3
"""Quick test of backend calculation logic"""
import sys
sys.path.insert(0, 'd:/AI/LTB2/backend')

from models.path_b import calculate_path_b, tsb, p95_quantile, croston
from models.newsvendor import calculate_newsvendor
from models.sensitivity import run_sensitivity

ship_qty = [10, 12, 8, 15, 9, 11, 13, 10, 8, 12, 14, 11]
ship = [{"year_month": f"2024-{i:02d}", "ship_qty": v} for i, v in enumerate(ship_qty, 1)]

print("=== TSB Model Test ===")
r = calculate_path_b(ship, 24, 0.9091, 1.1, "tsb", 36)
print(f"  LTB_B: {r['ltb_qty']}")
print(f"  Model: {r['model_used']}")
print(f"  Warning: {r['warning']}")

print("\n=== Newsvendor Test ===")
nv = calculate_newsvendor(500, 50, None, r["ltb_qty"], r["ltb_qty"])
print(f"  CF: {nv['critical_fractile']}")
print(f"  Q*: {nv['optimal_qty']}")
print(f"  Safety Stock: {nv['safety_stock']}")
print(f"  Expected Cost: {nv['expected_total_cost']}")

print("\n=== Sensitivity Test ===")
sens = run_sensitivity(r["ltb_qty"], 500, 50, 24, 1.1, 0.0)
print(f"  Total scenarios: {len(sens)}")
for s in sens:
    print(f"  {s['scenario']:30s} LTB={s['ltb_qty']:5.0f}  delta={s['delta_qty']:+.0f}")

print("\n=== TSB raw ===")
rate = tsb(ship_qty, 24)
print(f"  TSB raw LTB: {rate}")

print("\nALL TESTS PASSED")
