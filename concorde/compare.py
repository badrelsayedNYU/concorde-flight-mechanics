"""Hand calculation vs FlightGear, phase by phase (report Tables 4.1 to 4.3).

Run:  python -m concorde.compare   (writes results/comparison.csv)
"""
import csv, pathlib
from .mission import run
from . import sim


def compare(res=None):
    res = res or run()
    calc = {p["phase"]: p for p in res["phases"]}
    rows = []
    for s in sim.phase_summary():
        c = calc[s["phase"]]
        rows.append(dict(
            phase=s["phase"],
            time_sim_s=round(s["t"], 1), time_calc_s=round(c["t"], 1),
            fuel_sim_lb=round(s["fuel"], 1), fuel_calc_lb=round(c["fuel"], 1),
            fuel_diff_pct=round(100 * (c["fuel"] - s["fuel"]) / s["fuel"]) if s["phase"] != "Descent" else "",
            dist_sim_nm=round(s["dist_nm"], 1), dist_calc_nm=round(c["dist_nm"], 1),
            fuel_per_nm_sim=round(s["fuel"] / s["dist_nm"], 1) if s["dist_nm"] > 5 else "",
            fuel_per_nm_calc=round(c["fuel"] / c["dist_nm"], 1) if s["dist_nm"] > 5 else "",
            v_end_sim_fps=round(s["V_end"], 1), v_end_calc_fps=round(c["V1"], 1),
        ))
    return rows


def main():
    res = run()
    rows = compare(res)
    path = pathlib.Path(__file__).resolve().parents[1] / "results" / "comparison.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"{'Phase':17s} {'t sim':>7s} {'t calc':>7s} {'fuel sim':>9s} {'fuel calc':>9s} {'diff':>5s} {'nmi sim':>8s} {'nmi calc':>8s}")
    for r in rows:
        print(f"{r['phase']:17s} {r['time_sim_s']:7.1f} {r['time_calc_s']:7.1f} {r['fuel_sim_lb']:9,.0f} "
              f"{r['fuel_calc_lb']:9,.0f} {str(r['fuel_diff_pct']):>5s} {r['dist_sim_nm']:8.1f} {r['dist_calc_nm']:8.1f}")
    rows_s = sim.load()
    by = {r["checkpoint"]: r for r in rows_s}
    sim_fuel = by["Takeoff start"]["fuel_lb"] - by["Descent start"]["fuel_lb"]
    calc_fuel = sum(p["fuel"] for p in res["phases"] if p["phase"] != "Descent")
    print(f"Fuel used before descent: calc {calc_fuel:,.0f} lb, sim {sim_fuel:,.0f} lb "
          f"({100 * (calc_fuel - sim_fuel) / sim_fuel:+.1f}%)")
    print("wrote", path)


if __name__ == "__main__":
    main()
