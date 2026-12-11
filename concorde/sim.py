"""FlightGear checkpoint log for the KSFO-PHNL flight (Tyler's "Concorde Simulator Data" sheet).

data/sim_checkpoints.csv holds the 16 checkpoints, with positions in decimal degrees and
two logging slips corrected (see its note column). Phase boundaries follow report Section 3.
The landing is excluded: payload and fuel were removed by hand before touchdown.
"""
import csv, pathlib

CSV = pathlib.Path(__file__).resolve().parents[1] / "data" / "sim_checkpoints.csv"
ROUTE_NM = 2097.8  # FlightGear Route Manager distance, runway 28R to PHNL

# phase: (first checkpoint, last checkpoint)
PHASES = {
    "Lift-off": ("Takeoff start", "Lift-off"),
    "Turn": ("Start turn", "End turn"),
    "Climb": ("End turn", "Supersonic transition"),
    "Transonic accel.": ("Supersonic transition", "Cruise start"),
    "Cruise": ("Cruise start", "Descent start"),
    "Descent": ("Descent start", "Final approach"),
}


def load():
    rows = []
    with open(CSV, newline="") as f:
        for r in csv.DictReader(f):
            for k, v in r.items():
                if k not in ("checkpoint", "afterburners", "note"):
                    r[k] = float(v)
            r["dist_flown_nm"] = ROUTE_NM - r["dist_to_dest_nm"]
            rows.append(r)
    return rows


def phase_summary(rows=None):
    rows = rows or load()
    by = {r["checkpoint"]: r for r in rows}
    out = []
    for name, (a, b) in PHASES.items():
        A, B = by[a], by[b]
        out.append(dict(phase=name, t=B["elapsed_s"] - A["elapsed_s"], fuel=A["fuel_lb"] - B["fuel_lb"],
                        dist_nm=B["dist_flown_nm"] - A["dist_flown_nm"],
                        V_end=B["tas_kt"] * 1.68781, W_end=B["fuel_lb"] + (by["Takeoff start"]["gross_weight_lb"]
                                                                          - by["Takeoff start"]["fuel_lb"])))
    return out
