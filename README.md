# Concorde flight mechanics: San Francisco (KSFO) to Honolulu (PHNL) at Mach 2

AE 4653 Aircraft Flight Mechanics final project, NYU Tandon, Fall 2026.
Badr Elsayed, Tyler Morris, Jakob Adkins.

We flew the Concorde from San Francisco to Honolulu two ways: by hand with the course's
flight-phase equations, and in FlightGear (JSBSim flight model), then compared the two.
This repo holds the calculation model, the FlightGear checkpoint log, and the scripts that
make the report's comparison tables and graphs.

The route was first planned as KSFO to Winnipeg (CYWG) with a subsonic cruise (Nov 11
progress update). The flight was flown to Honolulu instead, so the whole mission could be
flown supersonically over water.

## Run

```bash
pip install -r requirements.txt
python -m concorde.mission   # phase-by-phase hand calcs -> results/mission.json
python -m concorde.compare   # calc vs FlightGear by phase -> results/comparison.csv
python -m plots.polar        # drag polar chart -> figures/polar_chart.png
python -m plots.profile      # altitude/Mach vs time and fuel vs distance -> figures/
```

## What's in it

| Path | Contents |
|---|---|
| `concorde/atmosphere.py` | 1976 standard atmosphere (density, speed of sound) |
| `concorde/aircraft.py` | Concorde data with sources, TSFC values and the fitted drag polar |
| `concorde/olympus.py` | Olympus 593 Mk 610 thrust tables from FlightGear's engine model |
| `concorde/route.py` | Great-circle distance and initial course |
| `concorde/mission.py` | Lift-off, turn, fastest climb, transonic acceleration, cruise, descent |
| `concorde/sim.py` | Loads the FlightGear checkpoints and sums them by phase |
| `concorde/compare.py` | Calculation vs simulation, phase by phase |
| `data/sim_checkpoints.csv` | The 16 FlightGear checkpoints (Tyler's "Concorde Simulator Data" sheet) |
| `plots/polar.py`, `plots/profile.py` | Report figures 2.1, 4.1 and 4.2 |
| `plots/house_style.py`, `plots/house.mplstyle` | Shared figure style (AIAA-based, colour-blind-safe) and export presets |

## Results

Hand calculation (`python -m concorde.mission`), takeoff at 408,226 lb with 205,226 lb of fuel:

| Phase | Time (s) | Fuel (lb) | Distance (nmi) | End weight (lb) |
|---|---:|---:|---:|---:|
| Lift-off | 31.5 | 1,849 | 1.0 | 406,377 |
| Turn (46°, 26° bank) | 22.2 | 448 | 1.6 | 405,929 |
| Fastest climb to 29,000 ft | 359.8 | 9,991 | 57.6 | 395,937 |
| Transonic accel. to Mach 2.02 at 51,300 ft | 481.6 | 14,353 | 116.8 | 381,584 |
| Cruise, Mach 2.02 at 51,300 ft | 5,451.3 | 86,023 | 1,754.4 | 295,561 |
| Descent (decel. + best-range glide, idle) | 1,025.3 | 0 | 151.2 | 295,561 |
| **Total** | **7,371.8 (2.05 h)** | **112,665** | **2,082.5** | |

Compared with FlightGear (`python -m concorde.compare`):

| Phase | Time sim / calc (s) | Fuel sim / calc (lb) | Fuel diff. |
|---|---:|---:|---:|
| Lift-off | 57.6 / 31.5 | 1,904 / 1,850 | −3% |
| Turn | 47.8 / 22.2 | 1,292 / 448 | −65% |
| Climb | 580.1 / 359.8 | 15,244 / 9,991 | −34% |
| Transonic accel. | 803.2 / 481.6 | 21,610 / 14,353 | −34% |
| Cruise | 4,804.9 / 5,451.3 | 68,348 / 86,023 | +26% |
| Descent | 2,259.3 / 1,025.3 | 21,327 / 0 | n/a |

Fuel used before descent: 112,665 lb calculated against 110,204 lb in FlightGear (+2.2%).
The calculation climbs and accelerates faster and on less fuel than the simulator, then
flies a longer cruise at a higher fuel burn per mile (49.0 against 44.4 lb/nmi), so the
errors partly cancel. The landing is excluded: payload and fuel were removed by hand in
the simulator to get under the 245,000 lb landing weight.

## Assumptions

- Parabolic drag polar, C_D = C_D0 + K C_L², with one C_D0 = 0.0104. K is chosen in each
  regime so the maximum L/D matches Concorde's published values (11.47 at Mach 0.94,
  7.14 at Mach 2.04), giving K = 0.183 subsonic and 0.472 at Mach 2. Between Mach 1 and 2,
  K is interpolated linearly.
- TSFC: 1.39 lb/(lbf·h) at low altitude, 1.338 with reheat, 1.195 in supersonic dry flight.
- Lift-off on full reheat (152,200 lbf), drag and rolling friction neglected,
  V_LO = 1.2 V_stall with C_L,max = 0.90.
- Turn: level, constant speed, thrust = drag, using the speed (257 kt), bank (26°) and
  heading change (298° to 252°) flown in the simulator.
- Climb to 29,000 ft: course fastest-climb speed, capped at Mach 0.95, dry thrust T = σ T_SL.
- Transonic acceleration: the course thrust model gives only 17,700 lbf at Mach 2 and
  51,300 ft, against about 53,500 lb of drag, because it leaves out the intake ram effect.
  This phase uses the Olympus 593 thrust tables from FlightGear's engine model, reheat up
  to Mach 1.7 and dry above, integrated with the energy-height method along the
  altitude-Mach path flown in the simulator.
- Cruise: constant altitude and speed; the course range equation is solved for the fuel
  fraction that covers the route distance left after the other phases.
- Descent: idle deceleration from Mach 2.02 to 0.95 at cruise altitude (E = 7.14), then a
  best-range glide at E_m = 11.47, no fuel burned.

## Data notes

`data/sim_checkpoints.csv` corrects two slips in the logged sheet, flagged in its `note`
column: the end-of-turn fuel (logged 220,223.9 lb, which is 200,223.9 lb from the gross
weight) and the lift-off Mach (logged as 0). Positions are converted to decimal degrees.

## Sources

- Concorde specifications: https://en.wikipedia.org/wiki/Concorde
- Olympus 593: https://en.wikipedia.org/wiki/Rolls-Royce/Snecma_Olympus_593
- JSBSim engine model `Olympus593Mrk610.xml`: https://unpkg.com/jsbsim.js@0.0.4/JSBSim/engine/Olympus593Mrk610.xml
- FlightGear Concorde: https://wiki.flightgear.org/Concorde
