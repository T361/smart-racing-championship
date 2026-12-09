"""All tunable game parameters in ONE place (frozen; see docs/RULES_FROZEN.md)."""
MAX_FUEL = 100.0
REFUEL_MAX = 40.0            # max units bought per stop
STOP_TIME = 3.0              # seconds, any positive purchase
LOW_FUEL_FRAC = 0.25         # bots refuel below 25% of the tank
MAX_NITRO = 3
INITIAL_NITRO = 1
NITRO_MULT = 1.5
NITRO_DURATION = 4.0
NITRO_FUEL_MULT = 2.0
NITRO_MIN_EDGE_TIME = 6.0    # bot rule: use a charge when next edge is long ...
NITRO_MAX_DIFFICULTY = 2     # ... and easy, ...
NITRO_MIN_FUEL = 30.0        # ... and fuel is comfortable
LAPS = 2
TIME_LIMIT = 900.0
FUEL_DIFF_STEP = 0.1         # fuel multiplier = 1 + 0.1*(difficulty-1)
OIL_SLOW = 0.25              # oil magnitude m (levels): speed x 1/(1+0.25 m)
OIL_DURATION = 20.0
OIL_LEVELS = 2.0
SPEED_DURATION = 15.0
SPEED_CAP_DEFAULT = 0.5
STATION_DURATION = 30.0
NITRO_BONUS_DURATION = 25.0
RESTRICTED_CAP = 0.6         # base "Restricted" edge speed multiplier
OIL_R = 0.25                 # difficulty penalty added per oil level in R
T_ROUND = 3                  # all durations rounded to milliseconds
MAX_SIM_STEPS = 3_000_000    # watchdog
POINTS = (25, 18, 15, 12, 10, 8, 6, 4, 2, 1)
BONUS_FASTEST_LAP = 1        # only if the racer finishes within the top 10
UNFINISHED_POINTS = 0        # DNF and time-limit-ranked racers score 0
PRESETS = {
    "Balanced": (0.25, 0.25, 0.20, 0.15, 0.15),
    "Speed":    (0.15, 0.55, 0.05, 0.10, 0.15),
    "Economy":  (0.10, 0.15, 0.55, 0.10, 0.10),
    "Safety":   (0.10, 0.10, 0.10, 0.35, 0.35),
}
DETOUR_ALPHA = 1.0           # detour penalty = alpha*extra_seconds + beta*extra_fuel
DETOUR_BETA = 0.5
SCALE = 10                   # DP scaling: tenths
MAX_ROUTES = 20              # bounded alternative-route enumeration
MAX_RETRIES = 50
