# Data dictionary

| Field | Unit | Meaning | Class |
|---|---|---|---|
| heat_loss_coefficient_wk | W/K | Fabric + bridging + ventilation loss per degree | calculated |
| peak_heat_load_kw | kW | Design-day heat load at design external temperature | calculated |
| space_heat_kwh | kWh/yr | Useful space-heating demand (degree-day model) | calculated |
| annual_bill_gbp | £/yr | Energy bill incl. standing charges, excl. maintenance | calculated |
| co2e_kg | kg/yr | Operational carbon, DESNZ 2026 factors | calculated |
| primary_energy_kwh_m2 | kWh/m2/yr | SAP 10.2 primary-energy factors applied to delivered energy | calculated |
| indicative_score / band | 1-100 / A-G | Screening mapping from bill per m2 - NOT EPC/RdSAP | calculated |
| evidence | category | measured / observed / assumed / default / published | input metadata |
| ber_style_kgco2_m2 | kgCO2/m2/yr | Non-domestic screening intensity - NOT SBEM BER | calculated |
| ter_style_kgco2_m2 | kgCO2/m2/yr | Illustrative notional comparator - NOT Part L TER | calculated |
| emitter_ok_45c | boolean | Radiator output at 45/35 C meets room peak load | calculated |
