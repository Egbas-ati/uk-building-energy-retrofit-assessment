"""Run the default screening case and print headline KPIs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from building_energy.database import scenario_set
from building_energy.measures import pathway_optimiser
from building_energy.model import assess, default_property, overheating_risk

if __name__ == "__main__":
    prop = default_property()
    print("Baseline:", assess(prop))
    print("Heat loss W/K:", {k: round(v, 1) for k, v in prop.heat_loss_breakdown().items()})
    print("Overheating screening:", overheating_risk(prop))
    for name, p, heating, measures, capex in scenario_set(prop):
        r = assess(p, heating)
        print(f"{name}: bill £{r['annual_bill_gbp']:,}/yr, CO2e {r['co2e_kg']:,} kg/yr, "
              f"peak {r['peak_heat_load_kw']} kW, indicative band {r['indicative_band']}*")
    best = pathway_optimiser(prop, 20000)["best_within_budget"]
    print("Best £20k pathway:", best)
    print("*Indicative screening band only - not an EPC or RdSAP rating.")
