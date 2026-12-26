"""Fabric-first measures library and retrofit pathway optimiser.

Costs are screening ranges for a typical UK semi-detached house, not
quotations. Sequencing follows fabric-first / whole-house retrofit
practice: repair and ventilation strategy before or alongside insulation,
heating sized after fabric work.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

from .model import Property, assess


@dataclass(frozen=True)
class Measure:
    id: str
    name: str
    sequence: int  # fabric-first order
    cost_low_gbp: float
    cost_high_gbp: float
    disruption: str  # low / medium / high
    lifetime_years: int
    embodied_co2e_kg: float
    risk_flags: tuple = ()
    description: str = ""

    @property
    def cost_mid_gbp(self) -> float:
        return (self.cost_low_gbp + self.cost_high_gbp) / 2


MEASURES = [
    Measure("loft_insulation", "Loft insulation to 300 mm", 2, 700, 1400, "low", 40, 180,
            ("Maintain eaves ventilation; check roof leaks first",),
            "Top up loft insulation; roof U-value 0.35 -> 0.13 W/m2K."),
    Measure("cavity_wall_fill", "Cavity wall insulation", 3, 1200, 2600, "low", 40, 420,
            ("Survey cavity condition and exposure zone; not for defective masonry",),
            "Fill cavity; wall U-value 1.50 -> 0.55 W/m2K."),
    Measure("external_wall_insulation", "External wall insulation (EWI)", 4, 9000, 15000, "high", 40, 2600,
            ("Moisture detailing at reveals/sills; planning and boundary checks",),
            "EWI over filled cavity; wall U-value -> 0.30 W/m2K."),
    Measure("floor_insulation", "Suspended floor insulation", 3, 1800, 3600, "medium", 40, 350,
            ("Keep sub-floor ventilation; check joist condition and damp",),
            "Insulate between joists; floor U-value 0.65 -> 0.25 W/m2K."),
    Measure("glazing_upgrade", "Glazing upgrade (low-e double/triple)", 5, 4500, 8000, "medium", 30, 900,
            ("Trickle ventilation / Part F background ventilation must be maintained",),
            "Window U-value 2.80 -> 1.30 W/m2K."),
    Measure("draught_proofing", "Draught proofing & airtightness", 2, 300, 900, "low", 15, 40,
            ("Do not seal without a ventilation strategy (Part F)",),
            "Air changes 0.90 -> 0.60 ach."),
    Measure("mvhr", "MVHR ventilation", 6, 4500, 7500, "high", 20, 650,
            ("Airtightness target needed; filter maintenance; condensate route",),
            "Mechanical ventilation with 85% heat recovery at 0.55 ach."),
    Measure("heating_controls", "Smart heating controls & zoning", 2, 350, 900, "low", 15, 30,
            (), "Weather compensation / load compensation and zoning; 8% demand saving."),
    Measure("door_upgrade", "Insulated external doors", 5, 1200, 2400, "low", 30, 220,
            (), "Door U-value 2.20 -> 1.20 W/m2K."),
    Measure("solar_pv", "Rooftop solar PV 3.5 kWp", 7, 5500, 7500, "medium", 25, 1400,
            ("Roof condition, DNO notification (G98/G99), shading survey",),
            "Adds 3.5 kWp PV after fabric measures."),
]
MEASURE_BY_ID = {m.id: m for m in MEASURES}


def apply_measures(prop: Property, measure_ids) -> Property:
    """Return a new Property with measures applied in fabric-first order."""
    p = prop.clone()
    unknown = [i for i in measure_ids if i not in MEASURE_BY_ID]
    if unknown:
        raise ValueError(f"Unknown measure(s): {unknown}")
    ordered = sorted(measure_ids, key=lambda i: MEASURE_BY_ID[i].sequence)
    for mid in ordered:
        if mid == "loft_insulation":
            _set_u(p, "roof", 0.13)
        elif mid == "cavity_wall_fill":
            _set_u(p, "wall", 0.55)
        elif mid == "external_wall_insulation":
            _set_u(p, "wall", 0.30)
        elif mid == "floor_insulation":
            _set_u(p, "floor", 0.25)
        elif mid == "glazing_upgrade":
            _set_u(p, "window", 1.30)
        elif mid == "door_upgrade":
            _set_u(p, "door", 1.20)
        elif mid == "draught_proofing":
            p.air_changes_per_hour = min(p.air_changes_per_hour, 0.60)
        elif mid == "mvhr":
            p.air_changes_per_hour = min(p.air_changes_per_hour, 0.55)
            p.mvhr_efficiency = 0.85
        elif mid == "heating_controls":
            p.controls_factor *= 0.92
        elif mid == "solar_pv":
            p.solar_pv_kwp += 3.5
        else:
            raise ValueError(f"Unknown measure: {mid}")
    return p


def _set_u(prop: Property, kind: str, u: float) -> None:
    for e in prop.elements:
        if e.kind == kind:
            e.u_value = min(e.u_value, u)


def measure_impacts(prop: Property, heating: str = "gas_boiler") -> list:
    """Standalone impact of each measure versus the current property."""
    base = assess(prop, heating)
    rows = []
    for m in MEASURES:
        r = assess(apply_measures(prop, [m.id]), heating)
        saving = base["annual_bill_gbp"] - r["annual_bill_gbp"]
        carbon = base["co2e_kg"] - r["co2e_kg"]
        rows.append({
            "id": m.id, "measure": m.name, "sequence": m.sequence,
            "cost_mid_gbp": m.cost_mid_gbp, "disruption": m.disruption,
            "bill_saving_gbp_yr": saving, "carbon_saving_kg_yr": carbon,
            "peak_load_kw_after": r["peak_heat_load_kw"],
            "simple_payback_years": round(m.cost_mid_gbp / saving, 1) if saving > 0 else None,
            "gbp_per_tonne_co2e_yr": round(m.cost_mid_gbp / (carbon / 1000)) if carbon > 0 else None,
            "embodied_co2e_kg": m.embodied_co2e_kg,
            "risk_flags": "; ".join(m.risk_flags),
        })
    return sorted(rows, key=lambda r: r["sequence"])


def pathway_optimiser(prop: Property, budget_gbp: float = 20000,
                      heating: str = "ashp", objective: str = "carbon") -> dict:
    """Enumerate measure subsets (2^10) and return greedy + Pareto results.

    Objective: maximise annual carbon saving (or bill saving) within budget.
    Heating is held constant so fabric/PV choices are compared fairly;
    run with heating='gas_boiler' to see pre-heat-pump economics.
    """
    base = assess(prop, heating)
    ids = [m.id for m in MEASURES]
    evaluated = []
    for n in range(len(ids) + 1):
        for combo in itertools.combinations(ids, n):
            cost = sum(MEASURE_BY_ID[i].cost_mid_gbp for i in combo)
            if cost > budget_gbp:
                continue
            r = assess(apply_measures(prop, combo), heating)
            evaluated.append({
                "measures": list(combo), "cost_gbp": cost,
                "annual_bill_gbp": r["annual_bill_gbp"],
                "bill_saving_gbp_yr": base["annual_bill_gbp"] - r["annual_bill_gbp"],
                "co2e_kg": r["co2e_kg"],
                "carbon_saving_kg_yr": base["co2e_kg"] - r["co2e_kg"],
                "peak_heat_load_kw": r["peak_heat_load_kw"],
                "indicative_band": r["indicative_band"],
                "indicative_score": r["indicative_score"],
            })
    key = "carbon_saving_kg_yr" if objective == "carbon" else "bill_saving_gbp_yr"
    best = max(evaluated, key=lambda e: e[key])
    # Pareto frontier: cost vs carbon saving (non-dominated)
    frontier = []
    for e in sorted(evaluated, key=lambda e: (e["cost_gbp"], -e["carbon_saving_kg_yr"])):
        if not frontier or e["carbon_saving_kg_yr"] > frontier[-1]["carbon_saving_kg_yr"]:
            frontier.append(e)
    # Greedy by carbon saved per pound, respecting sequence order in output
    greedy, spent = [], 0.0
    impacts = {r["id"]: r for r in measure_impacts(prop, heating)}
    ranked = sorted(ids, key=lambda i: -(impacts[i]["carbon_saving_kg_yr"]
                                         / MEASURE_BY_ID[i].cost_mid_gbp))
    for i in ranked:
        c = MEASURE_BY_ID[i].cost_mid_gbp
        if spent + c <= budget_gbp and impacts[i]["carbon_saving_kg_yr"] > 0:
            greedy.append(i); spent += c
    greedy_result = next(e for e in evaluated if set(e["measures"]) == set(greedy))
    return {"budget_gbp": budget_gbp, "heating": heating, "objective": objective,
            "baseline": base, "best_within_budget": best,
            "greedy_pathway": greedy_result, "pareto_frontier": frontier,
            "subsets_evaluated": len(evaluated)}
