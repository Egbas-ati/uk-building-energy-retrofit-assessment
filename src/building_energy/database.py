"""SQLite ETL: properties, elements, rooms, measures, scenarios, zones."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .heating import heating_comparison
from .measures import MEASURES, apply_measures
from .model import Property, assess, default_property, room_heat_losses
from .sbem import assess_zone, default_zones

ROOT = Path(__file__).resolve().parents[2]
FABRIC_PACKAGE = ["loft_insulation", "cavity_wall_fill", "floor_insulation",
                  "draught_proofing", "heating_controls"]
DEEP_PACKAGE = FABRIC_PACKAGE + ["external_wall_insulation", "glazing_upgrade",
                                 "door_upgrade", "mvhr", "solar_pv"]


def scenario_set(prop: Property) -> list:
    """Named scenarios shared by dashboard, reports, SQL and Power BI."""
    fabric = apply_measures(prop, FABRIC_PACKAGE)
    deep = apply_measures(prop, DEEP_PACKAGE)
    def cost(ids):
        from .measures import MEASURE_BY_ID
        return sum(MEASURE_BY_ID[i].cost_mid_gbp for i in ids)
    return [
        ("Baseline (gas boiler)", prop, "gas_boiler", [], 0),
        ("Fabric-first package (gas)", fabric, "gas_boiler", FABRIC_PACKAGE, cost(FABRIC_PACKAGE)),
        ("Fabric-first + ASHP", fabric, "ashp", FABRIC_PACKAGE, cost(FABRIC_PACKAGE) + 12500 - 7500),
        ("Deep retrofit + ASHP + PV", deep, "ashp", DEEP_PACKAGE, cost(DEEP_PACKAGE) + 12500 - 7500),
        ("ASHP only (no fabric)", prop, "ashp", [], 12500 - 7500),
    ]


def build_database(db_path: str | Path, prop: Property | None = None) -> dict:
    prop = prop or default_property()
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    con.execute("INSERT INTO dim_property VALUES (1,?,?,?,?,?,?,?,?,?)",
                (prop.name, prop.archetype, prop.age_band, prop.region,
                 prop.floor_area_m2, prop.volume_m3, prop.air_changes_per_hour,
                 prop.ach_evidence.value, prop.thermal_bridging_y))
    for i, e in enumerate(prop.elements, 1):
        con.execute("INSERT INTO dim_element VALUES (?,?,?,?,?,?,?,?,?)",
                    (i, 1, e.name, e.kind, e.area_m2, e.u_value,
                     e.evidence.value, e.construction, round(e.heat_loss_wk, 1)))
    for i, r in enumerate(room_heat_losses(prop), 1):
        con.execute("INSERT INTO dim_room VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (i, 1, r["room"], r["floor_area_m2"], r["design_temp_c"],
                     r["heat_loss_wk"], r["peak_kw"], r["radiator_rated_kw_dt50"],
                     r["radiator_kw_45_35"], int(r["emitter_ok_45c"])))
    for m in MEASURES:
        con.execute("INSERT INTO dim_measure VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (m.id, m.name, m.sequence, m.cost_low_gbp, m.cost_high_gbp,
                     m.cost_mid_gbp, m.disruption, m.lifetime_years,
                     m.embodied_co2e_kg, "; ".join(m.risk_flags), m.description))
    scenarios = scenario_set(prop)
    # Rename deep scenario label used by SQL Q8
    for sid, (name, p, heating, measures, capex) in enumerate(scenarios, 1):
        label = "Fabric-first + ASHP + PV" if name.startswith("Deep") else name
        r = assess(p, heating)
        con.execute("INSERT INTO fact_scenario VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (sid, 1, label, heating, ",".join(measures),
                     r["heat_loss_coefficient_wk"], r["peak_heat_load_kw"],
                     r["space_heat_kwh"], r["gas_kwh"], r["electricity_kwh"],
                     r["annual_bill_gbp"], r["co2e_kg"], r["primary_energy_kwh_m2"],
                     r["indicative_score"], r["indicative_band"], capex))
        from .config import MONTHS
        for mi, (month, kwh) in enumerate(zip(MONTHS, p.monthly_space_heat_kwh()), 1):
            con.execute("INSERT INTO fact_monthly VALUES (?,?,?,?)",
                        (sid, month, mi, round(kwh)))
    for zid, z in enumerate(default_zones(), 1):
        r = assess_zone(z)
        con.execute("INSERT INTO fact_zone VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (zid, r["zone"], r["activity"], r["floor_area_m2"], r["hvac"],
                     r["gas_kwh"], r["electricity_kwh"], r["energy_use_kwh_m2"],
                     r["ber_style_kgco2_m2"], r["ter_style_kgco2_m2"],
                     r["ber_ter_ratio"], r["primary_energy_kwh_m2"]))
    con.commit()
    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ["dim_element", "dim_room", "dim_measure",
                        "fact_scenario", "fact_monthly", "fact_zone"]}
    con.close()
    return counts


def named_queries() -> list:
    text = (ROOT / "sql" / "queries.sql").read_text()
    queries, current, sql = [], None, []
    for line in text.splitlines():
        if line.startswith("-- Q"):
            if current:
                queries.append((current, "\n".join(sql).strip()))
            current, sql = line[3:].strip(), []
        elif current and not line.startswith("--"):
            sql.append(line)
    if current:
        queries.append((current, "\n".join(sql).strip()))
    return [(q, s.rstrip(";")) for q, s in queries if s.strip()]


def run_query(db_path, sql: str):
    con = sqlite3.connect(db_path)
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    con.close()
    return cols, rows
