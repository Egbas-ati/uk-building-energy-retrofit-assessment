"""Parsers for published factor files, so defaults can be refreshed.

The toolkit ships with dated defaults (config.py) and a source register
(docs/data_sources.md). These parsers accept simple CSV exports a user
might prepare from Ofgem/DESNZ publications; they never scrape or invent
values, and they validate units before use.
"""
from __future__ import annotations

import csv
import io

from .config import Tariffs


def parse_tariff_csv(text: str) -> Tariffs:
    """Parse key,value rows: electricity_p_kwh, gas_p_kwh, standing charges."""
    rows = {r["key"].strip(): float(r["value"])
            for r in csv.DictReader(io.StringIO(text))}
    required = {"electricity_p_kwh", "gas_p_kwh"}
    missing = required - rows.keys()
    if missing:
        raise ValueError(f"Missing tariff keys: {sorted(missing)}")
    for k, v in rows.items():
        if v < 0 or v > 200:
            raise ValueError(f"Implausible tariff value {k}={v} (p/kWh or p/day)")
    return Tariffs(
        electricity_p_kwh=rows["electricity_p_kwh"],
        gas_p_kwh=rows["gas_p_kwh"],
        electricity_standing_p_day=rows.get("electricity_standing_p_day", 54.77),
        gas_standing_p_day=rows.get("gas_standing_p_day", 29.65),
        export_p_kwh=rows.get("export_p_kwh", 15.0))


def parse_carbon_factors_csv(text: str) -> dict:
    """Parse fuel,kgco2e_per_kwh rows (DESNZ conversion-factor style)."""
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        value = float(r["kgco2e_per_kwh"])
        if not 0 <= value <= 1.5:
            raise ValueError(f"Implausible carbon factor: {value}")
        out[r["fuel"].strip().lower()] = value
    if "electricity" not in out or "natural_gas" not in out:
        raise ValueError("Need electricity and natural_gas factors")
    return out


def benchmark_vs_tdcv(gas_kwh: float, electricity_kwh: float) -> dict:
    """Plausibility check against Ofgem Typical Domestic Consumption Values."""
    from .config import TDCV_ELECTRICITY_KWH, TDCV_GAS_KWH
    return {
        "gas_vs_tdcv_pct": round(100 * (gas_kwh / TDCV_GAS_KWH - 1)),
        "electricity_vs_tdcv_pct": round(100 * (electricity_kwh / TDCV_ELECTRICITY_KWH - 1)),
        "note": "TDCVs are population benchmarks, not targets for a specific home.",
    }
