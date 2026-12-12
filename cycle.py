"""
cycle.py  --  integrated turbojet cycle (steady-flow devices chained together).

Stations: 0 ambient | 1 compressor inlet (total, after ram + diffuser) |
2 compressor exit | 3 combustor exit (turbine inlet) | 4 turbine exit |
5 nozzle exit.  The turbine is sized so that its shaft work exactly drives the
compressor (eta_m * W_turbine = W_compressor), which is what couples the
components together.  Pure Python; no Dash.
"""
import math

from config import (COMP_EXIT_LIMIT_K, CP_J, CP_KJ, ETA_BURNER, ETA_MECH, EXPONENT,
                    GAMMA, LHV_KJ, PI_BURNER, PI_DIFFUSER, R_AIR_J, R_AIR_KJ,
                    TIT_LIMIT_K)
from thermo import compressor, delta_s, nozzle_exit, speed_of_sound


def run_engine_cycle(T0=288.15, P0=101.325, V0=0.0, pr=10.0, T3=1400.0,
                     eta_c=0.85, eta_t=0.88, eta_n=0.95, eta_b=ETA_BURNER,
                     eta_m=ETA_MECH, pi_b=PI_BURNER, pi_d=PI_DIFFUSER,
                     mdot=20.0, fully_expanded=False, include_fuel_mass=True):
    """Return a dictionary of station data, performance numbers, and warnings."""
    if T0 <= 0 or P0 <= 0 or V0 < 0 or mdot <= 0:
        raise ValueError("Ambient conditions and mass flow must be positive.")
    if pr <= 1:
        raise ValueError("Compressor pressure ratio must be greater than 1.")
    for eff in (eta_t, eta_b, eta_m):
        if not 0 < eff <= 1:
            raise ValueError("Efficiencies must be greater than 0 and no more than 1.")

    # --- Station 0 -> 1: ram compression and diffuser --------------------
    tt0 = T0 + V0 ** 2 / (2 * CP_J)
    pt0 = P0 * (tt0 / T0) ** (GAMMA / (GAMMA - 1))
    t1, p1 = tt0, pt0 * pi_d

    # --- Station 1 -> 2: compressor ---------------------------------------
    comp = compressor(t1, p1, pr, eta_c)
    t2, p2, w_c = comp["T2"], comp["P2"], comp["work"]          # w_c in kJ/kg air

    # --- Station 2 -> 3: combustor (fuel-air ratio from energy balance) --
    if T3 <= t2:
        raise ValueError("Turbine inlet temperature must exceed the compressor exit temperature.")
    p3 = p2 * pi_b
    if include_fuel_mass:
        f = CP_KJ * (T3 - t2) / (eta_b * LHV_KJ - CP_KJ * T3)
        mass_factor = 1 + f
    else:
        f = CP_KJ * (T3 - t2) / (eta_b * LHV_KJ)
        mass_factor = 1.0

    # --- Station 3 -> 4: turbine sized to drive the compressor -----------
    w_t_air = w_c / eta_m                      # kJ per kg of compressor air
    t4 = T3 - w_t_air / (mass_factor * CP_KJ)
    if t4 <= 0:
        raise ValueError("Compressor work is larger than the turbine can supply at this T3.")
    t4s = T3 - (T3 - t4) / eta_t
    p4 = p3 * (t4s / T3) ** (GAMMA / (GAMMA - 1))
    if p4 <= P0 * 1.0001:
        raise ValueError("Turbine exit pressure is at or below ambient, so the nozzle cannot "
                         "produce thrust. Raise T3 or lower the pressure ratio.")

    # --- Station 4 -> 5: nozzle -------------------------------------------
    nz = nozzle_exit(t4, p4, P0, eta_n, fully_expanded)
    ve, pe, te = nz["Ve"], nz["Pe"], nz["Te"]

    m_air = mdot
    m_fuel = f * mdot
    m_exit = mdot * mass_factor
    rho_e = pe * 1000 / (R_AIR_J * te)
    a_exit = m_exit / (rho_e * ve)                                     # m^2
    thrust = m_exit * ve - m_air * V0 + (pe - P0) * 1000 * a_exit      # N

    # --- Performance -------------------------------------------------------
    q_fuel = m_fuel * LHV_KJ                                           # kW
    v_eq = ve + (pe - P0) * 1000 * a_exit / m_exit                     # effective jet speed
    d_ke = 0.5 * (m_exit * v_eq ** 2 - m_air * V0 ** 2) / 1000         # kW (rate of KE added)
    eta_th = d_ke / q_fuel
    thrust_power = thrust * V0 / 1000                                  # kW
    eta_p = thrust_power / d_ke if d_ke > 0 else 0.0
    eta_o = thrust_power / q_fuel
    if thrust <= 0:
        raise ValueError("Net thrust is zero or negative at this flight condition. "
                         "Raise T\u2083, the pressure ratio, or lower the flight speed.")
    tsfc = m_fuel / thrust * 1e6                                       # g/(kN*s)

    # --- Conservation checks ----------------------------------------------
    w_turb_kw = m_exit * CP_KJ * (T3 - t4)
    w_comp_kw = m_air * w_c
    e_in = m_air * CP_KJ * t1 + m_fuel * eta_b * LHV_KJ
    e_out = (m_exit * (CP_KJ * te + ve ** 2 / 2000)
             + (1 - eta_m) * w_turb_kw)
    balance = dict(E_in=e_in, E_out=e_out, residual=e_in - e_out,
                   residual_pct=100 * (e_in - e_out) / e_in,
                   mass_residual=m_air + m_fuel - m_exit if include_fuel_mass else 0.0,
                   shaft_residual=eta_m * w_turb_kw - w_comp_kw)

    # --- Warnings ----------------------------------------------------------
    warnings = []
    if T3 > TIT_LIMIT_K:
        warnings.append(("bad", f"Turbine inlet temperature {T3:.0f} K exceeds the {TIT_LIMIT_K:.0f} K blade-material limit."))
    if t2 > COMP_EXIT_LIMIT_K:
        warnings.append(("bad", f"Compressor discharge {t2:.0f} K exceeds the {COMP_EXIT_LIMIT_K:.0f} K limit."))
    if nz["choked"]:
        warnings.append(("info", "Convergent nozzle is choked; part of the thrust comes from exit pressure."))

    stations = [
        dict(st="0 Ambient", T=T0, P=P0, note=f"V\u2080 = {V0:.0f} m/s, M\u2080 = {V0 / speed_of_sound(T0):.2f}"),
        dict(st="1 Compressor in", T=t1, P=p1, note="total, after ram + diffuser"),
        dict(st="2 Compressor out", T=t2, P=p2, note=f"w_c = {w_c:.1f} kJ/kg"),
        dict(st="3 Turbine in", T=T3, P=p3, note=f"f = {f:.4f}"),
        dict(st="4 Turbine out", T=t4, P=p4, note=f"w_t = {w_t_air / mass_factor:.1f} kJ/kg gas"),
        dict(st="5 Nozzle exit", T=te, P=pe, note=f"V_e = {ve:.0f} m/s, M_e = {nz['mach']:.2f}"),
    ]

    return dict(
        inputs=dict(T0=T0, P0=P0, V0=V0, pr=pr, T3=T3, eta_c=eta_c, eta_t=eta_t,
                    eta_n=eta_n, mdot=mdot, fully_expanded=fully_expanded),
        T1=t1, P1=p1, T2=t2, P2=p2, T2s=comp["T2s"], T3=T3, P3=p3, T4=t4, T4s=t4s,
        P4=p4, Te=te, Pe=pe, Ve=ve, mach_e=nz["mach"], choked=nz["choked"],
        f=f, m_fuel=m_fuel, m_exit=m_exit, A_exit=a_exit, V_eq=v_eq,
        w_c=w_c, w_t=w_t_air / mass_factor, W_comp_kW=w_comp_kw, W_turb_kW=w_turb_kw,
        F=thrust, F_kN=thrust / 1000, Fs=thrust / mdot, tsfc=tsfc,
        eta_th=eta_th, eta_p=eta_p, eta_o=eta_o, Q_fuel_kW=q_fuel,
        stations=stations, balance=balance, warnings=warnings,
    )


# ---------------------------------------------------------------------
# Parametric sweeps and T-s diagram data
# ---------------------------------------------------------------------
def sweep(param, values, **base):
    """Run the cycle for each value of `param`; invalid points are skipped."""
    rows = []
    for v in values:
        kwargs = dict(base)
        kwargs[param] = v
        try:
            rows.append((v, run_engine_cycle(**kwargs)))
        except ValueError:
            continue
    return rows


def _s(t, p):
    """Entropy relative to 288.15 K, 101.325 kPa, in kJ/(kg*K)."""
    return delta_s(288.15, 101.325, t, p)


def ts_path(res, n=25):
    """Return labelled (T, s) polylines for a T-s diagram of the engine cycle."""
    t1, p1, t2, p2 = res["T1"], res["P1"], res["T2"], res["P2"]
    t3, p3, t4, p4 = res["T3"], res["P3"], res["T4"], res["P4"]
    te, pe = res["Te"], res["Pe"]
    t0, p0 = res["inputs"]["T0"], res["inputs"]["P0"]

    def line(ta, pa, tb, pb):
        pts = [(ta + (tb - ta) * i / n, pa + (pb - pa) * i / n) for i in range(n + 1)]
        return [t for t, _ in pts], [_s(t, p) for t, p in pts]

    segs = []
    for label, a, b in (("1\u21922 compressor", (t1, p1), (t2, p2)),
                        ("2\u21923 combustor", (t2, p2), (t3, p3)),
                        ("3\u21924 turbine", (t3, p3), (t4, p4)),
                        ("4\u21925 nozzle", (t4, p4), (te, pe))):
        T, S = line(a[0], a[1], b[0], b[1])
        segs.append(dict(label=label, T=T, s=S))
    ideal_T, ideal_S = line(t1, p1, res["T2s"], p2)
    segs.append(dict(label="1\u21922s ideal compression", T=ideal_T, s=ideal_S, dash=True))
    T, S = line(te, pe, t0, p0)
    segs.append(dict(label="5\u21920 exhaust mixes with atmosphere", T=T, s=S, dash=True))
    points = [("1", t1, _s(t1, p1)), ("2", t2, _s(t2, p2)), ("3", t3, _s(t3, p3)),
              ("4", t4, _s(t4, p4)), ("5", te, _s(te, pe))]
    return dict(segments=segs, points=points)
