"""PDF / Excel screening reports with caveats on every output."""
from __future__ import annotations

from pathlib import Path

from .database import scenario_set
from .heating import CHECKLIST, emitter_summary, heating_comparison
from .measures import measure_impacts, pathway_optimiser
from .model import Property, assess, default_property, overheating_risk, room_heat_losses
from .sbem import assess_zone, default_zones

CAVEAT = ("Screening assessment only. Not an EPC, RdSAP, SAP, SBEM/BRUKL, "
          "MCS design or Building Regulations compliance calculation.")


def report_data(prop: Property | None = None) -> dict:
    prop = prop or default_property()
    scenarios = []
    for name, p, heating, measures, capex in scenario_set(prop):
        r = assess(p, heating)
        r.update({"scenario": name, "capex_gbp": capex, "measures": ", ".join(measures)})
        scenarios.append(r)
    return {
        "property": prop, "baseline": assess(prop),
        "heat_loss_breakdown": prop.heat_loss_breakdown(),
        "rooms": room_heat_losses(prop), "scenarios": scenarios,
        "measures": measure_impacts(prop),
        "heating": heating_comparison(apply_fabric(prop)),
        "emitters": emitter_summary(prop),
        "pathway": pathway_optimiser(prop, budget_gbp=20000),
        "zones": [assess_zone(z) for z in default_zones()],
        "overheating": overheating_risk(prop), "caveat": CAVEAT,
    }


def apply_fabric(prop):
    from .database import FABRIC_PACKAGE
    from .measures import apply_measures
    return apply_measures(prop, FABRIC_PACKAGE)


def write_excel(path, prop=None) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    d = report_data(prop)
    wb = Workbook()
    header = PatternFill("solid", fgColor="1F4E5F")
    def sheet(title, rows, widths=None):
        ws = wb.create_sheet(title) if wb.sheetnames != ["Sheet"] or title != "Summary" else wb.active
        ws.title = title
        if rows:
            for c, key in enumerate(rows[0].keys(), 1):
                cell = ws.cell(1, c, key)
                cell.font = Font(bold=True, color="FFFFFF"); cell.fill = header
            for r, row in enumerate(rows, 2):
                for c, v in enumerate(row.values(), 1):
                    ws.cell(r, c, v)
            for c in range(1, len(rows[0]) + 1):
                ws.column_dimensions[ws.cell(1, c).column_letter].width = 22
        return ws
    b = d["baseline"]
    sheet("Summary", [{"item": k, "value": v} for k, v in b.items()])
    sheet("Heat loss", [{"element": k, "heat_loss_wk": round(v, 1)}
                        for k, v in d["heat_loss_breakdown"].items()])
    sheet("Rooms", d["rooms"])
    sheet("Scenarios", [{k: v for k, v in s.items() if k != "band_caveat"}
                        for s in d["scenarios"]])
    sheet("Measures", d["measures"])
    sheet("Heating options", d["heating"])
    sheet("SBEM-style zones", [{k: v for k, v in z.items() if k != "caveat"}
                               for z in d["zones"]])
    ws = wb.create_sheet("Caveats & checklist")
    ws["A1"] = CAVEAT
    for i, item in enumerate(CHECKLIST, 3):
        ws.cell(i, 1, f"- {item}")
    ws.column_dimensions["A"].width = 110
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def write_pdf(path, prop=None) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)
    d = report_data(prop)
    styles = getSampleStyleSheet()
    story = [Paragraph("UK Building Energy & Retrofit Assessment Toolkit", styles["Title"]),
             Paragraph(d["property"].name, styles["Heading2"]),
             Paragraph(CAVEAT, styles["BodyText"]), Spacer(1, 4 * mm)]
    b = d["baseline"]
    story.append(Paragraph("Baseline screening results", styles["Heading2"]))
    rows = [["Metric", "Value"],
            ["Heat-loss coefficient", f"{b['heat_loss_coefficient_wk']} W/K"],
            ["Peak heat load", f"{b['peak_heat_load_kw']} kW"],
            ["Space heat demand", f"{b['space_heat_kwh']:,} kWh/yr"],
            ["Annual bill (gas boiler)", f"£{b['annual_bill_gbp']:,}"],
            ["CO2e", f"{b['co2e_kg']:,} kg/yr"],
            ["Indicative band (not EPC)", f"{b['indicative_band']} ({b['indicative_score']})"],
            ["Overheating screening", d["overheating"]["risk_level"]]]
    story.append(_table(rows))
    story.append(Paragraph("Heat-loss breakdown (W/K)", styles["Heading2"]))
    story.append(_table([["Element", "W/K"]] +
                        [[k, f"{v:.1f}"] for k, v in d["heat_loss_breakdown"].items()]))
    story.append(Paragraph("Retrofit scenarios", styles["Heading2"]))
    story.append(_table([["Scenario", "Peak kW", "Bill £/yr", "CO2e kg/yr", "Band*"]] +
                        [[s["scenario"], s["peak_heat_load_kw"], f"{s['annual_bill_gbp']:,}",
                          f"{s['co2e_kg']:,}", s["indicative_band"]] for s in d["scenarios"]]))
    story.append(Paragraph("* Indicative screening band only - not an EPC or RdSAP rating.",
                           styles["BodyText"]))
    best = d["pathway"]["best_within_budget"]
    story.append(Paragraph("Best pathway within £20,000 (carbon objective, ASHP heating)",
                           styles["Heading2"]))
    story.append(Paragraph(
        f"Measures: {', '.join(best['measures'])}. Cost £{best['cost_gbp']:,.0f}; "
        f"carbon saving {best['carbon_saving_kg_yr']:,} kg/yr; "
        f"bill £{best['annual_bill_gbp']:,}/yr; peak load {best['peak_heat_load_kw']} kW.",
        styles["BodyText"]))
    story.append(Paragraph("Heat-pump readiness checklist", styles["Heading2"]))
    for item in CHECKLIST:
        story.append(Paragraph(f"- {item}", styles["BodyText"]))
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="Building Energy Retrofit Screening Report").build(story)
    return path


def _table(rows):
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF4F6")]),
    ]))
    return t
