"""Hand calculation vs FlightGear: altitude and Mach against time (report Figure 4.1) and
fuel remaining against distance flown (Figure 4.2). Run: python -m plots.profile

Aviation units (ft, lb, nmi) on the primary axes, SI on the secondary axes (AIAA dual units)."""
import pathlib, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from concorde import aircraft as ac, sim
from concorde.mission import run
from plots import house_style as hs

FIG = pathlib.Path(__file__).resolve().parents[1] / "figures"
FT, LB, NMI = 0.3048, 0.45359237, 1.852          # exact conversions to m, kg, km
hs.use("web")

R = run()
P = R["profile"]
S = [r for r in sim.load() if r["checkpoint"] not in ("Final approach", "Touchdown/stop")]
CALC = dict(color=hs.OKABE_ITO["blue"], lw=1.8, label="Hand calculation")
SIM = dict(color=hs.OKABE_ITO["vermillion"], lw=1.2, marker="o", mfc="white", mew=1.2, ms=4.5,
           label="FlightGear")

# Figure 4.1: altitude and Mach vs time
fig, (a1, a2) = plt.subplots(2, 1, figsize=hs.figsize("web", 0.66), sharex=True)
tc = [p["t"] / 60 for p in P]; ts = [r["elapsed_s"] / 60 for r in S]
a1.plot(tc, [p["h"] / 1000 for p in P], **CALC); a1.plot(ts, [r["altitude_ft"] / 1000 for r in S], **SIM)
a2.plot(tc, [p["M"] for p in P], **CALC); a2.plot(ts, [r["mach"] for r in S], **SIM)
a1.set_ylabel("Altitude, 1000 ft"); a2.set_ylabel(hs.axis_label("Mach number", "M"))
a2.set_xlabel("Time from brake release, min")
a1.tick_params(right=False)
s1 = a1.secondary_yaxis("right", functions=(lambda k: k * FT, lambda km: km / FT))
s1.set_ylabel("Altitude, km")
hs.title(a1, "Altitude and Mach number, KSFO to PHNL")
a1.legend(loc="lower center")
hs.save(fig, FIG / "altitude_mach_vs_time")

# Figure 4.2: fuel remaining vs distance flown
fig, ax = plt.subplots(figsize=hs.figsize("web", 0.5))
ax.plot([p["x_nm"] for p in P], [(ac.FUEL - p["fuel_used"]) / 1000 for p in P], **CALC)
ax.plot([r["dist_flown_nm"] for r in S], [r["fuel_lb"] / 1000 for r in S], **SIM)
ax.set_xlabel("Distance flown, nmi"); ax.set_ylabel("Fuel remaining, 1000 lb")
ax.set_ylim(0, 215)
ax.tick_params(right=False, top=False)
sy = ax.secondary_yaxis("right", functions=(lambda k: k * LB, lambda t: t / LB)); sy.set_ylabel("Fuel remaining, t")
sx = ax.secondary_xaxis("top", functions=(lambda n: n * NMI, lambda km: km / NMI)); sx.set_xlabel("Distance flown, km")
hs.title(ax, "Fuel remaining against distance, up to the final approach")
ax.legend(loc="upper right")
hs.save(fig, FIG / "fuel_vs_distance")
