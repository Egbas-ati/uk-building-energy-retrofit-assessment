# Data sources and provenance

Accessed 2026-12-26. Classification key: **published** = dated published
factor; **assumed** = screening assumption chosen by the author;
**default** = archetype/age-band style default where no survey evidence
exists; **calculated** = model output. Nothing in the bundled sample is
measured data from a real property.

| Source | Publisher | URL | Value / use | Geography & period | Licence / notes | Class |
|---|---|---|---|---|---|---|
| Energy price cap tariffs | Ofgem | https://www.ofgem.gov.uk/energy-advice-households/energy-price-cap | Electricity 32.69p/kWh, standing 54.77p/day; gas 10.96p/kWh, standing 29.65p/day (average Direct Debit) | GB, Jan-Mar 2027 | Averages, not a household tariff; temporary VAT treatment in period; editable | published |
| Typical Domestic Consumption Values | Ofgem | https://www.ofgem.gov.uk/energy-advice-households/average-gas-and-electricity-use-explained | Medium TDCV 2,500 kWh electricity, 9,500 kWh gas - benchmark check only | GB, current | Population benchmark, not a target | published |
| GHG conversion factors 2026 | DESNZ | https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting | Electricity 0.13096, natural gas 0.18231 kgCO2e/kWh (gross CV) | UK, 2026 | Reporting factors; differ from SAP fixed factors | published |
| SAP 10.2 methodology & Table 12 factors | DESNZ / BRE | https://www.gov.uk/guidance/standard-assessment-procedure | Primary-energy factors electricity 1.501, gas 1.130; monthly BREDEM context and caveats | England & Wales methodology | This toolkit is SAP-aware only; it does not implement SAP/RdSAP | published (context) |
| RdSAP conventions | DESNZ / BRE | https://www.gov.uk/guidance/standard-assessment-procedure | Age bands, evidence/default discipline, reduced-data concept | Existing dwellings | Official RdSAP requires accredited software and assessor | published (context) |
| Approved Document L (conservation of fuel & power) | MHCLG / GOV.UK | https://www.gov.uk/government/publications/conservation-of-fuel-and-power-approved-document-l | Limiting/notional U-values and thermal-bridging y-value context (default y up to 0.20 in 2021 edition) | England | Compliance route not implemented here | published (context) |
| Approved Document F (ventilation) | MHCLG / GOV.UK | https://www.gov.uk/government/publications/ventilation-approved-document-f | Ventilation strategy alongside airtightness; MVHR context | England | Risk flags only in this toolkit | published (context) |
| Approved Document O (overheating) | MHCLG / GOV.UK | https://www.gov.uk/government/publications/overheating-approved-document-o | Overheating screening indicator design | England, new dwellings | Indicator only, not Part O assessment | published (context) |
| Boiler Upgrade Scheme | Ofgem / DESNZ | https://www.gov.uk/apply-boiler-upgrade-scheme | £7,500 standard air-to-water heat-pump grant default (editable) | England & Wales | Eligibility not guaranteed; check installer | published |
| Heat pump efficiency guidance | Energy Saving Trust | https://energysavingtrust.org.uk/advice/air-source-heat-pumps/ | SCOP 3.2 at 45 C flow sits in broad 3-4 guidance range | UK | Real SCOP depends on design and operation | published (context) |
| Heat-loss / MCS design context | MCS | https://mcscertified.com/ | Room-by-room heat loss and emitter checks before sizing | UK | Not an MCS design; checklist only | published (context) |
| Degree days & design temperature | Author screening assumption | n/a | 2,200 degree-days (base 15.5 C), design external -1.3 C, monthly profile | Crewe / North West representative | Calibrate with local weather data for real projects | assumed |
| Element U-values (default property) | Author, RdSAP-style defaults | n/a | Unfilled cavity 1.50, roof 0.35 observed, floor 0.65, glazing 2.80 W/m2K | 1930-49 semi archetype | Replace with survey evidence | default / observed |
| Measure costs & embodied carbon | Author screening ranges | n/a | Mid-range costs in measures library | UK typical semi | Not quotations; obtain installer quotes | assumed |
| District/storage heat tariffs | Author screening assumption | n/a | District 9p/kWh + £250/yr; storage blended 18p/kWh | UK illustrative | Actual network/off-peak tariffs vary widely | assumed |
| Indicative band mapping | Author | n/a | Score = 105 - 1.55 x bill per m2, banded A-G | n/a | Invented screening mapping, NOT SAP rating | assumed |
| SBEM-style activity intensities | Author screening assumptions | n/a | Heating/cooling/lighting intensities by activity | UK non-domestic illustrative | Not NCM/SBEM data | assumed |

## Calibration route for a real property
Replace defaults with: measured floor areas and element build-ups, observed
insulation depths, blower-door airtightness, smart-meter/bill history,
room-by-room heat-loss survey, emitter schedule, and installer quotations.
For official outcomes use accredited RdSAP/SAP/SBEM software and assessors.
