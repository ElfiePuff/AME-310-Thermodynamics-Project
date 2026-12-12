"""
explain.py  --  turns thermo.py results into worked, step-by-step explanations.

compute_component() returns (result lines, explanation steps, metrics dict).
Each step is (title, equation, substituted numbers, note).
"""
from config import CP_KJ, EXPONENT, GAMMA
import thermo

EXPLAIN_INTRO = {
    "inlet": "The inlet converts your sliders into air density, mass flow, and Mach number.",
    "compressor": "The compressor raises pressure by adding work to the air. Real compressors need more work than an ideal one, which is where efficiency comes in.",
    "combustor": "The combustor adds heat at nearly constant pressure, with a small pressure loss.",
    "turbine": "The turbine expands the hot gas to extract work. Real turbines deliver less work than an ideal one.",
    "nozzle": "The nozzle turns the remaining pressure into jet velocity.",
}


def compute_component(component, v):
    e = EXPONENT

    if component == "inlet":
        temp_c, p_kpa, vel, area = v[:4]
        m = thermo.inlet_metrics(temp_c, p_kpa, vel, area)
        if m is None:
            raise ValueError("Temperature, pressure, and area must be valid positive values.")
        a_snd = thermo.speed_of_sound(m["T_K"])
        results = [
            f"Temperature: {m['T_K']:.2f} K",
            f"Air density: {m['rho']:.4f} kg/m\u00b3",
            f"Mass flow rate: {m['mdot']:.4f} kg/s",
            f"Circular-equivalent diameter: {m['D']:.4f} m",
            f"Mach number: {m['mach']:.4f}",
        ]
        steps = [
            ("Convert temperature to kelvin", "T[K] = T[\u00b0C] + 273.15",
             f"T = {temp_c:.1f} + 273.15 = {m['T_K']:.2f} K", "Gas-law equations need absolute temperature."),
            ("Air density (ideal gas law)", "\u03c1 = P / (R\u00b7T)",
             f"\u03c1 = {p_kpa:.1f} / (0.287 \u00d7 {m['T_K']:.2f}) = {m['rho']:.4f} kg/m\u00b3",
             "P in kPa with R = 0.287 kJ/(kg\u00b7K) gives kg/m\u00b3."),
            ("Mass flow rate (continuity)", "\u1e41 = \u03c1 \u00b7 V \u00b7 A",
             f"\u1e41 = {m['rho']:.4f} \u00d7 {vel:.1f} \u00d7 {area:.4f} = {m['mdot']:.4f} kg/s",
             "Mass per second crossing the inlet area."),
            ("Equivalent diameter", "D = 2\u00b7\u221a(A / \u03c0)",
             f"D = 2 \u00d7 \u221a({area:.4f} / \u03c0) = {m['D']:.4f} m", "Diameter of a circle with the same area."),
            ("Speed of sound and Mach number", "a = \u221a(\u03b3\u00b7R\u00b7T),   M = V / a",
             f"a = \u221a(1.4 \u00d7 287 \u00d7 {m['T_K']:.2f}) = {a_snd:.1f} m/s,   M = {vel:.1f} / {a_snd:.1f} = {m['mach']:.4f}",
             "Mach number compares the flow speed to the local speed of sound."),
        ]
        return results, steps, m

    if component == "compressor":
        t1, p1, pr, eff, mdot = v
        m = thermo.compressor(t1, p1, pr, eff, mdot)
        results = [
            f"Outlet temperature T\u2082: {m['T2']:.2f} K",
            f"Outlet pressure P\u2082: {m['P2']:.2f} kPa",
            f"Compressor work: {m['work']:.2f} kJ/kg",
            f"Compressor power: {m['power']:.2f} kW",
        ]
        steps = [
            ("Ideal (isentropic) outlet temperature", "T\u2082\u209b = T\u2081 \u00b7 (P\u2082/P\u2081)^((\u03b3\u22121)/\u03b3)",
             f"T\u2082\u209b = {t1:.2f} \u00d7 {pr:.2f}^{e:.4f} = {m['T2s']:.2f} K",
             "What a reversible, adiabatic compressor would reach."),
            ("Real outlet temperature", "\u03b7_c = (T\u2082\u209b \u2212 T\u2081) / (T\u2082 \u2212 T\u2081)   \u2192   T\u2082 = T\u2081 + (T\u2082\u209b \u2212 T\u2081) / \u03b7_c",
             f"T\u2082 = {t1:.2f} + ({m['T2s']:.2f} \u2212 {t1:.2f}) / {eff:.2f} = {m['T2']:.2f} K",
             "Losses make the real air hotter than the ideal case."),
            ("Outlet pressure", "P\u2082 = P\u2081 \u00b7 (P\u2082/P\u2081)",
             f"P\u2082 = {p1:.2f} \u00d7 {pr:.2f} = {m['P2']:.2f} kPa", ""),
            ("Specific work", "w_c = c_p \u00b7 (T\u2082 \u2212 T\u2081)",
             f"w_c = 1.005 \u00d7 ({m['T2']:.2f} \u2212 {t1:.2f}) = {m['work']:.2f} kJ/kg",
             "Energy added to each kilogram of air."),
            ("Power", "\u1e86_c = \u1e41 \u00b7 w_c", f"\u1e86_c = {mdot:.2f} \u00d7 {m['work']:.2f} = {m['power']:.2f} kW", ""),
        ]
        return results, steps, dict(T2=m["T2"], P2=m["P2"], work=m["work"], power=m["power"],
                                    eta=eff, s_gen=m["s_gen"])

    if component == "combustor":
        t2, p2, t3, loss, mdot = v
        m = thermo.combustor(t2, p2, t3, loss, mdot)
        results = [
            f"Outlet temperature T\u2083: {t3:.2f} K",
            f"Outlet pressure P\u2083: {m['P3']:.2f} kPa",
            f"Heat added: {m['q']:.2f} kJ/kg",
            f"Heat addition rate: {m['Qdot']:.2f} kW",
        ]
        steps = [
            ("Outlet pressure", "P\u2083 = P\u2082 \u00b7 (1 \u2212 \u0394P)",
             f"P\u2083 = {p2:.2f} \u00d7 (1 \u2212 {loss:.3f}) = {m['P3']:.2f} kPa", "Burning fuel causes a small pressure loss."),
            ("Heat added per kg", "q = c_p \u00b7 (T\u2083 \u2212 T\u2082)",
             f"q = 1.005 \u00d7 ({t3:.2f} \u2212 {t2:.2f}) = {m['q']:.2f} kJ/kg",
             "Energy balance with constant c_p; the small fuel mass is ignored."),
            ("Heat addition rate", "Q\u0307 = \u1e41 \u00b7 q", f"Q\u0307 = {mdot:.2f} \u00d7 {m['q']:.2f} = {m['Qdot']:.2f} kW", ""),
        ]
        return results, steps, dict(T3=t3, P3=m["P3"], q=m["q"], Qdot=m["Qdot"], s_gen=m["s_gen"])

    if component == "turbine":
        t3, p3, er, eff, mdot = v
        m = thermo.turbine(t3, p3, er, eff, mdot)
        results = [
            f"Outlet temperature T\u2084: {m['T4']:.2f} K",
            f"Outlet pressure P\u2084: {m['P4']:.2f} kPa",
            f"Turbine work: {m['work']:.2f} kJ/kg",
            f"Turbine power: {m['power']:.2f} kW",
        ]
        steps = [
            ("Outlet pressure", "P\u2084 = P\u2083 / (P\u2083/P\u2084)", f"P\u2084 = {p3:.2f} / {er:.2f} = {m['P4']:.2f} kPa", ""),
            ("Ideal (isentropic) outlet temperature", "T\u2084\u209b = T\u2083 \u00b7 (P\u2084/P\u2083)^((\u03b3\u22121)/\u03b3)",
             f"T\u2084\u209b = {t3:.2f} \u00d7 ({m['P4']:.2f}/{p3:.2f})^{e:.4f} = {m['T4s']:.2f} K", "The lowest temperature the gas could reach."),
            ("Real outlet temperature", "\u03b7_t = (T\u2083 \u2212 T\u2084) / (T\u2083 \u2212 T\u2084\u209b)   \u2192   T\u2084 = T\u2083 \u2212 \u03b7_t \u00b7 (T\u2083 \u2212 T\u2084\u209b)",
             f"T\u2084 = {t3:.2f} \u2212 {eff:.2f} \u00d7 ({t3:.2f} \u2212 {m['T4s']:.2f}) = {m['T4']:.2f} K",
             "Losses mean the real gas leaves hotter than the ideal case."),
            ("Specific work", "w_t = c_p \u00b7 (T\u2083 \u2212 T\u2084)", f"w_t = 1.005 \u00d7 ({t3:.2f} \u2212 {m['T4']:.2f}) = {m['work']:.2f} kJ/kg", ""),
            ("Power", "\u1e86_t = \u1e41 \u00b7 w_t", f"\u1e86_t = {mdot:.2f} \u00d7 {m['work']:.2f} = {m['power']:.2f} kW", ""),
        ]
        return results, steps, dict(T4=m["T4"], P4=m["P4"], work=m["work"], power=m["power"],
                                    eta=eff, s_gen=m["s_gen"])

    if component == "nozzle":
        tt, pt, p_amb, eff = v[:4]
        nz = thermo.nozzle_exit(tt, pt, p_amb, eff)
        choked = nz["choked"]
        cmp_sym = "\u2264" if choked else ">"
        results = [
            f"Exit pressure: {nz['Pe']:.2f} kPa",
            f"Exit temperature: {nz['Te']:.2f} K",
            f"Estimated exit velocity: {nz['Ve']:.2f} m/s",
            f"Exit Mach number: {nz['mach']:.3f}",
            f"Nozzle condition: {'choked' if choked else 'not choked'}",
        ]
        steps = [
            ("Critical (choking) pressure", "P* = P\u209c \u00b7 (2/(\u03b3+1))^(\u03b3/(\u03b3\u22121))",
             f"P* = {pt:.2f} \u00d7 {thermo.CRITICAL_RATIO:.4f} = {nz['P_crit']:.2f} kPa",
             "Below this back-pressure the throat reaches Mach 1."),
            ("Choked or not?", "If P_amb \u2264 P*: choked, P_exit = P*.  Otherwise P_exit = P_amb.",
             f"{p_amb:.2f} {cmp_sym} {nz['P_crit']:.2f}  \u2192  {'choked' if choked else 'not choked'}, P_exit = {nz['Pe']:.2f} kPa", ""),
            ("Ideal exit temperature", "T\u2091\u209b = T\u209c \u00b7 (P_exit/P\u209c)^((\u03b3\u22121)/\u03b3)",
             f"T\u2091\u209b = {tt:.2f} \u00d7 ({nz['Pe']:.2f}/{pt:.2f})^{e:.4f} = {nz['Te_ideal']:.2f} K", ""),
            ("Exit velocity", "V\u2091 = \u221a(2 \u00b7 \u03b7_n \u00b7 c_p \u00b7 (T\u209c \u2212 T\u2091\u209b))",
             f"V\u2091 = \u221a(2 \u00d7 {eff:.2f} \u00d7 1005 \u00d7 ({tt:.2f} \u2212 {nz['Te_ideal']:.2f})) = {nz['Ve']:.2f} m/s",
             "c_p is in J/(kg\u00b7K) here so the answer comes out in m/s."),
            ("Actual exit temperature", "T\u2091 = T\u209c \u2212 V\u2091\u00b2 / (2\u00b7c_p)",
             f"T\u2091 = {tt:.2f} \u2212 {nz['Ve']:.2f}\u00b2 / (2 \u00d7 1005) = {nz['Te']:.2f} K", ""),
            ("Exit Mach number", "M\u2091 = V\u2091 / \u221a(\u03b3\u00b7R\u00b7T\u2091)",
             f"M\u2091 = {nz['Ve']:.2f} / \u221a(1.4 \u00d7 287 \u00d7 {nz['Te']:.2f}) = {nz['mach']:.3f}", ""),
        ]
        return results, steps, dict(Pe=nz["Pe"], Te=nz["Te"], Ve=nz["Ve"], mach=nz["mach"], choked=choked)

    raise ValueError("Unknown engine section.")
