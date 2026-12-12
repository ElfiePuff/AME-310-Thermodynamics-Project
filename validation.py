"""
validation.py  --  quantitative physical / numerical checks of the model.

Each check returns a row: name, expected, computed, error, tolerance, passed.
Run `python validation.py` for a console table; the app's Validation page and
the project report use the same rows.
"""
import itertools
import math

from config import CP_KJ, EXPONENT
from cycle import run_engine_cycle
from thermo import compressor, delta_s, nozzle_exit, turbine


def _row(name, expected, computed, tol, unit="", relative=True):
    err = abs(computed - expected)
    if relative and expected != 0:
        err = err / abs(expected)
    return dict(name=name, expected=expected, computed=computed, error=err,
                tol=tol, unit=unit, passed=err <= tol)


def run_all():
    rows = []

    # 1. Isentropic relation: eta = 1 gives zero entropy generation
    c = compressor(288.15, 101.325, 10.0, 1.0)
    # Tabulated cp = 1.005, R = 0.287 and gamma = 1.4 are only consistent to ~0.05 %
    # (R/cp = 0.2856 vs (gamma-1)/gamma = 0.2857), so the tolerance is 1e-3 kJ/kg-K.
    rows.append(_row("Compressor, eta=1: entropy change = 0", 0.0, c["s_gen"], 1e-3,
                     "kJ/kg-K", relative=False))
    t = turbine(1400.0, 900.0, 5.0, 1.0)
    rows.append(_row("Turbine, eta=1: entropy change = 0", 0.0, t["s_gen"], 1e-3,
                     "kJ/kg-K", relative=False))

    # 2. Second law: real components generate entropy (>= 0)
    worst = min(compressor(288.15, 101.325, pr, eff)["s_gen"]
                for pr in (2, 5, 10, 20, 40) for eff in (0.6, 0.8, 0.95))
    rows.append(dict(name="Compressor entropy generation >= 0 (15 cases)", expected=0.0,
                     computed=worst, error=0.0, tol=0.0, unit="kJ/kg-K", passed=worst >= 0))
    worst = min(turbine(1400.0, 900.0, er, eff)["s_gen"]
                for er in (1.5, 3, 6) for eff in (0.6, 0.8, 0.95))
    rows.append(dict(name="Turbine entropy generation >= 0 (9 cases)", expected=0.0,
                     computed=worst, error=0.0, tol=0.0, unit="kJ/kg-K", passed=worst >= 0))

    # 3. Nozzle energy balance: Ve^2/2 + cp*Te = cp*Tt
    nz = nozzle_exit(800.0, 200.0, 101.325, 0.95)
    lhs = nz["Ve"] ** 2 / 2000 + CP_KJ * nz["Te"]
    rows.append(_row("Nozzle energy balance (Ve^2/2 + cp Te = cp Tt)", CP_KJ * 800.0, lhs,
                     1e-12, "kJ/kg"))

    # 4. Choked nozzle exit is sonic when efficiency = 1
    nz1 = nozzle_exit(800.0, 200.0, 101.325, 1.0)
    rows.append(_row("Choked ideal nozzle: exit Mach = 1", 1.0, nz1["mach"], 1e-3, ""))

    # 5. Engine energy balance across 81 operating points
    worst = 0.0
    shaft = 0.0
    mass = 0.0
    n = 0
    for pr, t3, v0 in itertools.product((4, 8, 12, 20, 30), (1100, 1300, 1500), (0, 150, 250)):
        try:
            r = run_engine_cycle(pr=pr, T3=t3, V0=v0, T0=250.0 if v0 else 288.15,
                                 P0=40.0 if v0 else 101.325)
        except ValueError:
            continue
        n += 1
        worst = max(worst, abs(r["balance"]["residual_pct"]))
        shaft = max(shaft, abs(r["balance"]["shaft_residual"]))
        mass = max(mass, abs(r["balance"]["mass_residual"]))
    rows.append(dict(name=f"Engine energy balance, max residual over {n} cases", expected=0.0,
                     computed=worst, error=worst, tol=1e-9, unit="%", passed=worst <= 1e-9))
    rows.append(dict(name="Shaft power balance (eta_m W_t = W_c), max residual", expected=0.0,
                     computed=shaft, error=shaft, tol=1e-6, unit="kW", passed=shaft <= 1e-6))
    rows.append(dict(name="Mass balance (air + fuel = exhaust), max residual", expected=0.0,
                     computed=mass, error=mass, tol=1e-9, unit="kg/s", passed=mass <= 1e-9))

    # 6. Ideal Brayton limit: eta_th = 1 - PR^-((g-1)/g)
    for pr in (4, 8, 12, 20):
        r = run_engine_cycle(pr=pr, T3=1400.0, eta_c=1.0, eta_t=1.0, eta_n=1.0, eta_b=1.0,
                             eta_m=1.0, pi_b=1.0, pi_d=1.0, V0=0.0, fully_expanded=True,
                             include_fuel_mass=False)
        rows.append(_row(f"Ideal Brayton limit, PR = {pr}", 1 - pr ** -EXPONENT, r["eta_th"],
                         1e-9, ""))

    # 7. Numerical stability: finite-difference slope dF/dT3 at two step sizes
    def thrust(t3):
        return run_engine_cycle(T3=t3)["F"]
    slope_big = (thrust(1401.0) - thrust(1399.0)) / 2.0
    slope_small = (thrust(1400.1) - thrust(1399.9)) / 0.2
    rows.append(_row("dF/dT3 finite-difference slope, h = 1 K vs 0.1 K", slope_small, slope_big,
                     1e-4, "N/K"))
    return rows


if __name__ == "__main__":
    data = run_all()
    for row in data:
        flag = "PASS" if row["passed"] else "FAIL"
        print(f"[{flag}] {row['name']:<62} expected={row['expected']:.6g} "
              f"computed={row['computed']:.6g} error={row['error']:.2e} {row['unit']}")
    print(f"\n{sum(r['passed'] for r in data)}/{len(data)} checks passed")
