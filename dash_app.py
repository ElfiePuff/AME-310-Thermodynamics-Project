"""
app.py  --  entry point.  Run with:   python dash_app.py   then open http://127.0.0.1:8050/

Project layout
--------------
config.py         constants, labels, default values
thermo.py         pure component physics (inlet, compressor, combustor, turbine, nozzle)
cycle.py          integrated engine cycle, sweeps, T-s data
explain.py        step-by-step worked equations
validation.py     conservation / second-law / analytical checks
investigations.py five parametric studies for the report
story.py          the story text, help words, how-to-play lines
missions.py       the 7 story chapters, win conditions, progress logic
performance.py    engineering feedback, warnings, plain-English summaries
figures.py        Plotly figures
ui.py             Dash layouts
callbacks.py      Dash callbacks
assets/           styles.css, particles.js, images
"""
import json

from dash import Dash, dcc, html

import callbacks
import ui
from config import GAME_TITLE, GEOM
from missions import DEFAULT_PROGRESS

FONTS = ("https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900"
         "&family=Rajdhani:wght@500;600;700&display=swap")

app = Dash(__name__, suppress_callback_exceptions=True, external_stylesheets=[FONTS], title=GAME_TITLE)

# The particle script (assets/particles.js) reads its geometry from window.GEOM.
app.index_string = """<!DOCTYPE html>
<html>
<head>
{%metas%}
<title>{%title%}</title>
{%favicon%}
{%css%}
<script>window.GEOM = __GEOM__;</script>
</head>
<body>
{%app_entry%}
<footer>
{%config%}
{%scripts%}
{%renderer%}
</footer>
</body>
</html>
""".replace("__GEOM__", json.dumps(GEOM))

app.layout = html.Div([
    dcc.Location(id="url", refresh="callback-nav"),
    dcc.Store(id="mission-progress", storage_type="session", data=DEFAULT_PROGRESS),
    dcc.Store(id="calc-store", storage_type="session", data={}),
    dcc.Store(id="cases-store", storage_type="session", data={}),
    html.Div(id="page-content"),
    html.Div(id="celebration", className="celebration"),
    ui.make_help_layout(),
])

callbacks.register(app)

if __name__ == "__main__":
    app.run(debug=True)
