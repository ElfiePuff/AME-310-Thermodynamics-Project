# Turbojet Engine Simulator (AME 310)

## Run it
    pip install dash plotly pillow
    python app.py
Then open http://127.0.0.1:8050/

Put these files before you run:
- `turbojet_engine.png` next to `app.py` (your engine picture)
- `assets/home_background.jpg` and `assets/character.png` (optional; a gradient and an emoji appear if missing)

## How it plays
- **Story Mode**: a short story, then a map of 7 chapters. Each chapter has a goal, steps, a hint,
  and a "finished tasks" logbook. Chapters unlock one at a time (map buttons: "Unlock all chapters",
  "Start over", "Replay story").
- **Free Play**: tap the engine (or the big part buttons) to open each component calculator.
- **Engine Lab**: one complete engine, with comparison (A vs B), a T-s diagram and a "what if" graph.
- **Model Check**: the validation results (energy, mass, second law, ideal Brayton limit).
- The yellow **Help** button (top right) explains how to play and the key words.
- All graphs are locked (no zoom, drag or double-click) so touchscreens work smoothly.

## Files
config.py, thermo.py, cycle.py, explain.py, validation.py, investigations.py   (physics, no Dash)
story.py, missions.py, performance.py                                         (story text, chapters, feedback)
figures.py, ui.py, callbacks.py, app.py                                       (interface)
assets/styles.css, assets/particles.js                                        (look and animation)

Run `python validation.py` or `python investigations.py` for the numbers used in the report.
