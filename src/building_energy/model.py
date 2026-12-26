"""Core building-physics screening model.

RdSAP/SBEM-AWARE, not RdSAP or SBEM. This module implements transparent
steady-state heat-loss physics (element U x A, thermal bridging y-value,
0.33 x n x V ventilation) and a degree-day annualisation with a heating
pattern / gains-utilisation factor. It does not implement BREDEM/SAP,
does not produce an official EPC, and must not be used for compliance.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from enum import Enum

from . import config


class Evidence(str, Enum):
    """How an input value was obtained (RdSAP-style evidence discipline)."""
    MEASURED = "measured"      # meter, test or instrument reading
    OBSERVED = "observed"      # seen on survey (e.g. loft insulation depth)
    ASSUMED = "assumed"        # assessor judgement
    DEFAULT = "default"        # age-band / archetype default, no evidence
    PUBLISHED = "published"    # dated published factor (tariff, carbon)
    CALCULATED = "calculated"  # model output, never an input


@dataclass
class Element:
    name: str
    kind: str  # wall, roof, floor, window, door, party_wall
    area_m2: float
    u_value: float  # W/m2K
    evidence: Evidence = Evidence.DEFAULT
    construction: str = ""

    @property
    def heat_loss_wk(self) -> float:
        return self.area_m2 * self.u_value


@dataclass
class Room:
    name: str
    floor_area_m2: float
    volume_m3: float
    design_temp_c: float
    external_wall_m2: float
    window_m2: float
    radiator_rated_kw: float = 0.0  # output at dT50, if known
    evidence: Evidence = Evidence.OBSERVED


@dataclass
class Property:
    name: str = "1930s semi-detached house, Crewe (screening case)"
    archetype: str = "Semi-detached house"
    age_band: str = "1930-1949"
    region: str = "North West England"
    floor_area_m2: float = 92.0
    volume_m3: float = 230.0
    elements: list = field(default_factory=list)
    rooms: list = field(default_factory=list)
    air_changes_per_hour: float = 0.9
    ach_evidence: Evidence = Evidence.DEFAULT
    thermal_bridging_y: float = 0.12  # W/m2K of exposed envelope
    internal_temp_c: float = 20.5
    design_external_c: float = config.DESIGN_EXTERNAL_C
    degree_days: float = config.HEATING_DEGREE_DAYS
    heating_pattern_factor: float = 0.72  # intermittent heating + gains utilisation
    hot_water_kwh: float = 2100.0  # useful DHW heat per year
    lighting_appliances_kwh: float = 2400.0
    boiler_efficiency: float = 0.84
    controls_factor: float = 1.0  # <1 with better controls
    mvhr_efficiency: float = 0.0  # heat-recovery effectiveness if fitted
    solar_pv_kwp: float = 0.0
    solar_yield_kwh_kwp: float = 850.0
    glazing_orientation: str = "south-west"
    shading_factor: float = 0.85  # 1 = unshaded
    thermal_mass: str = "medium"
    openable_window_ratio: float = 0.35

    # -- heat loss ------------------------------------------------------
    @property
    def exposed_area_m2(self) -> float:
        return sum(e.area_m2 for e in self.elements if e.kind != "party_wall")

    @property
    def fabric_wk(self) -> float:
        return sum(e.heat_loss_wk for e in self.elements)

    @property
    def bridging_wk(self) -> float:
        return self.thermal_bridging_y * self.exposed_area_m2

    @property
    def ventilation_wk(self) -> float:
        return 0.33 * self.air_changes_per_hour * self.volume_m3 * (1 - self.mvhr_efficiency)

    @property
    def heat_loss_coefficient_wk(self) -> float:
        return self.fabric_wk + self.bridging_wk + self.ventilation_wk

    def peak_heat_load_kw(self, design_external_c: float | None = None) -> float:
        ext = self.design_external_c if design_external_c is None else design_external_c
        return self.heat_loss_coefficient_wk * (self.internal_temp_c - ext) / 1000

    def heat_loss_breakdown(self) -> dict:
        out = {e.name: e.heat_loss_wk for e in self.elements}
        out["Thermal bridging"] = self.bridging_wk
        out["Ventilation & infiltration"] = self.ventilation_wk
        return out

    # -- annual energy --------------------------------------------------
    def annual_space_heat_kwh(self) -> float:
        gross = self.heat_loss_coefficient_wk * self.degree_days * 24 / 1000
        return gross * self.heating_pattern_factor * self.controls_factor

    def monthly_space_heat_kwh(self) -> list:
        annual = self.annual_space_heat_kwh()
        return [annual * f for f in config.MONTHLY_DD_FRACTION]

    def clone(self) -> "Property":
        import copy
        return copy.deepcopy(self)


def default_property() -> Property:
    p = Property()
    p.elements = [
        Element("External walls (cavity, unfilled)", "wall", 82, 1.50,
                Evidence.DEFAULT, "Brick cavity, no fill evidenced"),
        Element("Roof (100 mm loft insulation)", "roof", 46, 0.35,
                Evidence.OBSERVED, "Pitched roof, insulation seen in loft"),
        Element("Ground floor (suspended timber)", "floor", 46, 0.65,
                Evidence.ASSUMED, "Uninsulated suspended floor"),
        Element("Windows (older double glazing)", "window", 14, 2.80,
                Evidence.OBSERVED, "PVC double glazing, pre-2002 units"),
        Element("External doors", "door", 3.6, 2.20, Evidence.OBSERVED),
        Element("Party wall", "party_wall", 38, 0.00,
                Evidence.ASSUMED, "Assumed filled/sealed; verify on survey"),
    ]
    p.rooms = [
        Room("Living room", 18, 45, 21, 16, 4.5, 2.2),
        Room("Kitchen-diner", 16, 40, 20, 14, 3.5, 1.8),
        Room("Hall & stairs", 10, 30, 18, 8, 1.0, 1.0),
        Room("Bedroom 1", 14, 35, 19, 15, 2.0, 1.6),
        Room("Bedroom 2", 12, 30, 19, 12, 1.5, 1.3),
        Room("Bedroom 3 / study", 9, 22.5, 19, 9, 1.0, 1.0),
        Room("Bathroom", 6, 15, 22, 5, 0.5, 0.8),
        Room("WC & utility", 7, 12.5, 18, 3, 0.0, 0.5),
    ]
    return p


# ----------------------------------------------------------------------
# U-value from layer build-up (BS EN ISO 6946 simplified, homogeneous layers)
# ----------------------------------------------------------------------
def u_value_from_layers(layers, rsi: float = 0.13, rse: float = 0.04) -> float:
    """layers: iterable of (thickness_m, conductivity_w_mk)."""
    r = rsi + rse
    for thickness, conductivity in layers:
        if thickness <= 0 or conductivity <= 0:
            raise ValueError("Layer thickness and conductivity must be positive")
        r += thickness / conductivity
    return 1.0 / r


def ventilation_heat_loss_wk(ach: float, volume_m3: float,
                             mvhr_efficiency: float = 0.0) -> float:
    return 0.33 * ach * volume_m3 * (1 - mvhr_efficiency)


def radiator_output_kw(rated_kw_dt50: float, flow_c: float, return_c: float,
                       room_c: float, exponent: float = 1.3) -> float:
    """Emitter output correction from the dT50 rating point."""
    mean_water = (flow_c + return_c) / 2
    dt = mean_water - room_c
    if dt <= 0:
        return 0.0
    return rated_kw_dt50 * (dt / 50) ** exponent


def room_heat_losses(prop: Property, wall_u=None, window_u=None) -> list:
    """Allocate whole-house losses to rooms by exposed area and volume.

    Room fabric uses the property-average wall/window U-values unless
    overridden; bridging, roof/floor and ventilation are allocated by
    floor-area share. Transparent screening allocation, not a full
    room-by-room survey calculation.
    """
    walls = [e for e in prop.elements if e.kind == "wall"]
    windows = [e for e in prop.elements if e.kind == "window"]
    wu = wall_u if wall_u is not None else (walls[0].u_value if walls else 1.5)
    gu = window_u if window_u is not None else (windows[0].u_value if windows else 2.8)
    other_wk = prop.heat_loss_coefficient_wk - sum(
        r.external_wall_m2 * wu + r.window_m2 * gu for r in prop.rooms)
    total_floor = sum(r.floor_area_m2 for r in prop.rooms) or 1
    rows = []
    for r in prop.rooms:
        wk = r.external_wall_m2 * wu + r.window_m2 * gu + other_wk * r.floor_area_m2 / total_floor
        peak = wk * (r.design_temp_c - prop.design_external_c) / 1000
        rows.append({
            "room": r.name, "floor_area_m2": r.floor_area_m2,
            "design_temp_c": r.design_temp_c, "heat_loss_wk": round(wk, 1),
            "peak_kw": round(peak, 3),
            "radiator_rated_kw_dt50": r.radiator_rated_kw,
            "radiator_kw_55_45": round(radiator_output_kw(r.radiator_rated_kw, 55, 45, r.design_temp_c), 3),
            "radiator_kw_45_35": round(radiator_output_kw(r.radiator_rated_kw, 45, 35, r.design_temp_c), 3),
            "emitter_ok_45c": radiator_output_kw(r.radiator_rated_kw, 45, 35, r.design_temp_c) >= peak,
        })
    return rows


# ----------------------------------------------------------------------
# Annual assessment (indicative, NOT an EPC)
# ----------------------------------------------------------------------
def indicative_band(score: float) -> str:
    for limit, band in [(92, "A"), (81, "B"), (69, "C"), (55, "D"),
                        (39, "E"), (21, "F")]:
        if score >= limit:
            return band
    return "G"


def assess(prop: Property, heating: str = "gas_boiler", scop: float | None = None,
           tariffs: config.Tariffs | None = None) -> dict:
    """Annual energy / cost / carbon screening for a heating choice."""
    tariffs = tariffs or config.Tariffs()
    space = prop.annual_space_heat_kwh()
    useful = space + prop.hot_water_kwh
    gas_kwh = electricity_heat_kwh = 0.0
    if heating == "gas_boiler":
        gas_kwh = useful / prop.boiler_efficiency
    elif heating in ("ashp", "gshp", "district", "storage"):
        eff = scop if scop is not None else {"ashp": 3.2, "gshp": 3.8,
                                             "district": 0.95, "storage": 0.95}[heating]
        electricity_heat_kwh = useful / eff
    elif heating == "hybrid":
        eff = scop or 3.1
        electricity_heat_kwh = useful * 0.8 / eff
        gas_kwh = useful * 0.2 / prop.boiler_efficiency
    else:
        raise ValueError(f"Unknown heating option: {heating}")
    solar_gen = prop.solar_pv_kwp * prop.solar_yield_kwh_kwp
    electricity_kwh = prop.lighting_appliances_kwh + electricity_heat_kwh
    self_consumed = min(solar_gen * 0.45, electricity_kwh)
    export = max(solar_gen - self_consumed, 0.0)
    grid_electricity = electricity_kwh - self_consumed
    bill = tariffs.annual_bill(grid_electricity, gas_kwh, export)
    if heating == "district":
        # Heat-network screening tariff (assumption): 9p/kWh heat + standing
        # charge, replacing the electricity-priced heat above.
        bill = (prop.lighting_appliances_kwh - self_consumed) * tariffs.electricity_p_kwh / 100 \
            + tariffs.electricity_standing_p_day * 365 / 100 \
            + electricity_heat_kwh * 0.09 + 250 - export * tariffs.export_p_kwh / 100
    elif heating == "storage":
        # Off-peak storage screening tariff (assumption): blended 18p/kWh.
        bill = (prop.lighting_appliances_kwh - self_consumed) * tariffs.electricity_p_kwh / 100 \
            + tariffs.electricity_standing_p_day * 365 / 100 \
            + electricity_heat_kwh * 0.18 - export * tariffs.export_p_kwh / 100
    co2 = (gas_kwh * config.GAS_KGCO2E_PER_KWH
           + grid_electricity * config.ELECTRICITY_KGCO2E_PER_KWH)
    primary = (gas_kwh * config.PEF_GAS + grid_electricity * config.PEF_ELECTRICITY)
    # Screening score mapping (invented for this toolkit, NOT the SAP rating):
    # anchored so a typical unretrofitted 1930s semi lands in band D/E.
    score = max(1.0, min(100.0, 105 - 1.55 * bill / prop.floor_area_m2))
    return {
        "heating": heating,
        "heat_loss_coefficient_wk": round(prop.heat_loss_coefficient_wk, 1),
        "peak_heat_load_kw": round(prop.peak_heat_load_kw(), 2),
        "space_heat_kwh": round(space),
        "useful_heat_kwh": round(useful),
        "gas_kwh": round(gas_kwh),
        "electricity_kwh": round(grid_electricity),
        "solar_generation_kwh": round(solar_gen),
        "export_kwh": round(export),
        "annual_bill_gbp": round(bill),
        "co2e_kg": round(co2),
        "primary_energy_kwh": round(primary),
        "primary_energy_kwh_m2": round(primary / prop.floor_area_m2, 1),
        "energy_use_kwh_m2": round((gas_kwh + grid_electricity) / prop.floor_area_m2, 1),
        "indicative_score": round(score),
        "indicative_band": indicative_band(score),
        "band_caveat": "Indicative screening band only - not an EPC or RdSAP rating",
    }


def overheating_risk(prop: Property) -> dict:
    """Part O-aware screening indicator (not a Part O assessment)."""
    glazing = sum(e.area_m2 for e in prop.elements if e.kind == "window")
    ratio = glazing / prop.floor_area_m2
    orientation_factor = {"south": 1.3, "south-west": 1.25, "west": 1.2,
                          "south-east": 1.15, "east": 1.0, "north": 0.7}.get(
                              prop.glazing_orientation, 1.0)
    mass_factor = {"low": 1.25, "medium": 1.0, "high": 0.8}.get(prop.thermal_mass, 1.0)
    score = ratio * 100 * orientation_factor * prop.shading_factor * mass_factor
    score *= (1.15 - prop.openable_window_ratio)
    level = "low" if score < 12 else "moderate" if score < 20 else "high"
    return {"glazing_ratio": round(ratio, 3), "risk_score": round(score, 1),
            "risk_level": level,
            "note": "Screening indicator only; Part O requires its own assessment route."}


def uncertainty(prop: Property, heating: str = "ashp", samples: int = 400,
                seed: int = 42) -> dict:
    """Monte Carlo over U-values, airtightness, SCOP and tariffs."""
    rng = random.Random(seed)
    bills, co2s, peaks = [], [], []
    for _ in range(samples):
        p = prop.clone()
        u_mult = rng.gauss(1.0, 0.12)
        for e in p.elements:
            if e.kind != "party_wall":
                e.u_value *= max(0.6, u_mult)
        p.air_changes_per_hour = max(0.2, rng.gauss(prop.air_changes_per_hour, 0.18))
        scop = max(2.2, rng.gauss(3.2, 0.25))
        t = config.Tariffs(
            electricity_p_kwh=config.ELECTRICITY_P_PER_KWH * rng.gauss(1, 0.08),
            gas_p_kwh=config.GAS_P_PER_KWH * rng.gauss(1, 0.10))
        r = assess(p, heating, scop=scop, tariffs=t)
        bills.append(r["annual_bill_gbp"]); co2s.append(r["co2e_kg"])
        peaks.append(r["peak_heat_load_kw"])

    def pct(values, q):
        s = sorted(values)
        return round(s[min(len(s) - 1, int(q * len(s)))], 2)
    return {k: {"p10": pct(v, 0.10), "p50": pct(v, 0.50), "p90": pct(v, 0.90)}
            for k, v in [("annual_bill_gbp", bills), ("co2e_kg", co2s),
                         ("peak_heat_load_kw", peaks)]}
