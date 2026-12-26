-- UK Building Energy & Retrofit Assessment Toolkit: SQLite schema
-- Screening data model for properties, elements, measures and scenarios.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_property (
    property_id INTEGER PRIMARY KEY,
    name TEXT, archetype TEXT, age_band TEXT, region TEXT,
    floor_area_m2 REAL, volume_m3 REAL, air_changes_per_hour REAL,
    ach_evidence TEXT, thermal_bridging_y REAL
);
CREATE TABLE IF NOT EXISTS dim_element (
    element_id INTEGER PRIMARY KEY,
    property_id INTEGER REFERENCES dim_property(property_id),
    name TEXT, kind TEXT, area_m2 REAL, u_value REAL,
    evidence TEXT, construction TEXT, heat_loss_wk REAL
);
CREATE TABLE IF NOT EXISTS dim_room (
    room_id INTEGER PRIMARY KEY,
    property_id INTEGER REFERENCES dim_property(property_id),
    room TEXT, floor_area_m2 REAL, design_temp_c REAL,
    heat_loss_wk REAL, peak_kw REAL, radiator_rated_kw_dt50 REAL,
    radiator_kw_45_35 REAL, emitter_ok_45c INTEGER
);
CREATE TABLE IF NOT EXISTS dim_measure (
    measure_id TEXT PRIMARY KEY,
    name TEXT, sequence INTEGER, cost_low_gbp REAL, cost_high_gbp REAL,
    cost_mid_gbp REAL, disruption TEXT, lifetime_years INTEGER,
    embodied_co2e_kg REAL, risk_flags TEXT, description TEXT
);
CREATE TABLE IF NOT EXISTS fact_scenario (
    scenario_id INTEGER PRIMARY KEY,
    property_id INTEGER REFERENCES dim_property(property_id),
    scenario TEXT, heating TEXT, measures TEXT,
    heat_loss_coefficient_wk REAL, peak_heat_load_kw REAL,
    space_heat_kwh REAL, gas_kwh REAL, electricity_kwh REAL,
    annual_bill_gbp REAL, co2e_kg REAL, primary_energy_kwh_m2 REAL,
    indicative_score INTEGER, indicative_band TEXT, capex_gbp REAL
);
CREATE TABLE IF NOT EXISTS fact_monthly (
    scenario_id INTEGER REFERENCES fact_scenario(scenario_id),
    month TEXT, month_index INTEGER, space_heat_kwh REAL
);
CREATE TABLE IF NOT EXISTS fact_zone (
    zone_id INTEGER PRIMARY KEY,
    zone TEXT, activity TEXT, floor_area_m2 REAL, hvac TEXT,
    gas_kwh REAL, electricity_kwh REAL, energy_use_kwh_m2 REAL,
    ber_style_kgco2_m2 REAL, ter_style_kgco2_m2 REAL, ber_ter_ratio REAL,
    primary_energy_kwh_m2 REAL
);
CREATE INDEX IF NOT EXISTS idx_element_property ON dim_element(property_id);
CREATE INDEX IF NOT EXISTS idx_scenario_property ON fact_scenario(property_id);
CREATE INDEX IF NOT EXISTS idx_monthly_scenario ON fact_monthly(scenario_id);

CREATE VIEW IF NOT EXISTS vw_scenario_kpis AS
SELECT s.scenario, s.heating, s.peak_heat_load_kw, s.annual_bill_gbp,
       s.co2e_kg, s.indicative_band, s.capex_gbp,
       (SELECT annual_bill_gbp FROM fact_scenario WHERE scenario='Baseline (gas boiler)')
           - s.annual_bill_gbp AS bill_saving_vs_baseline_gbp,
       (SELECT co2e_kg FROM fact_scenario WHERE scenario='Baseline (gas boiler)')
           - s.co2e_kg AS carbon_saving_vs_baseline_kg
FROM fact_scenario s;

CREATE VIEW IF NOT EXISTS vw_element_losses AS
SELECT e.name, e.kind, e.area_m2, e.u_value, e.evidence, e.heat_loss_wk,
       ROUND(100.0 * e.heat_loss_wk / (SELECT SUM(heat_loss_wk) FROM dim_element), 1)
           AS pct_of_fabric_loss
FROM dim_element e;
