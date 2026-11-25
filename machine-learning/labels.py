"""Step 8: completion-probability heuristic + training targets derived from a valid plan.
The weights are TUNABLE GUESSES, not ground truth. Replace with real adherence data once the app logs it."""
import math, random
from config import *
from validator import plan_stats

COMFORT_SETS = {0: 40, 1: 65, 2: 90}   # weekly sets a typical user of that level can sustain

def sigmoid(x): return 1.0 / (1.0 + math.exp(-x))

def heuristic_completion_prob(profile, plan, stats, rng, noise=0.3):
    exp, days = profile["experience"], plan["days_per_week"]
    time_pressure = stats["max_session_min"] / profile["session_minutes"]      # ~1.0 = uses the whole window
    freq_ratio = days / profile["days_available"]                              # ~1.0 = every available day
    vol_ratio = stats["total_sets"] / COMFORT_SETS[exp]
    logit = (1.5
             + 0.2 * (profile["activity_level"] - 2)                           # active people stick with it
             + 0.15 * (exp - 1)
             - 2.0 * max(0.0, time_pressure - 0.75)
             - 1.0 * max(0.0, freq_ratio - 0.70)
             - 0.9 * max(0.0, vol_ratio - 0.80)
             - 1.5 * stats["hard_share"] * (1 - exp / 2)                       # hard lifts for beginners
             - 0.25 * max(0, days - 3)
             - 0.15 * len(profile["limitations"])
             + rng.gauss(0, noise))
    return round(min(0.98, max(0.03, sigmoid(logit))), 3)

def build_targets(profile, plan, stats):
    return {
        "days_per_week": plan["days_per_week"],
        "weekly_sets_per_muscle": {m: round(v, 1) for m, v in stats["weekly_volume"].items()},
        "session_minutes": round(stats["avg_session_min"]),
        "exercise_ids": sorted({i["exercise_id"] for s in plan["sessions"] for i in s["exercises"]}),
    }
