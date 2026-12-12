"""
config.py  --  constants, text, and layout settings shared by every module.

No thermodynamics or Dash code lives here; this file only holds numbers and
labels so they can be edited in one place.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

# ---------------------------------------------------------------------
# Thermodynamic constants (ideal-gas air, constant specific heats)
# ---------------------------------------------------------------------
R_AIR_KJ = 0.287       # kJ/(kg*K)
R_AIR_J = 287.0        # J/(kg*K)
CP_KJ = 1.005          # kJ/(kg*K)
CP_J = 1005.0          # J/(kg*K)
GAMMA = 1.4
EXPONENT = (GAMMA - 1) / GAMMA          # (gamma-1)/gamma = 0.2857

# Engine-cycle constants used by the integrated Engine Lab
LHV_KJ = 43000.0       # lower heating value of jet fuel, kJ/kg
ETA_BURNER = 0.98      # combustion efficiency
ETA_MECH = 0.99        # shaft mechanical efficiency
PI_DIFFUSER = 0.98     # inlet (diffuser) total-pressure recovery
PI_BURNER = 0.95       # combustor total-pressure ratio (5 % loss)

# Operating limits that trigger warnings
TIT_LIMIT_K = 1600.0   # turbine inlet temperature (blade material limit)
COMP_EXIT_LIMIT_K = 900.0   # compressor discharge temperature limit

# ---------------------------------------------------------------------
# Titles, credits, images
# ---------------------------------------------------------------------
GAME_TITLE = "Turbojet Engine Simulator"
GAME_SUBTITLE = "Test the thermodynamic cycle"
CREDIT = "Made by Elena Huh  \u2022  AME 310 Thermodynamics"

IMAGE_PATH = "turbojet_engine.png"
HOME_BG = "home_background.jpg"       # put in assets/
CHARACTER_IMG = "character.png"       # put in assets/

# Empty space above the engine cut off the simulator view (fraction of height)
ENGINE_CROP_TOP = 0.15

# Default inlet slider values (also used by the Reset button)
INLET_DEFAULTS = dict(temp=15, pressure=200, velocity=100, area=0.05)

# Particle animation geometry in "paper" coordinates (0-1 across the image)
GEOM = dict(
    mouth_x=0.22, min_h=0.035, max_h=0.185, comp_end_x=0.43, comp_h=0.08,
    noz_start_x=0.80, noz_h=0.05, plume_h=0.09, exit_x=1.0,
)

# Clickable regions (x positions)
HOTSPOT_X = {
    "inlet":      [0.06, 0.12, 0.17],
    "compressor": [0.27, 0.34, 0.41],
    "combustor":  [0.49, 0.5, 0.59],
    "turbine":    [0.64, 0.6, 0.7],
    "nozzle":     [0.7, 0.75, 0.9],
}

COMPONENT_TITLES = {
    "inlet": "Inlet",
    "compressor": "Compressor",
    "combustor": "Combustor",
    "turbine": "Turbine",
    "nozzle": "Nozzle",
}

# Default input values for each component calculator: (label, default)
CALCULATOR_FIELDS = {
    "inlet": [
        ("Air temperature (\u00b0C)", 15),
        ("Air pressure (kPa absolute)", 200),
        ("Air speed (m/s)", 100),
        ("Intake size (m\u00b2)", 0.05),
    ],
    "compressor": [
        ("Inlet temperature T\u2081 (K)", 288.15),
        ("Inlet pressure P\u2081 (kPa)", 200),
        ("Pressure ratio P\u2082/P\u2081 (how hard to squeeze)", 4.0),
        ("Compressor efficiency (0\u20131)", 0.85),
        ("Mass flow (kg/s)", 1.0),
    ],
    "combustor": [
        ("Inlet temperature T\u2082 (K)", 500),
        ("Inlet pressure P\u2082 (kPa)", 700),
        ("Target outlet temperature T\u2083 (K) (how hot)", 1200),
        ("Pressure loss fraction (e.g. 0.05 = 5%)", 0.05),
        ("Mass flow (kg/s)", 1.0),
    ],
    "turbine": [
        ("Inlet temperature T\u2083 (K)", 1200),
        ("Inlet pressure P\u2083 (kPa)", 665),
        ("Expansion ratio P\u2083/P\u2084 (how much it spins)", 3.0),
        ("Turbine efficiency (0\u20131)", 0.88),
        ("Mass flow (kg/s)", 1.0),
    ],
    "nozzle": [
        ("Inlet total temperature T\u209c (K) (how hot the air is)", 800),
        ("Inlet total pressure P\u209c (kPa)", 200),
        ("Ambient pressure (kPa)", 101.325),
        ("Nozzle efficiency (0\u20131)", 0.95),
    ],
}

# Flight-condition presets for the Engine Cycle Lab: (T0 degC, P0 kPa, V0 m/s)
FLIGHT_PRESETS = {
    "sls": ("Sea-level static", 15.0, 101.325, 0.0),
    "to": ("Takeoff roll (80 m/s)", 15.0, 101.325, 80.0),
    "cruise": ("Cruise, 10 km, M 0.83", -50.0, 26.5, 250.0),
}

# Starter designs for the Engine Cycle Lab: key -> (label, pressure ratio, T3 K, air kg/s)
DESIGN_PRESETS = {
    "balanced": ("Balanced starter engine", 10.0, 1400.0, 20.0),
    "saver": ("Fuel saver (squeeze hard, cooler flame)", 20.0, 1300.0, 20.0),
    "power": ("Maximum power (more air, hotter flame)", 8.0, 1600.0, 30.0),
}
