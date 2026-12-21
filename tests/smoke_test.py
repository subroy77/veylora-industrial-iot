"""Engine smoke test: python tests/smoke_test.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dairyguard.engine import reset_demo, run_configured_scenario, get_events, query_df

reset_demo()
base = {
    "factory_name": "Smoke Test Factory", "production_line": "Line-01",
    "product_name": "Demo SKU", "batch_quantity_kg": 850,
    "duration_minutes": 5, "baseline_output_per_min": 110,
    "actual_output_per_min": 65, "unit_cost_per_kg": 100,
    "average_unit_weight_kg": 0.1, "nominal_temperature_c": 74,
    "temperature_limit_c": 77, "deviation_value": 82,
    "nominal_pressure_bar": 2.2, "pressure_limit_bar": 3,
    "nominal_current_a": 7.2, "current_limit_a": 9.5,
    "nominal_vibration_mm_s": 2.4, "vibration_limit_mm_s": 4,
    "cold_storage_limit_c": -18, "cold_excursion_c": 5,
    "current_excess": 0.8, "vibration_excess": 0.6,
    "equipment_temperature_rise_c": 2,
}
scenarios = [
    ("process_deviation", "PAS-001", "temperature"),
    ("equipment_condition", "FRZ-001", "temperature"),
    ("line_bottleneck", "FIL-001", "temperature"),
    ("cold_storage", "CST-001", "temperature"),
    ("batch_exposure", "PAS-001", "temperature"),
    ("combined", "FRZ-001", "temperature"),
]
for index, (scenario, asset, metric) in enumerate(scenarios, start=1):
    config = dict(base, scenario_type=scenario, asset_id=asset,
                  deviation_metric=metric, batch_id=f"SMOKE-{index:03d}")
    result = run_configured_scenario(config)
    assert result["event_title"], f"Missing event for {scenario}"
    assert result["estimated_exposure_kg"] >= 0, f"Invalid exposure for {scenario}"

events = get_events()
assert len(events) >= 6, "Expected one event per configured scenario"
telemetry = query_df("SELECT * FROM telemetry")
assert len(telemetry) >= 6 * 5 * 8, "Expected telemetry for all assets and simulation minutes"
print("VEYLORA Scenario Studio smoke test passed: six scenario types, event generation and telemetry.")
