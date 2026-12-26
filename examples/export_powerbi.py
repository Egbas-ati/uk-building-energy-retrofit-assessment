"""Export Power BI-ready CSV star schema to sample_data/powerbi/."""
import csv
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from building_energy.database import scenario_set
from building_energy.measures import MEASURES, measure_impacts
from building_energy.model import assess, default_property, room_heat_losses
from building_energy.sbem import assess_zone, default_zones

OUT = ROOT / "sample_data" / "powerbi"

def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(name, len(rows))

if __name__ == "__main__":
    prop = default_property()
    write("dim_property.csv", [{"property_id": 1, "name": prop.name,
        "archetype": prop.archetype, "age_band": prop.age_band, "region": prop.region,
        "floor_area_m2": prop.floor_area_m2}])
    write("dim_element.csv", [{"element": e.name, "kind": e.kind, "area_m2": e.area_m2,
        "u_value": e.u_value, "evidence": e.evidence.value,
        "heat_loss_wk": round(e.heat_loss_wk, 1)} for e in prop.elements])
    write("dim_room.csv", room_heat_losses(prop))
    write("dim_measure.csv", measure_impacts(prop))
    scenarios = []
    for name, p, heating, measures, capex in scenario_set(prop):
        r = assess(p, heating)
        scenarios.append({"scenario": name, "heating": heating, "capex_gbp": capex,
            "peak_heat_load_kw": r["peak_heat_load_kw"], "annual_bill_gbp": r["annual_bill_gbp"],
            "co2e_kg": r["co2e_kg"], "gas_kwh": r["gas_kwh"],
            "electricity_kwh": r["electricity_kwh"],
            "primary_energy_kwh_m2": r["primary_energy_kwh_m2"],
            "indicative_score": r["indicative_score"], "indicative_band": r["indicative_band"]})
    write("fact_scenario.csv", scenarios)
    monthly = []
    for name, p, heating, measures, capex in scenario_set(prop):
        from building_energy.config import MONTHS
        for i, (m, kwh) in enumerate(zip(MONTHS, p.monthly_space_heat_kwh()), 1):
            monthly.append({"scenario": name, "month": m, "month_index": i,
                            "space_heat_kwh": round(kwh)})
    write("fact_monthly.csv", monthly)
    write("fact_zone.csv", [{k: v for k, v in assess_zone(z).items() if k != "caveat"}
                            for z in default_zones()])
