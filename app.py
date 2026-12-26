"""Streamlit dashboard: UK Building Energy & Retrofit Assessment Toolkit.

Run: streamlit run app.py
Screening only - not an EPC, RdSAP, SAP, SBEM/BRUKL or MCS design.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import pandas as pd
import streamlit as st

from building_energy import config, visualisation as viz
from building_energy.database import FABRIC_PACKAGE, build_database, named_queries, run_query, scenario_set
from building_energy.heating import CHECKLIST, emitter_summary, heating_comparison
from building_energy.measures import MEASURES, apply_measures, measure_impacts, pathway_optimiser
from building_energy.model import assess, default_property, overheating_risk, room_heat_losses, uncertainty
from building_energy.reporting import write_excel, write_pdf
from building_energy.sbem import assess_zone, default_zones

st.set_page_config(page_title="UK Building Energy & Retrofit Assessment", layout="wide")
ROOT = Path(__file__).parent
hero = ROOT / "assets" / "building_energy_hero.jpg"
if hero.exists():
    st.image(str(hero), use_container_width=True)
st.title("UK Building Energy & Retrofit Assessment Toolkit")
st.caption("RdSAP/SBEM-aware screening, room-by-room heat loss, fabric-first retrofit "
           "pathways and low-carbon heating assessment. Illustrative render above - "
           "not a real property. **Not an EPC, RdSAP, SAP, SBEM/BRUKL, MCS design "
           "or compliance calculation.**")

prop = default_property()
with st.sidebar:
    st.header("Property (screening inputs)")
    prop.floor_area_m2 = st.number_input("Floor area (m2)", 30.0, 400.0, prop.floor_area_m2)
    prop.air_changes_per_hour = st.slider("Air changes per hour", 0.2, 2.0, prop.air_changes_per_hour, 0.05)
    prop.thermal_bridging_y = st.slider("Thermal bridging y-value (W/m2K)", 0.0, 0.25, prop.thermal_bridging_y, 0.01)
    wall_u = st.slider("Wall U-value (W/m2K)", 0.1, 2.2, 1.5, 0.05)
    for e in prop.elements:
        if e.kind == "wall":
            e.u_value = wall_u
    budget = st.slider("Pathway budget (£)", 2000, 60000, 20000, 1000)
    flow_c = st.slider("Heat-pump flow temperature (C)", 35, 65, 45)

base = assess(prop)
cols = st.columns(5)
cols[0].metric("Heat-loss coefficient", f"{base['heat_loss_coefficient_wk']} W/K")
cols[1].metric("Peak heat load", f"{base['peak_heat_load_kw']} kW")
cols[2].metric("Annual bill", f"£{base['annual_bill_gbp']:,}")
cols[3].metric("CO2e", f"{base['co2e_kg']:,} kg/yr")
cols[4].metric("Indicative band*", f"{base['indicative_band']} ({base['indicative_score']})")
st.caption("*Indicative screening band only - not an EPC or RdSAP rating. "
           f"Overheating screening: {overheating_risk(prop)['risk_level']} risk.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["Heat loss & rooms", "Fabric pathway", "Heating options",
     "SBEM-style zones", "Uncertainty", "SQL explorer & downloads"])

with tab1:
    st.plotly_chart(viz.heat_loss_waterfall(prop.heat_loss_breakdown()), use_container_width=True)
    rooms = room_heat_losses(prop)
    st.dataframe(pd.DataFrame(rooms), use_container_width=True)
    st.plotly_chart(viz.room_chart(rooms), use_container_width=True)
    st.write("Evidence levels:", {e.name: e.evidence.value for e in prop.elements})
    fabric = apply_measures(prop, FABRIC_PACKAGE)
    st.plotly_chart(viz.monthly_heat(config.MONTHS, prop.monthly_space_heat_kwh(),
                                     fabric.monthly_space_heat_kwh()),
                    use_container_width=True)

with tab2:
    st.dataframe(pd.DataFrame(measure_impacts(prop)), use_container_width=True)
    pathway = pathway_optimiser(prop, budget_gbp=budget)
    best = pathway["best_within_budget"]
    st.subheader(f"Best pathway within £{budget:,} (carbon objective, ASHP heating)")
    st.write(f"Measures: {', '.join(best['measures']) or 'none'} | "
             f"cost £{best['cost_gbp']:,.0f} | carbon saving "
             f"{best['carbon_saving_kg_yr']:,} kg/yr | bill £{best['annual_bill_gbp']:,}/yr | "
             f"peak {best['peak_heat_load_kw']} kW | indicative band {best['indicative_band']}*")
    st.plotly_chart(viz.pareto_chart(pathway["pareto_frontier"]), use_container_width=True)
    scenarios = []
    for name, p, heating, measures, capex in scenario_set(prop):
        r = assess(p, heating); r["scenario"] = name; r["capex_gbp"] = capex
        scenarios.append(r)
    st.plotly_chart(viz.scenario_chart(scenarios), use_container_width=True)
    st.dataframe(pd.DataFrame(scenarios), use_container_width=True)

with tab3:
    fabric = apply_measures(prop, FABRIC_PACKAGE)
    st.write(f"After fabric-first package: peak load {fabric.peak_heat_load_kw():.2f} kW "
             f"(baseline {prop.peak_heat_load_kw():.2f} kW). Size heating after fabric.")
    st.dataframe(pd.DataFrame(heating_comparison(fabric, flow_c=flow_c)),
                 use_container_width=True)
    em = emitter_summary(prop)
    st.write(f"Rooms meeting peak load at 45 C flow (baseline fabric): "
             f"{em['rooms_ok_at_45c']}/{em['rooms_total']}. "
             f"Upgrade likely: {', '.join(em['rooms_needing_upgrade_45c']) or 'none'}")
    st.subheader("Heat-pump readiness checklist")
    for item in CHECKLIST:
        st.write(f"- {item}")

with tab4:
    st.caption("BER/TER-style screening intensities only - not SBEM/BRUKL or compliance.")
    st.dataframe(pd.DataFrame([assess_zone(z) for z in default_zones()]),
                 use_container_width=True)

with tab5:
    st.write("Monte Carlo over U-values, airtightness, SCOP and tariffs (ASHP, baseline fabric):")
    st.dataframe(pd.DataFrame(uncertainty(prop)).T, use_container_width=True)

with tab6:
    db = ROOT / "building_energy.db"
    if st.button("Build SQLite database"):
        st.write(build_database(db, prop))
    if db.exists():
        queries = named_queries()
        choice = st.selectbox("Analyst query", [q for q, _ in queries])
        sql = dict(queries)[choice]
        st.code(sql, language="sql")
        cols_q, rows = run_query(db, sql)
        st.dataframe(pd.DataFrame(rows, columns=cols_q), use_container_width=True)
    if st.button("Generate PDF and Excel reports"):
        pdf = write_pdf(ROOT / "building_energy_retrofit_report.pdf", prop)
        xlsx = write_excel(ROOT / "building_energy_retrofit_report.xlsx", prop)
        st.download_button("Download PDF", pdf.read_bytes(), pdf.name)
        st.download_button("Download Excel", xlsx.read_bytes(), xlsx.name)
