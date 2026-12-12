"""
callbacks.py  --  every Dash callback, registered on the app by register(app).

Routing, story/level progress, the free-play simulator, the component
calculators, and the Engine Cycle Lab live here. Physics comes from
thermo / explain / cycle, figures from figures, layouts from ui.
"""
from urllib.parse import parse_qs

from dash import ALL, Input, Output, State, callback_context, dcc, html, no_update

import ui
from config import (CALCULATOR_FIELDS, COMPONENT_TITLES, DESIGN_PRESETS, FLIGHT_PRESETS,
                    INLET_DEFAULTS)
from cycle import run_engine_cycle
from explain import compute_component
from figures import comparison_figure, make_engine_figure, sweep_figure, ts_figure
from missions import (DEFAULT_PROGRESS, FINAL_LEVEL, LEVELS, complete, live_text, mission_met,
                      mission_summary)
from performance import component_feedback, engine_feedback, plain_summary
from thermo import inlet_metrics

SLIDER_INPUTS = [
    Input("temp-slider", "value"), Input("pressure-slider", "value"),
    Input("velocity-slider", "value"), Input("area-slider", "value"),
]

COMPONENT_DASH = {
    "compressor": ("Compressor", [("T\u2082", "T2", "K", 1), ("P\u2082", "P2", "kPa", 1), ("w", "work", "kJ/kg", 1)]),
    "combustor": ("Combustor", [("T\u2083", "T3", "K", 1), ("P\u2083", "P3", "kPa", 1), ("q", "q", "kJ/kg", 1)]),
    "turbine": ("Turbine", [("T\u2084", "T4", "K", 1), ("P\u2084", "P4", "kPa", 1), ("w", "work", "kJ/kg", 1)]),
    "nozzle": ("Nozzle", [("V\u2091", "Ve", "m/s", 1), ("M\u2091", "mach", "", 3), ("T\u2091", "Te", "K", 1)]),
}


def _query_int(search, key, default=0):
    try:
        return int(parse_qs((search or "").lstrip("?")).get(key, [str(default)])[0])
    except (TypeError, ValueError):
        return default


def register(app):
    # =================================================================
    # Routing and progress
    # =================================================================
    @app.callback(Output("page-content", "children"),
                  Input("url", "pathname"), Input("url", "search"), State("mission-progress", "data"))
    def display_page(pathname, search, progress):
        pathname = (pathname or "/").rstrip("/") or "/"
        progress = progress or DEFAULT_PROGRESS
        mission_id = progress.get("active")
        url_mission = _query_int(search, "mission")
        if url_mission in LEVELS:        # the URL is authoritative on refresh
            mission_id = url_mission

        if pathname == "/":
            return ui.make_home_screen(progress)
        if pathname == "/story":
            return ui.make_story_page(_query_int(search, "page"))
        if pathname == "/missions":
            return ui.make_map_page(progress)
        if pathname == "/level":
            return ui.make_level_page(_query_int(search, "n", 1), progress)
        if pathname == "/simulator":
            return ui.make_simulator_page(mission_id=mission_id)
        if pathname.startswith("/simulator/"):
            component = pathname.split("/")[-1].lower()
            if component in COMPONENT_TITLES:
                return ui.make_simulator_page(component=component, mission_id=mission_id)
        if pathname == "/engine":
            return ui.make_engine_page(mission_id=mission_id)
        if pathname == "/validation":
            return ui.make_validation_page()
        return html.Div([dcc.Link("\u2190 Home", href="/", className="back-link"), html.H2("Page not found")],
                        style={"padding": "30px"})

    @app.callback(Output("info-bar", "style"), Input("mission-progress", "data"))
    def color_mission_bar(progress):
        if (progress or {}).get("active") in LEVELS:
            return {"backgroundColor": "#26619C", "borderBottom": "2px solid #A7D8FF"}
        return {}

    @app.callback(Output("mission-progress", "data"),
                  Input("url", "pathname"), Input("url", "search"), State("mission-progress", "data"))
    def sync_mission_state(pathname, search, progress):
        progress = dict(progress or DEFAULT_PROGRESS)
        pathname = (pathname or "/").rstrip("/") or "/"
        if pathname in ("/", "/validation", "/story", "/level"):
            progress.update(active=None, done=False, celebrate=None)
            return progress
        if pathname == "/missions":
            progress.update(active=None, done=False, celebrate=None, seen_story=True)
            return progress
        if pathname in ("/simulator", "/engine") or pathname.startswith("/simulator/"):
            mid = _query_int(search, "mission")
            if mid in LEVELS:
                progress.update(active=mid, done=False, celebrate=None)
                return progress
            if pathname in ("/simulator", "/engine"):
                progress.update(active=None, done=False, celebrate=None)
                return progress
        return no_update

    @app.callback(Output("task-banner", "children"),
                  Input("mission-progress", "data"), Input("url", "pathname"))
    def render_task(progress, pathname):
        return ui.task_banner(progress)

    # ---- map tools: unlock everything / start over --------------------
    @app.callback(Output("mission-progress", "data", allow_duplicate=True),
                  Output("url", "search", allow_duplicate=True),
                  Input("unlock-all", "n_clicks"), Input("reset-progress", "n_clicks"),
                  State("mission-progress", "data"), prevent_initial_call=True)
    def map_tools(unlock_clicks, reset_clicks, progress):
        trigger = callback_context.triggered_id
        progress = dict(progress or DEFAULT_PROGRESS)
        if trigger == "unlock-all" and unlock_clicks:
            progress["unlock_all"] = True
            return progress, f"?t={unlock_clicks}"
        if trigger == "reset-progress" and reset_clicks:
            fresh = dict(DEFAULT_PROGRESS)
            fresh["seen_story"] = True
            return fresh, f"?t=r{reset_clicks}"
        return no_update, no_update

    # ---- help window --------------------------------------------------
    @app.callback(Output("help-overlay", "className"),
                  Input("help-open", "n_clicks"), Input("help-close", "n_clicks"), prevent_initial_call=True)
    def toggle_help(_open, _close):
        return "help-overlay show" if callback_context.triggered_id == "help-open" else "help-overlay"

    # ---- celebration overlay -----------------------------------------
    @app.callback(Output("celebration", "children"), Output("celebration", "className"),
                  Input("mission-progress", "data"))
    def render_celebration(progress):
        progress = progress or {}
        cel = progress.get("celebrate")
        if cel not in LEVELS:
            return None, "celebration"
        lv = LEVELS[cel]
        summary = (progress.get("log") or {}).get(str(cel), "")
        if cel < FINAL_LEVEL:
            nxt = dcc.Link("Next chapter \u25b6", href=f"/level?n={cel + 1}", className="menu-btn small go")
        else:
            nxt = dcc.Link("See my certificate \U0001F3C6", href="/missions", className="menu-btn small go")
        return (html.Div([
            html.Div([
                html.Div("\u2b50\u2b50\u2b50", className="stars"),
                html.H1("Great job!"),
                html.H2(f"Chapter {cel} complete: {lv['title']}"),
                html.P(lv["success"], className="cel-story"),
                html.P(f"\U0001F4D2 Logbook: {summary}", className="cel-log") if summary else None,
                html.Div([nxt,
                          html.Button("Keep playing", id="close-celebration", n_clicks=0, className="menu-btn small"),
                          dcc.Link("Map", href="/missions", className="menu-btn small")],
                         className="cel-actions"),
            ], className="cel-text"),
            ui.character("character cel-char"),
        ], className="cel-card"), "celebration show")

    @app.callback(Output("mission-progress", "data", allow_duplicate=True),
                  Input("close-celebration", "n_clicks"), State("mission-progress", "data"),
                  prevent_initial_call=True)
    def close_celebration(n_clicks, progress):
        if not n_clicks:
            return no_update
        progress = dict(progress or DEFAULT_PROGRESS)
        progress["celebrate"] = None
        return progress

    # =================================================================
    # Free-play simulator: engine figure, particles, dashboard
    # =================================================================
    @app.callback(Output("engine-figure", "figure"), *SLIDER_INPUTS)
    def update_engine_figure(temp_c, pressure_kpa, velocity, area):
        return make_engine_figure(temp_c, pressure_kpa, velocity, area)

    # Feeds the live mass flow (and the pause state) to the particle animation.
    app.clientside_callback(
        """
        function(t, p, v, a, clicks) {
            const tk = t + 273.15;
            const rho = (tk > 0 && p > 0) ? p / (0.287 * tk) : 0;
            const mdot = rho * v * a;
            const f = Math.max(0, Math.min(1, (a - 0.001) / (0.2 - 0.001)));
            const paused = ((clicks || 0) % 2) === 1;
            window.__engine = {mdot: mdot, areaFrac: f, paused: paused};
            return [window.__engine, paused ? "\\u25b6 Resume flow" : "\\u23f8 Pause flow"];
        }
        """,
        Output("particle-params", "data"), Output("engine-toggle", "children"),
        *SLIDER_INPUTS, Input("engine-toggle", "n_clicks"),
    )

    @app.callback(Output("temp-slider", "value"), Output("pressure-slider", "value"),
                  Output("velocity-slider", "value"), Output("area-slider", "value"),
                  Input("reset-inlet", "n_clicks"), prevent_initial_call=True)
    def reset_inlet(n_clicks):
        d = INLET_DEFAULTS
        return d["temp"], d["pressure"], d["velocity"], d["area"]

    @app.callback(Output("dashboard", "children"), Output("info-items", "children"),
                  Output("task-live", "children"),
                  *SLIDER_INPUTS, Input("calc-store", "data"), Input("mission-progress", "data"))
    def update_dashboard(temp_c, pressure_kpa, velocity, area, calc, progress):
        calc = calc or {}
        m = inlet_metrics(temp_c, pressure_kpa, velocity, area)
        if m:
            inlet_stats = [ui.stat("P", f"{pressure_kpa:.1f}", "kPa"), ui.stat("T", f"{m['T_K']:.1f}", "K"),
                           ui.stat("V", f"{velocity:.1f}", "m/s"), ui.stat("\u1e41", f"{m['mdot']:.2f}", "kg/s"),
                           ui.stat("Mach", f"{m['mach']:.3f}")]
        else:
            inlet_stats = [ui.stat(lbl, "\u2014") for lbl in ("P", "T", "V", "\u1e41", "Mach")]
        groups = [html.Div([html.Div("Inlet (live)", className="dgroup-title"),
                            html.Div(inlet_stats, className="dstats")], className="dgroup")]
        for key, (title, fields) in COMPONENT_DASH.items():
            data = calc.get(key)
            stats = []
            for label, mkey, unit, digits in fields:
                value = f"{data[mkey]:.{digits}f}" if data and mkey in data else "\u2014"
                stats.append(ui.stat(label, value, unit if data else ""))
            groups.append(html.Div([html.Div(title, className="dgroup-title"), html.Div(stats, className="dstats")],
                                   className="dgroup" + ("" if data else " empty")))
        if m:
            info = [ui.stat("Air flow", f"{m['mdot']:.1f}", "kg/s"),
                    ui.stat("Air density", f"{m['rho']:.2f}", "kg/m\u00b3"),
                    ui.stat("Intake width", f"{m['D']:.2f}", "m")]
        else:
            info = [ui.stat(label, "\u2014") for label in ("Air flow", "Air density", "Intake width")]
        live = ""
        active = (progress or {}).get("active")
        if m and active == 1 and not (progress or {}).get("done"):
            live = live_text(1, m)
        return groups, info, live

    @app.callback(Output("mission-progress", "data", allow_duplicate=True), *SLIDER_INPUTS,
                  State("mission-progress", "data"), prevent_initial_call=True)
    def check_inlet_mission(temp_c, pressure_kpa, velocity, area, progress):
        progress = progress or {}
        if progress.get("active") != 1 or progress.get("done"):
            return no_update
        m = inlet_metrics(temp_c, pressure_kpa, velocity, area)
        if m and mission_met(1, "inlet_sliders", m):
            return complete(progress, 1, mission_summary(1, m))
        return no_update

    @app.callback(Output("url", "pathname"), Output("url", "search", allow_duplicate=True),
                  Input("engine-figure", "clickData"), State("mission-progress", "data"),
                  prevent_initial_call=True)
    def open_component_page(click_data, progress):
        if not click_data:
            return no_update, no_update
        component = click_data["points"][0].get("customdata")
        if component not in COMPONENT_TITLES:
            return no_update, no_update
        mission_id = (progress or {}).get("active")
        search = f"?mission={mission_id}" if mission_id in LEVELS else ""
        return f"/simulator/{component}", search

    # =================================================================
    # Component calculators + equation pop-up
    # =================================================================
    @app.callback(
        Output("calculation-results", "children"), Output("explain-modal", "children"),
        Output("explain-modal", "className"), Output("mission-progress", "data", allow_duplicate=True),
        Output("calc-store", "data"),
        Input("calculate-button", "n_clicks"),
        State("param-1", "value"), State("param-2", "value"), State("param-3", "value"),
        State("param-4", "value"), State("param-5", "value"),
        State("url", "pathname"), State("mission-progress", "data"), State("calc-store", "data"),
        prevent_initial_call=True)
    def calculate_component(n_clicks, p1, p2, p3, p4, p5, pathname, progress, calc_store):
        nothing = (no_update,) * 5
        if not n_clicks:
            return nothing
        component = (pathname or "").strip("/").split("/")[-1].lower()
        if component not in COMPONENT_TITLES:
            return nothing
        values = [p1, p2, p3, p4, p5]
        try:
            if any(v is None for v in values[:len(CALCULATOR_FIELDS[component])]):
                raise ValueError("Please fill in every box before pressing Calculate.")
            values = [float(v) if v is not None else None for v in values]
            results, steps, metrics = compute_component(component, values)
        except (ValueError, TypeError, ZeroDivisionError) as error:
            return (html.Div(f"\u26a0\ufe0f {error}", className="fb bad"), no_update, "modal-backdrop",
                    no_update, no_update)

        store = dict(calc_store or {})
        store[component] = metrics
        progress = progress or {}
        mid = progress.get("active")
        new_progress = no_update
        if mid in LEVELS and not progress.get("done") and mission_met(mid, component, metrics):
            new_progress = complete(progress, mid, mission_summary(mid, metrics))
        shown = html.Div([html.H4("Results"), html.Ul([html.Li(r) for r in results]),
                          ui.badges(component_feedback(component, metrics))])
        return (shown, ui.make_explanation(component, steps, results), "modal-backdrop", new_progress, store)

    @app.callback(Output("explain-modal", "className", allow_duplicate=True),
                  Input("show-explain", "n_clicks"), prevent_initial_call=True)
    def show_explanation(n_clicks):
        return "modal-backdrop show" if n_clicks else no_update

    @app.callback(Output("explain-modal", "className", allow_duplicate=True),
                  Input("close-explain", "n_clicks"), prevent_initial_call=True)
    def close_explanation(n_clicks):
        return "modal-backdrop" if n_clicks else no_update

    # =================================================================
    # Engine Cycle Lab
    # =================================================================
    @app.callback(Output("eng-T0", "value"), Output("eng-P0", "value"), Output("eng-V0", "value"),
                  Input("eng-preset", "value"), prevent_initial_call=True)
    def apply_flight_preset(key):
        _label, t0, p0, v0 = FLIGHT_PRESETS[key]
        return t0, p0, v0

    @app.callback(Output("eng-pr", "value"), Output("eng-T3", "value"), Output("eng-mdot", "value"),
                  Input("eng-design", "value"), prevent_initial_call=True)
    def apply_design_preset(key):
        if key not in DESIGN_PRESETS:
            return no_update, no_update, no_update
        _label, pr, t3, mdot = DESIGN_PRESETS[key]
        return pr, t3, mdot

    @app.callback(
        Output("eng-plain", "children"), Output("eng-kpis", "children"), Output("eng-stations", "children"),
        Output("eng-feedback", "children"), Output("eng-ts", "figure"), Output("eng-sweep", "figure"),
        Output("engine-result", "data"), Output("task-live-eng", "children"),
        Input("eng-T0", "value"), Input("eng-P0", "value"), Input("eng-V0", "value"),
        Input("eng-pr", "value"), Input("eng-T3", "value"), Input("eng-etac", "value"),
        Input("eng-etat", "value"), Input("eng-etan", "value"), Input("eng-mdot", "value"),
        Input("eng-nozzle", "value"), Input("eng-sweep-param", "value"),
        Input("mission-progress", "data"))
    def update_engine_lab(t0c, p0, v0, pr, t3, etac, etat, etan, mdot, nozzle, sweep_param, progress):
        base = dict(T0=t0c + 273.15, P0=p0, V0=v0, pr=pr, T3=t3, eta_c=etac, eta_t=etat,
                    eta_n=etan, mdot=mdot, fully_expanded=(nozzle == "cd"))
        try:
            res = run_engine_cycle(**base)
        except ValueError as error:
            return (html.Div(f"\u26a0\ufe0f {error}", className="fb bad"), "", "", "", no_update, no_update,
                    None, "")
        if sweep_param == "pr":
            values, label = [2 + 2 * i for i in range(20)], "squeeze (pressure ratio)"
        else:
            values, label = list(range(900, 2001, 50)), "flame temperature T\u2083 (K)"
        sweep_base = {k: v for k, v in base.items() if k != sweep_param}
        plain = [html.P(line, className="plain-line") for line in plain_summary(res)]
        active = (progress or {}).get("active")
        live = live_text(active, res) if active in LEVELS and not (progress or {}).get("done") else ""
        return (plain, ui.kpi_cards(res), ui.station_table(res["stations"]), ui.badges(engine_feedback(res)),
                ts_figure(res), sweep_figure(sweep_param, values, sweep_base, label), res, live)

    @app.callback(Output("mission-progress", "data", allow_duplicate=True),
                  Input("engine-result", "data"), State("mission-progress", "data"),
                  prevent_initial_call=True)
    def check_engine_mission(res, progress):
        progress = progress or {}
        active = progress.get("active")
        if not res or active not in LEVELS or progress.get("done"):
            return no_update
        if mission_met(active, "engine", res):
            return complete(progress, active, mission_summary(active, res))
        return no_update

    @app.callback(Output("cases-store", "data"),
                  Input("save-a", "n_clicks"), Input("save-b", "n_clicks"), Input("clear-cases", "n_clicks"),
                  State("engine-result", "data"), State("cases-store", "data"), prevent_initial_call=True)
    def save_case(_a, _b, _clear, res, cases):
        cases = dict(cases or {})
        trigger = callback_context.triggered_id
        if trigger == "clear-cases":
            return {}
        if res and trigger == "save-a":
            cases["A"] = res
        elif res and trigger == "save-b":
            cases["B"] = res
        else:
            return no_update
        return cases

    @app.callback(Output("eng-compare", "children"), Output("eng-compare-graph", "figure"),
                  Input("cases-store", "data"))
    def show_comparison(cases):
        cases = cases or {}
        return (ui.comparison_table(cases.get("A"), cases.get("B")),
                comparison_figure(cases.get("A"), cases.get("B")))
