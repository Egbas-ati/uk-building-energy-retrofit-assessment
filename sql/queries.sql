-- 12 analyst queries. Each starts with a -- Qn: business question line.

-- Q1: Which building elements lose the most heat?
SELECT name, kind, area_m2, u_value, evidence, heat_loss_wk, pct_of_fabric_loss
FROM vw_element_losses ORDER BY heat_loss_wk DESC;

-- Q2: How much of the evidence base is default rather than observed/measured?
SELECT evidence, COUNT(*) AS elements, ROUND(SUM(heat_loss_wk),1) AS heat_loss_wk
FROM dim_element GROUP BY evidence ORDER BY heat_loss_wk DESC;

-- Q3: Which rooms need emitter upgrades for 45 C heat-pump operation?
SELECT room, peak_kw, radiator_kw_45_35,
       ROUND(peak_kw - radiator_kw_45_35, 3) AS shortfall_kw
FROM dim_room WHERE emitter_ok_45c = 0 ORDER BY shortfall_kw DESC;

-- Q4: Rank scenarios by carbon, then bill.
SELECT scenario, heating, annual_bill_gbp, co2e_kg, indicative_band, capex_gbp
FROM fact_scenario ORDER BY co2e_kg ASC, annual_bill_gbp ASC;

-- Q5: Savings and simple payback of each scenario versus baseline.
SELECT scenario, bill_saving_vs_baseline_gbp, carbon_saving_vs_baseline_kg,
       capex_gbp,
       CASE WHEN bill_saving_vs_baseline_gbp > 0
            THEN ROUND(capex_gbp / bill_saving_vs_baseline_gbp, 1) END AS payback_years
FROM vw_scenario_kpis ORDER BY carbon_saving_vs_baseline_kg DESC;

-- Q6: Cheapest fabric measures per pound of mid-range cost (sequence order).
SELECT name, sequence, cost_mid_gbp, disruption, lifetime_years
FROM dim_measure ORDER BY sequence, cost_mid_gbp;

-- Q7: Measures carrying moisture or ventilation risk flags.
SELECT name, risk_flags FROM dim_measure WHERE risk_flags <> '' ORDER BY sequence;

-- Q8: Monthly heating profile of the baseline versus deep-retrofit scenario.
SELECT m.month,
       MAX(CASE WHEN s.scenario='Baseline (gas boiler)' THEN m.space_heat_kwh END) AS baseline_kwh,
       MAX(CASE WHEN s.scenario='Fabric-first + ASHP + PV' THEN m.space_heat_kwh END) AS retrofit_kwh
FROM fact_monthly m JOIN fact_scenario s ON s.scenario_id = m.scenario_id
GROUP BY m.month_index, m.month ORDER BY m.month_index;

-- Q9: Peak-load reduction achieved by each scenario (heat-pump sizing impact).
SELECT scenario, peak_heat_load_kw,
       ROUND((SELECT peak_heat_load_kw FROM fact_scenario
              WHERE scenario='Baseline (gas boiler)') - peak_heat_load_kw, 2) AS peak_reduction_kw
FROM fact_scenario ORDER BY peak_heat_load_kw ASC;

-- Q10: Non-domestic zones ranked by BER/TER-style ratio.
SELECT zone, activity, hvac, ber_style_kgco2_m2, ter_style_kgco2_m2, ber_ter_ratio
FROM fact_zone ORDER BY ber_ter_ratio ASC;

-- Q11: Embodied carbon of measures versus lifetime (screening).
SELECT name, embodied_co2e_kg, lifetime_years,
       ROUND(embodied_co2e_kg / lifetime_years, 1) AS embodied_kg_per_year
FROM dim_measure ORDER BY embodied_kg_per_year DESC;

-- Q12: Scenario carbon intensity per square metre with window ranking.
SELECT scenario, ROUND(co2e_kg / 92.0, 1) AS kgco2e_m2,
       RANK() OVER (ORDER BY co2e_kg) AS carbon_rank,
       ROUND(annual_bill_gbp / 92.0, 2) AS bill_gbp_m2
FROM fact_scenario ORDER BY carbon_rank;
