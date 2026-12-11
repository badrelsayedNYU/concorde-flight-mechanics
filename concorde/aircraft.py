"""Concorde data used in the calculations (Tables 2.1 and 2.2 of the report).

Published values: Concorde specifications (https://en.wikipedia.org/wiki/Concorde) and
Olympus 593 data (https://en.wikipedia.org/wiki/Rolls-Royce/Snecma_Olympus_593).
Weights and fuel match the values set in FlightGear for the KSFO-PHNL flight.
Estimated values are marked as such.
"""

S = 3856.2            # wing area, ft^2 (published)
SPAN = 84.0           # ft (published)
AR = SPAN**2 / S      # aspect ratio (computed, ~1.83)

W0 = 408_226          # takeoff gross weight, lb (FlightGear, = MTOW)
FUEL = 205_226        # fuel loaded, lb (FlightGear)
ZFW = W0 - FUEL       # zero-fuel weight, lb

T_DRY = 4 * 31_000    # lbf, 4 x Olympus 593 Mk 610 dry at sea level (published)
T_REHEAT = 4 * 38_050 # lbf, with reheat at sea level (published)

# Thrust-specific fuel consumption, lb/(lbf*h)
TSFC_LOW = 1.39       # low-altitude dry (lift-off, turn, subsonic climb)
TSFC_REHEAT = 1.338   # with reheat, transonic acceleration (JSBSim engine file)
TSFC_CRUISE = 1.195   # supersonic dry, Mach 2 cruise (published)

# Published maximum L/D used to fit the parabolic drag polar
EM_SUB = 11.47        # Mach 0.94
EM_SUP = 7.14         # Mach 2.04

CD0 = 0.0104          # estimated, same in both regimes
K_SUB = 1 / (4 * CD0 * EM_SUB**2)   # ~0.183, from Em = 1/(2 sqrt(K CD0))
K_SUP = 1 / (4 * CD0 * EM_SUP**2)   # ~0.472 (linear theory sqrt(M^2-1)/4 = 0.43 at M2)


def K_of_mach(M):
    """Induced drag factor: subsonic value up to Mach 1, linear to the Mach 2 value, then constant."""
    if M <= 1.0:
        return K_SUB
    if M >= 2.0:
        return K_SUP
    return K_SUB + (K_SUP - K_SUB) * (M - 1.0)


CLMAX_TO = 0.90       # effective C_L,max at lift-off (estimated)
M_CLIMB_CAP = 0.95    # subsonic climb speed limit
M_CRUISE = 2.02       # cruise Mach (as flown)
H_CRUISE = 51_300     # cruise altitude, ft (as flown)
H_CLIMB_TOP = 29_000  # end of subsonic climb, ft
M_REHEAT_OFF = 1.7    # reheat cancelled above this Mach, as on the real aircraft
