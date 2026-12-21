from datetime import datetime
import json
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dairyguard.engine import (ASSETS, SCENARIOS, acknowledge, advance, clear_events,
    get_events, get_state, init_db, query_df, reset_demo, resolve, set_scenario, telemetry_summary, run_configured_scenario)

st.set_page_config(page_title="VEYLORA | Operational Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
init_db()
# Seed the demonstration batches on a fresh deployment/database so the
# preset Command Centre -> Batch Genealogy walkthrough works immediately.
if int(query_df("SELECT COUNT(*) AS n FROM batches").iloc[0]["n"]) == 0:
    reset_demo()

st.markdown("""
<style>
.block-container {padding-top: 1.3rem; padding-bottom: 2rem;}
.dg-hero {background:linear-gradient(110deg,#10243a,#174b68); padding:22px 26px; border-radius:14px; color:white; margin-bottom:18px;}
.dg-hero h1 {color:white; margin:0; font-size:2.05rem;}
.dg-hero p {color:#d7e8f3; margin:5px 0 0 0; font-size:1rem;}
.small-muted {color:#7b8794;font-size:.82rem;}
[data-testid="stMetric"] {background:rgba(120,140,160,.08);padding:12px;border-radius:10px;}
</style>
<div class="dg-hero"><h1>VEYLORA</h1><p>Operational Intelligence Platform · Virtual factory and configurable risk simulation</p></div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("VEYLORA")
    st.caption("Operational intelligence demonstration")
    page = st.radio("Navigation", ["Command Centre", "Scenario Studio", "Virtual Factory", "Batch Genealogy", "Incident Investigation", "Loss & Impact", "About & Demo Guide"])
    st.divider()
    st.markdown("**Simulation controls**")
    scenario_label = st.selectbox("Inject scenario", list(SCENARIOS.values()), index=0)
    scenario = {v:k for k,v in SCENARIOS.items()}[scenario_label]
    set_scenario(scenario)
    if st.button("▶ Advance 1 simulation minute", use_container_width=True):
        advance(1, scenario); st.rerun()
    if st.button("⏩ Run 10 simulation minutes", use_container_width=True):
        advance(10, scenario); st.rerun()
    if st.button("Reset demonstration", use_container_width=True):
        reset_demo(); st.rerun()
    st.caption("All generated readings and events are synthetic. No physical factory or sensor is connected.")

state = get_state()
events = get_events()
telemetry = telemetry_summary()
batches = query_df("SELECT * FROM batches ORDER BY batch_id")
open_events = events[events["status"] == "Open"] if not events.empty else events

if page == "Scenario Studio":
    st.subheader("Scenario Studio")
    st.write("Configure a virtual production scenario with your own factory, process, batch, operating values and abnormal conditions. The same common input model can be reused across customer demonstrations. No plant connection is made.")
    st.info("All values entered here are simulation inputs. They are not validated plant limits, food-safety limits or equipment specifications.")
    scenario_options = {
        "process_deviation": "1 · Process parameter deviation",
        "equipment_condition": "2 · Equipment condition anomaly",
        "line_bottleneck": "3 · Production-line bottleneck",
        "cold_storage": "4 · Cold-storage excursion",
        "batch_exposure": "5 · Batch exposure / traceability review",
        "combined": "6 · Combined cross-process incident",
    }
    with st.form("scenario_studio_form"):
        st.markdown("### A. Customer and production context")
        c1,c2 = st.columns(2)
        factory_name = c1.text_input("Factory / site name", "Customer Demo Factory")
        production_line = c2.text_input("Production line", "Ice Cream Line 01")
        c3,c4,c5 = st.columns(3)
        product_name = c3.text_input("Product / SKU", "Vanilla Cup 100 ml")
        batch_id = c4.text_input("Batch / lot ID", "DEMO-BATCH-001")
        batch_quantity_kg = c5.number_input("Batch quantity (kg)", min_value=1.0, max_value=1000000.0, value=850.0, step=50.0)
        c1,c2,c3 = st.columns(3)
        duration_minutes = c1.number_input("Simulation duration (minutes)", min_value=1, max_value=120, value=10)
        baseline_output_per_min = c2.number_input("Baseline production rate (units/min)", min_value=0.0, value=110.0, step=5.0)
        unit_cost_per_kg = c3.number_input("Illustrative product value per kg (₹)", min_value=0.0, value=100.0, step=10.0)
        average_unit_weight_kg = st.number_input("Average finished-unit weight (kg)", min_value=0.001, max_value=100.0, value=0.1, step=0.01, help="Used only to convert a simulated unit-throughput gap into an illustrative kg exposure.")

        st.markdown("### B. Scenario selection")
        scenario_label = st.selectbox("Choose a scenario", list(scenario_options.values()))
        scenario_type = {v:k for k,v in scenario_options.items()}[scenario_label]
        c1,c2 = st.columns(2)
        asset_names = {a["asset_id"]: f"{a['name']} ({a['stage']})" for a in ASSETS}
        default_asset = {"process_deviation":"PAS-001","equipment_condition":"FRZ-001","line_bottleneck":"FIL-001","cold_storage":"CST-001","batch_exposure":"PAS-001","combined":"FRZ-001"}.get(scenario_type,"PAS-001")
        asset_id = c1.selectbox("Affected asset / process", list(asset_names), format_func=lambda x: asset_names[x], index=list(asset_names).index(default_asset))
        deviation_metric = c2.selectbox("Primary process signal", ["temperature", "pressure", "throughput"])

        st.markdown("### C. Common operating baseline and limits")
        c1,c2 = st.columns(2)
        nominal_temperature_c = c1.number_input("Baseline temperature (°C)", value=74.0, step=0.5)
        temperature_limit_c = c2.number_input("Temperature upper limit (°C)", value=77.0, step=0.5)
        c1,c2,c3 = st.columns(3)
        nominal_pressure_bar = c1.number_input("Baseline pressure (bar)", value=2.2, step=0.1)
        pressure_limit_bar = c2.number_input("Pressure upper limit (bar)", value=3.0, step=0.1)
        nominal_current_a = c3.number_input("Baseline motor current (A)", value=7.2, step=0.1)
        c1,c2,c3 = st.columns(3)
        current_limit_a = c1.number_input("Motor current limit (A)", value=9.5, step=0.1)
        nominal_vibration_mm_s = c2.number_input("Baseline vibration (mm/s)", value=2.4, step=0.1)
        vibration_limit_mm_s = c3.number_input("Vibration limit (mm/s)", value=4.0, step=0.1)
        st.markdown("### D. Scenario-specific inputs")
        actual_output_per_min = baseline_output_per_min
        deviation_value = 80.0
        cold_storage_limit_c = -18.0
        cold_excursion_c = 5.0
        current_excess = 0.8
        vibration_excess = 0.6
        equipment_temperature_rise_c = 2.0
        if scenario_type in ("process_deviation", "batch_exposure"):
            st.caption("Enter the process signal that deviates and the value to simulate. Compare it with the configured limit above.")
            deviation_value = st.number_input(f"Simulated {deviation_metric} reading", value=80.0 if deviation_metric == "temperature" else (3.5 if deviation_metric == "pressure" else 65.0), step=0.5)
        elif scenario_type == "equipment_condition":
            st.caption("Configure a multi-signal equipment anomaly. Current and vibration are raised above their limits during the simulation.")
            c1,c2,c3 = st.columns(3)
            current_excess = c1.number_input("Current increase above limit (A)", min_value=0.0, value=0.8, step=0.1)
            vibration_excess = c2.number_input("Vibration increase above limit (mm/s)", min_value=0.0, value=0.6, step=0.1)
            equipment_temperature_rise_c = c3.number_input("Equipment temperature rise (°C)", min_value=0.0, value=2.0, step=0.5)
        elif scenario_type == "line_bottleneck":
            actual_output_per_min = st.number_input("Actual downstream output (units/min)", min_value=0.0, value=65.0, step=5.0)
        elif scenario_type == "cold_storage":
            c1,c2 = st.columns(2)
            cold_storage_limit_c = c1.number_input("Cold-storage temperature limit (°C)", value=-18.0, step=0.5)
            cold_excursion_c = c2.number_input("Temperature excursion above limit (°C)", min_value=0.0, value=5.0, step=0.5)
        else:
            st.caption("Combined incident injects a process deviation, equipment condition anomaly and reduced output to demonstrate cross-process correlation.")
            c1,c2,c3 = st.columns(3)
            actual_output_per_min = c1.number_input("Actual output (units/min)", min_value=0.0, value=65.0, step=5.0)
            current_excess = c2.number_input("Current increase above limit (A)", min_value=0.0, value=0.8, step=0.1)
            vibration_excess = c3.number_input("Vibration increase above limit (mm/s)", min_value=0.0, value=0.6, step=0.1)
        submitted = st.form_submit_button("▶ Run configured scenario", use_container_width=True, type="primary")
    if submitted:
        if not factory_name.strip() or not production_line.strip() or not product_name.strip() or not batch_id.strip():
            st.error("Please enter the factory, production line, product and batch identifiers.")
        else:
            config = {"factory_name":factory_name,"production_line":production_line,"product_name":product_name,
                      "batch_id":batch_id,"batch_quantity_kg":batch_quantity_kg,"duration_minutes":duration_minutes,
                      "baseline_output_per_min":baseline_output_per_min,"unit_cost_per_kg":unit_cost_per_kg,"average_unit_weight_kg":average_unit_weight_kg,
                      "scenario_type":scenario_type,"asset_id":asset_id,"deviation_metric":deviation_metric,
                      "nominal_temperature_c":nominal_temperature_c,"temperature_limit_c":temperature_limit_c,
                      "deviation_value":deviation_value,"nominal_pressure_bar":nominal_pressure_bar,
                      "pressure_limit_bar":pressure_limit_bar,"nominal_current_a":nominal_current_a,
                      "current_limit_a":current_limit_a,"nominal_vibration_mm_s":nominal_vibration_mm_s,
                      "vibration_limit_mm_s":vibration_limit_mm_s,"actual_output_per_min":actual_output_per_min,
                      "cold_storage_limit_c":cold_storage_limit_c,"cold_excursion_c":cold_excursion_c,
                      "current_excess":current_excess,"vibration_excess":vibration_excess,
                      "equipment_temperature_rise_c":equipment_temperature_rise_c}
            result = run_configured_scenario(config)
            st.session_state["last_scenario_result"] = result
            st.session_state["last_scenario_config"] = config
            st.success("Configured scenario executed. Synthetic telemetry and an incident record have been generated.")
    if "last_scenario_result" in st.session_state:
        result = st.session_state["last_scenario_result"]
        st.markdown("### Latest simulation result")
        a,b,c,d = st.columns(4)
        a.metric("Event severity", result["severity"])
        b.metric("Affected batch", result["batch_id"])
        c.metric("Estimated exposure", f"{result['estimated_exposure_kg']:,.1f} kg")
        d.metric("Illustrative value exposure", f"₹{result['estimated_value']:,.0f}")
        st.write(f"**Detected event:** {result['event_title']} · **Asset:** {result['asset_name']} · **Site:** {result['factory_name']}")
        st.caption("Exposure is a configurable simulation estimate, not actual loss, measured savings or a product-safety determination.")
        st.markdown("### What to inspect next")
        st.write("Open Incident Investigation for evidence and operator workflow, Batch Genealogy for the affected lot, and Virtual Factory for generated telemetry.")
        st.download_button("Download this scenario configuration (JSON)", data=json.dumps(st.session_state.get("last_scenario_config", {}), indent=2), file_name="veylora_scenario_config.json", mime="application/json")

elif page == "Command Centre":
    st.subheader("Production command centre")
    st.caption(f"Virtual simulation step: {state['step']} · Active scenario: {SCENARIOS.get(state['scenario'], 'Normal production')} · Data origin: SIMULATED")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Virtual assets", len(ASSETS))
    c2.metric("Active batches", int((batches["status"] == "In Production").sum()) if not batches.empty else 0)
    c3.metric("Open risk events", len(open_events))
    c4.metric("Telemetry records", len(telemetry))
    st.markdown("### Factory process status")
    latest = query_df("SELECT t.* FROM telemetry t INNER JOIN (SELECT asset_id, MAX(id) mid FROM telemetry GROUP BY asset_id) x ON t.id=x.mid")
    if latest.empty:
        st.info("The virtual factory has not generated telemetry yet. Use the simulation controls in the sidebar to start the demonstration.")
    else:
        cols = st.columns(4)
        for i, asset in enumerate(ASSETS):
            row = latest[latest.asset_id == asset["asset_id"]]
            if row.empty: continue
            r = row.iloc[0]
            abnormal = (asset["asset_id"] == "PAS-001" and r.temperature_c > 77) or (asset["asset_id"] == "FRZ-001" and r.motor_current_a > 9.5) or (asset["asset_id"] == "FIL-001" and r.throughput_per_min < 70) or (asset["asset_id"] == "CST-001" and r.temperature_c > -12)
            with cols[i%4]:
                st.markdown(f"**{asset['name']}**")
                st.markdown("🔴 Risk indicator" if abnormal else "🟢 Normal")
                st.caption(f"{asset['stage']} · {r['batch_id']}")
                st.caption(f"Temp: {r['temperature_c']:.1f} °C · Output: {r['throughput_per_min']:.0f}/min")
    st.markdown("### Latest operational risk events")
    if events.empty: st.success("No risk events recorded. Run a non-normal scenario to demonstrate event detection.")
    else:
        show = events[["ts","severity","category","title","asset_id","batch_id","status"]].head(8).copy()
        show["ts"] = pd.to_datetime(show["ts"], errors="coerce").dt.strftime("%H:%M:%S")
        st.dataframe(show, use_container_width=True, hide_index=True)
    st.info("Demo note: thresholds are illustrative configuration values, not validated Dairy Day process limits.")

elif page == "Virtual Factory":
    st.subheader("Virtual factory and process telemetry")
    st.write("Eight simulated process assets generate time-stamped telemetry. Choose a scenario in the sidebar and advance the simulation to observe changes.")
    if telemetry.empty:
        st.warning("No telemetry yet. Advance the simulation from the sidebar.")
    else:
        stages = st.multiselect("Process stages", sorted(telemetry.stage.unique()), default=sorted(telemetry.stage.unique()))
        filtered = telemetry[telemetry.stage.isin(stages)].copy()
        metric = st.selectbox("Telemetry signal", ["temperature_c","motor_current_a","vibration_mm_s","throughput_per_min","pressure_bar"])
        fig = px.line(filtered.sort_values("id"), x="id", y=metric, color="stage", markers=True, title=f"Simulated {metric.replace('_',' ').title()} trend")
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("### Latest readings by asset")
        latest = query_df("SELECT t.* FROM telemetry t INNER JOIN (SELECT asset_id, MAX(id) mid FROM telemetry GROUP BY asset_id) x ON t.id=x.mid")
        st.dataframe(latest[["asset_id","stage","batch_id","temperature_c","pressure_bar","motor_current_a","vibration_mm_s","throughput_per_min","data_origin"]], use_container_width=True, hide_index=True)
    st.markdown("### Process sequence")
    st.write("Mixing → Pasteurisation → Homogenisation → Ageing → Freezing → Packaging → Hardening → Cold Storage")

elif page == "Batch Genealogy":
    st.subheader("Batch genealogy and exposure review")
    st.caption("Synthetic batch records used to demonstrate traceability and risk association.")
    st.dataframe(batches, use_container_width=True, hide_index=True)
    selected = st.selectbox("Select batch", batches.batch_id.tolist() if not batches.empty else ["No batch"])
    if not batches.empty:
        batch = batches[batches.batch_id == selected].iloc[0]
        st.markdown(f"### {batch['product']} · {selected}")
        st.metric("Nominal batch quantity", f"{batch['quantity_kg']:,.0f} kg")
        related = events[events.batch_id == selected] if not events.empty else events
        if related.empty: st.success("No risk event is currently associated with this batch.")
        else:
            st.warning(f"{len(related)} risk event(s) associated with this batch. This is an investigation signal, not a product-safety verdict.")
            st.dataframe(related[["ts","severity","title","description","estimated_exposure_kg","status"]], use_container_width=True, hide_index=True)

elif page == "Incident Investigation":
    st.subheader("Incident investigation and operator workflow")
    if events.empty:
        st.info("No incidents yet. Inject one of the scenarios from the sidebar.")
    else:
        for _, ev in events.iterrows():
            with st.expander(f"{ev['severity']} · {ev['title']} · {ev['event_id']} · {ev['status']}", expanded=(ev['status']=="Open")):
                st.write(ev["description"])
                st.markdown("**Recommended operator action**")
                st.write(ev["recommendation"])
                st.write(f"Asset: {ev['asset_id']} · Batch: {ev['batch_id']} · Estimated exposure: {ev['estimated_exposure_kg']:.0f} kg")
                try: st.json(json.loads(ev["evidence"]))
                except Exception: st.code(ev["evidence"])
                a,b = st.columns(2)
                with a:
                    if ev["status"] == "Open" and st.button("Acknowledge", key=f"ack_{ev['event_id']}"):
                        acknowledge(ev["event_id"]); st.rerun()
                with b:
                    if ev["status"] != "Resolved" and st.button("Mark resolved", key=f"res_{ev['event_id']}"):
                        resolve(ev["event_id"]); st.rerun()
    st.caption("Acknowledgement and resolution are demonstration workflow states; no plant control action is performed.")

elif page == "Loss & Impact":
    st.subheader("Production loss and impact assessment")
    st.caption("Exposure figures are configurable synthetic estimates, not actual Dairy Day losses or promised savings.")
    if events.empty:
        st.info("Generate an incident scenario to populate the impact assessment.")
    else:
        exposure = events.groupby("category", as_index=False)["estimated_exposure_kg"].sum().sort_values("estimated_exposure_kg", ascending=False)
        total = float(events["estimated_exposure_kg"].sum())
        a,b,c = st.columns(3)
        a.metric("Estimated exposure", f"{total:,.0f} kg")
        b.metric("Events recorded", len(events))
        c.metric("Unresolved events", int((events.status != "Resolved").sum()))
        fig = px.bar(exposure, x="category", y="estimated_exposure_kg", title="Illustrative exposure by risk category", labels={"estimated_exposure_kg":"Estimated exposure (kg)","category":"Risk category"})
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("### Event-level exposure")
        st.dataframe(events[["title","category","batch_id","estimated_exposure_kg","status"]], use_container_width=True, hide_index=True)
        st.markdown("**How to interpret this estimate**")
        st.write("The prototype uses scenario-configured exposure quantities to show how the platform could prioritise incidents. A production deployment should calculate exposure from actual batch quantities, process history, validated rules and customer-approved cost assumptions.")

else:
    st.subheader("About VEYLORA Virtual")
    st.markdown("""
    **Purpose:** Demonstrate how an industrial intelligence layer can correlate equipment conditions, process parameters, production flow and batch genealogy in an ice-cream manufacturing environment.

    **What is real in this prototype:** The application logic, simulation engine, event detection, SQLite persistence, visualisation and operator workflow.

    **What is simulated:** All sensor measurements, factory assets, batches, operating conditions and exposure estimates. There is no connection to a physical factory, PLC, SCADA, MES or ERP system.

    **Safety boundary:** VEYLORA Virtual is advisory only. It does not control equipment, certify food safety, release batches or replace validated HACCP/quality procedures.
    """)
    st.markdown("### Suggested customer demo")
    st.markdown("""
    1. Open Scenario Studio and enter a customer/site, line, SKU and batch identifier.
    2. Select one of the six scenarios and enter the customer's demonstration values and limits.
    3. Run the configured simulation and inspect the generated telemetry.
    4. Open Batch Genealogy and Incident Investigation to inspect the affected lot and evidence.
    5. Download the scenario configuration JSON so the same inputs can be replayed later.
    6. Repeat with equipment, bottleneck, cold-storage or combined scenarios.
    """)
    st.markdown("### Proposed integration path")
    st.markdown("For a future pilot, approved read-only data adapters could ingest signals from existing PLC/SCADA systems, OPC UA or Modbus gateways, MES/ERP batch records and refrigeration monitoring systems. This prototype does not implement or claim those live integrations.")

st.divider()
st.caption("VEYLORA Virtual · Demonstration software · All factory telemetry and scenario data are synthetic")
