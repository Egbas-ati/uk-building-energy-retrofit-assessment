"""Generate README/dashboard visuals.

The hero SVG embeds the photorealistic JPG as a base64 data URI so the
realistic image renders on GitHub after a text-only upload. Every SVG is
validated as XML before writing; ampersands are escaped.
"""
import base64
import io
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
ASSETS = ROOT / "assets"


def write_svg(name: str, svg: str) -> Path:
    ET.fromstring(svg)  # raises if invalid XML
    path = ASSETS / name
    path.write_text(svg, encoding="utf-8")
    print(f"{name}: {path.stat().st_size/1024:.0f} KB, valid XML")
    return path


def hero_svg() -> str:
    from PIL import Image
    img = Image.open(ASSETS / "building_energy_hero.jpg").convert("RGB")
    img.thumbnail((1280, 720))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=78)
    b64 = base64.b64encode(buf.getvalue()).decode()
    title = escape("UK Building Energy & Retrofit Assessment Toolkit")
    sub = escape("Fabric-first retrofit - heat loss - low-carbon heating - RdSAP/SBEM-aware screening")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">
<defs><linearGradient id="shade" x1="0" y1="0" x2="0" y2="1">
<stop offset="0.55" stop-color="#000000" stop-opacity="0"/>
<stop offset="1" stop-color="#0b2530" stop-opacity="0.82"/></linearGradient></defs>
<image href="data:image/jpeg;base64,{b64}" width="1280" height="720" preserveAspectRatio="xMidYMid slice"/>
<rect width="1280" height="720" fill="url(#shade)"/>
<text x="48" y="636" font-family="Segoe UI, Arial, sans-serif" font-size="40" font-weight="700" fill="#ffffff">{title}</text>
<text x="48" y="676" font-family="Segoe UI, Arial, sans-serif" font-size="21" fill="#cfe6ec">{sub}</text>
</svg>'''


def animated_flow_svg() -> str:
    boxes = [("Survey evidence", "measured / observed / assumed / default"),
             ("Heat-loss model", "U x A + bridging + ventilation"),
             ("Fabric-first pathway", "budget &amp; carbon optimiser"),
             ("Low-carbon heating", "sized from peak load"),
             ("SQL + Power BI", "KPIs, DAX, reports")]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="300" '
             'viewBox="0 0 1280 300">',
             '<rect width="1280" height="300" fill="#0e2a35"/>',
             f'<text x="40" y="52" font-family="Segoe UI, Arial" font-size="28" '
             f'font-weight="700" fill="#ffffff">{escape("Assessment workflow")}</text>']
    for i, (t, s) in enumerate(boxes):
        x = 40 + i * 248
        parts.append(f'<rect x="{x}" y="110" width="216" height="110" rx="14" fill="#16404f" stroke="#2e7d96"/>')
        parts.append(f'<text x="{x+108}" y="158" text-anchor="middle" font-family="Segoe UI, Arial" font-size="19" font-weight="700" fill="#ffffff">{escape(t)}</text>')
        parts.append(f'<text x="{x+108}" y="188" text-anchor="middle" font-family="Segoe UI, Arial" font-size="13" fill="#b9d6de">{s}</text>')
        if i < len(boxes) - 1:
            parts.append(f'<line x1="{x+216}" y1="165" x2="{x+248}" y2="165" stroke="#e8a33d" stroke-width="3"/>'
                         f'<circle r="5" fill="#e8a33d"><animate attributeName="cx" '
                         f'values="{x+216};{x+248}" dur="1.6s" repeatCount="indefinite"/>'
                         f'<animate attributeName="cy" values="165;165" dur="1.6s" repeatCount="indefinite"/></circle>')
    parts.append(f'<text x="40" y="268" font-family="Segoe UI, Arial" font-size="15" fill="#8fb4bf">'
                 f'{escape("Screening only - not an EPC, RdSAP, SAP, SBEM/BRUKL or MCS design.")}</text>')
    parts.append("</svg>")
    return "".join(parts)


def results_svg() -> str:
    from building_energy.database import scenario_set
    from building_energy.model import assess, default_property
    rows = []
    for name, p, heating, measures, capex in scenario_set(default_property()):
        r = assess(p, heating)
        rows.append((name, r["annual_bill_gbp"], r["co2e_kg"], r["indicative_band"]))
    max_bill = max(r[1] for r in rows)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="560" viewBox="0 0 1280 560">',
             '<rect width="1280" height="560" fill="#ffffff"/>',
             f'<text x="48" y="58" font-family="Segoe UI, Arial" font-size="30" font-weight="700" fill="#12303c">'
             f'{escape("Default case: annual bill by retrofit scenario")}</text>',
             f'<text x="48" y="90" font-family="Segoe UI, Arial" font-size="16" fill="#5b6b73">'
             f'{escape("1930s semi, Crewe - screening model, dated Ofgem/DESNZ defaults")}</text>']
    for i, (name, bill, co2, band) in enumerate(rows):
        y = 140 + i * 78
        w = 760 * bill / max_bill
        parts.append(f'<text x="48" y="{y+24}" font-family="Segoe UI, Arial" font-size="17" fill="#12303c">{escape(name)}</text>')
        parts.append(f'<rect x="430" y="{y}" width="{w:.0f}" height="34" rx="6" fill="#1f7a8c"/>')
        parts.append(f'<text x="{442+w:.0f}" y="{y+24}" font-family="Segoe UI, Arial" font-size="17" font-weight="700" fill="#12303c">'
                     f'£{bill:,} - {co2:,} kgCO2e - band {band}*</text>')
    parts.append(f'<text x="48" y="536" font-family="Segoe UI, Arial" font-size="14" fill="#5b6b73">'
                 f'{escape("*Indicative screening band only - not an EPC or RdSAP rating.")}</text></svg>')
    return "".join(parts)


def powerbi_blueprint_svg() -> str:
    pages = ["Executive summary", "Heat loss &amp; rooms", "Fabric pathway",
             "Heating options", "SBEM-style zones", "Evidence &amp; risks"]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="520" viewBox="0 0 1280 520">',
             '<rect width="1280" height="520" fill="#0e2a35"/>',
             f'<text x="48" y="62" font-family="Segoe UI, Arial" font-size="30" font-weight="700" fill="#ffffff">'
             f'{escape("Power BI dashboard blueprint (six pages)")}</text>']
    for i, page in enumerate(pages):
        x, y = 48 + (i % 3) * 408, 110 + (i // 3) * 190
        parts.append(f'<rect x="{x}" y="{y}" width="376" height="158" rx="14" fill="#16404f" stroke="#2e7d96"/>')
        parts.append(f'<text x="{x+24}" y="{y+52}" font-family="Segoe UI, Arial" font-size="21" font-weight="700" fill="#ffffff">{i+1}. {page}</text>')
        for j, w in enumerate([300, 240, 272]):
            parts.append(f'<rect x="{x+24}" y="{y+76+j*24}" width="{w}" height="12" rx="6" fill="#2e7d96" opacity="0.75"/>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    write_svg("building_energy_hero.svg", hero_svg())
    write_svg("heat_loss_flow_animated.svg", animated_flow_svg())
    write_svg("default_scenario_results.svg", results_svg())
    write_svg("powerbi_dashboard_blueprint.svg", powerbi_blueprint_svg())
