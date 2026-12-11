"""Hand calculation vs FlightGear: altitude and Mach against time (report Figure 4.1) and
fuel remaining against distance flown (Figure 4.2). Run: python -m plots.profile"""
import pathlib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from concorde import aircraft as ac, sim
from concorde.mission import run

FIG = pathlib.Path(__file__).resolve().parents[1] / "figures"
NAVY="#0B1F3A"; BLUE="#2E5C8A"; ORG="#F26B1D"; GRID="#DDE3EA"; MUTED="#5B6B7F"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.edgecolor":MUTED,
  "axes.labelcolor":NAVY,"xtick.color":MUTED,"ytick.color":MUTED,
  "axes.spines.top":False,"axes.spines.right":False})

R = run()
P = R["profile"]
S = [r for r in sim.load() if r["checkpoint"] not in ("Final approach", "Touchdown/stop")]
CALC = dict(color=BLUE, lw=2.2, label="Hand calculation")
SIM = dict(color=ORG, lw=1.6, marker="o", ms=4.5, label="FlightGear")

# Figure 4.1: altitude and Mach vs time
fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.4, 5.2), dpi=300, sharex=True, gridspec_kw={"hspace": 0.12})
tc = [p["t"] / 60 for p in P]; ts = [r["elapsed_s"] / 60 for r in S]
a1.plot(tc, [p["h"] / 1000 for p in P], **CALC); a1.plot(ts, [r["altitude_ft"] / 1000 for r in S], **SIM)
a2.plot(tc, [p["M"] for p in P], **CALC); a2.plot(ts, [r["mach"] for r in S], **SIM)
a1.set_ylabel("Altitude (1,000 ft)"); a2.set_ylabel("Mach number"); a2.set_xlabel("Time from brake release (min)")
a1.set_title("Altitude and Mach number, KSFO to PHNL", fontsize=10.5, color=NAVY, loc="left")
a1.legend(frameon=False, fontsize=9, loc="lower center")
for ax in (a1, a2): ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
fig.savefig(FIG / "altitude_mach_vs_time.png", dpi=300, bbox_inches="tight", facecolor="white")

# Figure 4.2: fuel remaining vs distance flown
fig, ax = plt.subplots(figsize=(7.4, 3.8), dpi=300)
ax.plot([p["x_nm"] for p in P], [(ac.FUEL - p["fuel_used"]) / 1000 for p in P], **CALC)
ax.plot([r["dist_flown_nm"] for r in S], [r["fuel_lb"] / 1000 for r in S], **SIM)
ax.set_xlabel("Distance flown (nmi)"); ax.set_ylabel("Fuel remaining (1,000 lb)")
ax.set_title("Fuel remaining against distance, up to the final approach", fontsize=10.5, color=NAVY, loc="left")
ax.set_ylim(0, 215); ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(frameon=False, fontsize=9, loc="upper right")
fig.savefig(FIG / "fuel_vs_distance.png", dpi=300, bbox_inches="tight", facecolor="white")
print("wrote", FIG / "altitude_mach_vs_time.png", "and", FIG / "fuel_vs_distance.png")
