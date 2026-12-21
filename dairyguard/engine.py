"""VEYLORA virtual factory simulation and risk intelligence engine.

All telemetry produced by this module is synthetic and intended for demonstration only.
"""
from __future__ import annotations

import json
import random
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "dairyguard.db"

ASSETS = [
    {"asset_id": "MIX-001", "name": "Mixing Tank", "stage": "Mixing", "kind": "tank"},
    {"asset_id": "PAS-001", "name": "Pasteuriser", "stage": "Pasteurisation", "kind": "process"},
    {"asset_id": "HOM-001", "name": "Homogeniser", "stage": "Homogenisation", "kind": "motor"},
    {"asset_id": "AGE-001", "name": "Ageing Tank", "stage": "Ageing", "kind": "tank"},
    {"asset_id": "FRZ-001", "name": "Continuous Freezer", "stage": "Freezing", "kind": "motor"},
    {"asset_id": "FIL-001", "name": "Filling & Packaging Line", "stage": "Packaging", "kind": "line"},
    {"asset_id": "HRD-001", "name": "Hardening Tunnel", "stage": "Hardening", "kind": "cold"},
    {"asset_id": "CST-001", "name": "Finished Goods Cold Store", "stage": "Cold Storage", "kind": "cold"},
]
STAGES = [a["stage"] for a in ASSETS]

SCENARIOS = {
    "normal": "Normal production",
    "batch_deviation": "Pasteurisation process deviation",
    "equipment_risk": "Freezer equipment deterioration",
    "packaging_bottleneck": "Packaging-line bottleneck",
    "cold_storage": "Cold-storage temperature excursion",
    "combined": "Combined production incident",
}


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(reset: bool = False):
    conn = connect()
    cur = conn.cursor()
    if reset:
        for table in ("telemetry", "risk_events", "batches", "actions", "simulation_state"):
            cur.execute(f"DROP TABLE IF EXISTS {table}")
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS telemetry (
      id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, asset_id TEXT NOT NULL,
      stage TEXT NOT NULL, batch_id TEXT NOT NULL, temperature_c REAL,
      pressure_bar REAL, motor_current_a REAL, vibration_mm_s REAL,
      throughput_per_min REAL, operating_state TEXT NOT NULL, scenario TEXT NOT NULL,
      data_origin TEXT NOT NULL DEFAULT 'SIMULATED'
    );
    CREATE TABLE IF NOT EXISTS batches (
      batch_id TEXT PRIMARY KEY, product TEXT NOT NULL, quantity_kg REAL NOT NULL,
      status TEXT NOT NULL, current_stage TEXT NOT NULL, created_at TEXT NOT NULL,
      risk_status TEXT NOT NULL DEFAULT 'Normal'
    );
    CREATE TABLE IF NOT EXISTS risk_events (
      event_id TEXT PRIMARY KEY, ts TEXT NOT NULL, severity TEXT NOT NULL,
      category TEXT NOT NULL, asset_id TEXT NOT NULL, batch_id TEXT NOT NULL,
      title TEXT NOT NULL, description TEXT NOT NULL, recommendation TEXT NOT NULL,
      estimated_exposure_kg REAL NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'Open',
      evidence TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS actions (
      id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL,
      action TEXT NOT NULL, operator TEXT NOT NULL, ts TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS simulation_state (
      id INTEGER PRIMARY KEY CHECK(id=1), step INTEGER NOT NULL,
      scenario TEXT NOT NULL, running INTEGER NOT NULL
    );
    """)
    cur.execute("INSERT OR IGNORE INTO simulation_state(id,step,scenario,running) VALUES(1,0,'normal',0)")
    conn.commit()
    conn.close()


def reset_demo():
    init_db(reset=True)
    conn = connect()
    now = datetime.now(timezone.utc)
    batches = [
        ("BATCH-1024", "Vanilla Cup 100 ml", 850.0, "In Production", "Freezing"),
        ("BATCH-1025", "Chocolate Cone", 620.0, "In Production", "Packaging"),
        ("BATCH-1026", "Mango Tub 500 ml", 940.0, "Queued", "Ageing"),
        ("BATCH-1027", "Strawberry Cup 100 ml", 710.0, "In Production", "Pasteurisation"),
    ]
    for i, (bid, product, qty, status, stage) in enumerate(batches):
        conn.execute("INSERT OR REPLACE INTO batches VALUES(?,?,?,?,?,?,?)",
                     (bid, product, qty, status, stage, (now-timedelta(minutes=30-i*5)).isoformat(), "Normal"))
    conn.commit(); conn.close()


def get_state():
    conn = connect(); row = conn.execute("SELECT * FROM simulation_state WHERE id=1").fetchone(); conn.close()
    return dict(row)


def set_scenario(scenario: str):
    conn = connect(); conn.execute("UPDATE simulation_state SET scenario=? WHERE id=1", (scenario,)); conn.commit(); conn.close()


def _latest_batch(stage: str, step: int) -> str:
    mapping = {"Mixing": "BATCH-1027", "Pasteurisation": "BATCH-1027", "Homogenisation": "BATCH-1027",
               "Ageing": "BATCH-1026", "Freezing": "BATCH-1024", "Packaging": "BATCH-1025",
               "Hardening": "BATCH-1024", "Cold Storage": "BATCH-1024"}
    return mapping.get(stage, "BATCH-1024")


def _insert_event(conn, severity, category, asset_id, batch_id, title, description, recommendation, exposure, evidence):
    # Suppress duplicate open events with the same title, keeping the demo readable.
    existing = conn.execute("SELECT event_id FROM risk_events WHERE title=? AND status='Open'", (title,)).fetchone()
    if existing:
        return
    conn.execute("INSERT INTO risk_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                 (str(uuid.uuid4())[:8].upper(), datetime.now(timezone.utc).isoformat(), severity, category,
                  asset_id, batch_id, title, description, recommendation, float(exposure), "Open", json.dumps(evidence)))


def advance(steps: int = 1, scenario: Optional[str] = None):
    """Generate simulated telemetry and assess risk for each simulation step."""
    conn = connect()
    state = conn.execute("SELECT * FROM simulation_state WHERE id=1").fetchone()
    active_scenario = scenario or state["scenario"]
    step = state["step"]
    for _ in range(max(1, min(int(steps), 100))):
        step += 1
        now = datetime.now(timezone.utc)
        ts = (now + timedelta(seconds=step)).isoformat()
        readings: Dict[str, Dict] = {}
        for asset in ASSETS:
            stage, aid = asset["stage"], asset["asset_id"]
            temp = {"Mixing": 6.0, "Pasteurisation": 74.0, "Homogenisation": 68.0, "Ageing": 4.0,
                    "Freezing": -5.0, "Packaging": 5.0, "Hardening": -28.0, "Cold Storage": -22.0}[stage]
            pressure = {"Pasteurisation": 2.2, "Homogenisation": 145.0}.get(stage, 1.0)
            current = {"Homogenisation": 4.5, "Freezing": 7.2, "Packaging": 3.0}.get(stage, 1.2)
            vibration = {"Homogenisation": 2.0, "Freezing": 2.4, "Packaging": 1.2}.get(stage, 0.5)
            throughput = {"Mixing": 125, "Pasteurisation": 120, "Homogenisation": 120, "Ageing": 118,
                          "Freezing": 115, "Packaging": 110, "Hardening": 108, "Cold Storage": 105}[stage]
            temp += random.uniform(-0.35, 0.35)
            pressure += random.uniform(-0.08, 0.08)
            current += random.uniform(-0.18, 0.18)
            vibration += random.uniform(-0.12, 0.12)
            throughput += random.uniform(-2.0, 2.0)
            if active_scenario in ("batch_deviation", "combined") and stage == "Pasteurisation":
                temp += 5.0 + (step % 3) * 0.8
            if active_scenario in ("equipment_risk", "combined") and stage == "Freezing":
                current += 2.7 + (step % 4) * 0.25
                vibration += 2.1 + (step % 3) * 0.3
                temp += 1.8
                throughput -= 15
            if active_scenario in ("packaging_bottleneck", "combined") and stage == "Packaging":
                throughput -= 48
            if active_scenario in ("cold_storage", "combined") and stage == "Cold Storage":
                temp += 8.0 + (step % 3) * 0.5
            batch = _latest_batch(stage, step)
            readings[aid] = {"temperature_c": round(temp, 2), "pressure_bar": round(pressure, 2),
                             "motor_current_a": round(current, 2), "vibration_mm_s": round(vibration, 2),
                             "throughput_per_min": round(max(0, throughput), 1), "batch_id": batch}
            conn.execute("""INSERT INTO telemetry(ts,asset_id,stage,batch_id,temperature_c,pressure_bar,
                motor_current_a,vibration_mm_s,throughput_per_min,operating_state,scenario,data_origin)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,'SIMULATED')""",
                (ts, aid, stage, batch, temp, pressure, current, vibration, max(0, throughput), "RUNNING", active_scenario))

        p = readings["PAS-001"]
        if active_scenario in ("batch_deviation", "combined") and p["temperature_c"] > 77:
            _insert_event(conn, "High", "Batch / process deviation", "PAS-001", p["batch_id"],
                          "Pasteurisation process deviation", "Simulated process temperature is above the configured demonstration limit. The batch requires review against the plant's validated process record.",
                          "Place the batch under the site's approved review/hold procedure; verify the validated process record and escalate to Quality.",
                          710, {"temperature_c": p["temperature_c"], "demo_limit_c": 77.0, "data_origin": "SIMULATED"})
        f = readings["FRZ-001"]
        if active_scenario in ("equipment_risk", "combined") and f["motor_current_a"] > 9.5 and f["vibration_mm_s"] > 4.0:
            _insert_event(conn, "High", "Equipment condition", "FRZ-001", f["batch_id"],
                          "Freezer abnormal operating signature", "Motor-current and vibration indicators are simultaneously elevated, with reduced simulated throughput.",
                          "Inspect the freezer operating condition and review the approved maintenance procedure. Do not rely on this simulated indicator as a failure prediction.",
                          850, {"motor_current_a": f["motor_current_a"], "vibration_mm_s": f["vibration_mm_s"], "throughput": f["throughput_per_min"]})
        pack = readings["FIL-001"]
        if active_scenario in ("packaging_bottleneck", "combined") and pack["throughput_per_min"] < 70:
            _insert_event(conn, "Medium", "Production flow", "FIL-001", pack["batch_id"],
                          "Packaging throughput bottleneck", "Packaging throughput has fallen below the demonstration threshold while upstream production remains active.",
                          "Inspect the packaging station, check material availability and rebalance upstream/downstream flow.",
                          620, {"packaging_throughput": pack["throughput_per_min"], "upstream_freezer_throughput": f["throughput_per_min"]})
        cold = readings["CST-001"]
        if active_scenario in ("cold_storage", "combined") and cold["temperature_c"] > -12:
            _insert_event(conn, "High", "Cold storage", "CST-001", cold["batch_id"],
                          "Cold-storage temperature excursion", "Simulated storage temperature is above the configured demonstration threshold.",
                          "Verify the independent calibrated temperature record, assess exposure duration and follow the site's approved product disposition procedure.",
                          940, {"temperature_c": cold["temperature_c"], "demo_threshold_c": -12.0})
        conn.execute("UPDATE batches SET risk_status='Review required' WHERE batch_id IN (SELECT batch_id FROM risk_events WHERE status='Open')")
    conn.execute("UPDATE simulation_state SET step=?,scenario=? WHERE id=1", (step, active_scenario))
    conn.commit(); conn.close()
    return step


def query_df(sql: str, params=()):
    import pandas as pd
    conn = connect(); df = pd.read_sql_query(sql, conn, params=params); conn.close(); return df


def get_events(limit=100):
    return query_df("SELECT * FROM risk_events ORDER BY ts DESC LIMIT ?", (limit,))


def acknowledge(event_id: str, operator: str = "Demo Operator"):
    conn = connect()
    conn.execute("UPDATE risk_events SET status='Acknowledged' WHERE event_id=?", (event_id,))
    conn.execute("INSERT INTO actions(event_id,action,operator,ts) VALUES(?,?,?,?)",
                 (event_id, "Acknowledged for investigation", operator, datetime.now(timezone.utc).isoformat()))
    conn.commit(); conn.close()


def resolve(event_id: str, operator: str = "Demo Operator"):
    conn = connect()
    conn.execute("UPDATE risk_events SET status='Resolved' WHERE event_id=?", (event_id,))
    conn.execute("INSERT INTO actions(event_id,action,operator,ts) VALUES(?,?,?,?)",
                 (event_id, "Marked resolved (demo workflow)", operator, datetime.now(timezone.utc).isoformat()))
    conn.commit(); conn.close()


def clear_events():
    conn = connect(); conn.execute("DELETE FROM risk_events"); conn.execute("UPDATE batches SET risk_status='Normal'"); conn.commit(); conn.close()


def telemetry_summary():
    return query_df("SELECT * FROM telemetry ORDER BY id DESC LIMIT 500")


def run_configured_scenario(params: dict):
    """Run a customer-configurable synthetic scenario using presenter-supplied inputs.

    Values are simulation inputs only; they are not plant operating limits.
    """
    conn = connect()
    now = datetime.now(timezone.utc)
    scenario_type = params.get("scenario_type", "process_deviation")
    factory = str(params.get("factory_name", "Virtual Customer Factory"))[:100]
    line = str(params.get("production_line", "Line-01"))[:100]
    batch_id = str(params.get("batch_id", "DEMO-BATCH-001"))[:60]
    product = str(params.get("product_name", "Demo Product"))[:100]
    quantity = max(1.0, float(params.get("batch_quantity_kg", 500)))
    duration = max(1, min(120, int(params.get("duration_minutes", 10))))
    asset_id = str(params.get("asset_id", "PAS-001"))
    asset = next((a for a in ASSETS if a["asset_id"] == asset_id), ASSETS[1])
    stage = asset["stage"]
    nominal_temp = float(params.get("nominal_temperature_c", 74.0))
    temp_limit = float(params.get("temperature_limit_c", 77.0))
    nominal_pressure = float(params.get("nominal_pressure_bar", 2.2))
    pressure_limit = float(params.get("pressure_limit_bar", 3.0))
    nominal_current = float(params.get("nominal_current_a", 7.2))
    current_limit = float(params.get("current_limit_a", 9.5))
    nominal_vibration = float(params.get("nominal_vibration_mm_s", 2.4))
    vibration_limit = float(params.get("vibration_limit_mm_s", 4.0))
    baseline_output = max(0.0, float(params.get("baseline_output_per_min", 110)))
    actual_output = max(0.0, float(params.get("actual_output_per_min", 65)))
    cold_limit = float(params.get("cold_storage_limit_c", -18.0))
    exposure_cost = max(0.0, float(params.get("unit_cost_per_kg", 100)))
    deviation_value = float(params.get("deviation_value", temp_limit + 2.0))
    event_specs = []

    conn.execute("INSERT OR REPLACE INTO batches(batch_id,product,quantity_kg,status,current_stage,created_at,risk_status) VALUES(?,?,?,?,?,?,?)",
                 (batch_id, product, quantity, "In Production", stage, now.isoformat(), "Normal"))

    for minute in range(duration):
        ts = (now + timedelta(minutes=minute)).isoformat()
        for a in ASSETS:
            s = a["stage"]
            temp_defaults = {"Mixing": 6, "Pasteurisation": nominal_temp if s == stage else 74,
                             "Homogenisation": 68, "Ageing": 4, "Freezing": -5,
                             "Packaging": 5, "Hardening": -28, "Cold Storage": -22}
            temp = temp_defaults[s] + random.uniform(-0.2, 0.2)
            pressure = (nominal_pressure if s == stage else {"Pasteurisation":2.2,"Homogenisation":145}.get(s,1.0)) + random.uniform(-0.03,0.03)
            current = (nominal_current if s == stage else {"Homogenisation":4.5,"Freezing":7.2,"Packaging":3.0}.get(s,1.2)) + random.uniform(-0.05,0.05)
            vibration = (nominal_vibration if s == stage else {"Homogenisation":2.0,"Freezing":2.4,"Packaging":1.2}.get(s,0.5)) + random.uniform(-0.04,0.04)
            output = baseline_output + random.uniform(-1.0,1.0)
            if a["asset_id"] == asset_id:
                if scenario_type in ("process_deviation", "batch_exposure"):
                    metric = params.get("deviation_metric", "temperature")
                    if metric == "temperature": temp = deviation_value + random.uniform(-0.15,0.15)
                    elif metric == "pressure": pressure = deviation_value + random.uniform(-0.03,0.03)
                    elif metric == "throughput": output = deviation_value + random.uniform(-1,1)
                elif scenario_type == "equipment_condition":
                    current = max(current, current_limit + float(params.get("current_excess", 0.8)))
                    vibration = max(vibration, vibration_limit + float(params.get("vibration_excess", 0.6)))
                    temp += float(params.get("equipment_temperature_rise_c", 2.0))
                    output = actual_output
                elif scenario_type == "line_bottleneck":
                    output = actual_output
                elif scenario_type == "cold_storage":
                    temp = max(temp, cold_limit + float(params.get("cold_excursion_c", 5.0)))
                elif scenario_type == "combined":
                    temp = deviation_value + random.uniform(-0.15,0.15)
                    if a["asset_id"] == "FRZ-001":
                        current = current_limit + float(params.get("current_excess",0.8))
                        vibration = vibration_limit + float(params.get("vibration_excess",0.6))
                        temp += float(params.get("equipment_temperature_rise_c",2.0))
                    if a["asset_id"] == "FIL-001":
                        output = actual_output
            conn.execute("""INSERT INTO telemetry(ts,asset_id,stage,batch_id,temperature_c,pressure_bar,motor_current_a,vibration_mm_s,throughput_per_min,operating_state,scenario,data_origin)
                            VALUES(?,?,?,?,?,?,?,?,?,?,?,'SIMULATED')""",
                         (ts,a["asset_id"],s,batch_id,temp,pressure,current,vibration,max(0,output),"RUNNING",scenario_type))

    evidence = {"factory":factory,"production_line":line,"asset_id":asset_id,"process_stage":stage,
                "batch_id":batch_id,"duration_minutes":duration,"scenario_type":scenario_type,
                "configured_inputs":params,"data_origin":"SIMULATED"}
    severity = "Medium"
    title = "Configured production scenario detected"
    category = "Configured scenario"
    description = f"A presenter-configured {scenario_type.replace('_',' ')} scenario was simulated at {factory}, {line}, stage {stage}."
    recommendation = "Review the displayed telemetry, confirm the condition against approved site procedures, and record the operator decision."
    exposure = min(quantity, max(0.0, quantity * min(1.0, duration / 60.0)))

    if scenario_type in ("process_deviation", "batch_exposure"):
        metric = params.get("deviation_metric", "temperature")
        if metric == "temperature": exceeded = deviation_value > temp_limit; observed, limit, unit = deviation_value, temp_limit, "°C"
        elif metric == "pressure": exceeded = deviation_value > pressure_limit; observed, limit, unit = deviation_value, pressure_limit, "bar"
        else: exceeded = deviation_value < baseline_output; observed, limit, unit = deviation_value, baseline_output, "units/min"
        title = "Process parameter deviation" if scenario_type == "process_deviation" else "Batch exposure review required"
        category = "Process / batch risk"
        description = f"Configured {metric} reading {observed:.2f} {unit} was compared with the presenter-defined limit {limit:.2f} {unit}. Batch {batch_id} is associated with the simulated event."
        recommendation = "Verify the configured value against the site's validated process limits and batch record. Follow the approved Quality review or hold procedure; this simulation does not determine product safety."
        severity = "High" if exceeded else "Low"
        evidence.update({"metric":metric,"observed":observed,"configured_limit":limit,"exceeded":exceeded,"unit":unit})
    elif scenario_type == "equipment_condition":
        category="Equipment condition"; title="Multi-signal equipment condition anomaly"
        description=f"Simulated current and vibration exceed the configured limits for {asset['name']}; equipment temperature and output trends are included for context."
        recommendation="Inspect equipment condition and maintenance history under the site's approved maintenance procedure. This is an anomaly demonstration, not a validated failure prediction."
        severity="High"; exposure=min(quantity, baseline_output*duration)
        evidence.update({"current_limit_a":current_limit,"vibration_limit_mm_s":vibration_limit,"configured_current_excess_a":params.get("current_excess",0.8),"configured_vibration_excess_mm_s":params.get("vibration_excess",0.6)})
    elif scenario_type == "line_bottleneck":
        category="Production flow"; title="Production throughput bottleneck"
        gap=max(0.0,baseline_output-actual_output); exposure=min(quantity,gap*duration*max(0.001,float(params.get("average_unit_weight_kg",0.1))))
        description=f"Configured downstream output of {actual_output:.1f} units/min is below baseline {baseline_output:.1f} units/min for {duration} simulated minutes."
        recommendation="Check the downstream station, material availability and buffer capacity; assess whether upstream throughput should be rebalanced by authorised operations staff."
        severity="High" if baseline_output > 0 and gap/baseline_output > .3 else "Medium"
        evidence.update({"baseline_output_per_min":baseline_output,"actual_output_per_min":actual_output,"throughput_gap_per_min":gap})
    elif scenario_type == "cold_storage":
        category="Cold-chain exposure"; title="Cold-storage temperature excursion"
        observed=cold_limit+float(params.get("cold_excursion_c",5.0))
        description=f"Simulated storage temperature of {observed:.1f} °C exceeds the presenter-defined threshold of {cold_limit:.1f} °C for {duration} minutes."
        recommendation="Verify the independent calibrated temperature record, establish exposure duration and follow the site's approved Quality and product-disposition procedure."
        severity="High"; exposure=quantity
        evidence.update({"observed_temperature_c":observed,"configured_limit_c":cold_limit,"duration_minutes":duration})
    elif scenario_type == "combined":
        category="Cross-process operational risk"; title="Combined process and equipment risk event"
        description="The configured scenario combines a process deviation with equipment-condition and throughput abnormalities. The event demonstrates multi-signal correlation and potential downstream exposure."
        recommendation="Review the process and equipment evidence together, identify the associated batch and follow authorised Quality and Maintenance escalation workflows."
        severity="Critical"; exposure=quantity

    _insert_event(conn,severity,category,asset_id,batch_id,title,description,recommendation,exposure,evidence)
    conn.execute("UPDATE batches SET risk_status='Review required' WHERE batch_id=?",(batch_id,))
    state=conn.execute("SELECT step FROM simulation_state WHERE id=1").fetchone()
    conn.execute("UPDATE simulation_state SET step=?,scenario=? WHERE id=1",(int(state["step"])+duration,scenario_type))
    conn.commit(); conn.close()
    return {"batch_id":batch_id,"event_title":title,"severity":severity,"estimated_exposure_kg":exposure,
            "estimated_value":exposure*exposure_cost,"duration_minutes":duration,"factory_name":factory,"asset_name":asset["name"]}
