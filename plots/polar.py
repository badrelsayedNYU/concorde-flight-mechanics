"""Drag polar and L/D vs C_L chart (report Figure 2.1). Run: python -m plots.polar"""
import math, pathlib, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from concorde import aircraft as ac
from concorde.atmosphere import atm
from concorde.mission import run
from plots import house_style as hs

R = run()
CD0, Ks, Kp, S = ac.CD0, ac.K_SUB, ac.K_SUP, ac.S
cr = next(p for p in R["phases"] if p["phase"] == "Cruise")
OUT = pathlib.Path(__file__).resolve().parents[1] / "figures" / "polar_chart.png"
OI = hs.OKABE_ITO
SUB, SUP = OI["blue"], OI["vermillion"]
hs.use("web")
sup_cl = (cr["CL_start"], cr["CL_end"])  # Mach 2.02 cruise at 51,300 ft
CL = np.linspace(0.0, 0.6, 400)
fig, (a1, a2) = plt.subplots(1, 2, figsize=hs.figsize("web", 0.48))
for K, c, lab in [(Ks, SUB, "Subsonic (M 0.94)"), (Kp, SUP, "Supersonic (M 2.0)")]:
    CD = CD0 + K * CL**2; a1.plot(CD, CL, color=c, lw=1.8, label=lab)
    cls = math.sqrt(CD0 / K); cds = 2 * CD0; Em = cls / cds
    a1.plot([0, cds * 2.2], [0, cls * 2.2], color=c, lw=1.0, ls=(0, (4, 3)))
    a1.plot(cds, cls, "o", color=c, mfc="white", mew=1.5, ms=6, zorder=5)
    E = CL / (CD0 + K * CL**2); a2.plot(CL, E, color=c, lw=1.8, label=lab)
    a2.plot(cls, Em, "o", color=c, mfc="white", mew=1.5, ms=6, zorder=5)
    a2.annotate(f"$E_m$ = {Em:.2f}\n$C_L^*$ = {cls:.3f}", (cls, Em),
                xytext=(cls + 0.07, Em + (0.3 if K == Ks else 1.0)), color=c,
                arrowprops=dict(arrowstyle="-", color=c, lw=0.8))
# cruise operating range
c0, c1 = sup_cl
xs = np.linspace(c1, c0, 30)
a2.plot(xs, xs / (CD0 + Kp * xs**2), color=SUP, lw=7, alpha=0.28, solid_capstyle="round")
a2.annotate("Mach 2.02 cruise", (0.5 * (c0 + c1), c1 / (CD0 + Kp * c1**2)), xytext=(0.2, 3.4), color=SUP,
            arrowprops=dict(arrowstyle="-", color=SUP, lw=0.8))
a1.set_xlabel(hs.axis_label("Drag coefficient", "C_D")); a1.set_ylabel(hs.axis_label("Lift coefficient", "C_L"))
a1.set_title(r"a) Drag polar, $C_D = C_{D_0} + K\,C_L^{\,2}$", loc="left")
a1.set_xlim(0, 0.08); a1.set_ylim(0, 0.6)
a1.text(0.078, 0.02, "dashed line from origin is tangent\nat the maximum-$L/D$ point",
        color=hs.GREY, va="bottom", ha="right", fontsize=hs.current().font_pt - 1)
a2.set_xlabel(hs.axis_label("Lift coefficient", "C_L")); a2.set_ylabel(hs.axis_label("Lift-to-drag ratio", "E = C_L/C_D"))
a2.set_title("b) Lift-to-drag ratio vs. $C_L$", loc="left")
a2.set_xlim(0, 0.6); a2.set_ylim(0, 13.5)
a2.legend(loc="lower right")
hs.save(fig, OUT)
