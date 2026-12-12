"""Streamlit interface for the AME 310 Turbojet Engine Simulator."""
import base64
from copy import deepcopy
from html import escape
import json
import math
import mimetypes
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import html

import validation
from config import (
    ASSETS_DIR, CALCULATOR_FIELDS, CHARACTER_IMG, COMPONENT_TITLES, CREDIT,
    DESIGN_PRESETS, ENGINE_CROP_TOP, FLIGHT_PRESETS, GAME_SUBTITLE, GAME_TITLE,
    GEOM, HOME_BG, HOTSPOT_X, INLET_DEFAULTS,
)
from cycle import run_engine_cycle
from explain import EXPLAIN_INTRO, compute_component
from figures import (
    FIG_HEIGHT, FIG_WIDTH, IMAGE_SOURCE, STATIC_GRAPH, comparison_figure, sweep_figure, ts_figure,
)
from missions import (
    DEFAULT_PROGRESS, FINAL_LEVEL, LEVELS, complete, is_unlocked, live_text,
    mission_met, mission_summary,
)
from performance import component_feedback, engine_feedback, plain_summary
from story import GLOSSARY, HOW_TO_PLAY, INTRO_PAGES
from thermo import inlet_metrics

# Resolve assets next to this file, so it works from any folder and on Streamlit Cloud.
ASSETS = Path(__file__).resolve().parent / ASSETS_DIR
s = st.session_state

BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;800&family=Rajdhani:wght@500;600;700&display=swap');
[data-testid="stAppViewContainer"] { background:#e0eaf5; }
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display:none; }
[data-testid="stMainBlockContainer"] :is(p, li, label, button, input, td, th) {
    font-family:'Rajdhani', sans-serif; font-weight:600; }
[data-testid="stMainBlockContainer"] :is(h1, h2, h3) { font-family:'Orbitron', sans-serif; }
.st-key-help_fab { position:fixed; top:16px; right:18px; z-index:1000; width:auto !important; }
.st-key-help_fab button { background:#f59e0b; border:0; border-radius:999px; padding:10px 22px;
    box-shadow:0 4px 12px rgba(0,0,0,.3); color:#1e293b; }
.st-key-help_fab button:hover { background:#fbbf24; color:#0f172a; }
.st-key-help_fab button p { font-size:18px; font-weight:700; }
</style>
"""

HOME_CSS = """
<style>
[data-testid="stMainBlockContainer"] {
    max-width:none; margin:4px; width:calc(100% - 8px); min-height:calc(100vh - 8px);
    padding:0 16px 40px; border-radius:10px; background:__BACKGROUND__; }
.home-title { font:800 clamp(30px, 5.4vw, 70px)/1.15 'Orbitron', sans-serif; color:white;
    text-align:center; text-shadow:0 0 24px rgba(56,189,248,.85); }
.home-subtitle { font:500 clamp(16px, 1.7vw, 22px) 'Rajdhani', sans-serif; letter-spacing:.14em;
    color:#bae6fd; text-align:center; margin-bottom:14px; }
.home-credit { font:500 14px 'Rajdhani', sans-serif; color:#bae6fd; text-align:center; }
.st-key-home_menu { max-width:484px; width:100% !important; margin:0 auto; gap:17px; }
.st-key-home_menu :is([data-testid="stElementContainer"], .stButton, button) { width:100% !important; }
.st-key-home_menu button {
    min-height:90px; justify-content:flex-start; text-align:left; padding:12px 30px;
    background:rgba(15,23,48,.76); border:2px solid #9cc9e8; border-radius:18px; color:white;
    transition:transform .15s, box-shadow .15s; }
.st-key-home_menu button:is(:hover, :focus-visible) {
    background:rgba(30,58,110,.9); border-color:#e0f2fe; color:white;
    transform:translateY(-2px); box-shadow:0 0 18px rgba(125,211,252,.6); }
.st-key-home_menu button :is(div, span) { justify-content:flex-start !important; }
.st-key-home_menu button > div { flex:1; }
.st-key-home_menu button::before { font-size:36px; width:62px; flex:none; }
.st-key-home_menu button p { font:700 21px/1.3 'Orbitron', sans-serif !important;
    letter-spacing:.04em; text-align:left; }
.st-key-home_menu button p::after { display:block; font:500 17px/1.3 'Rajdhani', sans-serif;
    letter-spacing:.02em; color:#bae6fd; }
__CARDS__
</style>
"""


def css_text(text):
    """Make a string safe to use inside a CSS content: "..." value."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def visit(page, component=None, mission=None):
    s.page = page
    s.component = component
    s.equations = component is not None
    s.progress.update(active=mission, done=False, celebrate=None)


def choose_component(component):
    s.component = component
    s.equations = component is not None


def show_guide():
    image = ASSETS / CHARACTER_IMG
    if image.is_file():
        st.image(str(image), width=180)


def home():
    background = "linear-gradient(135deg, #1b2a6b, #0e7490)"  # used if the image is missing
    image = ASSETS / HOME_BG
    if image.is_file():
        mime = mimetypes.guess_type(image.name)[0] or "image/jpeg"
        encoded = base64.b64encode(image.read_bytes()).decode("ascii")
        background = f'url("data:{mime};base64,{encoded}") center / cover no-repeat'

    chapter = min(len(s.progress["completed"]) + 1, FINAL_LEVEL)
    story_page = "map" if s.progress["seen_story"] else "intro"
    cards = (
        ("story", "🚀", "Story Mode", f"Chapter {chapter} of {FINAL_LEVEL}", story_page),
        ("free", "🛠️", "Free Play", "Tap the engine and play with it", "simulator"),
        ("lab", "🧪", "Engine Lab", "Design a complete engine", "lab"),
        ("check", "✅", "Model Check", "Proof the math is right", "validation"),
    )
    card_css = "\n".join(
        f'.st-key-home_{key} button::before {{ content:"{icon}"; }}\n'
        f'.st-key-home_{key} button p::after {{ content:"{css_text(detail)}"; }}'
        for key, icon, _, detail, _ in cards
    )
    st.markdown(HOME_CSS.replace("__BACKGROUND__", background).replace("__CARDS__", card_css),
                unsafe_allow_html=True)
    st.markdown(f'<div class="home-title">{escape(GAME_TITLE)}</div>'
                f'<div class="home-subtitle">{escape(GAME_SUBTITLE)}</div>',
                unsafe_allow_html=True)
    with st.container(key="home_menu"):
        for key, _, label, _, page in cards:
            st.button(label, key=f"home_{key}", on_click=visit, args=(page,))
    st.markdown(f'<div class="home-credit">{escape(CREDIT)}</div>', unsafe_allow_html=True)


def finish_intro():
    s.progress["seen_story"] = True
    visit("map")


def story_intro():
    index = s.story_index
    scene = INTRO_PAGES[index]
    st.title(f"{scene['emoji']} {scene['title']}")
    show_guide()
    for line in scene["lines"]:
        st.write(line)
    st.caption(f"{index + 1} of {len(INTRO_PAGES)}")
    previous, following, skip = st.columns(3)
    if previous.button("Previous", disabled=index == 0):
        s.story_index -= 1
        st.rerun()
    if index + 1 == len(INTRO_PAGES):
        following.button("Go to chapter map", on_click=finish_intro)
    elif following.button("Next"):
        s.story_index += 1
        st.rerun()
    skip.button("Skip story", on_click=finish_intro)


def chapter_map():
    st.title("Rebuild the Engine")
    completed = s.progress["completed"]
    st.progress(len(completed) / FINAL_LEVEL, f"{len(completed)} of {FINAL_LEVEL} chapters complete")
    if len(completed) == FINAL_LEVEL:
        st.success("🏆 Certificate of Engineering · Chief Engineer of Skylark Island")
        st.write("You rebuilt the jet engine and the medicine reached the clinic.")
    chapters, log = st.columns([3, 2])
    with chapters:
        for n, level in LEVELS.items():
            label = f"Chapter {n} · {level['title']} ({level['part']})"
            if n in completed:
                label += " ✓"
            if st.button(label, key=f"chapter_{n}", disabled=not is_unlocked(s.progress, n)):
                s.chapter = n
                visit("briefing")
                st.rerun()
    with log:
        st.subheader("Logbook")
        for n in completed:
            st.write(f"**{LEVELS[n]['title']}** · {s.progress['log'].get(str(n), 'Completed')}")
        if not completed:
            st.caption("Complete a chapter to record your results here.")
        if st.button("Unlock all chapters"):
            s.progress["unlock_all"] = True
            st.rerun()
        if st.button("Start over"):
            s.progress = deepcopy(DEFAULT_PROGRESS)
            s.progress["seen_story"] = True
            st.rerun()
        if st.button("Replay story"):
            s.story_index = 0
            visit("intro")
            st.rerun()


def task_details(level):
    st.info(level["task"])
    with st.expander("Need a hint?"):
        for index, step in enumerate(level["steps"], 1):
            st.write(f"{index}. {step.replace('blue Calculate', 'Calculate').replace('green Thrust', 'Thrust')}")
        st.write(level["hint"])


def briefing():
    n = s.chapter
    level = LEVELS[n]
    st.title(f"Chapter {n} · {level['title']}")
    st.write(level["story"])
    task_details(level)
    source = level["source"]
    page = "lab" if source == "engine" else "simulator"
    component = source if source in COMPONENT_TITLES else None
    st.button("Start chapter", type="primary", on_click=visit, args=(page, component, n))


def check_mission(source, metrics, live=False):
    n = s.progress["active"]
    if n is None or s.progress["done"]:
        return
    if mission_met(n, source, metrics):
        s.progress = complete(s.progress, n, mission_summary(n, metrics))
        st.rerun()
    if live and LEVELS[n]["source"] == source:
        st.caption(live_text(n, metrics))


def mission_banner():
    n = s.progress["active"]
    if n is None:
        return
    level = LEVELS[n]
    st.subheader(f"Chapter {n} · {level['title']}")
    if not s.progress["done"]:
        task_details(level)
    else:
        st.success(f"{level['success']}  {s.progress['log'][str(n)]}")
        if n < FINAL_LEVEL:
            if st.button("Next chapter"):
                s.chapter = n + 1
                visit("briefing")
                st.rerun()
        else:
            st.button("View certificate", on_click=visit, args=("map",))


def feedback(items):
    styles = {"ok": st.success, "info": st.info, "bad": st.warning}
    for level, message in items:
        styles.get(level, st.info)(message)


def render_flow(mdot, area, paused):
    """Overlay the original particle animation on the cropped engine image."""
    fraction = max(0, min(1, (area - 0.001) / 0.199))
    opening = GEOM["min_h"] + fraction * (GEOM["max_h"] - GEOM["min_h"])
    mouth = GEOM["mouth_x"] * 100
    wide = GEOM["max_h"] * 100
    narrow = opening * 100
    points = f"0,{50-wide} {mouth},{50-narrow} {mouth},{50+narrow} 0,{50+wide}"
    labels = "".join(
        f'<span style="left:{100 * sum(xs) / len(xs)}%">{COMPONENT_TITLES[key]}</span>'
        for key, xs in HOTSPOT_X.items()
    )
    state = json.dumps(dict(mdot=mdot, areaFrac=fraction, paused=paused))
    cropped_height = FIG_HEIGHT * (1 - ENGINE_CROP_TOP)
    ratio = FIG_WIDTH / cropped_height
    max_width = 310 * ratio
    particles = (ASSETS / "particles.js").read_text(encoding="utf-8")
    html(f"""
    <style>
        body {{ margin:0; font: 12px system-ui; }}
        .engine {{ position:relative; max-width:{max_width:.0f}px;
                   aspect-ratio:{ratio:.5f}; margin:auto; overflow:hidden;
                   border-radius:12px; background:#e2e8f0; }}
        .layers {{ position:absolute; width:100%;
                   height:{100 / (1 - ENGINE_CROP_TOP)}%;
                   top:{-100 * ENGINE_CROP_TOP / (1 - ENGINE_CROP_TOP)}%; }}
        img, svg, canvas {{ position:absolute; inset:0; width:100%; height:100%; }}
        span {{ position:absolute; top:72%; transform:translateX(-50%);
               background:#0f172a; color:white; border-radius:5px; padding:4px;
               font-size:clamp(8px, 1.8vw, 12px); }}
    </style>
    <div class="engine"><div class="layers">
        <img src="{IMAGE_SOURCE}" alt="Turbojet engine cutaway">
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            <polygon points="{points}" fill="#38bdf8" opacity=".35"/>
        </svg>
        <canvas id="particle-canvas" width="{FIG_WIDTH}" height="{FIG_HEIGHT}" aria-hidden="true"></canvas>
        {labels}
    </div></div>
    <script>window.GEOM={json.dumps(GEOM)}; window.__engine={state};</script>
    <script>{particles}</script>
    """, height=312)


def reset_intake():
    s.intake.update(INLET_DEFAULTS)
    for name, value in INLET_DEFAULTS.items():
        s[f"intake_{name}"] = float(value)


def component_calculator(component):
    specs = CALCULATOR_FIELDS[component]
    st.subheader(f"{COMPONENT_TITLES[component]} calculator")
    st.write(EXPLAIN_INTRO[component])
    if st.button("Hide equations" if s.equations else "Show equations"):
        s.equations = not s.equations
    explanation = st.container()
    with st.form(f"calculator_{component}"):
        values = [
            st.number_input(label, value=float(default), step=0.01, format="%.4f")
            for label, default in specs
        ]
        submitted = st.form_submit_button("Calculate", type="primary")
    if submitted:
        s.equations = False
        s.calculations.pop(component, None)
        try:
            if not all(math.isfinite(value) for value in values):
                raise ValueError("Enter a finite number in every field.")
            s.calculations[component] = compute_component(component, values)
        except (ValueError, TypeError, ArithmeticError) as error:
            st.error(str(error))
    saved = s.calculations.get(component)
    if s.equations:
        example = saved or compute_component(component, [default for _, default in specs])
        with explanation:
            st.caption("Last calculation" if saved else "Worked example with the default inputs")
            for title, equation, substitution, note in example[1]:
                st.markdown(f"**{title}**")
                st.text(equation)
                st.text(substitution)
                if note:
                    st.caption(note)
    if saved:
        results, _, metrics = saved
        st.markdown("**Results**")
        for result in results:
            st.write(result)
        feedback(component_feedback(component, metrics))
        if submitted:
            check_mission(component, metrics)


def simulator():
    st.title("Turbojet Free Play")
    mission_banner()
    controls, engine = st.columns([1, 2])
    with controls:
        st.subheader("Engine air intake")
        for name, label, minimum, maximum, step in (
            ("temp", "Air temperature (°C)", -50, 100, 1),
            ("pressure", "Air pressure (kPa)", 1, 1000, 1),
            ("velocity", "Air speed (m/s)", 0, 500, 1),
            ("area", "Intake size (m²)", 0.001, 0.2, 0.001),
        ):
            key = f"intake_{name}"
            s[key] = float(s.get(key, s.intake[name]))
            s.intake[name] = st.slider(label, float(minimum), float(maximum),
                                       step=float(step), key=key)
        paused = st.toggle("Pause flow", value=s.flow_paused)
        s.flow_paused = paused
        st.button("Reset intake", on_click=reset_intake)
    intake = s.intake
    metrics = inlet_metrics(intake["temp"], intake["pressure"], intake["velocity"], intake["area"])
    with engine:
        render_flow(metrics["mdot"], intake["area"], paused)
        for column, (key, label) in zip(st.columns(5), COMPONENT_TITLES.items()):
            column.button(label, on_click=choose_component, args=(key,),
                          type="primary" if s.component == key else "secondary")
        columns = st.columns(3)
        columns[0].metric("Air flow", f"{metrics['mdot']:.1f} kg/s")
        columns[1].metric("Air density", f"{metrics['rho']:.2f} kg/m³")
        columns[2].metric("Intake width", f"{metrics['D']:.2f} m")
        check_mission("inlet_sliders", metrics, live=True)
    if s.component is not None:
        st.button("Back to whole engine", on_click=choose_component, args=(None,))
        calculator, illustration = st.columns([1, 1])
        with calculator:
            component_calculator(s.component)
        with illustration:
            path = ASSETS / f"{s.component}.png"
            if path.is_file():
                st.image(str(path), caption=COMPONENT_TITLES[s.component])
    st.subheader("Component dashboard")
    dashboard = [{
        "Component": "Inlet (live)",
        "Readings": f"{intake['pressure']} kPa · {metrics['T_K']:.1f} K · "
                    f"{intake['velocity']} m/s · Mach {metrics['mach']:.3f}",
    }]
    dashboard.extend(
        {"Component": COMPONENT_TITLES[key], "Readings": " · ".join(data[0][:3])}
        for key, data in s.calculations.items()
    )
    st.table(dashboard)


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


def compare_cases():
    st.subheader("Engine A vs Engine B")
    a, b = s.cases.get("A"), s.cases.get("B")
    if a is None and b is None:
        st.caption("Save an engine as A, change a setting, then save the new engine as B.")
        return
    rows = []
    for label, read, template in _COMPARE_ROWS:
        av = read(a) if a else None
        bv = read(b) if b else None
        rows.append({
            "Quantity": label,
            "Engine A": template.format(av) if av is not None else "—",
            "Engine B": template.format(bv) if bv is not None else "—",
            "B − A": template.format(bv - av) if a and b else "—",
        })
    st.dataframe(rows, hide_index=True)
    st.plotly_chart(comparison_figure(a, b), config=STATIC_GRAPH)


ENGINE_DEFAULTS = dict(T0=15.0, P0=101.325, V0=0.0, pr=10.0, T3=1400,
                       mdot=20, eta_c=0.85, eta_t=0.88, eta_n=0.95,
                       fully_expanded=False)


def apply_flight():
    _, temp, pressure, speed = FLIGHT_PRESETS[s.lab_flight]
    s.lab.update(T0=temp, P0=pressure, V0=speed)
    for name in ("T0", "P0", "V0"):
        s[f"lab_{name}"] = s.lab[name]


def apply_design():
    key = s.lab_design
    if key in DESIGN_PRESETS:
        _, pr, temp, mdot = DESIGN_PRESETS[key]
        s.lab.update(pr=pr, T3=int(temp), mdot=int(mdot))
        for name in ("pr", "T3", "mdot"):
            s[f"lab_{name}"] = s.lab[name]


def lab_slider(name, label, low, high, step):
    key = f"lab_{name}"
    s[key] = type(step)(s.get(key, s.lab[name]))
    s.lab[name] = st.slider(label, low, high, step=step, key=key)


def engine_controls():
    st.selectbox("Starter design", ["custom", *DESIGN_PRESETS],
                 format_func=lambda key: DESIGN_PRESETS[key][0] if key in DESIGN_PRESETS else "Custom",
                 key="lab_design", on_change=apply_design)
    st.selectbox("Flight condition", list(FLIGHT_PRESETS),
                 format_func=lambda key: FLIGHT_PRESETS[key][0],
                 key="lab_flight", on_change=apply_flight)
    lab_slider("mdot", "Air gulped per second (kg/s)", 1, 100, 1)
    lab_slider("pr", "Squeeze (pressure ratio)", 2.0, 40.0, 0.5)
    lab_slider("T3", "Flame temperature T₃ (K)", 800, 2000, 10)
    with st.expander("More settings"):
        lab_slider("T0", "Outside temperature (°C)", -60.0, 50.0, 1.0)
        s.setdefault("lab_P0", s.lab["P0"])
        s.lab["P0"] = st.number_input("Outside pressure (kPa)", 10.0, 105.0,
                                     step=0.5, format="%.3f", key="lab_P0")
        lab_slider("V0", "Plane speed (m/s)", 0.0, 350.0, 5.0)
        lab_slider("eta_c", "Compressor efficiency", 0.6, 1.0, 0.01)
        lab_slider("eta_t", "Turbine efficiency", 0.6, 1.0, 0.01)
        lab_slider("eta_n", "Nozzle efficiency", 0.8, 1.0, 0.01)
        s.setdefault("lab_nozzle", s.lab["fully_expanded"])
        s.lab["fully_expanded"] = st.radio(
            "Nozzle shape", [False, True], key="lab_nozzle",
            format_func=lambda flared: "Flared (convergent–divergent)" if flared else "Simple (convergent)",
        )


def engine_lab():
    st.title("Engine Lab")
    mission_banner()
    controls, output = st.columns([1, 2])
    with controls:
        engine_controls()
    base = dict(s.lab, T0=s.lab["T0"] + 273.15)
    try:
        result = run_engine_cycle(**base)
    except ValueError as error:
        result = None
        output.error(str(error))
    with controls:
        st.subheader("Save comparison cases")
        if st.button("Save as A", disabled=result is None):
            s.cases["A"] = result
        if st.button("Save as B", disabled=result is None):
            s.cases["B"] = result
        if st.button("Clear cases", disabled=not s.cases):
            s.cases.clear()
    with output:
        if result is not None:
            check_mission("engine", result, live=True)
            for line in plain_summary(result):
                st.write(line)
            thrust, consumption, fuel = st.columns(3)
            thrust.metric("Thrust", f"{result['F_kN']:.2f} kN")
            consumption.metric("TSFC", f"{result['tsfc']:.1f} g/(kN·s)")
            fuel.metric("Fuel flow", f"{result['m_fuel']:.3f} kg/s")
            specific, thermal, propulsive, overall = st.columns(4)
            specific.metric("Specific thrust", f"{result['Fs']:.0f} N·s/kg")
            thermal.metric("Thermal efficiency", f"{result['eta_th']:.1%}")
            static = result["inputs"]["V0"] == 0
            propulsive.metric("Propulsive efficiency", "n/a" if static else f"{result['eta_p']:.1%}")
            overall.metric("Overall efficiency", "n/a" if static else f"{result['eta_o']:.1%}")
            st.plotly_chart(ts_figure(result), config=STATIC_GRAPH)
            st.subheader("Station data")
            st.dataframe([
                {"Station": station["st"], "T (K)": round(station["T"], 1),
                 "P (kPa)": round(station["P"], 1), "Note": station["note"]}
                for station in result["stations"]
            ], hide_index=True)
            with st.expander("Checks and warnings", expanded=bool(result["warnings"])):
                feedback(engine_feedback(result))
            st.subheader("What if I change it?")
            variable = st.radio("Sweep variable", ["pr", "T3"], horizontal=True,
                                format_func=lambda key: "Pressure ratio" if key == "pr" else "Flame temperature")
            values, label = (range(2, 41, 2), "pressure ratio") if variable == "pr" else (
                range(900, 2001, 50), "flame temperature T₃ (K)")
            sweep_base = {name: value for name, value in base.items() if name != variable}
            st.plotly_chart(sweep_figure(variable, values, sweep_base, label), config=STATIC_GRAPH)
        compare_cases()


def model_check():
    st.title("Model Check")
    results = validation.run_all()
    st.write(f"{sum(row['passed'] for row in results)} of {len(results)} automated checks passed.")
    st.dataframe([
        {"Check": row["name"], "Expected": row["expected"], "Computed": row["computed"],
         "Unit": row["unit"], "Error": row["error"], "Tolerance": row["tol"],
         "Result": "PASS" if row["passed"] else "FAIL"}
        for row in results
    ], hide_index=True)


def main():
    st.set_page_config(page_title=GAME_TITLE, page_icon="✈️", layout="wide",
                       initial_sidebar_state="collapsed")
    for key, default in dict(page="home", component=None, equations=False, story_index=0,
                             progress=DEFAULT_PROGRESS, intake=INLET_DEFAULTS,
                             lab=ENGINE_DEFAULTS, cases={}, calculations={}, flow_paused=False).items():
        if key not in s:
            s[key] = deepcopy(default)
    st.markdown(BASE_CSS, unsafe_allow_html=True)
    with st.container(key="help_fab"):
        with st.popover("❓ Help"):
            for line in HOW_TO_PLAY[:3]:
                st.write(line.replace('blue Task box', 'chapter goal'))
            for term, definition in GLOSSARY:
                st.markdown(f"**{term}** · {definition}")
    if s.page != "home":
        home_column, map_column, _ = st.columns([1, 1, 6])
        home_column.button("Home", on_click=visit, args=("home",))
        if s.page == "briefing" or s.progress["active"]:
            map_column.button("Chapter map", on_click=visit, args=("map",))
    pages = {"home": home, "intro": story_intro, "map": chapter_map,
             "briefing": briefing, "simulator": simulator, "lab": engine_lab,
             "validation": model_check}
    pages[s.page]()


if __name__ == "__main__":
    main()
