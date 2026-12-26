"""Low-carbon heating screening, sized from calculated heat loss.

Screening only: not an MCS design. Emitter, cylinder, noise, planning,
DNO and electrical-capacity checks are surfaced as a checklist.
"""
from __future__ import annotations

import math

from . import config
from .model import Property, assess, room_heat_losses


def scop_at_flow_temp(flow_c: float, base_scop_45: float = 3.2) -> float:
    """Screening SCOP sensitivity: roughly -2.2% per degree of flow temp."""
    return round(base_scop_45 * (1 - 0.022 * (flow_c - 45)), 2)


def size_heat_pump_kw(peak_kw: float, margin: float = 1.10) -> float:
    """Indicative nominal size: peak x margin, rounded up to 0.5 kW steps."""
    return math.ceil(peak_kw * margin * 2) / 2


OPTIONS = [
    # id, name, capex mid GBP, grant eligible
    ("gas_boiler", "Existing gas boiler (baseline)", 0, False),
    ("ashp", "Air-source heat pump", 12500, True),
    ("gshp", "Ground-source heat pump (screening)", 24000, True),
    ("hybrid", "Hybrid heat pump + boiler", 11000, False),
    ("district", "District heat connection (readiness)", 6000, False),
    ("storage", "Electric storage / direct electric", 4500, False),
]

CHECKLIST = [
    "Room-by-room heat loss verified on survey (not age-band defaults)",
    "Emitter output checked at design flow temperature (45 C or lower preferred)",
    "Hot-water cylinder space, capacity and legionella cycle confirmed",
    "Outdoor unit location: noise assessment, permitted-development limits, neighbour distance",
    "DNO notification / G98-G99 and consumer-unit capacity checked",
    "Pipework diameters, primary circuit volume and buffer/volumiser need assessed",
    "Fabric and ventilation/moisture risks resolved before or alongside install",
    "Grant eligibility (e.g. Boiler Upgrade Scheme) confirmed with installer - not assumed",
]


def heating_comparison(prop: Property, flow_c: float = 45.0,
                       grant_gbp: float = config.BUS_GRANT_GBP) -> list:
    peak = prop.peak_heat_load_kw()
    rows = []
    for oid, name, capex, grant_eligible in OPTIONS:
        scop = None
        if oid == "ashp":
            scop = scop_at_flow_temp(flow_c, 3.2)
        elif oid == "gshp":
            scop = scop_at_flow_temp(flow_c, 3.8)
        elif oid == "hybrid":
            scop = scop_at_flow_temp(flow_c + 5, 3.2)
        r = assess(prop, oid, scop=scop)
        grant = grant_gbp if grant_eligible else 0
        rows.append({
            "id": oid, "option": name,
            "indicative_size_kw": size_heat_pump_kw(peak) if oid in ("ashp", "gshp", "hybrid") else round(peak, 1),
            "flow_temp_c": flow_c if oid in ("ashp", "gshp", "hybrid") else None,
            "scop_screening": scop,
            "capex_gbp": capex, "grant_assumed_gbp": grant,
            "net_capex_gbp": capex - grant,
            "annual_bill_gbp": r["annual_bill_gbp"], "co2e_kg": r["co2e_kg"],
            "indicative_band": r["indicative_band"],
        })
    base = rows[0]
    for r in rows:
        saving = base["annual_bill_gbp"] - r["annual_bill_gbp"]
        r["bill_saving_vs_gas_gbp_yr"] = saving
        r["carbon_saving_vs_gas_kg_yr"] = base["co2e_kg"] - r["co2e_kg"]
        r["simple_payback_years"] = (round(r["net_capex_gbp"] / saving, 1)
                                     if saving > 0 and r["net_capex_gbp"] > 0 else None)
    return rows


def emitter_summary(prop: Property) -> dict:
    rooms = room_heat_losses(prop)
    return {
        "rooms_total": len(rooms),
        "rooms_ok_at_45c": sum(1 for r in rooms if r["emitter_ok_45c"]),
        "rooms_needing_upgrade_45c": [r["room"] for r in rooms if not r["emitter_ok_45c"]],
        "total_peak_kw_rooms": round(sum(r["peak_kw"] for r in rooms), 2),
        "checklist": CHECKLIST,
    }
