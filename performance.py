"""
performance.py  --  engineering feedback and warnings (no arbitrary game points).

Each function returns a list of (level, message) tuples. level is one of
"ok", "info", "bad" and is turned into coloured badges by the UI.
"""
from config import COMP_EXIT_LIMIT_K, TIT_LIMIT_K


def component_feedback(component, m):
    """Feedback for a single-component calculator result dictionary `m`."""
    out = []
    if "s_gen" in m:
        if m["s_gen"] >= -1e-3:
            out.append(("ok", f"Second law satisfied: entropy generation = {max(m['s_gen'], 0):.4f} kJ/(kg\u00b7K) \u2265 0."))
        else:
            out.append(("bad", "Entropy generation is negative, which is physically impossible."))
    if component == "compressor":
        out.append(("ok", f"Isentropic efficiency = {m['eta'] * 100:.0f} %: "
                          f"real work is {m['work']:.1f} kJ/kg vs {m['work'] * m['eta']:.1f} kJ/kg ideal."))
        if m["T2"] > COMP_EXIT_LIMIT_K:
            out.append(("bad", f"Outlet {m['T2']:.0f} K exceeds the {COMP_EXIT_LIMIT_K:.0f} K compressor limit."))
    elif component == "combustor":
        if m["T3"] > TIT_LIMIT_K:
            out.append(("bad", f"Outlet {m['T3']:.0f} K exceeds the {TIT_LIMIT_K:.0f} K turbine blade limit."))
        else:
            out.append(("ok", f"Outlet {m['T3']:.0f} K is within the {TIT_LIMIT_K:.0f} K blade limit."))
    elif component == "turbine":
        out.append(("ok", f"Isentropic efficiency = {m['eta'] * 100:.0f} %: "
                          f"real work is {m['work']:.1f} kJ/kg vs {m['work'] / m['eta']:.1f} kJ/kg ideal."))
    elif component == "nozzle":
        out.append(("info", "Choked (sonic) throat: exit pressure fixed at P*." if m["choked"]
                    else "Nozzle not choked: gas expands fully to ambient pressure."))
    return out


def engine_feedback(res):
    """Feedback for the integrated Engine Cycle Lab."""
    b = res["balance"]
    out = [("ok" if abs(b["residual_pct"]) < 1e-6 else "bad",
            f"Energy balance residual = {b['residual']:.2e} kW ({b['residual_pct']:.1e} %).")]
    out.append(("ok" if abs(b["shaft_residual"]) < 1e-6 else "bad",
                f"Shaft balance: turbine work \u00d7 \u03b7m \u2212 compressor work = {b['shaft_residual']:.1e} kW."))
    out.extend(res["warnings"])
    if res["T3"] <= TIT_LIMIT_K and res["T2"] <= COMP_EXIT_LIMIT_K:
        out.append(("ok", "All temperature limits respected."))
    return out


def plain_summary(res):
    """Two or three friendly sentences describing an engine result."""
    f_kn = res["F_kN"]
    lift_kg = res["F"] / 9.81
    lines = [f"Your engine pushes with {f_kn:.1f} kN of thrust. That is about the same as lifting {lift_kg:,.0f} kg.",
             f"It burns {res['m_fuel']:.2f} kg of fuel every second."]
    if res["T3"] > TIT_LIMIT_K:
        lines.append("\u26a0\ufe0f The flame is too hot for the engine metal. Turn the flame temperature down.")
    elif res["T2"] > COMP_EXIT_LIMIT_K:
        lines.append("\u26a0\ufe0f The squeezed air is too hot. Turn the squeeze down.")
    else:
        lines.append("\u2705 All temperatures are safe.")
    return lines
