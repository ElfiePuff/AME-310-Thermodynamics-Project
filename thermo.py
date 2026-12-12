"""
thermo.py  --  pure thermodynamic calculations (no Dash, no plotting).

Every function takes plain numbers and returns plain dictionaries, so the model
can be tested and validated separately from the graphical interface.

Assumptions: ideal-gas air, constant specific heats (cp = 1.005 kJ/kg-K,
gamma = 1.4), steady flow, adiabatic components, negligible changes in
potential energy.
"""
import math

from config import (CP_J, CP_KJ, EXPONENT, GAMMA, R_AIR_J, R_AIR_KJ)


# ---------------------------------------------------------------------
# Small property helpers
# ---------------------------------------------------------------------
def speed_of_sound(temp_k):
    """a = sqrt(gamma * R * T)   [m/s]"""
    return math.sqrt(GAMMA * R_AIR_J * temp_k)


def delta_s(t1, p1, t2, p2):
    """Entropy change of an ideal gas, kJ/(kg*K): cp ln(T2/T1) - R ln(P2/P1)."""
    return CP_KJ * math.log(t2 / t1) - R_AIR_KJ * math.log(p2 / p1)


def _check_eff(eff):
    if not 0 < eff <= 1:
        raise ValueError("Efficiency must be greater than 0 and no more than 1.")


# ---------------------------------------------------------------------
# Inlet
# ---------------------------------------------------------------------
def inlet_metrics(temp_c, pressure_kpa, velocity, area):
    """Density, mass flow, equivalent diameter and Mach number at the inlet."""
    temp_k = temp_c + 273.15
    if temp_k <= 0 or pressure_kpa <= 0 or area <= 0:
        return None
    rho = pressure_kpa / (R_AIR_KJ * temp_k)
    return dict(
        T_K=temp_k, P=pressure_kpa, V=velocity, A=area, rho=rho,
        mdot=rho * velocity * area,
        D=2 * math.sqrt(area / math.pi),
        mach=velocity / speed_of_sound(temp_k),
    )


# ---------------------------------------------------------------------
# Compressor
# ---------------------------------------------------------------------
def compressor(t1, p1, pr, eff, mdot=1.0):
    """Adiabatic compressor with isentropic efficiency eff."""
    if t1 <= 0 or p1 <= 0 or pr <= 1:
        raise ValueError("Use positive temperatures and pressures, and a pressure ratio greater than 1.")
    _check_eff(eff)
    t2s = t1 * pr ** EXPONENT
    t2 = t1 + (t2s - t1) / eff
    p2 = p1 * pr
    work = CP_KJ * (t2 - t1)
    return dict(T2s=t2s, T2=t2, P2=p2, work=work, power=mdot * work,
                eta=eff, s_gen=delta_s(t1, p1, t2, p2))


# ---------------------------------------------------------------------
# Combustor
# ---------------------------------------------------------------------
def combustor(t2, p2, t3, loss, mdot=1.0):
    """Constant-cp heat addition with a fractional total-pressure loss."""
    if t2 <= 0 or p2 <= 0 or t3 <= t2:
        raise ValueError("Use positive inlet values and an outlet temperature higher than the inlet temperature.")
    if not 0 <= loss < 1:
        raise ValueError("Pressure loss fraction must be from 0 up to, but not including, 1.")
    p3 = p2 * (1 - loss)
    q = CP_KJ * (t3 - t2)
    return dict(T3=t3, P3=p3, q=q, Qdot=mdot * q, s_gen=delta_s(t2, p2, t3, p3))


# ---------------------------------------------------------------------
# Turbine
# ---------------------------------------------------------------------
def turbine(t3, p3, er, eff, mdot=1.0):
    """Adiabatic turbine with isentropic efficiency eff and expansion ratio er."""
    if t3 <= 0 or p3 <= 0 or er <= 1:
        raise ValueError("Use positive temperatures and pressures, and an expansion ratio greater than 1.")
    _check_eff(eff)
    p4 = p3 / er
    t4s = t3 * (p4 / p3) ** EXPONENT
    t4 = t3 - eff * (t3 - t4s)
    work = CP_KJ * (t3 - t4)
    return dict(T4s=t4s, T4=t4, P4=p4, work=work, power=mdot * work,
                eta=eff, s_gen=delta_s(t3, p3, t4, p4))


# ---------------------------------------------------------------------
# Nozzle
# ---------------------------------------------------------------------
CRITICAL_RATIO = (2 / (GAMMA + 1)) ** (GAMMA / (GAMMA - 1))   # P*/Pt = 0.5283


def nozzle_exit(tt, pt, p_amb, eff, fully_expanded=False):
    """
    Nozzle exit state from total conditions (tt, pt) and ambient pressure.

    Convergent nozzle (default): the flow chokes when ambient pressure is at or
    below the critical pressure, so the exit pressure stays at P*.
    fully_expanded=True models a convergent-divergent nozzle that expands the
    gas all the way to ambient pressure.
    """
    if tt <= 0 or pt <= 0 or p_amb <= 0:
        raise ValueError("Temperatures and pressures must be positive.")
    _check_eff(eff)
    if pt <= p_amb:
        raise ValueError("Inlet total pressure must be greater than ambient pressure.")
    p_crit = pt * CRITICAL_RATIO
    throat_choked = p_amb <= p_crit
    choked = throat_choked and not fully_expanded
    p_exit = p_crit if choked else p_amb
    te_ideal = tt * (p_exit / pt) ** EXPONENT
    ve = math.sqrt(2 * eff * CP_J * (tt - te_ideal))
    te = tt - ve ** 2 / (2 * CP_J)
    return dict(P_crit=p_crit, choked=choked, throat_choked=throat_choked,
                Pe=p_exit, Te_ideal=te_ideal, Te=te, Ve=ve,
                mach=ve / speed_of_sound(te))
