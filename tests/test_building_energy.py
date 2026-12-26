import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from building_energy.data_sources import (benchmark_vs_tdcv,
                                          parse_carbon_factors_csv,
                                          parse_tariff_csv)
from building_energy.database import build_database, named_queries, run_query
from building_energy.heating import (emitter_summary, heating_comparison,
                                     scop_at_flow_temp, size_heat_pump_kw)
from building_energy.measures import (MEASURES, apply_measures, measure_impacts,
                                      pathway_optimiser)
from building_energy.model import (assess, default_property, indicative_band,
                                   overheating_risk, radiator_output_kw,
                                   room_heat_losses, u_value_from_layers,
                                   uncertainty, ventilation_heat_loss_wk)
from building_energy.reporting import write_excel, write_pdf
from building_energy.sbem import Zone, assess_zone, default_zones


class TestHeatLoss(unittest.TestCase):
    def setUp(self):
        self.prop = default_property()

    def test_heat_loss_coefficient(self):
        self.assertAlmostEqual(self.prop.heat_loss_coefficient_wk, 307.4, delta=1.0)

    def test_breakdown_sums_to_total(self):
        self.assertAlmostEqual(sum(self.prop.heat_loss_breakdown().values()),
                               self.prop.heat_loss_coefficient_wk, places=6)

    def test_peak_load(self):
        self.assertAlmostEqual(self.prop.peak_heat_load_kw(), 6.7, delta=0.15)

    def test_ventilation_formula(self):
        self.assertAlmostEqual(ventilation_heat_loss_wk(1.0, 100), 33.0)
        self.assertAlmostEqual(ventilation_heat_loss_wk(1.0, 100, 0.85), 4.95)

    def test_u_value_from_layers(self):
        u = u_value_from_layers([(0.1, 0.04), (0.215, 0.77)])
        self.assertTrue(0.3 < u < 0.4)

    def test_u_value_rejects_bad_layer(self):
        with self.assertRaises(ValueError):
            u_value_from_layers([(0, 0.04)])

    def test_radiator_correction(self):
        self.assertAlmostEqual(radiator_output_kw(2.0, 75, 65, 20), 2.0, delta=0.01)
        self.assertLess(radiator_output_kw(2.0, 45, 35, 20), 0.8)
        self.assertEqual(radiator_output_kw(2.0, 20, 18, 21), 0.0)

    def test_room_losses_positive_and_emitter_flags(self):
        rooms = room_heat_losses(self.prop)
        self.assertEqual(len(rooms), 8)
        self.assertTrue(all(r["peak_kw"] > 0 for r in rooms))
        self.assertTrue(all(isinstance(r["emitter_ok_45c"], bool) for r in rooms))

    def test_monthly_sums_to_annual(self):
        self.assertAlmostEqual(sum(self.prop.monthly_space_heat_kwh()),
                               self.prop.annual_space_heat_kwh(), delta=1.0)


class TestAssessment(unittest.TestCase):
    def setUp(self):
        self.prop = default_property()

    def test_baseline_kpis(self):
        r = assess(self.prop)
        self.assertEqual(r["indicative_band"], "D")
        self.assertTrue(2700 < r["annual_bill_gbp"] < 3100)
        self.assertTrue(3000 < r["co2e_kg"] < 3600)
        self.assertIn("not an EPC", r["band_caveat"])

    def test_indicative_band_thresholds(self):
        self.assertEqual(indicative_band(95), "A")
        self.assertEqual(indicative_band(70), "C")
        self.assertEqual(indicative_band(10), "G")

    def test_ashp_cuts_carbon(self):
        self.assertLess(assess(self.prop, "ashp")["co2e_kg"],
                        assess(self.prop)["co2e_kg"] / 2)

    def test_unknown_heating_raises(self):
        with self.assertRaises(ValueError):
            assess(self.prop, "fusion")

    def test_overheating_indicator(self):
        r = overheating_risk(self.prop)
        self.assertIn(r["risk_level"], ("low", "moderate", "high"))

    def test_uncertainty_ordering(self):
        u = uncertainty(self.prop, samples=120)
        for metric in u.values():
            self.assertLessEqual(metric["p10"], metric["p50"])
            self.assertLessEqual(metric["p50"], metric["p90"])


class TestMeasuresAndPathway(unittest.TestCase):
    def setUp(self):
        self.prop = default_property()

    def test_fabric_package_reduces_peak(self):
        p = apply_measures(self.prop, ["loft_insulation", "cavity_wall_fill",
                                       "floor_insulation", "draught_proofing"])
        self.assertLess(p.peak_heat_load_kw(), 4.2)

    def test_measures_do_not_mutate_original(self):
        apply_measures(self.prop, ["cavity_wall_fill"])
        wall = [e for e in self.prop.elements if e.kind == "wall"][0]
        self.assertEqual(wall.u_value, 1.50)

    def test_unknown_measure_raises(self):
        with self.assertRaises(ValueError):
            apply_measures(self.prop, ["magic"])

    def test_measure_impacts_cover_library(self):
        rows = measure_impacts(self.prop)
        self.assertEqual(len(rows), len(MEASURES))
        self.assertTrue(all(r["carbon_saving_kg_yr"] > 0 for r in rows))

    def test_pathway_within_budget(self):
        pw = pathway_optimiser(self.prop, budget_gbp=20000)
        self.assertLessEqual(pw["best_within_budget"]["cost_gbp"], 20000)
        self.assertGreater(pw["best_within_budget"]["carbon_saving_kg_yr"], 300)
        self.assertGreater(len(pw["pareto_frontier"]), 5)

    def test_pareto_frontier_monotonic(self):
        frontier = pathway_optimiser(self.prop, 30000)["pareto_frontier"]
        savings = [f["carbon_saving_kg_yr"] for f in frontier]
        self.assertEqual(savings, sorted(savings))


class TestHeatingAndZones(unittest.TestCase):
    def setUp(self):
        self.prop = default_property()

    def test_scop_falls_with_flow_temp(self):
        self.assertGreater(scop_at_flow_temp(35), scop_at_flow_temp(55))

    def test_heat_pump_sizing(self):
        self.assertEqual(size_heat_pump_kw(3.89), 4.5)

    def test_heating_comparison_options(self):
        rows = heating_comparison(self.prop)
        self.assertEqual(len(rows), 6)
        ashp = [r for r in rows if r["id"] == "ashp"][0]
        self.assertGreater(ashp["carbon_saving_vs_gas_kg_yr"], 2000)

    def test_emitter_summary(self):
        em = emitter_summary(self.prop)
        self.assertEqual(em["rooms_total"], 8)
        self.assertTrue(em["checklist"])

    def test_zone_screening(self):
        r = assess_zone(Zone())
        self.assertGreater(r["ber_ter_ratio"], 1.5)
        self.assertIn("not SBEM", r["caveat"])

    def test_heat_pump_zone_beats_gas_zone(self):
        zones = [assess_zone(z) for z in default_zones()]
        self.assertLess(zones[1]["ber_style_kgco2_m2"], zones[0]["ber_style_kgco2_m2"])


class TestDataSqlReports(unittest.TestCase):
    def test_tariff_parser(self):
        t = parse_tariff_csv("key,value\nelectricity_p_kwh,30\ngas_p_kwh,10\n")
        self.assertEqual(t.electricity_p_kwh, 30)

    def test_tariff_parser_rejects_missing(self):
        with self.assertRaises(ValueError):
            parse_tariff_csv("key,value\ngas_p_kwh,10\n")

    def test_carbon_parser(self):
        f = parse_carbon_factors_csv(
            "fuel,kgco2e_per_kwh\nelectricity,0.13\nnatural_gas,0.18\n")
        self.assertEqual(f["electricity"], 0.13)

    def test_tdcv_benchmark(self):
        b = benchmark_vs_tdcv(9500, 2500)
        self.assertEqual(b["gas_vs_tdcv_pct"], 0)

    def test_database_and_queries(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            counts = build_database(db)
            self.assertEqual(counts["fact_scenario"], 5)
            queries = named_queries()
            self.assertEqual(len(queries), 12)
            for _, sql in queries:
                cols, rows = run_query(db, sql)
                self.assertTrue(cols)
                self.assertTrue(rows)

    def test_reports_generate(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = write_pdf(Path(tmp) / "r.pdf")
            xlsx = write_excel(Path(tmp) / "r.xlsx")
            self.assertGreater(pdf.stat().st_size, 2000)
            self.assertGreater(xlsx.stat().st_size, 2000)


if __name__ == "__main__":
    unittest.main()
