"""Dated screening defaults. See docs/data_sources.md for provenance.

Every value here is editable. Published factors, assumptions and calculated
outputs are kept in separate classes throughout the toolkit.
"""
from dataclasses import dataclass

# Ofgem average Direct Debit price-cap defaults, Jan-Mar 2027 (accessed 2026-12-26)
ELECTRICITY_P_PER_KWH = 32.69
ELECTRICITY_STANDING_P_PER_DAY = 54.77
GAS_P_PER_KWH = 10.96
GAS_STANDING_P_PER_DAY = 29.65
# DESNZ 2026 GHG conversion factors (accessed 2026-12-26)
ELECTRICITY_KGCO2E_PER_KWH = 0.13096
GAS_KGCO2E_PER_KWH = 0.18231  # gross calorific value basis
# SAP 10.2 Table 12 primary-energy factors (screening use only)
PEF_ELECTRICITY = 1.501
PEF_GAS = 1.130
# Ofgem Typical Domestic Consumption Values (medium, current)
TDCV_ELECTRICITY_KWH = 2500
TDCV_GAS_KWH = 9500
# Screening climate assumptions for Crewe / North West England (editable)
DESIGN_EXTERNAL_C = -1.3
HEATING_DEGREE_DAYS = 2200  # base 15.5 C, representative screening assumption
# Monthly degree-day fractions (representative profile, sums to 1)
MONTHLY_DD_FRACTION = [0.165, 0.145, 0.125, 0.090, 0.055, 0.025,
                       0.012, 0.014, 0.040, 0.080, 0.120, 0.129]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Boiler Upgrade Scheme standard air-to-water grant, England & Wales (editable)
BUS_GRANT_GBP = 7500


@dataclass(frozen=True)
class Tariffs:
    electricity_p_kwh: float = ELECTRICITY_P_PER_KWH
    electricity_standing_p_day: float = ELECTRICITY_STANDING_P_PER_DAY
    gas_p_kwh: float = GAS_P_PER_KWH
    gas_standing_p_day: float = GAS_STANDING_P_PER_DAY
    export_p_kwh: float = 15.0  # screening assumption; SEG rates vary

    def annual_bill(self, electricity_kwh: float, gas_kwh: float,
                    export_kwh: float = 0.0) -> float:
        bill = electricity_kwh * self.electricity_p_kwh / 100
        bill += self.electricity_standing_p_day * 365 / 100
        if gas_kwh > 0:
            bill += gas_kwh * self.gas_p_kwh / 100
            bill += self.gas_standing_p_day * 365 / 100
        bill -= export_kwh * self.export_p_kwh / 100
        return bill
