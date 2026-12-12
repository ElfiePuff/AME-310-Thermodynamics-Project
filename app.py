"""Streamlit interface for the AME 310 Turbojet Engine Simulator.

Run with:   streamlit run app.py

The physics, story and chapter files are the same ones the Dash version uses.
This file replaces ui.py + callbacks.py, and reuses assets/styles.css for the look.
(The original Dash version is kept in dash_app.py.)
"""
import base64
import io
import json
from html import escape
from pathlib import Path

import streamlit as st
import streamlit.components.v2 as components
from PIL import Image

import validation
from config import (CALCULATOR_FIELDS, CHARACTER_IMG, COMPONENT_TITLES, CREDIT, DESIGN_PRESETS,
                    ENGINE_CROP_TOP, FLIGHT_PRESETS, GAME_SUBTITLE, GAME_TITLE, GEOM, HOME_BG,
                    HOTSPOT_X, IMAGE_PATH, INLET_DEFAULTS)
from cycle import run_engine_cycle
from explain import EXPLAIN_INTRO, compute_component
from figures import STATIC_GRAPH, comparison_figure, sweep_figure, ts_figure
from missions import (DEFAULT_PROGRESS, FINAL_LEVEL, LEVELS, complete, is_unlocked, live_text,
                      mission_met, mission_summary)
from performance import component_feedback, engine_feedback, plain_summary
from story import GLOSSARY, GUIDE_NAME, HOW_TO_PLAY, INTRO_PAGES
from thermo import inlet_metrics

BASE = Path(__file__).resolve().parent
ASSETS = BASE / "assets"
s = st.session_state


# ---------------------------------------------------------------------
# Images and styles
# ---------------------------------------------------------------------
@st.cache_data
def data_uri(path, max_width=None):
    """Read an image as a data: URI, shrinking large ones so pages load quickly."""
    image = Image.open(path)
    kind = "JPEG" if image.format == "JPEG" else "PNG"
    if max_width and image.width > max_width:
        image = image.resize((max_width, round(image.height * max_width / image.width)))
    buffer = io.BytesIO()
    image.save(buffer, kind)
    return f"data:image/{kind.lower()};base64,{base64.b64encode(buffer.getvalue()).decode()}"


def find_image(name):
    for folder in (ASSETS, BASE):
        if (folder / name).is_file():
            return folder / name
    return None


# Rules that make Streamlit's own elements look like the Dash ones.
STREAMLIT_CSS = """
.stApp { background:linear-gradient(rgba(5,10,30,.30), rgba(5,10,30,.55)), __BG__ center/cover no-repeat,
         linear-gradient(135deg, #0b1026, #1e3a8a); background-attachment:fixed; }
[data-testid="stHeader"], [data-testid="stSidebar"] { display:none; }
[data-testid="stMainBlockContainer"] { max-width:none; padding:0 0 30px; position:relative; }
.stApp, .stApp :is(p, li, label, button, input, summary, td, th, div.stMarkdown),
[role="dialog"] :is(p, li, label, button, input, div) { font-family:'Rajdhani','Segoe UI',sans-serif; }
.stApp :is(p, label, summary) { font-weight:600; }

/* buttons */
.stApp .stButton button, [role="dialog"] .stButton button {
    background:#0284c7; color:#fff; border:0; border-radius:12px; min-height:48px; padding:10px 20px; }
.stApp .stButton button:hover, [role="dialog"] .stButton button:hover { background:#0369a1; color:#fff; }
.stApp .stButton button p, [role="dialog"] .stButton button p { font-size:18px; font-weight:700; }
.stApp .stButton button:disabled { opacity:.6; }
.stApp [class*="st-key-sec_"] button { background:#475569; }
.stApp [class*="st-key-go_"] button, [role="dialog"] [class*="st-key-go_"] button { background:#16a34a; }
.stApp [class*="st-key-back_"] button { background:rgba(8,12,30,.75); color:#bae6fd; border-radius:999px; }
.st-key-help_fab { position:fixed; top:12px; right:14px; z-index:300; width:auto !important; }
.stApp .st-key-help_fab button { background:#f59e0b; color:#1f2937; border-radius:999px;
    box-shadow:0 4px 14px rgba(0,0,0,.4); }
.st-key-corner { position:absolute; top:20px; left:24px; z-index:5; width:auto !important; }
.st-key-corner_right { position:absolute; top:20px; right:130px; z-index:5; width:auto !important; }

/* white panels and cards */
[class*="st-key-panel_"], [class*="st-key-card_"] {
    background:rgba(255,255,255,.97); color:#0f172a; border-radius:18px; padding:18px 20px;
    box-shadow:0 10px 30px rgba(0,0,0,.35); }
[role="dialog"], [role="dialog"] :is(h1,h2,h3,h4,p,li,dd) { color:#0f172a; }
.st-key-panel_side { gap:.35rem; }
.st-key-card_plain { background:#ecfeff; border:3px solid #22d3ee; }

/* home */
.st-key-home { min-height:100vh; justify-content:center; align-items:center; gap:34px; padding:20px; text-align:center; }
.st-key-menu { width:min(480px, 92vw) !important; margin:0 auto; }
.st-key-menu :is([data-testid="stElementContainer"], .stButton, button) { width:100% !important; }
.stApp .st-key-menu button { justify-content:flex-start; text-align:left; min-height:72px; padding:14px 22px;
    background:rgba(15,23,42,.6); border:2px solid rgba(186,230,253,.85); border-radius:18px;
    backdrop-filter:blur(4px); transition:transform .15s, box-shadow .15s; }
.stApp .st-key-menu button:hover { transform:scale(1.03); background:rgba(56,189,248,.35);
    box-shadow:0 0 24px rgba(56,189,248,.7); }
:is(.st-key-menu, .st-key-trail) button :is(div, span) { justify-content:flex-start !important; text-align:left; }
:is(.st-key-menu, .st-key-trail) button > div { flex:1; }
.st-key-menu button::before { font-size:38px; width:60px; flex:none; }
.stApp .st-key-menu button p { font:700 20px/1.3 'Orbitron',sans-serif; letter-spacing:.08em; }
.st-key-menu button p::after { display:block; font:500 17px 'Rajdhani',sans-serif; letter-spacing:0; color:#bae6fd; }

/* story + briefing */
.st-key-scene { min-height:100vh; justify-content:center; max-width:1000px; margin:0 auto; padding:80px 30px 40px; }
.st-key-card_bubble { border-radius:26px; padding:26px; }
.guide { text-align:center; }
.guide img { height:min(55vh,430px); max-width:100%; object-fit:contain; }

/* chapter map */
.st-key-map { max-width:1150px; margin:0 auto; padding:70px 24px 40px; }
.st-key-trail :is([data-testid="stElementContainer"], .stButton, button) { width:100% !important; }
.stApp .st-key-trail button { justify-content:flex-start; gap:16px; min-height:96px; padding:12px 18px;
    border-radius:18px; background:rgba(15,23,42,.8); border:2px solid rgba(148,163,184,.5); }
.stApp [class*="st-key-node_done_"] button { border-color:#4ade80; background:rgba(22,101,52,.75); }
.stApp [class*="st-key-node_open_"] button { border-color:#38bdf8; }
.stApp [class*="st-key-node_current_"] button { border-color:#fbbf24; background:rgba(120,53,15,.75);
    animation:pulse 1.6s ease-in-out infinite; }
.st-key-trail button::before { flex:none; width:52px; height:52px; border-radius:50%; background:#334155;
    display:flex; align-items:center; justify-content:center; font:900 22px 'Orbitron',sans-serif; }
[class*="st-key-node_current_"] button::before { background:#f59e0b !important; color:#1f2937; }
.stApp .st-key-trail button p { font:700 20px/1.35 'Orbitron',sans-serif; }
.st-key-trail button p::before { display:block; font:600 14px 'Rajdhani',sans-serif; color:#94a3b8; }
.st-key-trail button p::after { display:block; white-space:pre-line; font:600 16px/1.3 'Rajdhani',sans-serif; color:#bae6fd; }

/* task card */
[class*="st-key-task_"] { margin:12px 20px 0; width:calc(100% - 40px) !important; }
[class*="st-key-task_"] .task { margin:0; }

/* simulator + lab */
.st-key-infobar { background:rgba(8,12,30,.93); border-bottom:2px solid #38bdf8; padding:10px 150px 10px 24px; }
.st-key-infobar .info-items { width:100%; }
.st-key-infobar.mission, .st-key-infobar_mission { background:#26619C; border-bottom:2px solid #A7D8FF;
    padding:10px 150px 10px 24px; }
.st-key-simrow { padding:16px 20px 20px; }
.st-key-simrow [data-testid="stColumn"]:first-child { flex:0 0 340px !important; width:340px !important; }
.st-key-simrow [data-testid="stColumn"]:last-child { flex:1 1 0 !important; min-width:0; }
.stApp [class*="st-key-part_"] button { min-height:56px; box-shadow:0 4px 10px rgba(0,0,0,.3); }
.stApp [class*="st-key-part_"] button p { font-size:19px; }
.st-key-parts [data-testid="stElementContainer"] { flex:1 1 130px; }
.st-key-simrow .field-label { margin-top:4px; }
.page-bottom { height:110px; }
.st-key-celebration { position:fixed; inset:0; z-index:350; background:rgba(8,12,30,.85);
    backdrop-filter:blur(6px); justify-content:center; align-items:center; overflow-y:auto; padding:16px;
    text-align:center; color:#fff; }
.st-key-celebration [data-testid="stElementContainer"] { max-width:760px; }
.st-key-cel_buttons { justify-content:center; }
.st-key-celebration img { height:min(35vh,300px); }
@media (max-width:900px) {
  .st-key-simrow [data-testid="stColumn"] { flex:1 1 100% !important; width:100% !important; }
  .st-key-simrow [data-testid="stHorizontalBlock"] { flex-wrap:wrap; }
}
"""


def css_string(text):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\A ")


def load_styles():
    background = find_image(HOME_BG)
    bg = f'url("{data_uri(str(background), 1920)}")' if background else "linear-gradient(#0b1026,#1e3a8a)"
    st.html("<style>@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900"
            "&family=Rajdhani:wght@500;600;700&display=swap');</style>")
    st.html(f"<style>{(ASSETS / 'styles.css').read_text(encoding='utf-8')}"
            f"{STREAMLIT_CSS.replace('__BG__', bg)}</style>")


def character(css_class="character big"):
    path = find_image(CHARACTER_IMG)
    if path:
        return f'<img class="{css_class}" src="{data_uri(str(path), 500)}" alt="Mission guide">'
    return f'<div class="{css_class} placeholder">\U0001F9D1\u200d\U0001F680</div>'


# ---------------------------------------------------------------------
# Clickable engine picture with the particle animation
# ---------------------------------------------------------------------
ENGINE_HTML = """<div class="wrap"><div class="inner">
<img alt="Turbojet engine cutaway"><svg viewBox="0 0 100 100" preserveAspectRatio="none">
<polygon fill="rgba(100,200,255,.35)"></polygon></svg><canvas></canvas><div class="labels"></div>
</div></div>"""

ENGINE_CSS = """
.wrap { position:relative; width:100%; max-width:1100px; margin:0 auto; background:#fff; border-radius:14px;
        overflow:hidden; box-shadow:0 10px 30px rgba(0,0,0,.35); cursor:pointer; }
.inner { position:absolute; left:0; width:100%; }
img, svg, canvas, .labels { position:absolute; inset:0; width:100%; height:100%; }
canvas { pointer-events:none; }
.labels button { position:absolute; transform:translate(-50%, 20px); font:600 12px 'Rajdhani',sans-serif;
        color:#fff; background:rgba(15,23,42,.85); border:1px solid #38bdf8; padding:2px 5px; cursor:pointer; }
.labels i { position:absolute; width:1px; height:20px; background:rgba(15,23,42,.6); }
"""


@st.cache_data
def engine_js():
    """Wrap assets/particles.js so it draws inside the Streamlit component."""
    particles = (ASSETS / "particles.js").read_text(encoding="utf-8")
    for old, new in (("window.GEOM", "data.geom"), ("window.__engine", "data.state"),
                     ("document.getElementById('particle-canvas')", "canvas"),
                     ("const inlet = [], exhaust = [];", "const inlet = store.inlet, exhaust = store.exhaust;"),
                     ("requestAnimationFrame(", "store.raf = requestAnimationFrame(")):
        particles = particles.replace(old, new)
    return """
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  const find = (selector) => parentElement.querySelector(selector);
  const wrap = find('.wrap'), inner = find('.inner'), canvas = find('canvas'), labels = find('.labels');
  const shown = data.height * (1 - data.crop);
  wrap.style.aspectRatio = data.width + ' / ' + shown;
  inner.style.top = (-100 * data.height * data.crop / shown) + '%';
  inner.style.height = (100 * data.height / shown) + '%';
  find('img').src = data.image;
  find('polygon').setAttribute('points', data.wedge);
  canvas.width = data.width; canvas.height = data.height;
  labels.innerHTML = '';
  for (const part of data.parts) {
    const line = document.createElement('i'), tag = document.createElement('button');
    line.style.left = tag.style.left = (100 * part.center) + '%';
    line.style.top = tag.style.top = '66%';
    tag.textContent = part.title;
    tag.onclick = (e) => { e.stopPropagation(); setTriggerValue('part', part.key); };
    labels.append(line, tag);
  }
  wrap.onclick = (e) => {
    const box = inner.getBoundingClientRect();
    let best = null, distance = 40;
    for (const part of data.parts) for (const x of part.xs) for (const y of [0.42, 0.5, 0.58]) {
      const d = Math.hypot(e.clientX - box.left - x * box.width, e.clientY - box.top - (1 - y) * box.height);
      if (d < distance) { distance = d; best = part.key; }
    }
    if (best) setTriggerValue('part', best);
  };
  const store = parentElement.flowStore || (parentElement.flowStore = { inlet: [], exhaust: [], raf: 0 });
  cancelAnimationFrame(store.raf);
""" + particles + """
  return () => cancelAnimationFrame(store.raf);
}
"""


engine_component = components.component("turbojet_engine", html=ENGINE_HTML, css=ENGINE_CSS, js=engine_js())


def engine_clicked():
    part = s.engine_picture.part
    if part in COMPONENT_TITLES:
        pick(part)


def engine_picture(mdot, area):
    path = str(find_image(IMAGE_PATH))
    with Image.open(path) as image:
        height = round(1000 * image.height / image.width)
    fraction = max(0, min(1, (area - 0.001) / 0.199))
    opening = 100 * (GEOM["min_h"] + fraction * (GEOM["max_h"] - GEOM["min_h"]))
    mouth, widest = 100 * GEOM["mouth_x"], 100 * GEOM["max_h"]
    data = dict(
        image=data_uri(path, 1200), width=1000, height=height, crop=ENGINE_CROP_TOP, geom=GEOM,
        wedge=f"0,{50 - widest} {mouth},{50 - opening} {mouth},{50 + opening} 0,{50 + widest}",
        state=dict(mdot=mdot, areaFrac=fraction, paused=s.paused),
        parts=[dict(key=k, title=COMPONENT_TITLES[k], xs=xs, center=sum(xs) / len(xs))
               for k, xs in HOTSPOT_X.items()])
    engine_component(data=json.loads(json.dumps(data)), key="engine_picture", on_part_change=engine_clicked)


# ---------------------------------------------------------------------
# Navigation and small helpers
# ---------------------------------------------------------------------
def go(page, component=None, mission=None, story=None):
    s.page, s.component = page, component
    s.progress = {**s.progress, "active": mission, "done": False, "celebrate": None}
    if page == "map":
        s.progress["seen_story"] = True
    if story is not None:
        s.story_page = story


def pick(component):
    s.component = component


def stat(label, value, unit=""):
    return (f'<div class="stat"><span class="stat-label">{label}</span>'
            f'<span class="stat-value">{value}<small>{unit}</small></span></div>')


def badges(items):
    rows = "".join(f'<li class="fb {level}">{escape(message)}</li>' for level, message in items)
    return f'<ul class="feedback">{rows}</ul>'


def table(headers, rows):
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(c))}</td>" for c in row) + "</tr>" for row in rows)
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def check_mission(source, metrics):
    n = s.progress["active"]
    if n in LEVELS and not s.progress["done"] and mission_met(n, source, metrics):
        s.progress = complete(s.progress, n, mission_summary(n, metrics))
        st.rerun()


def info_bar(items=""):
    mission = s.progress["active"] in LEVELS
    with st.container(key="infobar_mission" if mission else "infobar", horizontal=True,
                      vertical_alignment="center"):
        st.button("\u2190 Map" if mission else "\u2190 Home", key="back_bar", on_click=go,
                  args=("map" if mission else "home",))
        if items:
            st.html(f'<div class="info-items">{items}</div>')


def task_banner():
    n = s.progress["active"]
    if n not in LEVELS:
        return
    level = LEVELS[n]
    if s.progress["done"]:
        with st.container(key="task_done"):
            st.html(f'<div class="task done"><div class="task-title">\u2705 Chapter complete!</div>'
                    f'<div class="task-text">{escape(level["success"])}</div></div>')
            if n < FINAL_LEVEL:
                st.button("Next chapter \u25b6", key="go_next", on_click=open_level, args=(n + 1,))
            else:
                st.button("See my certificate \u25b6", key="go_cert", on_click=go, args=("map",))
        return
    steps = "".join(f"<li>{escape(step)}</li>" for step in level["steps"])
    with st.container(key="task_open"):
        st.html(f'<div class="task"><div class="task-title">{level["emoji"]} Chapter {n}: {escape(level["title"])}</div>'
                f'<div class="task-text">{escape(level["task"])}</div>'
                f'<details class="task-details"><summary>\U0001F4A1 Need a hint?</summary><ol>{steps}</ol>'
                f'<p class="task-hint">{escape(level["hint"])}</p></details></div>')


def live_status(metrics):
    n = s.progress["active"]
    if n in LEVELS and not s.progress["done"]:
        text = live_text(n, metrics)
        if text:
            st.html(f'<div class="task-live">{escape(text)}</div>')


# ---------------------------------------------------------------------
# Pop-ups
# ---------------------------------------------------------------------
@st.dialog("\u2753 How to play", width="large")
def help_window():
    steps = "".join(f"<li>{escape(t)}</li>" for t in HOW_TO_PLAY)
    words = "".join(f"<dt>{escape(a)}</dt><dd>{escape(b)}</dd>" for a, b in GLOSSARY)
    st.html(f'<ol>{steps}</ol><h3>Words to know</h3><dl class="glossary">{words}</dl>')
    if st.button("Got it!", key="go_help"):
        st.rerun()


def equation_window(component):
    def body():
        saved = s.results.get(component)
        results, steps, _ = saved or compute_component(component, [d for _, d in CALCULATOR_FIELDS[component]])
        blocks = "".join(
            f'<div class="step"><div class="step-title">{i}. {escape(title)}</div>'
            f'<div class="eq">{escape(equation)}</div><div class="eq calc">{escape(numbers)}</div>'
            + (f'<p class="step-note">{escape(note)}</p>' if note else "") + "</div>"
            for i, (title, equation, numbers, note) in enumerate(steps, 1))
        items = "".join(f"<li>{escape(r)}</li>" for r in results)
        st.html(f'<p>{escape(EXPLAIN_INTRO[component])}</p>'
                '<p class="step-note">Assumptions: ideal-gas air, R = 0.287 kJ/(kg\u00b7K), '
                f'c_p = 1.005 kJ/(kg\u00b7K), \u03b3 = 1.4.</p>{blocks}<h4>Results</h4><ul>{items}</ul>')
        if st.button("Got it", key="go_explain"):
            st.rerun()
    st.dialog(f"How the {COMPONENT_TITLES[component].lower()} calculation works", width="large")(body)()


def celebration():
    n = s.progress.get("celebrate")
    if n not in LEVELS:
        return
    level = LEVELS[n]
    summary = s.progress["log"].get(str(n), "")
    with st.container(key="celebration"):
        st.html(f'<div class="cel-text"><div class="stars">\u2b50\u2b50\u2b50</div><h1>Great job!</h1>'
                f'<h2>Chapter {n} complete: {escape(level["title"])}</h2>'
                f'<p class="cel-story">{escape(level["success"])}</p>'
                f'<p class="cel-log">\U0001F4D2 Logbook: {escape(summary)}</p></div>'
                f'<div>{character("character cel-char")}</div>')
        with st.container(key="cel_buttons", horizontal=True, horizontal_alignment="center"):
            if n < FINAL_LEVEL:
                st.button("Next chapter \u25b6", key="go_cel_next", on_click=open_level, args=(n + 1,))
            else:
                st.button("See my certificate \U0001F3C6", key="go_cel_cert", on_click=go, args=("map",))
            st.button("Keep playing", key="sec_keep", on_click=lambda: s.progress.update(celebrate=None))
            st.button("Map", key="sec_cel_map", on_click=go, args=("map",))


# ---------------------------------------------------------------------
# Home, story, chapter map, briefing
# ---------------------------------------------------------------------
def home():
    seen = s.progress["seen_story"]
    done = len(s.progress["completed"])
    story_sub = (f"Chapter {min(done + 1, FINAL_LEVEL)} of {FINAL_LEVEL}" if seen and done < FINAL_LEVEL
                 else "Rebuild the engine and save the island" if not seen else "All chapters complete!")
    cards = (("story", "\U0001F680", "Story Mode", story_sub, "map" if seen else "story"),
             ("free", "\U0001F6E0\ufe0f", "Free Play", "Tap the engine and play with it", "simulator"),
             ("lab", "\U0001F9EA", "Engine Lab", "Design a complete engine", "lab"),
             ("check", "\u2705", "Model Check", "Proof the math is right", "validation"))
    st.html("<style>" + "".join(
        f'.st-key-menu_{k} button::before {{ content:"{icon}"; }}'
        f'.st-key-menu_{k} button p::after {{ content:"{css_string(sub)}"; }}'
        for k, icon, _, sub, _ in cards) + "</style>")
    with st.container(key="home"):
        st.html(f'<h1 class="game-title">{escape(GAME_TITLE)}</h1><div class="game-sub">{escape(GAME_SUBTITLE)}</div>')
        with st.container(key="menu"):
            for k, _, title, _, page in cards:
                st.button(title, key=f"menu_{k}", on_click=go, args=(page,),
                          kwargs={"story": 0} if page == "story" else None)
        st.html(f'<div style="text-align:center;color:#cbd5e1;letter-spacing:.1em">{escape(CREDIT)}</div>')


def story():
    i = max(0, min(s.story_page, len(INTRO_PAGES) - 1))
    page = INTRO_PAGES[i]
    last = i == len(INTRO_PAGES) - 1
    with st.container(key="corner"):
        st.button("\u2190 Home", key="back_home", on_click=go, args=("home",))
    with st.container(key="corner_right"):
        st.button("Skip story \u25b6\u25b6", key="back_skip", on_click=go, args=("map",))
    with st.container(key="scene"):
        left, right = st.columns([2, 3], vertical_alignment="center")
        left.html(f'<div class="guide">{character()}</div>')
        with right.container(key="card_bubble"):
            lines = "".join(f'<p class="story-line">{escape(t)}</p>' for t in page["lines"])
            dots = "".join(f'<span class="dot{" on" if j == i else ""}"></span>' for j in range(len(INTRO_PAGES)))
            st.html(f'<div class="scene-emoji">{page["emoji"]}</div><div class="bubble-title">{escape(page["title"])}</div>'
                    f'{lines}<div class="dots">{dots}</div>')
            with st.container(horizontal=True):
                if i > 0:
                    st.button("\u25c0 Back", key="sec_story_back", on_click=go, args=("story",), kwargs={"story": i - 1})
                if last:
                    st.button("Start Chapter 1 \u25b6", key="go_start", on_click=go, args=("map",))
                else:
                    st.button("Next \u25b6", key="go_story", on_click=go, args=("story",), kwargs={"story": i + 1})


def open_level(n):
    s.chapter = n
    go("level")


def chapter_map():
    progress = s.progress
    done = set(progress["completed"])
    log = progress.get("log") or {}
    next_level = next((n for n in LEVELS if n not in done and is_unlocked(progress, n)), None)
    nodes, rules = [], []
    for n, level in LEVELS.items():
        if n in done:
            state, badge, status = "done", "\u2705", "Done!"
        elif is_unlocked(progress, n):
            state, badge, status = ("current" if n == next_level else "open"), str(n), "Tap to play"
        else:
            state, badge, status = "locked", "\U0001F512", f"Finish Chapter {n - 1} first"
        key = f"node_{state}_{n}"
        nodes.append((key, n, f"{level['emoji']} {level['title']}", state == "locked"))
        rules.append(f'.st-key-{key} button::before {{ content:"{badge}"; }}'
                     f'.st-key-{key} button p::before {{ content:"Chapter {n}"; }}'
                     f'.st-key-{key} button p::after {{ content:"{css_string(level["part"] + chr(10) + status)}"; }}')
    st.html(f"<style>{''.join(rules)}</style>")
    with st.container(key="corner"):
        st.button("\u2190 Home", key="back_home", on_click=go, args=("home",))
    with st.container(key="map"):
        left, right = st.columns([11, 9])
        with left:
            st.html('<div class="map-left"><h2>\U0001F5FA\ufe0f Rebuild the Engine</h2></div>')
            with st.container(key="trail"):
                for key, n, title, locked in nodes:
                    st.button(title, key=key, disabled=locked, on_click=open_level, args=(n,))
            with st.container(horizontal=True):
                st.button("Unlock all chapters", key="sec_unlock", on_click=lambda: s.progress.update(unlock_all=True))
                st.button("Start over", key="sec_reset", on_click=reset_progress)
                st.button("Replay story", key="sec_replay", on_click=go, args=("story",), kwargs={"story": 0})
        with right:
            percent = int(100 * len(done) / FINAL_LEVEL)
            rows = "".join(f'<li><b>Chapter {n}: {escape(LEVELS[n]["title"])}</b><br>'
                           f'<span class="log-line">{escape(log.get(str(n)) or "Completed")}</span></li>'
                           for n in sorted(done)) or "<li>Nothing yet. Finish Chapter 1 to fill your logbook!</li>"
            certificate = ('<div class="card certificate"><h2>\U0001F3C6 Certificate of Engineering</h2>'
                           '<p>Chief Engineer of Skylark Island</p>'
                           '<p>You rebuilt the jet engine and the medicine reached the clinic. Great work!</p></div>'
                           if len(done) == FINAL_LEVEL else "")
            st.html(f'<div class="map-right"><div class="map-char">{character("character big-hud")}</div>{certificate}'
                    f'<div class="card"><h3>Your journey</h3><div class="bar"><div class="bar-fill" style="width:{percent}%">'
                    f'</div></div><div class="bar-text">{len(done)} of {FINAL_LEVEL} chapters finished</div></div>'
                    f'<div class="card"><h3>\U0001F4D2 Finished tasks</h3><ul class="logbook">{rows}</ul></div></div>')


def reset_progress():
    s.progress = {**DEFAULT_PROGRESS, "completed": [], "log": {}, "seen_story": True}
    s.results, s.cases = {}, {}


def start_chapter(n):
    source = LEVELS[n]["source"]
    page = "lab" if source == "engine" else "simulator"
    go(page, component=source if source in COMPONENT_TITLES else None, mission=n)


def briefing():
    n = s.chapter
    level = LEVELS[n]
    with st.container(key="corner"):
        st.button("\u2190 Map", key="back_map", on_click=go, args=("map",))
    with st.container(key="scene"):
        left, right = st.columns([2, 3], vertical_alignment="center")
        left.html(f'<div class="guide">{character()}</div>')
        with right.container(key="card_bubble"):
            steps = "".join(f"<li>{escape(step)}</li>" for step in level["steps"])
            st.html(f'<div class="mc-num dark">Chapter {n} of {FINAL_LEVEL}</div>'
                    f'<div class="bubble-title">{level["emoji"]} {escape(level["title"])}</div>'
                    f'<p class="story-line">{GUIDE_NAME}: \u201c{escape(level["story"])}\u201d</p>'
                    f'<div class="goal-box"><div class="goal-label">Your goal</div>'
                    f'<div class="goal-text">{escape(level["task"])}</div></div>'
                    f'<div class="goal-label">How to do it:</div><ol class="steps">{steps}</ol>')
            st.button("Let\u2019s go! \u25b6", key="go_level", on_click=start_chapter, args=(n,))


# ---------------------------------------------------------------------
# Free Play simulator
# ---------------------------------------------------------------------
INTAKE_SLIDERS = (
    ("temp", "Air temperature (\u00b0C)", "How warm the incoming air is.", -50.0, 100.0, 1.0, "%.0f"),
    ("pressure", "Air pressure (kPa)", "How tightly the air is packed.", 1.0, 1000.0, 1.0, "%.0f"),
    ("velocity", "Air speed (m/s)", "How fast the air rushes in.", 0.0, 500.0, 1.0, "%.0f"),
    ("area", "Intake size (m\u00b2)", "How wide the front opening is.", 0.001, 0.2, 0.001, "%.3f"),
)


def reset_intake():
    for name, value in INLET_DEFAULTS.items():
        s.intake[name] = s[f"intake_{name}"] = float(value)


def field(label, tip=""):
    st.html(f'<div class="field-label">{label}</div>' + (f'<div class="field-tip">{tip}</div>' if tip else ""))


def calculator(component):
    st.divider()
    st.button("\u2190 Back to the whole engine", key="sec_whole", on_click=pick, args=(None,))
    st.html(f'<h3>{COMPONENT_TITLES[component]} Calculator</h3><p class="field-tip">{escape(EXPLAIN_INTRO[component])}</p>')
    values = [st.number_input(label, value=float(default), format="%g", key=f"in_{component}_{i}")
              for i, (label, default) in enumerate(CALCULATOR_FIELDS[component])]
    with st.container(horizontal=True):
        calculate = st.button("Calculate", key="go_calc")
        explain = st.button("Show equations", key="sec_explain")
    if calculate:
        try:
            if any(v is None for v in values):
                raise ValueError("Please fill in every box before pressing Calculate.")
            values += [None] * (5 - len(values))
            s.results[component] = compute_component(component, values)
        except (ValueError, TypeError, ArithmeticError) as error:
            s.results.pop(component, None)
            st.error(str(error))
    saved = s.results.get(component)
    if saved:
        results, _, metrics = saved
        items = "".join(f"<li>{escape(r)}</li>" for r in results)
        st.html(f"<h4>Results</h4><ul>{items}</ul>" + badges(component_feedback(component, metrics)))
        if calculate:
            check_mission(component, metrics)
    if explain:
        equation_window(component)


DASH_GROUPS = {
    "compressor": [("T\u2082", "T2", "K", 1), ("P\u2082", "P2", "kPa", 1), ("w", "work", "kJ/kg", 1)],
    "combustor": [("T\u2083", "T3", "K", 1), ("P\u2083", "P3", "kPa", 1), ("q", "q", "kJ/kg", 1)],
    "turbine": [("T\u2084", "T4", "K", 1), ("P\u2084", "P4", "kPa", 1), ("w", "work", "kJ/kg", 1)],
    "nozzle": [("V\u2091", "Ve", "m/s", 1), ("M\u2091", "mach", "", 3), ("T\u2091", "Te", "K", 1)],
}


def dashboard(metrics):
    d = s.intake
    if metrics:
        inlet = (stat("P", f"{d['pressure']:.1f}", "kPa") + stat("T", f"{metrics['T_K']:.1f}", "K")
                 + stat("V", f"{d['velocity']:.1f}", "m/s") + stat("\u1e41", f"{metrics['mdot']:.2f}", "kg/s")
                 + stat("Mach", f"{metrics['mach']:.3f}"))
    else:
        inlet = "".join(stat(x, "\u2014") for x in ("P", "T", "V", "\u1e41", "Mach"))
    groups = f'<div class="dgroup"><div class="dgroup-title">Inlet (live)</div><div class="dstats">{inlet}</div></div>'
    for key, fields in DASH_GROUPS.items():
        data = s.results[key][2] if key in s.results else {}
        stats = "".join(stat(label, f"{data[m]:.{digits}f}" if m in data else "\u2014", unit if data else "")
                        for label, m, unit, digits in fields)
        groups += (f'<div class="dgroup{"" if data else " empty"}"><div class="dgroup-title">'
                   f'{COMPONENT_TITLES[key]}</div><div class="dstats">{stats}</div></div>')
    st.html(f'<div class="page-bottom"></div><div class="dashboard">{groups}</div>')


def simulator():
    # The numbers in the top bar depend on the sliders, so read the sliders' latest values first.
    for name, *_ in INTAKE_SLIDERS:
        s.intake[name] = float(s.get(f"intake_{name}", s.intake[name]))
    metrics = inlet_metrics(s.intake["temp"], s.intake["pressure"], s.intake["velocity"], s.intake["area"])
    items = (stat("Air flow", f"{metrics['mdot']:.1f}", "kg/s") + stat("Air density", f"{metrics['rho']:.2f}", "kg/m\u00b3")
             + stat("Intake width", f"{metrics['D']:.2f}", "m")) if metrics else ""
    info_bar(items)
    task_banner()
    if metrics and s.progress["active"] == 1:
        live_status(metrics)
    with st.container(key="simrow"):
        side, main = st.columns([1, 3])
        with side.container(key="panel_side"):
            st.html('<h3 style="margin:0">Engine Air Intake</h3>')
            for name, label, tip, low, high, step, fmt in INTAKE_SLIDERS:
                key = f"intake_{name}"
                s[key] = s.intake[name]
                field(label, tip)
                st.slider(label, low, high, step=step, format=fmt, key=key, label_visibility="collapsed")
            with st.container(horizontal=True):
                st.button("\u25b6 Resume flow" if s.paused else "\u23f8 Pause flow", key="sec_pause",
                          on_click=lambda: s.update(paused=not s.paused))
                st.button("\u21ba Reset", key="sec_reset_inlet", on_click=reset_intake)
            if s.component is None:
                st.html('<p class="field-tip">\U0001F446 Tap an engine part below the picture to open its calculator.</p>')
            else:
                calculator(s.component)
        with main:
            engine_picture(metrics["mdot"] if metrics else 0, s.intake["area"])
            with st.container(key="parts", horizontal=True):
                for key, title in COMPONENT_TITLES.items():
                    st.button(title, key=f"part_{key}", on_click=pick, args=(key,), width="stretch")
    dashboard(metrics)
    if metrics:
        check_mission("inlet_sliders", metrics)


# ---------------------------------------------------------------------
# Engine Lab
# ---------------------------------------------------------------------
LAB_DEFAULTS = dict(design=None, preset="sls", mdot=20, pr=10.0, T3=1400, T0=15.0, P0=101.325, V0=0.0,
                    etac=0.85, etat=0.88, etan=0.95, nozzle="conv", sweep="pr")


def lab_set(**values):
    for name, value in values.items():
        s.lab[name] = s[f"lab_{name}"] = value


def apply_preset():
    s.lab["preset"] = s.lab_preset
    _, t0, p0, v0 = FLIGHT_PRESETS[s.lab_preset]
    lab_set(T0=float(t0), P0=float(p0), V0=float(v0))


def apply_design():
    s.lab["design"] = s.lab_design
    if s.lab_design in DESIGN_PRESETS:
        _, pr, t3, mdot = DESIGN_PRESETS[s.lab_design]
        lab_set(pr=float(pr), T3=int(t3), mdot=int(mdot))


def seed(name):
    key = f"lab_{name}"
    s[key] = s.lab[name]
    return key


def keep(name):
    s.lab[name] = s[f"lab_{name}"]


def lab_slider(name, label, low, high, step, tip="", fmt=None):
    field(label, tip)
    st.slider(label, low, high, step=step, key=seed(name), format=fmt, label_visibility="collapsed",
              on_change=keep, args=(name,))


COMPARE_ROWS = [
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


def plot(figure, key):
    st.plotly_chart(figure, theme=None, config=STATIC_GRAPH, key=key)


def kpi_cards(res):
    static = res["inputs"]["V0"] == 0
    cards = [("Thrust (push)", f"{res['F_kN']:.2f}", "kN", "main"),
             ("Fuel use (TSFC)", f"{res['tsfc']:.1f}", "g/(kN\u00b7s)", "main"),
             ("Push per kg of air", f"{res['Fs']:.0f}", "N\u00b7s/kg", ""),
             ("Thermal efficiency", f"{res['eta_th'] * 100:.1f}", "%", ""),
             ("Propulsive eff.", "n/a" if static else f"{res['eta_p'] * 100:.1f}", "" if static else "%", ""),
             ("Overall eff.", "n/a" if static else f"{res['eta_o'] * 100:.1f}", "" if static else "%", ""),
             ("Fuel flow", f"{res['m_fuel']:.3f}", "kg/s", "")]
    return '<div class="kpi-row">' + "".join(
        f'<div class="kpi {c}"><div class="kpi-label">{a}</div><div class="kpi-value">{b}<small> {u}</small></div></div>'
        for a, b, u, c in cards) + "</div>"


def lab_controls():
    st.html('<h3 style="margin:0">Engine Lab</h3>')
    field("Pick a starter design")
    s.lab_design = s.lab["design"]
    st.selectbox("Design", list(DESIGN_PRESETS), format_func=lambda k: DESIGN_PRESETS[k][0], index=None,
                 placeholder="Choose a design...", key="lab_design", on_change=apply_design,
                 label_visibility="collapsed")
    field("Where is the plane?")
    st.selectbox("Flight condition", list(FLIGHT_PRESETS), format_func=lambda k: FLIGHT_PRESETS[k][0],
                 key=seed("preset"), on_change=apply_preset, label_visibility="collapsed")
    lab_slider("mdot", "Air gulped per second (kg/s)", 1, 100, 1, "More air means more push.")
    lab_slider("pr", "Squeeze (pressure ratio)", 2.0, 40.0, 0.5, "How hard the compressor squeezes the air.", "%.1f")
    lab_slider("T3", "Flame temperature T\u2083 (K)", 800, 2000, 10,
               "Hotter is stronger, but above 1600 K the metal is in danger.")
    with st.expander("More settings"):
        lab_slider("T0", "Outside temperature (\u00b0C)", -60.0, 50.0, 1.0, fmt="%.0f")
        lab_slider("P0", "Outside pressure (kPa)", 10.0, 105.0, 0.5, fmt="%.1f")
        lab_slider("V0", "Plane speed (m/s)", 0.0, 350.0, 5.0, fmt="%.0f")
        lab_slider("etac", "Compressor quality (efficiency)", 0.6, 1.0, 0.01)
        lab_slider("etat", "Turbine quality (efficiency)", 0.6, 1.0, 0.01)
        lab_slider("etan", "Nozzle quality (efficiency)", 0.8, 1.0, 0.01)
        st.radio("Nozzle shape", ["conv", "cd"], key=seed("nozzle"), on_change=keep, args=("nozzle",),
                 format_func=lambda k: "Simple (convergent)" if k == "conv" else "Flared (convergent\u2013divergent)")


def engine_lab():
    info_bar()
    task_banner()
    status = st.container()
    with st.container(key="simrow"):
        side, main = st.columns([1, 3])
        with side.container(key="panel_side"):
            lab_controls()
            st.divider()
            field("Compare two engines", "Save this engine as A, change something, then save as B.")
            d = s.lab
            base = dict(T0=d["T0"] + 273.15, P0=d["P0"], V0=d["V0"], pr=d["pr"], T3=d["T3"], eta_c=d["etac"],
                        eta_t=d["etat"], eta_n=d["etan"], mdot=d["mdot"], fully_expanded=d["nozzle"] == "cd")
            try:
                result, problem = run_engine_cycle(**base), None
            except ValueError as error:
                result, problem = None, str(error)
            with st.container(horizontal=True):
                if st.button("Save as A", key="save_a", disabled=result is None):
                    s.cases["A"] = result
                if st.button("Save as B", key="save_b", disabled=result is None):
                    s.cases["B"] = result
                st.button("Clear", key="sec_clear", on_click=lambda: s.cases.clear())
        with main:
            if problem:
                st.error(problem)
            else:
                with status:
                    live_status(result)
                with st.container(key="card_plain"):
                    st.html("".join(f'<p class="plain-line">{escape(line)}</p>' for line in plain_summary(result)))
                st.html(kpi_cards(result))
                with st.container(key="card_ts"):
                    st.html('<h4>Temperature map of the engine</h4><p class="field-tip">Each number is a place in the '
                            'engine (1 = after the intake, 5 = the exit).</p>')
                    plot(ts_figure(result), "plot_ts")
                with st.container(key="card_stations"):
                    st.html("<h4>Station data</h4>" + table(
                        ["Place", "T (K)", "P (kPa)", "Note"],
                        [[x["st"], f"{x['T']:.1f}", f"{x['P']:.1f}", x["note"]] for x in result["stations"]]))
                with st.container(key="card_checks"):
                    st.html("<h4>Checks and warnings</h4>" + badges(engine_feedback(result)))
                with st.container(key="card_sweep"):
                    st.html("<h4>What if I change it?</h4>")
                    st.radio("Sweep", ["pr", "T3"], key=seed("sweep"), on_change=keep, args=("sweep",), horizontal=True,
                             format_func=lambda k: "Squeeze (pressure ratio)" if k == "pr" else "Flame temperature",
                             label_visibility="collapsed")
                    variable = s.lab["sweep"]
                    values, label = (([2 + 2 * i for i in range(20)], "squeeze (pressure ratio)") if variable == "pr"
                                     else (list(range(900, 2001, 50)), "flame temperature T\u2083 (K)"))
                    plot(sweep_figure(variable, values, {k: v for k, v in base.items() if k != variable}, label),
                         "plot_sweep")
            a, b = s.cases.get("A"), s.cases.get("B")
            with st.container(key="card_compare"):
                st.html("<h4>Engine A vs Engine B</h4>")
                if not a and not b:
                    st.html('<p>Nothing saved yet. Tap "Save as A", change a slider, then tap "Save as B".</p>')
                else:
                    rows = [[label, fmt.format(read(a)) if a else "\u2014", fmt.format(read(b)) if b else "\u2014",
                             fmt.format(read(b) - read(a)) if a and b else "\u2014"]
                            for label, read, fmt in COMPARE_ROWS]
                    st.html(table(["Quantity", "Engine A", "Engine B", "B \u2212 A"], rows))
                plot(comparison_figure(a, b), "plot_compare")
    if result:
        check_mission("engine", result)


# ---------------------------------------------------------------------
# Model check
# ---------------------------------------------------------------------
def model_check():
    info_bar()
    rows = validation.run_all()
    body = "".join(
        f'<tr><td>{escape(r["name"])}</td><td>{r["expected"]:.6g} {escape(r["unit"])}</td><td>{r["computed"]:.6g}</td>'
        f'<td>{r["error"]:.2e}</td><td>{r["tol"]:.0e}</td>'
        f'<td class="{"pass" if r["passed"] else "fail"}">{"PASS" if r["passed"] else "FAIL"}</td></tr>' for r in rows)
    head = "".join(f"<th>{h}</th>" for h in ("Check", "Expected", "Computed", "Error", "Tolerance", "Result"))
    st.html(f'<div class="card val-card"><h2>Model check</h2><p>{sum(r["passed"] for r in rows)} of {len(rows)} automated '
            'checks pass. Energy, mass, shaft-power and second-law checks are recomputed every time this page loads '
            f'(validation.py).</p><div class="tbl-wrap"><table class="tbl"><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div></div>')


# ---------------------------------------------------------------------
def main():
    st.set_page_config(page_title=GAME_TITLE, page_icon="\u2708\ufe0f", layout="wide")
    defaults = dict(page="home", component=None, story_page=0, chapter=1, paused=False, results={}, cases={},
                    progress={**DEFAULT_PROGRESS, "completed": [], "log": {}},
                    intake={k: float(v) for k, v in INLET_DEFAULTS.items()}, lab=dict(LAB_DEFAULTS))
    for key, value in defaults.items():
        if key not in s:
            s[key] = value
    load_styles()
    with st.container(key="help_fab"):
        show_help = st.button("\u2753 Help", key="help_button")
    {"home": home, "story": story, "map": chapter_map, "level": briefing, "simulator": simulator,
     "lab": engine_lab, "validation": model_check}[s.page]()
    celebration()
    if show_help:
        help_window()


main()
