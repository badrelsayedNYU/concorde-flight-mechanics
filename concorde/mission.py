"""Phase-by-phase hand calculation of the KSFO-PHNL Mach 2 mission (report Section 2).

Phases: lift-off on reheat, level turn onto course, fastest climb to 29,000 ft,
transonic acceleration and climb to Mach 2.02 at 51,300 ft (energy-height method with
the Olympus thrust tables), constant-altitude/constant-speed cruise, and descent
(deceleration at cruise altitude, then best-range glide at idle).

Run:  python -m concorde.mission   (writes results/mission.json)
"""
import json, math, pathlib
from . import aircraft as ac, olympus
from .atmosphere import atm, RHO_SL, G
from .route import great_circle, KSFO, PHNL

NM = 6076.1  # ft per nautical mile

# Turn as flown in FlightGear (Tyler's checkpoints): 257 kt TAS, 26 deg bank, 298 -> 252 deg
TURN_V = 433.8
TURN_BANK = 26.0
TURN_HEADINGS = (298.0, 252.0)

# Altitude-Mach path of the transonic acceleration, from the FlightGear checkpoints
ACCEL_PATH = [(0.95, 29_000), (1.00, 29_016), (1.50, 40_423), (1.91, 48_237), (2.02, 51_300)]


def c_per_s(tsfc):
    return tsfc / 3600.0


def drag(W, rho, V, K, n=1.0):
    q = 0.5 * rho * V * V
    CL = n * W / (q * ac.S)
    return q * ac.S * (ac.CD0 + K * CL * CL)


def liftoff(W):
    """V_LO = 1.2 V_stall, full reheat; drag and rolling friction neglected."""
    T = ac.T_REHEAT
    V = math.sqrt(2.88 * (W / ac.S) / (RHO_SL * ac.CLMAX_TO))
    TW = T / W
    t = V / (G * TW)
    d = V**2 / (2 * G * TW)
    fuel = c_per_s(ac.TSFC_LOW) * T * t
    return dict(phase="Lift-off", t=t, fuel=fuel, V0=0.0, V1=V, dist_nm=d / NM, thrust=T,
                W_S=W / ac.S, ground_roll_ft=d,
                track=[(0, 0, 0.0, 0), (t, 0, V / atm(0)[1], d / NM)])


def turn(W, V=TURN_V, bank_deg=TURN_BANK, headings=TURN_HEADINGS):
    """Level coordinated turn at constant speed; thrust = drag."""
    dpsi = abs(headings[1] - headings[0])
    n = 1 / math.cos(math.radians(bank_deg))
    omega = G * math.tan(math.radians(bank_deg)) / V
    t = math.radians(dpsi) / omega
    D = drag(W, RHO_SL, V, ac.K_SUB, n)
    return dict(phase="Turn", t=t, fuel=c_per_s(ac.TSFC_LOW) * D * t, V0=V, V1=V,
                dist_nm=V * t / NM, thrust=D, W_S=W / ac.S, heading_change=dpsi, bank=bank_deg,
                n=n, omega=omega, radius_ft=V / omega,
                track=[(0, 0, V / atm(0)[1], 0), (t, 0, V / atm(0)[1], V * t / NM)])


def fastest_climb(W, h_top=ac.H_CLIMB_TOP, M_cap=ac.M_CLIMB_CAP, dh=100):
    """Course fastest-climb speed at each altitude, dry thrust T = sigma*T_SL, capped at M_cap."""
    W_start = W
    h = t = fuel = x = 0.0
    Vs, track = [], [(0, 0, None, 0)]
    while h < h_top:
        rho, a = atm(h + dh / 2)
        T = ac.T_DRY * rho / RHO_SL
        TW = T / W
        gam = 1 + math.sqrt(1 + 3 / (ac.EM_SUB * TW) ** 2)
        V = min(math.sqrt((T / ac.S) * gam / (3 * rho * ac.CD0)), M_cap * a)
        RC = V * (T - drag(W, rho, V, ac.K_SUB)) / W
        dt = dh / RC
        f = c_per_s(ac.TSFC_LOW) * T * dt
        t += dt; fuel += f; W -= f; x += V * dt; h += dh; Vs.append(V)
        track.append((t, h, V / a, x / NM))
    track[0] = (0, 0, Vs[0] / atm(0)[1], 0)
    return dict(phase="Climb", t=t, fuel=fuel, V0=Vs[0], V1=Vs[-1], dist_nm=x / NM,
                thrust=ac.T_DRY, W_S=W / ac.S, avg_rc_fpm=h_top / t * 60, track=track)


def _h_of_mach(M, path=ACCEL_PATH):
    for (m0, h0), (m1, h1) in zip(path, path[1:]):
        if M <= m1:
            return h0 + (h1 - h0) * (M - m0) / (m1 - m0)
    return path[-1][1]


def _energy_height(M):
    h = _h_of_mach(M)
    V = M * atm(h)[1]
    return h + V * V / (2 * G)


def _mach_of_energy_height(he, lo, hi):
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _energy_height(mid) < he:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _thrust(M, h):
    """Olympus table thrust and TSFC: reheat below Mach 1.7, dry above."""
    if M < ac.M_REHEAT_OFF:
        return olympus.thrust_reheat(M, h), ac.TSFC_REHEAT
    return olympus.thrust_dry(M, h), ac.TSFC_CRUISE


def transonic_acceleration(W, n=200):
    """Energy-height method along the flown altitude-Mach path: dt = dh_e / P_s, P_s = V (T - D) / W."""
    M0, M1 = ACCEL_PATH[0][0], ACCEL_PATH[-1][0]
    he0, he1 = _energy_height(M0), _energy_height(M1)
    t = fuel = x = 0.0
    track = [(0, ACCEL_PATH[0][1], M0, 0)]
    for k in range(n):
        ea = he0 + (he1 - he0) * k / n
        eb = he0 + (he1 - he0) * (k + 1) / n
        M = _mach_of_energy_height(0.5 * (ea + eb), M0, M1)
        h = _h_of_mach(M)
        rho, a = atm(h)
        V = M * a
        T, tsfc = _thrust(M, h)
        Ps = V * (T - drag(W, rho, V, ac.K_of_mach(M))) / W
        dt = (eb - ea) / Ps
        f = c_per_s(tsfc) * T * dt
        t += dt; fuel += f; W -= f; x += V * dt
        Me = _mach_of_energy_height(eb, M0, M1)
        track.append((t, _h_of_mach(Me), Me, x / NM))
    V0 = M0 * atm(ACCEL_PATH[0][1])[1]
    V1 = M1 * atm(ACCEL_PATH[-1][1])[1]
    return dict(phase="Transonic accel.", t=t, fuel=fuel, V0=V0, V1=V1, dist_nm=x / NM,
                thrust_start=_thrust(M0, ACCEL_PATH[0][1])[0], thrust_end=_thrust(M1, ACCEL_PATH[-1][1])[0],
                energy_height_gain=he1 - he0, W_S=W / ac.S, track=track)


def cruise_range(W1, xi, h, M, K, tsfc):
    """Course range equation, constant altitude and constant speed (nmi)."""
    rho, a = atm(h)
    V = M * a
    CL1 = W1 / (0.5 * rho * V * V * ac.S)
    E1 = CL1 / (ac.CD0 + K * CL1**2)
    Em = 1 / (2 * math.sqrt(K * ac.CD0))
    X = (2 * Em * V / c_per_s(tsfc)) * math.atan(xi * E1 / (2 * Em * (1 - K * CL1 * E1 * xi)))
    return X / NM


def cruise(W1, X_nm, h=ac.H_CRUISE, M=ac.M_CRUISE, K=ac.K_SUP, tsfc=ac.TSFC_CRUISE):
    """Solve the range equation for the fuel fraction xi that covers X_nm."""
    lo, hi = 0.0, 0.6
    for _ in range(80):
        xi = 0.5 * (lo + hi)
        if cruise_range(W1, xi, h, M, K, tsfc) < X_nm:
            lo = xi
        else:
            hi = xi
    rho, a = atm(h)
    V = M * a
    q = 0.5 * rho * V * V
    W2 = W1 * (1 - xi)
    CL1, CL2 = W1 / (q * ac.S), W2 / (q * ac.S)
    E = lambda CL: CL / (ac.CD0 + K * CL * CL)
    t = X_nm * NM / V
    track = [(t * f, h, M, X_nm * f) for f in (0, 0.5, 1)]
    return dict(phase="Cruise", t=t, fuel=xi * W1, V0=V, V1=V, dist_nm=X_nm, xi=xi,
                thrust_start=W1 / E(CL1), CL_start=CL1, CL_end=CL2, E_start=E(CL1), E_end=E(CL2),
                W_S=W1 / ac.S, sigma=rho / RHO_SL,
                table_thrust_available=olympus.thrust_dry(M, h),
                course_thrust_available=ac.T_DRY * rho / RHO_SL, track=track)


def descent(W, h_top=ac.H_CRUISE, M_top=ac.M_CRUISE, M_glide=0.95, dh=100):
    """Idle deceleration at cruise altitude (E = 7.14), then best-range glide at E_m = 11.47."""
    rho, a = atm(h_top)
    V1, V2 = M_top * a, M_glide * a
    t_dec = (V1 - V2) * ac.EM_SUP / G
    x_dec = (V1**2 - V2**2) * ac.EM_SUP / (2 * G)
    track = [(0, h_top, M_top, 0), (t_dec, h_top, M_glide, x_dec / NM)]
    h, t = h_top, t_dec
    V = V2
    while h > 0:
        rho, a = atm(h - dh / 2)
        V = min(math.sqrt(2 * W / ac.S / rho) * (ac.K_SUB / ac.CD0) ** 0.25, M_glide * a)
        t += dh / (V / ac.EM_SUB)
        h -= dh
        track.append((t, h, V / atm(h)[1], (x_dec + (h_top - h) * ac.EM_SUB) / NM))
    x_glide = h_top * ac.EM_SUB
    return dict(phase="Descent", t=t, fuel=0.0, V0=V1, V1=V, dist_nm=(x_dec + x_glide) / NM,
                dist_decel_nm=x_dec / NM, dist_glide_nm=x_glide / NM, W_S=W / ac.S, track=track)


def run():
    D_nm, course = great_circle(KSFO, PHNL)
    W = ac.W0
    phases = []
    for fn in (liftoff, turn, fastest_climb, transonic_acceleration):
        p = fn(W)
        W -= p["fuel"]
        p["W_end"] = W
        phases.append(p)
    W_cruise = W
    desc = descent(W_cruise)  # glide distance does not depend on weight; descent burns no fuel
    X_cruise = D_nm - sum(q["dist_nm"] for q in phases) - desc["dist_nm"]
    cr = cruise(W_cruise, X_cruise)
    W -= cr["fuel"]; cr["W_end"] = W
    desc = descent(W); desc["W_end"] = W
    phases += [cr, desc]

    # Cumulative profile for the comparison plots
    profile, t0, x0, fuel = [], 0.0, 0.0, 0.0
    for p in phases:
        for (t, h, M, x) in p.pop("track"):
            frac = t / p["t"] if p["t"] else 1.0
            profile.append(dict(t=t0 + t, h=h, M=M, x_nm=x0 + x, fuel_used=fuel + p["fuel"] * frac))
        t0 += p["t"]; x0 += p["dist_nm"]; fuel += p["fuel"]
    for p in phases:
        p["fuel_cum"] = sum(q["fuel"] for q in phases[:phases.index(p) + 1])
    return dict(route=dict(origin="KSFO", destination="PHNL", distance_nm=D_nm, initial_course_deg=course),
                W0=ac.W0, fuel_loaded=ac.FUEL, phases=phases, profile=profile,
                totals=dict(t_s=t0, fuel_lb=fuel, fuel_remaining_lb=ac.FUEL - fuel, W_end=W))


def main():
    res = run()
    path = pathlib.Path(__file__).resolve().parents[1] / "results" / "mission.json"
    path.write_text(json.dumps(res, indent=1))
    r = res["route"]
    print(f"KSFO-PHNL {r['distance_nm']:,.1f} nmi, initial course {r['initial_course_deg']:.0f} deg")
    print(f"{'Phase':17s} {'time s':>8s} {'fuel lb':>9s} {'cum fuel':>9s} {'end W lb':>10s} {'dist nmi':>9s}")
    for p in res["phases"]:
        print(f"{p['phase']:17s} {p['t']:8.1f} {p['fuel']:9,.1f} {p['fuel_cum']:9,.0f} {p['W_end']:10,.1f} {p['dist_nm']:9.1f}")
    T = res["totals"]
    print(f"Total {T['t_s']:,.1f} s ({T['t_s']/3600:.3f} h), fuel {T['fuel_lb']:,.0f} lb, "
          f"fuel left {T['fuel_remaining_lb']:,.0f} lb")
    print("wrote", path)


if __name__ == "__main__":
    main()
