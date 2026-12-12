"""
figures.py  --  every Plotly figure used by the app.

Depends on plotly and Pillow only; no thermodynamic formulas live here
(they come from thermo.py / cycle.py).
"""
import base64
import os

import plotly.graph_objects as go
from PIL import Image

from config import BASE_DIR, ASSETS_DIR, COMPONENT_TITLES, GEOM, HOTSPOT_X, IMAGE_PATH
from cycle import sweep, ts_path

# ---------------------------------------------------------------------
# Engine picture (looked up next to the code, in ./assets, or the cwd)
# ---------------------------------------------------------------------
def _find_image():
    for folder in (os.getcwd(), BASE_DIR, ASSETS_DIR):
        path = os.path.join(folder, IMAGE_PATH)
        if os.path.exists(path):
            return path
    raise FileNotFoundError(f"Put {IMAGE_PATH} next to app.py (or in the assets/ folder).")


_img_path = _find_image()
with Image.open(_img_path) as _img:
    FIG_WIDTH = 1000
    FIG_HEIGHT = int(FIG_WIDTH * _img.height / _img.width)
with open(_img_path, "rb") as _f:
    IMAGE_SOURCE = "data:image/png;base64," + base64.b64encode(_f.read()).decode("utf-8")


def make_engine_figure(temp_c, pressure_kpa, velocity, area):
    """Clickable engine image with the blue inlet wedge sized by the area slider."""
    fig = go.Figure()
    fig.add_layout_image(source=IMAGE_SOURCE, xref="paper", yref="paper", x=0, y=1,
                         sizex=1, sizey=1, sizing="stretch", layer="below")

    area_fraction = max(0, min(1, (area - 0.001) / (0.2 - 0.001)))
    mouth_x, lo, hi = GEOM["mouth_x"], GEOM["min_h"], GEOM["max_h"]
    opening = lo + area_fraction * (hi - lo)
    fig.add_trace(go.Scatter(
        x=[0, mouth_x, mouth_x, 0, 0],
        y=[0.5 + hi, 0.5 + opening, 0.5 - opening, 0.5 - hi, 0.5 + hi],
        mode="lines", fill="toself", fillcolor="rgba(100, 200, 255, 0.35)",
        line=dict(width=0), hoverinfo="skip", showlegend=False))

    for component, x_positions in HOTSPOT_X.items():
        xs = [x for x in x_positions for _ in (0.42, 0.50, 0.58)]
        ys = [y for _ in x_positions for y in (0.42, 0.50, 0.58)]
        title = COMPONENT_TITLES[component]
        fig.add_trace(go.Scatter(
            x=xs, y=ys, mode="markers", customdata=[component] * len(xs),
            text=[f"Click to open {title} calculator"] * len(xs),
            hovertemplate="%{text}<extra></extra>",
            marker=dict(size=70, color="rgba(0, 100, 255, 0.01)", line=dict(width=0)),
            showlegend=False, name=title))
        fig.add_annotation(
            x=sum(x_positions) / len(x_positions), y=0.34, xref="paper", yref="paper",
            text=title, showarrow=True, arrowhead=0, arrowwidth=1,
            arrowcolor="rgba(15,23,42,0.6)", ax=0, ay=30,
            font=dict(size=11, color="white"), bgcolor="rgba(15,23,42,0.82)",
            bordercolor="rgba(56,189,248,0.95)", borderwidth=1, borderpad=3)

    fig.update_layout(autosize=True, margin=dict(l=0, r=0, t=0, b=0), dragmode=False,
                      clickmode="event", hovermode="closest",
                      xaxis=dict(visible=False, range=[0, 1], fixedrange=True),
                      yaxis=dict(visible=False, range=[0, 1], fixedrange=True))
    return fig


# ---------------------------------------------------------------------
# Graph configs: nothing can be zoomed, dragged or double-clicked, so a
# touchscreen never gets stuck inside a zoomed plot.
# ---------------------------------------------------------------------
STATIC_GRAPH = {"staticPlot": True, "displayModeBar": False, "scrollZoom": False,
                "doubleClick": False, "showAxisDragHandles": False, "responsive": True}
# The clickable engine picture must still receive taps, so it uses fixed axes instead.
ENGINE_GRAPH = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False,
                "showAxisDragHandles": False, "editable": False, "responsive": True}


# ---------------------------------------------------------------------
# Engine Cycle Lab figures
# ---------------------------------------------------------------------
_COLORS = ["#0284c7", "#ea580c", "#16a34a", "#7c3aed", "#0f766e", "#64748b", "#94a3b8"]


def _base_layout(fig, title, xtitle, ytitle, height=380):
    fig.update_layout(title=dict(text=title, font=dict(size=16)), height=height,
                      margin=dict(l=55, r=20, t=45, b=45), paper_bgcolor="white",
                      plot_bgcolor="white", font=dict(color="#0f172a"),
                      legend=dict(orientation="h", y=-0.22, font=dict(size=11)))
    fig.update_layout(dragmode=False)
    fig.update_xaxes(title=xtitle, gridcolor="#e2e8f0", fixedrange=True)
    fig.update_yaxes(title=ytitle, gridcolor="#e2e8f0", fixedrange=True)
    return fig


def ts_figure(res, name="Case", fig=None, color_shift=0, title="T\u2013s diagram of the engine cycle"):
    """T-s diagram; pass `fig` to overlay a second case."""
    first = fig is None
    fig = fig or go.Figure()
    path = ts_path(res)
    for i, seg in enumerate(path["segments"]):
        fig.add_trace(go.Scatter(
            x=seg["s"], y=seg["T"], mode="lines", name=f"{name}: {seg['label']}",
            line=dict(color=_COLORS[(i + color_shift) % len(_COLORS)] if first else ("#dc2626" if not seg.get("dash") else "#fca5a5"),
                      width=2.5, dash="dash" if seg.get("dash") else "solid"),
            showlegend=first or i < 4))
    fig.add_trace(go.Scatter(
        x=[p[2] for p in path["points"]], y=[p[1] for p in path["points"]],
        mode="markers+text", text=[p[0] for p in path["points"]], textposition="top center",
        marker=dict(size=9, color="#0f172a"), showlegend=False, hoverinfo="skip"))
    return _base_layout(fig, title, "Entropy s \u2212 s\u2080 (kJ/kg\u00b7K)", "Temperature (K)")


def sweep_figure(param, values, base, xlabel):
    """Specific thrust and thermal efficiency versus one design parameter."""
    rows = sweep(param, values, **base)
    xs = [x for x, _ in rows]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r["Fs"] for _, r in rows], name="Specific thrust (N\u00b7s/kg)",
                             mode="lines+markers", line=dict(color="#0284c7", width=3)))
    fig.add_trace(go.Scatter(x=xs, y=[r["eta_th"] * 100 for _, r in rows], name="Thermal efficiency (%)",
                             mode="lines+markers", line=dict(color="#ea580c", width=3), yaxis="y2"))
    fig.add_trace(go.Scatter(x=xs, y=[r["tsfc"] for _, r in rows], name="TSFC (g/kN\u00b7s)",
                             mode="lines+markers", line=dict(color="#16a34a", width=3, dash="dot"), yaxis="y2"))
    _base_layout(fig, f"Performance vs {xlabel}", xlabel, "Specific thrust (N\u00b7s/kg)")
    fig.update_layout(yaxis2=dict(title="% or g/(kN\u00b7s)", overlaying="y", side="right", showgrid=False))
    return fig


def comparison_figure(case_a, case_b):
    """Overlay T-s diagrams for two saved cases."""
    fig = None
    if case_a:
        fig = ts_figure(case_a, "A")
    if case_b:
        fig = ts_figure(case_b, "B", fig=fig, color_shift=3)
    if fig is None:
        fig = go.Figure()
    return _base_layout(fig, "Case A (colours) vs Case B (red)", "Entropy s \u2212 s\u2080 (kJ/kg\u00b7K)", "Temperature (K)")
