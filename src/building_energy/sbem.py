"""Non-domestic SBEM-AWARE zone screening.

Produces BER/TER-STYLE indicative intensities for early design
conversations. It is not SBEM, not iSBEM, not BRUKL output and cannot
demonstrate Part L compliance or produce a non-domestic EPC.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import config

# Screening activity assumptions (editable): heating demand intensity and
# internal gains vary by activity; values are illustrative, not NCM data.
ACTIVITIES = {
    "office": {"heating_kwh_m2": 55, "cooling_kwh_m2": 12, "dhw_kwh_m2": 4,
               "lighting_w_m2": 9, "equipment_w_m2": 12, "hours": 2600},
    "retail": {"heating_kwh_m2": 65, "cooling_kwh_m2": 18, "dhw_kwh_m2": 3,
               "lighting_w_m2": 14, "equipment_w_m2": 8, "hours": 3400},
    "school": {"heating_kwh_m2": 70, "cooling_kwh_m2": 2, "dhw_kwh_m2": 8,
               "lighting_w_m2": 8, "equipment_w_m2": 6, "hours": 1900},
    "warehouse": {"heating_kwh_m2": 45, "cooling_kwh_m2": 0, "dhw_kwh_m2": 2,
                  "lighting_w_m2": 6, "equipment_w_m2": 4, "hours": 3000},
    "restaurant": {"heating_kwh_m2": 90, "cooling_kwh_m2": 25, "dhw_kwh_m2": 45,
                   "lighting_w_m2": 12, "equipment_w_m2": 20, "hours": 3600},
}


@dataclass
class Zone:
    name: str = "Office floor"
    activity: str = "office"
    floor_area_m2: float = 500.0
    hvac: str = "gas_boiler_radiators"  # or vrf_heat_pump, ashp_underfloor
    heating_efficiency: float = 0.88
    cooling_eer: float = 3.0
    lighting_w_m2: float | None = None  # None = activity default
    lighting_control_factor: float = 0.9  # daylight/occupancy controls
    fabric_factor: float = 1.0  # <1 better fabric than screening baseline
    renewable_kwh: float = 0.0


def assess_zone(zone: Zone) -> dict:
    a = ACTIVITIES[zone.activity]
    area = zone.floor_area_m2
    heating_useful = a["heating_kwh_m2"] * area * zone.fabric_factor
    cooling_useful = a["cooling_kwh_m2"] * area
    dhw_useful = a["dhw_kwh_m2"] * area
    lpd = zone.lighting_w_m2 if zone.lighting_w_m2 is not None else a["lighting_w_m2"]
    lighting = lpd * area * a["hours"] / 1000 * zone.lighting_control_factor
    equipment = a["equipment_w_m2"] * area * a["hours"] / 1000
    fans_pumps = 0.08 * (heating_useful + cooling_useful)  # screening allowance
    electric_hvac = zone.hvac in ("vrf_heat_pump", "ashp_underfloor")
    if electric_hvac:
        heating_delivered = (heating_useful + dhw_useful) / zone.heating_efficiency
        gas_kwh = 0.0
        electricity_kwh = heating_delivered + cooling_useful / zone.cooling_eer
    else:
        gas_kwh = (heating_useful + dhw_useful) / zone.heating_efficiency
        electricity_kwh = cooling_useful / zone.cooling_eer
    electricity_kwh += lighting + equipment + fans_pumps
    electricity_kwh = max(electricity_kwh - zone.renewable_kwh, 0.0)
    co2 = (gas_kwh * config.GAS_KGCO2E_PER_KWH
           + electricity_kwh * config.ELECTRICITY_KGCO2E_PER_KWH)
    primary = gas_kwh * config.PEF_GAS + electricity_kwh * config.PEF_ELECTRICITY
    ber_style = co2 / area
    # Notional-building-style target: same activity, good fabric, LED 6 W/m2,
    # heat-pump HVAC. Illustrative comparator, not the Part L notional building.
    notional = assess_zone(Zone(name="notional", activity=zone.activity,
                                floor_area_m2=area, hvac="vrf_heat_pump",
                                heating_efficiency=3.0, cooling_eer=3.5,
                                lighting_w_m2=6.0, lighting_control_factor=0.8,
                                fabric_factor=0.75)) if zone.name != "notional" else None
    ter_style = notional["ber_style_kgco2_m2"] if notional else ber_style
    return {
        "zone": zone.name, "activity": zone.activity, "floor_area_m2": area,
        "hvac": zone.hvac, "gas_kwh": round(gas_kwh),
        "electricity_kwh": round(electricity_kwh),
        "lighting_kwh": round(lighting),
        "energy_use_kwh_m2": round((gas_kwh + electricity_kwh) / area, 1),
        "ber_style_kgco2_m2": round(ber_style, 2),
        "ter_style_kgco2_m2": round(ter_style, 2),
        "ber_ter_ratio": round(ber_style / ter_style, 2) if ter_style else None,
        "primary_energy_kwh_m2": round(primary / area, 1),
        "caveat": "BER/TER-style screening intensities only - not SBEM/BRUKL, not compliance",
    }


def default_zones() -> list:
    return [Zone("Office floor (existing gas)", "office", 500),
            Zone("Office floor (heat pump + LED)", "office", 500,
                 hvac="vrf_heat_pump", heating_efficiency=3.0,
                 lighting_w_m2=6.0, fabric_factor=0.85),
            Zone("Retail unit", "retail", 320),
            Zone("Warehouse", "warehouse", 1200, lighting_w_m2=5.0)]
