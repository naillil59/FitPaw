"""Step 5: engineered features. Single source of truth; backend should mirror these formulas."""
from config import *

def age_group(age):
    for i, (lo, hi) in enumerate(AGE_BINS):
        if lo <= age <= hi:
            return i
    return len(AGE_BINS) - 1

def bmi(weight_lb, height_in):
    return 703.0 * weight_lb / (height_in ** 2)

def bmr(weight_lb, height_in, age, gender):
    """Mifflin-St Jeor. gender 1=male, 0=female."""
    kg, cm = weight_lb * 0.45359237, height_in * 2.54
    return 10 * kg + 6.25 * cm - 5 * age + (5 if gender == 1 else -161)

def one_hot(idx, n):
    v = [0] * n
    v[idx] = 1
    return v

def multi_hot(items, vocab):
    s = set(items)
    return [1 if x in s else 0 for x in vocab]

def compute_features(p):
    b = bmi(p["weight_lb"], p["height_in"])
    r = bmr(p["weight_lb"], p["height_in"], p["age"], p["gender"])
    tdee = r * ACTIVITY_MULTIPLIER[p["activity_level"]]
    act = p["activity_level"] / 4.0
    goals = multi_hot(p["goals"], GOALS)
    return {
        "bmi": round(b, 2), "bmr": round(r, 1), "tdee": round(tdee, 1),
        "age_group": age_group(p["age"]),
        "activity_score": act,
        "equipment_onehot": one_hot(p["equipment"], 3),
        "goals_multihot": goals,
        "muscles_multihot": multi_hot(p["muscle_focus"], MUSCLES),
        "limitations_multihot": multi_hot(p["limitations"], LIMITATIONS),
        "goal_activity": [round(g * act, 3) for g in goals],
    }

NUMERIC_FEATURES = ["age", "weight_lb", "height_in", "bmi", "bmr", "tdee",
                    "days_available", "session_minutes"]  # z-score these in Phase 3 (fit on train only)

FEATURE_NAMES = (
    ["gender", "activity_score", "experience_norm"] + NUMERIC_FEATURES
    + [f"age_group_{i}" for i in range(len(AGE_BINS))]
    + [f"equip_{i}" for i in range(3)]
    + [f"goal_{g}" for g in GOALS]
    + [f"focus_{m}" for m in MUSCLES]
    + [f"limit_{l}" for l in LIMITATIONS]
    + [f"goalxact_{g}" for g in GOALS]
)

def feature_vector(p, f=None):
    f = f or compute_features(p)
    raw = {"age": p["age"], "weight_lb": p["weight_lb"], "height_in": p["height_in"],
           "bmi": f["bmi"], "bmr": f["bmr"], "tdee": f["tdee"],
           "days_available": p["days_available"], "session_minutes": p["session_minutes"]}
    v = [p["gender"], f["activity_score"], p["experience"] / 2.0]
    v += [float(raw[k]) for k in NUMERIC_FEATURES]
    v += one_hot(f["age_group"], len(AGE_BINS)) + f["equipment_onehot"] + f["goals_multihot"]
    v += f["muscles_multihot"] + f["limitations_multihot"] + f["goal_activity"]
    assert len(v) == len(FEATURE_NAMES)
    return v
