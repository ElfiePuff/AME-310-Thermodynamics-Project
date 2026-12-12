"""
story.py  --  all the words of the story-mode adventure (no code logic).

Edit the text here to change the story. Keep each line short and friendly.
"""
GUIDE_NAME = "Ace"

INTRO_PAGES = [
    dict(
        title="Skylark Island",
        emoji="\U0001F3DD\ufe0f",
        lines=[
            "A big storm has cut Skylark Island off from the mainland.",
            "The only way to bring medicine to the island clinic is by air.",
        ],
    ),
    dict(
        title="The Broken Engine",
        emoji="\U0001F6E0\ufe0f",
        lines=[
            "The island's rescue jet is sitting in the hangar with its engine in pieces.",
            "You are the new engineer. The whole island is counting on you!",
        ],
    ),
    dict(
        title=f"Meet {GUIDE_NAME}",
        emoji="\U0001F9D1\u200d\U0001F680",
        lines=[
            f"Hi, I'm {GUIDE_NAME}, your guide. I'll be right beside you.",
            "We'll fix the engine one part at a time. No experience needed!",
        ],
    ),
    dict(
        title="How a jet engine works",
        emoji="\u2699\ufe0f",
        lines=[
            "1. INLET: the engine breathes in air.",
            "2. COMPRESSOR: it squeezes the air tight.",
            "3. COMBUSTOR: fuel burns and makes the air very hot.",
            "4. TURBINE: the hot air spins a wheel.",
            "5. NOZZLE: the air shoots out the back and pushes the jet forward!",
        ],
    ),
    dict(
        title="Ready?",
        emoji="\U0001F680",
        lines=[
            "You will play 7 short chapters. Each one has a clear goal and a hint.",
            "Finish them all and the rescue flight can take off. Let's go!",
        ],
    ),
]

# Glossary shown in the Help window (plain words)
GLOSSARY = [
    ("Inlet", "The front opening where air enters the engine."),
    ("Compressor", "Squeezes the air so it has more pressure."),
    ("Combustor", "Where fuel burns and heats the air."),
    ("Turbine", "A wheel spun by the hot air. It powers the compressor."),
    ("Nozzle", "The back opening where air rushes out to push the jet."),
    ("Mass flow", "How many kilograms of air pass through every second."),
    ("Pressure ratio", "How many times tighter the compressor squeezes the air."),
    ("Thrust", "The pushing force of the engine. More thrust = more power."),
    ("TSFC", "Fuel used for each unit of push. Lower is better (less fuel)."),
]

HOW_TO_PLAY = [
    "Tap a big button to choose what to do. You cannot break anything.",
    "Move the sliders or type numbers in the boxes, then press Calculate.",
    "The blue Task box at the top tells you your goal. Tap \"Need a hint?\" if you are stuck.",
    "Tap the \u2753 Help button any time to see this again.",
]
