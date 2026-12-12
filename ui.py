"""
ui.py  --  Dash layouts (screens, panels, small display helpers).

No callbacks and no physics here. Screens are built from config, story,
missions and figures; the callbacks module fills them with live data.
"""
import os

from dash import dcc, html, get_asset_url

import validation
from config import (ASSETS_DIR, CALCULATOR_FIELDS, COMPONENT_TITLES, CREDIT, CHARACTER_IMG,
                    DESIGN_PRESETS, ENGINE_CROP_TOP, FLIGHT_PRESETS, GAME_SUBTITLE, GAME_TITLE,
                    HOME_BG, INLET_DEFAULTS)
from explain import EXPLAIN_INTRO, compute_component
from figures import ENGINE_GRAPH, FIG_HEIGHT, FIG_WIDTH, STATIC_GRAPH, make_engine_figure
from missions import DEFAULT_PROGRESS, FINAL_LEVEL, LEVELS, is_unlocked
from story import GLOSSARY, GUIDE_NAME, HOW_TO_PLAY, INTRO_PAGES


# ---------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------
def asset_exists(name):
    return os.path.exists(os.path.join(ASSETS_DIR, name))


def character(class_name="character"):
    if asset_exists(CHARACTER_IMG):
        return html.Img(src=get_asset_url(CHARACTER_IMG), className=class_name, alt="Mission guide")
    return html.Div("\U0001F9D1\u200d\U0001F680", className=f"{class_name} placeholder")


def screen_background(fixed=False):
    url = get_asset_url(HOME_BG)
    att = " fixed" if fixed else ""
    return (f"linear-gradient(rgba(5,10,30,.30), rgba(5,10,30,.55)){att}, "
            f"url('{url}') center/cover no-repeat{att}, "
            f"linear-gradient(135deg, #0b1026, #1e3a8a){att}")


def slider(label, sid, tip=None, **kwargs):
    block = [html.Div(label, className="field-label")]
    if tip:
        block.append(html.Div(tip, className="field-tip"))
    block.append(dcc.Slider(id=sid, tooltip={"placement": "bottom", "always_visible": True}, **kwargs))
    return [html.Div(block, className="field")]


def stat(label, value, unit=""):
    return html.Div([html.Span(label, className="stat-label"),
                     html.Span([value, html.Small(unit)], className="stat-value")], className="stat")


def badges(items):
    """Feedback list: [(level, message), ...] -> coloured rows."""
    return html.Ul([html.Li(msg, className=f"fb {lvl}") for lvl, msg in items], className="feedback")


def info_bar(back_href, back_label, extra=None):
    if extra is None:
        extra = html.Div(className="info-items")

    return html.Div(
        [
            dcc.Link(back_label, href=back_href, className="back-link"),
            extra,
        ],
        id="info-bar",
        className="info-bar",
    )

def page_shell(children, fixed_bg=True):
    return html.Div(children, className="sim-page", style={"background": screen_background(fixed=fixed_bg)})


# ---------------------------------------------------------------------
# Help window (global; opened by the floating Help button)
# ---------------------------------------------------------------------
def make_help_layout():
    card = html.Div([
        html.H2("\u2753 How to play"),
        html.Ol([html.Li(t) for t in HOW_TO_PLAY]),
        html.H3("Words to know"),
        html.Dl([item for term, text in GLOSSARY
                 for item in (html.Dt(term), html.Dd(text))], className="glossary"),
        html.Button("Got it!", id="help-close", n_clicks=0, className="btn big-btn"),
    ], className="help-card")
    return html.Div([
        html.Button("\u2753 Help", id="help-open", n_clicks=0, className="help-fab"),
        html.Div(card, id="help-overlay", className="help-overlay"),
    ])


# ---------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------
def make_home_screen(progress):
    seen = (progress or {}).get("seen_story")
    done = len((progress or {}).get("completed", []))
    story_href = "/missions" if seen else "/story?page=0"
    story_sub = (f"Chapter {min(done + 1, FINAL_LEVEL)} of {FINAL_LEVEL}" if seen and done < FINAL_LEVEL
                 else "Rebuild the engine and save the island" if not seen else "All chapters complete!")
    options = [
        ("\U0001F680", "Story Mode", story_sub, story_href),
        ("\U0001F6E0\ufe0f", "Free Play", "Tap the engine and play with it", "/simulator"),
        ("\U0001F9EA", "Engine Lab", "Design a complete engine", "/engine"),
        ("\u2705", "Model Check", "Proof the math is right", "/validation"),
    ]
    buttons = [dcc.Link([html.Span(icon, className="mb-icon"),
                         html.Div([html.Div(title, className="mb-title"), html.Div(sub, className="mb-sub")])],
                        href=href, className="menu-btn") for icon, title, sub, href in options]
    return html.Div([
        html.Div([html.H1(GAME_TITLE, className="game-title"),
                  html.Div(GAME_SUBTITLE, className="game-sub")]),
        html.Div(buttons, className="menu"),
        html.Div(CREDIT, className="home-footer"),
    ], className="home", style={"background": screen_background()})


# ---------------------------------------------------------------------
# Story intro, level map, level briefing
# ---------------------------------------------------------------------
def make_story_page(page):
    page = max(0, min(page, len(INTRO_PAGES) - 1))
    p = INTRO_PAGES[page]
    last = page == len(INTRO_PAGES) - 1
    dots = html.Div([html.Span(className="dot" + (" on" if i == page else "")) for i in range(len(INTRO_PAGES))],
                    className="dots")
    nav = []
    if page > 0:
        nav.append(dcc.Link("\u25c0 Back", href=f"/story?page={page - 1}", className="menu-btn small"))
    nav.append(dcc.Link("Start Chapter 1 \u25b6" if last else "Next \u25b6",
                        href="/missions" if last else f"/story?page={page + 1}",
                        className="menu-btn small go"))
    return html.Div([
        dcc.Link("\u2190 Home", href="/", className="back-link corner"),
        dcc.Link("Skip story \u25b6\u25b6", href="/missions", className="back-link corner right"),
        html.Div(character("character big"), className="guide"),
        html.Div([
            html.Div(p["emoji"], className="scene-emoji"),
            html.Div(p["title"], className="bubble-title"),
            html.Div([html.P(line, className="story-line") for line in p["lines"]]),
            dots,
            html.Div(nav, className="cel-actions"),
        ], className="speech-bubble"),
    ], className="missions-screen", style={"background": screen_background()})


def make_map_page(progress):
    progress = progress or DEFAULT_PROGRESS
    done = set(progress.get("completed", []))
    log = progress.get("log") or {}
    next_level = next((n for n in LEVELS if n not in done and is_unlocked(progress, n)), None)

    nodes = []
    for n, lv in LEVELS.items():
        if n in done:
            state, badge = "done", "\u2705"
        elif is_unlocked(progress, n):
            state, badge = ("current" if n == next_level else "open"), str(n)
        else:
            state, badge = "locked", "\U0001F512"
        body = [html.Div(f"Chapter {n}", className="node-num"),
                html.Div(f"{lv['emoji']} {lv['title']}", className="node-title"),
                html.Div(lv["part"], className="node-part"),
                html.Div("Done!" if n in done else ("Tap to play" if state != "locked" else
                         f"Finish Chapter {n - 1} first"), className="node-status")]
        inner = [html.Div(badge, className="node-badge"), html.Div(body, className="node-body")]
        if state == "locked":
            nodes.append(html.Div(inner, className="node locked"))
        else:
            nodes.append(dcc.Link(inner, href=f"/level?n={n}", className=f"node {state}"))

    pct = int(100 * len(done) / FINAL_LEVEL)
    log_rows = [html.Li([html.B(f"Chapter {n}: {LEVELS[n]['title']}"), html.Br(),
                         html.Span(log.get(str(n)) or "Completed", className="log-line")])
                for n in sorted(done)]
    if not log_rows:
        log_rows = [html.Li("Nothing yet. Finish Chapter 1 to fill your logbook!")]

    right = [
        html.Div([html.H3("Your journey"),
                  html.Div(html.Div(style={"width": f"{pct}%"}, className="bar-fill"), className="bar"),
                  html.Div(f"{len(done)} of {FINAL_LEVEL} chapters finished", className="bar-text")],
                 className="card"),
        html.Div([html.H3("\U0001F4D2 Finished tasks"), html.Ul(log_rows, className="logbook")], className="card"),
    ]
    if len(done) == FINAL_LEVEL:
        right.insert(0, html.Div([
            html.H2("\U0001F3C6 Certificate of Engineering"),
            html.P("Chief Engineer of Skylark Island"),
            html.P("You rebuilt the jet engine and the medicine reached the clinic. Great work!")],
            className="card certificate"))
    tools = html.Div([
        html.Button("Unlock all chapters", id="unlock-all", n_clicks=0, className="btn secondary-btn"),
        html.Button("Start over", id="reset-progress", n_clicks=0, className="btn secondary-btn"),
        dcc.Link("Replay story", href="/story?page=0", className="btn secondary-btn linkbtn"),
    ], className="component-actions tools")

    return html.Div([
        dcc.Link("\u2190 Home", href="/", className="back-link corner"),
        html.Div([
            html.Div([html.H2("\U0001F5FA\ufe0f Rebuild the Engine"), html.Div(nodes, className="trail"), tools],
                     className="map-left"),
            html.Div([html.Div(character("character hud-char big-hud"), className="map-char"), *right],
                     className="map-right"),
        ], className="map-wrap"),
    ], className="map-screen", style={"background": screen_background()})


def make_level_page(n, progress):
    lv = LEVELS.get(n)
    if lv is None:
        return html.Div([dcc.Link("\u2190 Map", href="/missions", className="back-link"),
                         html.H2("Chapter not found")], style={"padding": "30px"})
    if not is_unlocked(progress, n):
        return html.Div([
            dcc.Link("\u2190 Map", href="/missions", className="back-link corner"),
            html.Div(html.Div([html.H2("\U0001F512 Not yet!"),
                               html.P(f"Finish Chapter {n - 1} first."),
                               dcc.Link("Back to the map", href="/missions", className="menu-btn small go")],
                              className="speech-bubble"), className="missions-screen"),
        ], style={"background": screen_background()})
    return html.Div([
        dcc.Link("\u2190 Map", href="/missions", className="back-link corner"),
        html.Div(character("character big"), className="guide"),
        html.Div([
            html.Div(f"Chapter {n} of {FINAL_LEVEL}", className="mc-num dark"),
            html.Div(f"{lv['emoji']} {lv['title']}", className="bubble-title"),
            html.P(f"{GUIDE_NAME}: \u201c{lv['story']}\u201d", className="story-line"),
            html.Div([html.Div("Your goal", className="goal-label"), html.Div(lv["task"], className="goal-text")],
                     className="goal-box"),
            html.Div("How to do it:", className="goal-label"),
            html.Ol([html.Li(step) for step in lv["steps"]], className="steps"),
            html.Div([dcc.Link("Let's go! \u25b6", href=f"{lv['path']}?mission={n}", className="menu-btn small go")],
                     className="cel-actions"),
        ], className="speech-bubble"),
    ], className="missions-screen", style={"background": screen_background()})


def task_banner(progress):
    """Always-visible task card shown on game screens while a chapter is active."""
    progress = progress or {}
    n = progress.get("active")
    if n not in LEVELS:
        return None
    lv = LEVELS[n]
    if progress.get("done"):
        nxt = (dcc.Link("Next chapter \u25b6", href=f"/level?n={n + 1}", className="menu-btn small go")
               if n < FINAL_LEVEL else dcc.Link("See my certificate \u25b6", href="/missions", className="menu-btn small go"))
        return html.Div([html.Div("\u2705 Chapter complete!", className="task-title"),
                         html.Div(lv["success"], className="task-text"), nxt], className="task done")
    return html.Div([
        html.Div(f"{lv['emoji']} Chapter {n}: {lv['title']}", className="task-title"),
        html.Div(lv["task"], className="task-text"),
        html.Details([html.Summary("\U0001F4A1 Need a hint?"),
                      html.Ol([html.Li(s) for s in lv["steps"]]),
                      html.P(lv["hint"], className="task-hint")], className="task-details"),
    ], className="task")


# ---------------------------------------------------------------------
# Free-play simulator (clickable engine + inlet sliders)
# ---------------------------------------------------------------------
def component_buttons(mission_id=None):
    suffix = f"?mission={mission_id}" if mission_id in LEVELS else ""
    return html.Div([
        dcc.Link(COMPONENT_TITLES[c], href=f"/simulator/{c}{suffix}", className="part-btn")
        for c in COMPONENT_TITLES], className="part-buttons")


def make_simulator_page(component=None, mission_id=None):
    d = INLET_DEFAULTS
    sidebar_children = [
        html.H3("Engine Air Intake"),
        *slider("Air temperature (\u00b0C)", "temp-slider", "How warm the incoming air is.",
                min=-50, max=100, step=1, value=d["temp"], marks={-50: "-50", 0: "0", 50: "50", 100: "100"}),
        *slider("Air pressure (kPa)", "pressure-slider", "How tightly the air is packed.",
                min=1, max=1000, step=10, value=d["pressure"], marks={1: "1", 250: "250", 500: "500", 1000: "1000"}),
        *slider("Air speed (m/s)", "velocity-slider", "How fast the air rushes in.",
                min=0, max=500, step=1, value=d["velocity"], marks={0: "0", 100: "100", 250: "250", 500: "500"}),
        *slider("Intake size (m\u00b2)", "area-slider", "How wide the front opening is.",
                min=0.001, max=0.2, step=0.001, value=d["area"],
                marks={0.001: "0.001", 0.05: "0.05", 0.1: "0.1", 0.2: "0.2"}),
        html.Div([
            html.Button("\u23f8 Pause flow", id="engine-toggle", n_clicks=0, className="btn secondary-btn"),
            html.Button("\u21ba Reset", id="reset-inlet", n_clicks=0, className="btn secondary-btn"),
        ], className="component-actions"),
    ]
    if component in COMPONENT_TITLES:
        sidebar_children.append(make_component_controls(component, mission_id))
    else:
        sidebar_children.append(html.P("\U0001F446 Tap an engine part below the picture to open its calculator.",
                                       className="field-tip", style={"marginTop": "16px"}))
    sidebar = html.Div(sidebar_children, className="panel sim-sidebar")

    crop_px = int(FIG_HEIGHT * ENGINE_CROP_TOP)
    shown_h = FIG_HEIGHT - crop_px
    engine = html.Div(
        html.Div([
            dcc.Graph(id="engine-figure", figure=make_engine_figure(15, 200, 100, 0.05), config=ENGINE_GRAPH,
                      style={"width": "100%", "height": "100%"}),
            html.Canvas(id="particle-canvas", width=FIG_WIDTH, height=FIG_HEIGHT, className="particle-canvas"),
        ], className="engine-inner",
            style={"top": f"-{100 * crop_px / shown_h:.3f}%", "height": f"{100 * FIG_HEIGHT / shown_h:.3f}%"}),
        className="engine-wrap", style={"aspectRatio": f"{FIG_WIDTH} / {shown_h}"})

    back_href = "/missions" if mission_id in LEVELS else "/"
    back_label = "\u2190 Map" if mission_id in LEVELS else "\u2190 Home"
    return page_shell([
        info_bar(back_href, back_label, html.Div(id="info-items", className="info-items")),
        html.Div(id="task-banner", className="task-wrap"),
        html.Div(id="task-live", className="task-live"),
        html.Div([sidebar,
                  html.Div([engine, component_buttons(mission_id), dcc.Store(id="particle-params")],
                           className="engine-col")], className="sim-row"),
        html.Div(id="dashboard", className="dashboard"),
        make_equation_modal(component) if component in COMPONENT_TITLES else None,
    ])


def make_component_controls(component, mission_id=None):
    title = COMPONENT_TITLES[component]
    specs = CALCULATOR_FIELDS[component]
    back_href = f"/simulator?mission={mission_id}" if mission_id in LEVELS else "/simulator"
    fields = []
    # Always create param-1..param-5 because the calculator callback reads all five.
    for index in range(5):
        if index < len(specs):
            label, default_value = specs[index]
            style = {"marginBottom": "12px"}
        else:
            label, default_value, style = "", None, {"display": "none"}
        fields.append(html.Div([
            html.Label(label, className="field-label"),
            dcc.Input(id=f"param-{index + 1}", type="number", value=default_value, step="any",
                      style={"width": "100%"}),
        ], style=style))
    return html.Div([
        html.Hr(),
        dcc.Link("\u2190 Back to the whole engine", href=back_href, className="back-link"),
        html.H3(f"{title} Calculator"),
        html.P(EXPLAIN_INTRO[component], className="field-tip"),
        *fields,
        html.Div([html.Button("Calculate", id="calculate-button", n_clicks=0, className="btn big-btn"),
                  html.Button("Show equations", id="show-explain", n_clicks=0, className="btn secondary-btn")],
                 className="component-actions"),
        html.Div(id="calculation-results", className="calculation-results"),
    ], className="component-controls")


def make_explanation(component, steps, results):
    blocks = []
    for i, (title, eq, calc, note) in enumerate(steps, start=1):
        block = [html.Div(f"{i}. {title}", className="step-title"),
                 html.Div(eq, className="eq"), html.Div(calc, className="eq calc")]
        if note:
            block.append(html.P(note, className="step-note"))
        blocks.append(html.Div(block, className="step"))
    return html.Div([
        html.H3(f"How the {COMPONENT_TITLES[component].lower()} calculation works"),
        html.P(EXPLAIN_INTRO[component]),
        html.P("Assumptions: ideal-gas air, R = 0.287 kJ/(kg\u00b7K), c_p = 1.005 kJ/(kg\u00b7K), \u03b3 = 1.4.",
               className="step-note"),
        *blocks,
        html.H4("Results"),
        html.Ul([html.Li(r) for r in results]),
        html.Button("Got it", id="close-explain", n_clicks=0, className="btn big-btn"),
    ], className="modal-card")


def make_equation_modal(component):
    """Worked example (default values), hidden until 'Show equations' is tapped."""
    values = [default for _label, default in CALCULATOR_FIELDS[component]]
    results, steps, _metrics = compute_component(component, values)
    return html.Div(make_explanation(component, steps, results), id="explain-modal",
                    className="modal-backdrop")


# ---------------------------------------------------------------------
# Engine Cycle Lab (integrated engine, comparison mode)
# ---------------------------------------------------------------------
def make_engine_page(mission_id=None):
    back_href = "/missions" if mission_id in LEVELS else "/"
    back_label = "\u2190 Map" if mission_id in LEVELS else "\u2190 Home"
    flight_options = [{"label": v[0], "value": k} for k, v in FLIGHT_PRESETS.items()]
    design_options = [{"label": v[0], "value": k} for k, v in DESIGN_PRESETS.items()]
    sidebar = html.Div([
        html.H3("Engine Lab"),
        html.Div("Pick a starter design", className="field-label"),
        dcc.Dropdown(id="eng-design", options=design_options, placeholder="Choose a design...",
                     clearable=False, searchable=False),
        html.Div("Where is the plane?", className="field-label", style={"marginTop": "12px"}),
        dcc.Dropdown(id="eng-preset", options=flight_options, value="sls", clearable=False, searchable=False),
        *slider("Air gulped per second (kg/s)", "eng-mdot", "More air means more push.",
                min=1, max=100, step=1, value=20, marks={1: "1", 50: "50", 100: "100"}),
        *slider("Squeeze (pressure ratio)", "eng-pr", "How hard the compressor squeezes the air.",
                min=2, max=40, step=0.5, value=10, marks={2: "2", 10: "10", 20: "20", 40: "40"}),
        *slider("Flame temperature T\u2083 (K)", "eng-T3", "Hotter is stronger, but above 1600 K the metal is in danger.",
                min=800, max=2000, step=10, value=1400,
                marks={800: "800", 1400: "1400", 1600: "1600", 2000: "2000"}),
        html.Details([
            html.Summary("More settings"),
            *slider("Outside temperature (\u00b0C)", "eng-T0", min=-60, max=50, step=1, value=15,
                    marks={-60: "-60", 0: "0", 50: "50"}),
            *slider("Outside pressure (kPa)", "eng-P0", min=10, max=105, step=0.5, value=101.325,
                    marks={10: "10", 50: "50", 100: "100"}),
            *slider("Plane speed (m/s)", "eng-V0", min=0, max=350, step=5, value=0,
                    marks={0: "0", 150: "150", 350: "350"}),
            *slider("Compressor quality (efficiency)", "eng-etac", min=0.6, max=1.0, step=0.01, value=0.85,
                    marks={0.6: "0.6", 0.8: "0.8", 1.0: "1.0"}),
            *slider("Turbine quality (efficiency)", "eng-etat", min=0.6, max=1.0, step=0.01, value=0.88,
                    marks={0.6: "0.6", 0.8: "0.8", 1.0: "1.0"}),
            *slider("Nozzle quality (efficiency)", "eng-etan", min=0.8, max=1.0, step=0.01, value=0.95,
                    marks={0.8: "0.8", 0.9: "0.9", 1.0: "1.0"}),
            html.Div("Nozzle shape", className="field-label"),
            dcc.RadioItems(id="eng-nozzle", value="conv", className="radio",
                           options=[{"label": " Simple (convergent)", "value": "conv"},
                                    {"label": " Flared (convergent\u2013divergent)", "value": "cd"}]),
        ], className="more"),
        html.Hr(),
        html.Div("Compare two engines", className="field-label"),
        html.Div("Save this engine as A, change something, then save as B.", className="field-tip"),
        html.Div([html.Button("Save as A", id="save-a", n_clicks=0, className="btn"),
                  html.Button("Save as B", id="save-b", n_clicks=0, className="btn"),
                  html.Button("Clear", id="clear-cases", n_clicks=0, className="btn secondary-btn")],
                 className="component-actions"),
    ], className="panel sim-sidebar")

    main = html.Div([
        html.Div(id="eng-plain", className="card plain"),
        html.Div(id="eng-kpis", className="kpi-row"),
        html.Div([html.H4("Temperature map of the engine"),
                  html.P("Each number is a place in the engine (1 = after the intake, 5 = the exit).",
                         className="field-tip"),
                  dcc.Graph(id="eng-ts", config=STATIC_GRAPH)], className="card"),
        html.Div([html.H4("Station data"), html.Div(id="eng-stations", className="tbl-wrap")], className="card"),
        html.Div([html.H4("Checks and warnings"), html.Div(id="eng-feedback")], className="card"),
        html.Div([
            html.H4("What if I change it?"),
            dcc.RadioItems(id="eng-sweep-param", value="pr", inline=True, className="radio",
                           options=[{"label": " Squeeze (pressure ratio)", "value": "pr"},
                                    {"label": " Flame temperature", "value": "T3"}]),
            dcc.Graph(id="eng-sweep", config=STATIC_GRAPH),
        ], className="card"),
        html.Div([html.H4("Engine A vs Engine B"), html.Div(id="eng-compare", className="tbl-wrap"),
                  dcc.Graph(id="eng-compare-graph", config=STATIC_GRAPH)], className="card"),
        dcc.Store(id="engine-result"),
    ], className="eng-main")

    return page_shell([
        info_bar(back_href, back_label),
        html.Div(id="task-banner", className="task-wrap"),
        html.Div(id="task-live-eng", className="task-live"),
        html.Div([sidebar, main], className="sim-row lab-row"),
    ])


def station_table(stations):
    head = html.Tr([html.Th("Place"), html.Th("T (K)"), html.Th("P (kPa)"), html.Th("Note")])
    rows = [html.Tr([html.Td(s["st"]), html.Td(f"{s['T']:.1f}"), html.Td(f"{s['P']:.1f}"),
                     html.Td(s["note"])]) for s in stations]
    return html.Table([html.Thead(head), html.Tbody(rows)], className="tbl")


def kpi_cards(res):
    def card(label, value, unit="", cls=""):
        return html.Div([html.Div(label, className="kpi-label"),
                         html.Div([value, html.Small(f" {unit}")], className="kpi-value")], className="kpi " + cls)
    static = res["inputs"]["V0"] == 0
    return [
        card("Thrust (push)", f"{res['F_kN']:.2f}", "kN", "main"),
        card("Fuel use (TSFC)", f"{res['tsfc']:.1f}", "g/(kN\u00b7s)", "main"),
        card("Push per kg of air", f"{res['Fs']:.0f}", "N\u00b7s/kg"),
        card("Thermal efficiency", f"{res['eta_th'] * 100:.1f}", "%"),
        card("Propulsive eff.", "n/a" if static else f"{res['eta_p'] * 100:.1f}", "" if static else "%"),
        card("Overall eff.", "n/a" if static else f"{res['eta_o'] * 100:.1f}", "" if static else "%"),
        card("Fuel flow", f"{res['m_fuel']:.3f}", "kg/s"),
    ]


_COMPARE_ROWS = [
    ("Pressure ratio", lambda r: r["inputs"]["pr"], "{:.1f}"),
    ("T\u2083 (K)", lambda r: r["T3"], "{:.0f}"),
    ("Flight speed (m/s)", lambda r: r["inputs"]["V0"], "{:.0f}"),
    ("Net thrust (kN)", lambda r: r["F_kN"], "{:.2f}"),
    ("Specific thrust (N\u00b7s/kg)", lambda r: r["Fs"], "{:.1f}"),
    ("TSFC (g/kN\u00b7s)", lambda r: r["tsfc"], "{:.2f}"),
    ("Thermal efficiency (%)", lambda r: r["eta_th"] * 100, "{:.2f}"),
    ("Overall efficiency (%)", lambda r: r["eta_o"] * 100, "{:.2f}"),
    ("Compressor work (kW)", lambda r: r["W_comp_kW"], "{:.0f}"),
    ("Exit velocity (m/s)", lambda r: r["Ve"], "{:.0f}"),
    ("Fuel flow (kg/s)", lambda r: r["m_fuel"], "{:.3f}"),
]


def comparison_table(case_a, case_b):
    if not case_a and not case_b:
        return html.P("Nothing saved yet. Tap \"Save as A\", change a slider, then tap \"Save as B\".")
    head = html.Tr([html.Th("Quantity"), html.Th("Engine A"), html.Th("Engine B"), html.Th("B \u2212 A")])
    rows = []
    for label, fn, fmt in _COMPARE_ROWS:
        a = fn(case_a) if case_a else None
        b = fn(case_b) if case_b else None
        diff = fmt.format(b - a) if a is not None and b is not None else "\u2014"
        rows.append(html.Tr([html.Td(label), html.Td(fmt.format(a) if a is not None else "\u2014"),
                             html.Td(fmt.format(b) if b is not None else "\u2014"), html.Td(diff)]))
    return html.Table([html.Thead(head), html.Tbody(rows)], className="tbl")


# ---------------------------------------------------------------------
# Validation page
# ---------------------------------------------------------------------
def make_validation_page():
    rows_data = validation.run_all()
    passed = sum(r["passed"] for r in rows_data)
    head = html.Tr([html.Th(h) for h in ("Check", "Expected", "Computed", "Error", "Tolerance", "Result")])
    rows = [html.Tr([html.Td(r["name"]), html.Td(f"{r['expected']:.6g} {r['unit']}"),
                     html.Td(f"{r['computed']:.6g}"), html.Td(f"{r['error']:.2e}"),
                     html.Td(f"{r['tol']:.0e}"),
                     html.Td("PASS" if r["passed"] else "FAIL", className="pass" if r["passed"] else "fail")])
            for r in rows_data]
    return page_shell([
        info_bar("/", "\u2190 Home"),
        html.Div([html.H2("Model check"),
                  html.P(f"{passed} of {len(rows_data)} automated checks pass. Energy, mass, shaft-power and "
                         "second-law checks are recomputed every time this page loads (validation.py)."),
                  html.Div(html.Table([html.Thead(head), html.Tbody(rows)], className="tbl"), className="tbl-wrap")],
                 className="card val-card"),
    ])
