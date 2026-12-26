"""Plotly figures for the dashboard (screening outputs, clearly labelled)."""
from __future__ import annotations

import plotly.graph_objects as go

TEAL, AMBER, SLATE = "#1F7A8C", "#E8A33D", "#5B6B73"


def heat_loss_waterfall(breakdown: dict):
    labels = list(breakdown.keys())
    fig = go.Figure(go.Waterfall(
        x=labels, y=list(breakdown.values()),
        measure=["relative"] * len(labels),
        connector={"line": {"color": SLATE}},
        increasing={"marker": {"color": TEAL}}))
    fig.update_layout(title="Heat-loss coefficient build-up (W/K)",
                      yaxis_title="W/K", template="plotly_white")
    return fig


def monthly_heat(months, baseline, retrofit):
    fig = go.Figure()
    fig.add_bar(x=months, y=baseline, name="Baseline", marker_color=SLATE)
    fig.add_bar(x=months, y=retrofit, name="Fabric-first", marker_color=TEAL)
    fig.update_layout(barmode="group", title="Monthly space-heat demand (kWh)",
                      template="plotly_white")
    return fig


def scenario_chart(scenarios):
    fig = go.Figure()
    fig.add_bar(x=[s["scenario"] for s in scenarios],
                y=[s["annual_bill_gbp"] for s in scenarios],
                name="Annual bill (£)", marker_color=AMBER)
    fig.add_scatter(x=[s["scenario"] for s in scenarios],
                    y=[s["co2e_kg"] for s in scenarios], name="CO2e (kg/yr)",
                    yaxis="y2", mode="lines+markers", line={"color": TEAL})
    fig.update_layout(title="Scenario bill and carbon (screening)",
                      yaxis={"title": "£/yr"},
                      yaxis2={"title": "kgCO2e/yr", "overlaying": "y", "side": "right"},
                      template="plotly_white")
    return fig


def pareto_chart(frontier):
    fig = go.Figure(go.Scatter(
        x=[f["cost_gbp"] for f in frontier],
        y=[f["carbon_saving_kg_yr"] for f in frontier],
        mode="lines+markers", line={"color": TEAL},
        text=[", ".join(f["measures"]) or "none" for f in frontier]))
    fig.update_layout(title="Pareto frontier: pathway cost vs carbon saving",
                      xaxis_title="Capital cost (£)",
                      yaxis_title="Carbon saving (kgCO2e/yr)",
                      template="plotly_white")
    return fig


def room_chart(rooms):
    fig = go.Figure()
    fig.add_bar(x=[r["room"] for r in rooms], y=[r["peak_kw"] for r in rooms],
                name="Room peak load (kW)", marker_color=SLATE)
    fig.add_bar(x=[r["room"] for r in rooms],
                y=[r["radiator_kw_45_35"] for r in rooms],
                name="Radiator output at 45/35 C (kW)", marker_color=TEAL)
    fig.update_layout(barmode="group",
                      title="Room peak load vs emitter output at 45 C flow",
                      template="plotly_white")
    return fig
