# Methodology

## Purpose and boundaries
Transparent screening for early retrofit decisions and graduate-role
demonstration. **Not** an EPC, RdSAP, SAP, SBEM/BRUKL, MCS design or
Building Regulations compliance calculation. No official rating is produced;
the A-G "indicative band" is an invented screening mapping from bill per m2.

## Heat loss (steady state)
- Fabric: sum of U x A per element (W/K), with evidence level per element
  (measured / observed / assumed / default).
- Thermal bridging: y-value (W/m2K) x exposed envelope area.
- Ventilation: 0.33 x air changes/hour x volume x (1 - MVHR efficiency).
- Peak load: heat-loss coefficient x (internal - design external) temperature.
- Rooms: wall/window losses from room exposed areas; remaining losses
  allocated by floor-area share. Emitter output corrected from dT50 rating
  with exponent 1.3: Q = Q50 x ((mean water - room)/50)^1.3.
- U-values from layers: 1 / (Rsi + sum(thickness/conductivity) + Rse),
  simplified homogeneous-layer method (not full BS EN ISO 6946 combined method).

## Annual energy
Degree-day annualisation: space heat = HLC x degree-days x 24 / 1000 x
heating-pattern/gains-utilisation factor x controls factor. Monthly split
uses a representative degree-day profile. This is deliberately simpler than
BREDEM/SAP monthly energy balance with solar/internal gains and thermal mass;
results are for comparing options, not predicting a specific household bill.

## Bills, carbon, primary energy
Dated Ofgem price-cap tariff defaults and DESNZ 2026 carbon factors
(see data_sources.md). Primary energy uses SAP 10.2 Table 12 factors for
screening comparability. Solar self-consumption assumed 45%.

## Measures and pathway optimiser
Each measure modifies element U-values, airtightness, MVHR, controls or PV.
All 2^10 subsets are enumerated; the optimiser reports the best subset
within budget (carbon or bill objective), a greedy carbon-per-pound pathway,
and the cost-vs-carbon Pareto frontier. Costs are mid-range screening values;
embodied carbon is an allowance, not product EPD data. Moisture/ventilation
risk flags follow whole-house retrofit practice (ventilation strategy with
airtightness, cavity condition, EWI detailing, Part F background ventilation).

## Heating options
Sized from peak load after fabric (10% margin, 0.5 kW steps). SCOP screening
sensitivity: -2.2% per degree of flow temperature above 45 C. District heat
and storage use stated screening tariffs. Grant assumed only where flagged
and must be confirmed. Checklist covers emitters, cylinder, noise, DNO,
pipework and grant eligibility.

## Non-domestic zones (SBEM-aware)
Activity-based heating/cooling/DHW/lighting intensities with HVAC efficiency
and lighting power density produce BER/TER-style intensities versus an
illustrative notional comparator. Not SBEM, not NCM, not compliance.

## Overheating and uncertainty
Overheating score combines glazing ratio, orientation, shading, thermal mass
and openable-window ratio (Part O-aware indicator only). Monte Carlo samples
U-value multiplier, airtightness, SCOP and tariffs (seeded, reproducible).

## Limitations
No hourly simulation, thermal-mass dynamics, moisture simulation (WUFI),
structural/fire/planning checks, measured calibration, or official
methodology implementation. Default property is an archetype, not a survey.
