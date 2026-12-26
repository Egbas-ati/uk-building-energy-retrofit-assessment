# UK Building Energy & Retrofit Assessment Toolkit

A purpose-driven portfolio project for **building energy, retrofit, energy
assessment, low-carbon heating and sustainability** graduate roles: RdSAP/
SBEM-aware screening, room-by-room heat-loss calculation, fabric-first
retrofit pathways and low-carbon heating assessment, delivered through
**Python, SQL, Streamlit and a Power BI-ready model**.

Built by **Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer**.

![UK retrofit house with external wall insulation, solar PV and heat pump](assets/building_energy_hero.svg)

*Photorealistic illustrative render embedded in the SVG so it displays on
GitHub; the dashboard uses the 2048×1152 HD JPG. Not a real property.*


**▶ Watch the narrated HD project presentation — professional audio explains the engineering work, methods and headline results.**

https://github.com/user-attachments/assets/82291771-1495-4ee5-9de5-d226a1ea9b2d


![Assessment workflow](assets/heat_loss_flow_animated.svg)

> **Important:** This is a screening toolkit. It is **not** an EPC, RdSAP,
> SAP, SBEM/BRUKL, MCS design or Building Regulations compliance calculation,
> and the A–G "indicative band" is an invented screening mapping — not an
> official rating. Official outcomes require accredited software/assessors.

## Business questions

- Where is this home losing heat, and how good is the evidence behind each input?
- What peak load must a heat pump meet — before and after fabric work?
- Which fabric-first pathway gives most carbon saving within a budget?
- Will existing radiators work at 45 °C flow, room by room?
- What moisture/ventilation risks must be managed alongside insulation?
- How does a non-domestic zone compare with a notional-style target?

## Skills demonstrated for UK graduate roles

| Role area | Evidence in this project |
|---|---|
| Building energy assessment | RdSAP-aware workflow, age bands, evidence levels (measured/observed/assumed/default), indicative banding with caveats |
| Heat-loss engineering | Element U×A, thermal bridging y-value, ventilation 0.33nV, room-by-room peak loads, emitter dT correction |
| Retrofit coordination | Fabric-first sequencing, measures library with cost/disruption/embodied carbon, moisture & ventilation risk flags (Parts L/F/O awareness) |
| Low-carbon heating | ASHP/GSHP/hybrid/district/storage screening sized from heat loss, SCOP–flow-temperature sensitivity, readiness checklist |
| Non-domestic energy | SBEM-aware zone screening, lighting power density, BER/TER-style intensities (clearly not SBEM) |
| SQL analytics | SQLite schema, KPI views, 12 analyst queries with business questions |
| Power BI | CSV star schema, relationships, 28 DAX measures, theme, six-page blueprint |
| Python engineering | Tested model, pathway optimiser (all 2^10 subsets + Pareto), Monte Carlo uncertainty, PDF/Excel reports |

## Architecture

```mermaid
flowchart LR
    A[Survey evidence<br/>measured / observed / assumed / default] --> B[Heat-loss model<br/>U x A + bridging + ventilation]
    B --> C[Fabric-first measures<br/>+ pathway optimiser]
    C --> D[Low-carbon heating<br/>sized from peak load]
    B --> E[(SQLite schema)]
    E --> F[SQL analyst queries]
    E --> G[Streamlit dashboard]
    E --> H[Power BI CSV + DAX model]
    C --> I[PDF / Excel reports]
```

## Default case: 1930s semi-detached house, Crewe (92 m²)

Heat-loss coefficient **307 W/K** (walls 123, ventilation 68, windows 39,
floor 30, bridging 23, roof 16 W/K), peak load **6.7 kW**, space heat
**11,687 kWh/yr**, overheating screening: moderate.

| Scenario | Peak kW | Bill £/yr | CO₂e kg/yr | Indicative band* |
|---|---:|---:|---:|---|
| Baseline (gas boiler) | 6.70 | 2,892 | 3,307 | D (56) |
| Fabric-first package (gas) | 3.89 | 2,180 | 2,123 | D (68) |
| Fabric-first + ASHP | 3.89 | 1,836 | 655 | C (74) |
| Deep retrofit + ASHP + PV | 2.05 | 851 | 359 | B (91) |
| ASHP only (no fabric) | 6.70 | 2,393 | 879 | D (65) |

![Default scenario results](assets/default_scenario_results.svg)

### Key findings

1. **Fabric first halves the heat pump**: the fabric package cuts peak load
   6.7 → 3.9 kW, so a ~4.5 kW heat pump replaces a ~7.5 kW unit, and
   fabric + ASHP beats ASHP-only on bill (£1,836 vs £2,393) and carbon
   (655 vs 879 kg/yr).
2. **Best £20k pathway** (carbon objective, ASHP heating, all 1,024 subsets
   enumerated): loft + cavity fill + floor insulation + MVHR + controls +
   3.5 kWp PV for £18,775 → bill £1,012/yr, 424 kgCO₂e/yr, peak 3.0 kW.
3. **Emitters are the hidden constraint**: at 45 °C flow, existing radiators
   meet the room peak load in **0 of 8 rooms** on baseline fabric — emitter
   upgrades or deeper fabric must be planned, not discovered on install day.
4. **Evidence quality matters**: walls and airtightness are age-band defaults
   in the sample; Monte Carlo P10–P90 peak load is 5.9–7.5 kW, which is why
   survey evidence precedes sizing.

\*Indicative screening band only — not an EPC or RdSAP rating.

## Data credibility

Dated published defaults (Ofgem Jan–Mar 2027 price-cap tariffs and TDCVs,
DESNZ 2026 carbon factors, SAP 10.2 primary-energy factors, Boiler Upgrade
Scheme grant) are separated from assumed parameters, age-band defaults and
calculated outputs. Full register with publisher, URL, access date
(2026-12-26), geography/period, licence notes and classification:
[`docs/data_sources.md`](docs/data_sources.md). The default property is an
archetype, not measured data from a real home.

## Run the dashboard

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run the example, ETL and tests

```bash
PYTHONPATH=src python examples/run_example.py
PYTHONPATH=src python examples/etl_to_sqlite.py
PYTHONPATH=src python examples/export_powerbi.py
python examples/generate_assets.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

**33 automated tests** cover heat loss, U-values, ventilation, emitters,
measures, pathway optimiser, indicative banding, SBEM-style zones, SQL
schema/views/queries, factor parsers and report generation.

## SQL and Power BI

- `sql/schema.sql` — properties, elements, rooms, measures, scenarios,
  monthly profile, zones, indexes and KPI views
- `sql/queries.sql` — 12 named analyst queries
- `powerbi/` — data model, **28 DAX measures**, theme and six-page blueprint
  (no `.pbix` claimed; CSVs in `sample_data/powerbi/`)

![Power BI dashboard blueprint](assets/powerbi_dashboard_blueprint.svg)

## Project structure

```
app.py                          Streamlit dashboard + SQL explorer
src/building_energy/
  config.py                     dated published defaults (editable)
  model.py                      heat loss, rooms, assessment, uncertainty
  measures.py                   fabric library + pathway optimiser
  heating.py                    low-carbon heating screening + checklist
  sbem.py                       non-domestic zone screening (not SBEM)
  database.py                   SQLite ETL + named queries
  reporting.py                  PDF / Excel reports
  visualisation.py              Plotly figures
  data_sources.py               tariff/carbon factor parsers, TDCV benchmark
sql/  powerbi/  sample_data/    SQL, DAX/blueprint, Power BI CSVs
docs/                           methodology, data sources, data dictionary
tests/                          33 automated tests
```

## Limitations

Steady-state degree-day screening, not BREDEM/SAP monthly balance or hourly
simulation. No moisture simulation, structural/fire/planning checks, or
measured calibration. Measure costs and embodied carbon are screening
ranges, not quotations or EPDs. District/storage tariffs are stated
assumptions. Next steps: hourly model, survey-data import, manufacturer
heat-pump performance maps, and calibration against metered homes.

## Author and licence

Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer. MIT Licence.
