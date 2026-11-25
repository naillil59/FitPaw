"""Shared by the mock label generator and the plan assembler, so both prescribe sets/reps/rest the same way."""
from config import COMPOUND_MOVEMENTS

REP_SCHEME = {"build_strength": (4, 6, 150), "build_muscle": (8, 12, 75), "lose_fat": (10, 15, 45),
              "improve_endurance": (15, 20, 45), "general_fitness": (8, 12, 60),
              "improve_mobility": (10, 15, 30), "gain_weight": (6, 10, 90)}
SCHEDULE = {2: [1, 4], 3: [1, 3, 5], 4: [1, 2, 4, 5], 5: [1, 2, 3, 5, 6], 6: [1, 2, 3, 4, 5, 6]}

def make_item(ex, sets, goal):
    """Compounds: goal's rep range, a bit more rest. Isolation/core: higher reps, less rest, max 3 sets."""
    rmin, rmax, rest = REP_SCHEME[goal]
    if ex["mode"] == "reps":
        if ex["movement"] in COMPOUND_MOVEMENTS:
            rest = min(240, rest + 15)
        else:
            rmin, rmax, rest = min(30, rmin + 3), min(30, rmax + 4), max(30, rest - 25)
            sets = min(sets, 3)
        return {"exercise_id": ex["id"], "sets": sets, "reps_min": rmin, "reps_max": rmax, "rest_sec": rest}
    if ex["mode"] == "hold":
        return {"exercise_id": ex["id"], "sets": sets, "duration_sec": 30, "rest_sec": 45}
    return {"exercise_id": ex["id"], "sets": 1, "duration_sec": 600, "rest_sec": 0}
