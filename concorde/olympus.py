"""Olympus 593 Mk 610 thrust tables from FlightGear's Concorde engine model (JSBSim).

Source: Olympus593Mrk610.xml, https://unpkg.com/jsbsim.js@0.0.4/JSBSim/engine/Olympus593Mrk610.xml
(breakPoint 0 tables, which include the intake ram-compression factors above Mach 1.3).

Each table gives thrust as a fraction of the engine's static sea-level rating, against Mach
number (rows) and density altitude in ft (columns). JSBSim scales them as
  dry thrust    = MILTHRUST * MilThrust(M, h)
  reheat thrust = MAXTHRUST * AugThrust(M, h)
with MILTHRUST = 31,350 lbf and MAXTHRUST = 37,080 lbf per engine.
The course model T = sigma * T_SL leaves out the ram effect and gives far too little thrust
at Mach 2, so the transonic acceleration and cruise checks use these tables instead.
"""
import bisect

N_ENGINES = 4
MILTHRUST = 31_350   # lbf per engine, dry static sea level (JSBSim)
MAXTHRUST = 37_080   # lbf per engine, reheat static sea level (JSBSim)
TSFC_DRY = 1.144     # lb/(lbf*h), JSBSim value (for reference)
ATSFC = 1.338        # lb/(lbf*h), with reheat (JSBSim)


MIL_ALT = [-10000, 0, 10000, 20000, 30000, 40000, 50000, 60000, 80000]
MIL_MACH = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.3, 1.4, 1.6, 1.8, 2.0, 2.2]
MIL = [
    [1.2600, 1.0000, 0.7400, 0.5340, 0.3720, 0.2410, 0.1490, 0.0805, 0.0],
    [1.1710, 0.9340, 0.6970, 0.5060, 0.3550, 0.2310, 0.1430, 0.0772, 0.0],
    [1.1500, 0.9210, 0.6920, 0.5060, 0.3570, 0.2330, 0.1450, 0.0783, 0.0],
    [1.1810, 0.9510, 0.7210, 0.5320, 0.3780, 0.2480, 0.1540, 0.0832, 0.0],
    [1.2580, 1.0200, 0.7820, 0.5820, 0.4170, 0.2750, 0.1700, 0.0918, 0.0],
    [1.3690, 1.1200, 0.8710, 0.6510, 0.4750, 0.3150, 0.1950, 0.1053, 0.0],
    [1.4850, 1.2300, 0.9750, 0.7440, 0.5450, 0.3640, 0.2250, 0.1215, 0.0],
    [1.5396, 1.2850, 1.0305, 0.7945, 0.5865, 0.3940, 0.2440, 0.1318, 0.0],
    [1.9129, 1.6080, 1.3032, 1.0140, 0.7536, 0.5088, 0.3156, 0.1704, 0.0],
    [2.0895, 1.7636, 1.4377, 1.1571, 0.9142, 0.6464, 0.4004, 0.2202, 0.0],
    [2.6159, 2.2043, 1.7928, 1.4382, 1.1333, 0.7997, 0.4955, 0.2725, 0.0],
    [3.6096, 3.0945, 2.5793, 2.0644, 1.6192, 1.1405, 0.7066, 0.3888, 0.0],
    [3.4042, 2.9203, 2.4365, 2.1427, 1.5725, 1.0989, 0.6809, 0.3745, 0.0],
]

AUG_ALT = [-10000, 0, 10000, 20000, 30000, 40000, 50000, 60000, 80000]
AUG_MACH = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.3, 1.4, 1.6, 1.8, 2.0, 2.2]
AUG = [
    [1.1816, 1.0000, 0.8184, 0.6627, 0.5280, 0.3756, 0.2327, 0.1280, 0.0],
    [1.1308, 0.9599, 0.7890, 0.6406, 0.5116, 0.3645, 0.2258, 0.1242, 0.0],
    [1.1150, 0.9474, 0.7798, 0.6340, 0.5070, 0.3615, 0.2240, 0.1232, 0.0],
    [1.1284, 0.9589, 0.7894, 0.6420, 0.5134, 0.3661, 0.2268, 0.1247, 0.0],
    [1.1707, 0.9942, 0.8177, 0.6647, 0.5309, 0.3784, 0.2345, 0.1290, 0.0],
    [1.2411, 1.0529, 0.8648, 0.7017, 0.5596, 0.3983, 0.2467, 0.1357, 0.0],
    [1.3287, 1.1254, 0.9221, 0.7462, 0.5936, 0.4219, 0.2614, 0.1438, 0.0],
    [1.3826, 1.1702, 0.9577, 0.7742, 0.6148, 0.4364, 0.2704, 0.1488, 0.0],
    [1.7238, 1.4579, 1.1920, 0.9625, 0.7632, 0.5411, 0.3353, 0.1846, 0.0],
    [2.1995, 1.8564, 1.5132, 1.2180, 0.9224, 0.6804, 0.4215, 0.2318, 0.0],
    [3.1142, 2.6242, 2.1343, 1.7122, 1.3491, 0.9520, 0.5899, 0.3244, 0.0],
    [4.9945, 4.2390, 3.5332, 2.8280, 2.2183, 1.5622, 0.9680, 0.5324, 0.0],
    [4.9250, 4.2250, 3.5250, 3.1000, 2.2750, 1.5898, 0.9850, 0.5418, 0.0],
]


def _interp2(machs, alts, table, M, h):
    """Bilinear interpolation, clamped to the table edges (as JSBSim does)."""
    M = min(max(M, machs[0]), machs[-1])
    h = min(max(h, alts[0]), alts[-1])
    i = min(max(bisect.bisect_right(machs, M) - 1, 0), len(machs) - 2)
    j = min(max(bisect.bisect_right(alts, h) - 1, 0), len(alts) - 2)
    u = (M - machs[i]) / (machs[i + 1] - machs[i])
    v = (h - alts[j]) / (alts[j + 1] - alts[j])
    return ((1 - u) * (1 - v) * table[i][j] + u * (1 - v) * table[i + 1][j]
            + (1 - u) * v * table[i][j + 1] + u * v * table[i + 1][j + 1])


def thrust_dry(M, h):
    """Total maximum dry thrust of all four engines, lbf."""
    return N_ENGINES * MILTHRUST * _interp2(MIL_MACH, MIL_ALT, MIL, M, h)


def thrust_reheat(M, h):
    """Total maximum reheat thrust of all four engines, lbf."""
    return N_ENGINES * MAXTHRUST * _interp2(AUG_MACH, AUG_ALT, AUG, M, h)
