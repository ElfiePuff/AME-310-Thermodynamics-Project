"""
investigations.py  --  five parametric studies used in the project report.

Run `python investigations.py` to print the tables.  Uses only cycle.py.
"""
from cycle import run_engine_cycle, sweep

SLS = dict(T0=288.15, P0=101.325, V0=0.0)
CRUISE = dict(T0=223.15, P0=26.5, V0=250.0)


def _row(x, r):
    return dict(x=x, F_kN=r["F_kN"], Fs=r["Fs"], tsfc=r["tsfc"], eta_th=r["eta_th"],
                eta_p=r["eta_p"], eta_o=r["eta_o"], T2=r["T2"], T4=r["T4"], f=r["f"])


def run_investigations():
    out = {}
    # 1. Compressor pressure ratio (cruise, T3 = 1400 K)
    out["1. Pressure ratio at cruise (T3 = 1400 K)"] = [
        _row(x, r) for x, r in sweep("pr", [4, 8, 12, 16, 20, 30], T3=1400.0, **CRUISE)]
    # 2. Turbine inlet temperature (cruise, PR = 12)
    out["2. Turbine inlet temperature at cruise (PR = 12)"] = [
        _row(x, r) for x, r in sweep("T3", [1000, 1200, 1400, 1600, 1800], pr=12.0, **CRUISE)]
    # 3. Compressor efficiency (sea-level static, PR = 12, T3 = 1400 K)
    out["3. Compressor efficiency, sea-level static (PR = 12, T3 = 1400 K)"] = [
        _row(x, r) for x, r in sweep("eta_c", [0.70, 0.80, 0.85, 0.90, 0.95], pr=12.0, T3=1400.0, **SLS)]
    # 4. Flight condition (PR = 12, T3 = 1400 K)
    rows = []
    for label, cond in (("Sea-level static", SLS), ("Takeoff 80 m/s", dict(SLS, V0=80.0)),
                        ("Cruise 10 km, 250 m/s", CRUISE)):
        rows.append(_row(label, run_engine_cycle(pr=12.0, T3=1400.0, **cond)))
    out["4. Flight condition (PR = 12, T3 = 1400 K)"] = rows
    # 5. Nozzle type (PR = 12, T3 = 1400 K)
    rows = []
    for label, cond in (("SLS convergent", SLS), ("SLS conv-div", SLS),
                        ("Cruise convergent", CRUISE), ("Cruise conv-div", CRUISE)):
        rows.append(_row(label, run_engine_cycle(pr=12.0, T3=1400.0, fully_expanded="conv-div" in label, **cond)))
    out["5. Nozzle type (PR = 12, T3 = 1400 K)"] = rows
    return out


if __name__ == "__main__":
    for title, rows in run_investigations().items():
        print("\n" + title)
        print(f"{'x':<24}{'F kN':>8}{'Fs':>8}{'TSFC':>8}{'eta_th':>8}{'eta_p':>8}{'eta_o':>8}{'T2':>8}{'T4':>8}{'f':>8}")
        for r in rows:
            print(f"{str(r['x']):<24}{r['F_kN']:8.2f}{r['Fs']:8.1f}{r['tsfc']:8.2f}{r['eta_th']:8.3f}"
                  f"{r['eta_p']:8.3f}{r['eta_o']:8.3f}{r['T2']:8.1f}{r['T4']:8.1f}{r['f']:8.4f}")
