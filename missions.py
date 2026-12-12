"""
missions.py  --  the seven story chapters ("levels"), win conditions, and progress.

Pure Python (no Dash). To change a goal, edit LEVELS (text) and mission_met()
(the numbers). Each level is an engineering target, not an arbitrary score.
"""
from config import TIT_LIMIT_K

LEVELS = {
    1: dict(
        title="Breathe In", part="Inlet", emoji="\U0001F32C\ufe0f", color="#0369a1",
        path="/simulator", source="inlet_sliders",
        story="The engine needs to breathe. Let's open the air intake the right amount.",
        task="Make the engine take in between 15 and 30 kg of air every second.",
        steps=["Look at the sliders on the left.",
               "Move the Air speed slider (or the Intake size slider) to the right.",
               "Watch \"Air flow\" at the top. Get it between 15 and 30."],
        hint="Faster air or a bigger intake means more air. Try Air speed = 150 m/s.",
        goal="Air flow 15 to 30 kg/s",
        success="Air is rushing in! The engine is breathing again.",
    ),
    2: dict(
        title="Squeeze It", part="Compressor", emoji="\U0001F5DC\ufe0f", color="#7c3aed",
        path="/simulator/compressor", source="compressor",
        story="Now the compressor must squeeze the air. More squeeze means more power later.",
        task="Squeeze the air to at least 1000 kPa without letting it get hotter than 700 K.",
        steps=["Find the box called \"Pressure ratio\".",
               "Type a bigger number, such as 5.",
               "Press the blue Calculate button."],
        hint="Try Pressure ratio = 5. Press Calculate and read the results below.",
        goal="Pressure \u2265 1000 kPa and temperature \u2264 700 K",
        success="The compressor is humming. The air is squeezed tight!",
    ),
    3: dict(
        title="Light the Fire", part="Combustor", emoji="\U0001F525", color="#c2410c",
        path="/simulator/combustor", source="combustor",
        story="Time to burn fuel! The air must get hot, but not so hot that the metal melts.",
        task="Heat the air to between 1400 K and 1600 K.",
        steps=["Find the box called \"Target outlet temperature\".",
               "Type a number between 1400 and 1600.",
               "Press Calculate."],
        hint="Try 1500. Above 1600 K the engine parts would be in danger.",
        goal="Outlet temperature 1400 to 1600 K",
        success="The flame is steady and the air is glowing hot!",
    ),
    4: dict(
        title="Spin the Wheel", part="Turbine", emoji="\U0001F300", color="#0f766e",
        path="/simulator/turbine", source="turbine",
        story="Hot air spins the turbine wheel. That wheel keeps the compressor running.",
        task="Make the turbine produce at least 350 kJ of work for every kg of air.",
        steps=["Find the box called \"Expansion ratio\".",
               "Type a bigger number, such as 5.",
               "Press Calculate."],
        hint="Try Expansion ratio = 5. A bigger ratio lets the turbine take out more work.",
        goal="Turbine work \u2265 350 kJ/kg",
        success="The turbine is spinning fast. The engine has a heartbeat!",
    ),
    5: dict(
        title="Shoot It Out", part="Nozzle", emoji="\U0001F4A8", color="#b91c1c",
        path="/simulator/nozzle", source="nozzle",
        story="The nozzle turns hot air into a fast jet. That jet is what pushes the plane.",
        task="Make the air leave the nozzle at 600 m/s or faster.",
        steps=["Find the box called \"Inlet total temperature\".",
               "Type a hotter number, such as 1200.",
               "Press Calculate."],
        hint="Try 1200. Hotter air shoots out faster.",
        goal="Exit speed \u2265 600 m/s",
        success="Whoosh! The jet is roaring!",
    ),
    6: dict(
        title="Engine Test", part="Whole engine", emoji="\U0001F9EA", color="#047857",
        path="/engine", source="engine",
        story="All five parts are fixed. Let's run the whole engine on the test stand.",
        task="Make the engine push with at least 18 kN of thrust, and keep every temperature safe.",
        steps=["Find the slider called \"Air gulped per second\".",
               "Slide it to the right (try 25).",
               "Watch the green Thrust card at the top."],
        hint="More air means more push. Try Air gulped per second = 25.",
        goal="Thrust \u2265 18 kN and temperatures safe",
        success="The test engine is strong and safe!",
    ),
    7: dict(
        title="Rescue Flight", part="Whole engine", emoji="\U0001F681", color="#4338ca",
        path="/engine", source="engine",
        story="Final test! The rescue flight needs a strong engine that also saves fuel.",
        task="Reach at least 20 kN of thrust and use no more than 22 units of fuel per push (TSFC), with safe temperatures.",
        steps=["Raise \"Air gulped per second\" for more thrust (try 30).",
               "Raise \"Squeeze\" (pressure ratio) to save fuel (try 20).",
               "Watch Thrust and Fuel use at the top."],
        hint="Try Air gulped per second = 30 and Squeeze = 20. Keep the flame temperature at 1400 K.",
        goal="Thrust \u2265 20 kN, fuel use \u2264 22, temperatures safe",
        success="Takeoff! The medicine is on its way to the island!",
    ),
}

FINAL_LEVEL = max(LEVELS)

# Kept for modules that still import MISSIONS
MISSIONS = LEVELS

DEFAULT_PROGRESS = {"active": None, "done": False, "celebrate": None, "completed": [],
                    "seen_story": False, "unlock_all": False, "log": {}}


def mission_met(mission_id, source, m):
    """Win conditions. `source` says which screen produced the metrics `m`."""
    if LEVELS.get(mission_id, {}).get("source") != source:
        return False
    if mission_id == 1:
        return 15 <= m["mdot"] <= 30
    if mission_id == 2:
        return m["P2"] >= 1000 and m["T2"] <= 700
    if mission_id == 3:
        return 1400 <= m["T3"] <= TIT_LIMIT_K
    if mission_id == 4:
        return m["work"] >= 350
    if mission_id == 5:
        return m["Ve"] >= 600
    if mission_id == 6:
        return m["F_kN"] >= 18 and m["T3"] <= TIT_LIMIT_K
    if mission_id == 7:
        return m["F_kN"] >= 20 and m["tsfc"] <= 22 and m["T3"] <= TIT_LIMIT_K
    return False


def mission_summary(mission_id, m):
    """One-line record of what the player achieved (shown in the logbook)."""
    if mission_id == 1:
        return f"Air flow {m['mdot']:.1f} kg/s"
    if mission_id == 2:
        return f"P\u2082 = {m['P2']:.0f} kPa, T\u2082 = {m['T2']:.0f} K"
    if mission_id == 3:
        return f"Outlet temperature {m['T3']:.0f} K"
    if mission_id == 4:
        return f"Turbine work {m['work']:.0f} kJ/kg"
    if mission_id == 5:
        return f"Exit speed {m['Ve']:.0f} m/s"
    return f"Thrust {m['F_kN']:.1f} kN, fuel use {m['tsfc']:.1f} g/(kN\u00b7s)"


def is_unlocked(progress, mission_id):
    p = progress or DEFAULT_PROGRESS
    if p.get("unlock_all") or mission_id == 1:
        return True
    return (mission_id - 1) in p.get("completed", [])


def complete(progress, mission_id, summary=""):
    p = dict(progress or DEFAULT_PROGRESS)
    p["done"] = True
    p["celebrate"] = mission_id
    p["completed"] = sorted(set(p.get("completed", [])) | {mission_id})
    log = dict(p.get("log") or {})
    log[str(mission_id)] = summary
    p["log"] = log
    return p


def live_text(mission_id, m):
    """Short 'right now' status line shown under the task card on screens with sliders."""
    if mission_id == 1:
        ok = "\u2705 " if mission_met(1, "inlet_sliders", m) else ""
        return f"{ok}Air flow right now: {m['mdot']:.1f} kg/s  (goal: 15 to 30)"
    if mission_id == 6:
        ok = "\u2705 " if mission_met(6, "engine", m) else ""
        return f"{ok}Thrust right now: {m['F_kN']:.1f} kN  (goal: 18 or more)"
    if mission_id == 7:
        ok_t = "\u2705" if m["F_kN"] >= 20 else "\u274c"
        ok_f = "\u2705" if m["tsfc"] <= 22 else "\u274c"
        return (f"{ok_t} Thrust {m['F_kN']:.1f} kN (goal 20 or more)   "
                f"{ok_f} Fuel use {m['tsfc']:.1f} (goal 22 or less)")
    return ""
