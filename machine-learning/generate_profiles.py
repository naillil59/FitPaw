"""Step 4 (+5): generate fictional user profiles with realistic distributions + edge-case quotas.
Usage: python generate_profiles.py --n 8000 --seed 42 --out data/profiles.jsonl"""
import argparse, json, random
from pathlib import Path
from config import *
from features import compute_features, bmi as calc_bmi

def clip(x, lo, hi):
    return max(lo, min(hi, x))

def sample_age(rng):
    bins = [(16, 17, .04), (18, 24, .26), (25, 32, .24), (33, 40, .17),
            (41, 50, .14), (51, 60, .10), (61, 75, .05)]
    lo, hi, _ = rng.choices(bins, [b[2] for b in bins])[0]
    return rng.randint(lo, hi)

def sample_limitations(rng, age, force_n=None):
    if force_n is None:
        p_any = clip(0.08 + 0.006 * max(0, age - 25), 0.08, 0.35)
        if rng.random() > p_any:
            return []
        force_n = rng.choices([1, 2], [.8, .2])[0]
    return rng.sample(LIMITATIONS, force_n)

def sample_goals(rng):
    weights = [.20, .24, .13, .09, .20, .05, .09]
    n = rng.choices([1, 2, 3], [.5, .35, .15])[0]
    goals = []
    while len(goals) < n:
        g = rng.choices(GOALS, weights)[0]
        clash = {"lose_fat", "gain_weight"}
        if g not in goals and not (g in clash and goals and clash & set(goals)):
            goals.append(g)
    return goals

def sample_focus(rng):
    if rng.random() < 0.30:
        return []
    return rng.sample(MUSCLES, rng.choices([1, 2, 3], [.5, .35, .15])[0])

def set_bmi(p, target_bmi):
    p["weight_lb"] = round(target_bmi * p["height_in"] ** 2 / 703.0, 1)

def base_profile(rng, idx):
    gender = 1 if rng.random() < 0.5 else 0
    age = sample_age(rng)
    height = round(clip(rng.gauss(69.3 if gender else 64.0, 2.8 if gender else 2.6), 58, 78), 1)
    p = {
        "profile_id": f"p{idx:06d}", "gender": gender, "age": age, "height_in": height,
        "weight_lb": 0.0,
        "activity_level": rng.choices([0, 1, 2, 3, 4], [.18, .30, .28, .17, .07])[0],
        "equipment": rng.choices([0, 1, 2], [.25, .30, .45])[0],
        "experience": rng.choices([0, 1, 2], [.45, .38, .17])[0],
        "goals": sample_goals(rng), "muscle_focus": sample_focus(rng),
        "days_available": rng.choices([2, 3, 4, 5, 6, 7], [.12, .28, .27, .18, .10, .05])[0],
        "session_minutes": rng.choices([20, 30, 45, 60, 75, 90], [.08, .22, .30, .25, .10, .05])[0],
        "limitations": sample_limitations(rng, age), "edge_case": None,
    }
    set_bmi(p, clip(rng.gauss(26.5, 5.0), 17.5, 45))
    return p

# ---- edge-case mutators: each forces a rare-but-important corner ----
def e_beginner_no_equipment(p, rng): p.update(experience=0, equipment=0)
def e_older_limited(p, rng):
    p.update(age=rng.randint(55, 75), experience=rng.choice([0, 0, 1]))
    p["limitations"] = sample_limitations(rng, p["age"], force_n=rng.choice([1, 2]))
def e_teen(p, rng): p.update(age=rng.randint(16, 17), experience=rng.choice([0, 0, 1]))
def e_high_bmi(p, rng): set_bmi(p, rng.uniform(35, 45)); p["experience"] = 0
def e_underweight(p, rng):
    set_bmi(p, rng.uniform(16.5, 18.4))
    if rng.random() < 0.6:
        p["goals"] = ["gain_weight"] + (["build_muscle"] if rng.random() < 0.4 else [])
def e_time_crunched(p, rng): p.update(session_minutes=20, days_available=rng.choice([2, 3]))
def e_max_availability(p, rng): p.update(experience=2, equipment=2, days_available=rng.choice([6, 7]), session_minutes=90)
def e_multi_limitation(p, rng): p["limitations"] = rng.sample(LIMITATIONS, rng.choice([2, 3]))
def e_focus_home(p, rng): p.update(equipment=1, muscle_focus=rng.sample(MUSCLES, 3))
def e_mobility_only(p, rng): p.update(goals=["improve_mobility"], age=rng.randint(45, 75))

EDGE_CASES = {
    "beginner_no_equipment": e_beginner_no_equipment, "older_with_limitations": e_older_limited,
    "teen": e_teen, "high_bmi": e_high_bmi, "underweight": e_underweight,
    "time_crunched": e_time_crunched, "max_availability_advanced": e_max_availability,
    "multi_limitation": e_multi_limitation, "single_focus_home": e_focus_home,
    "mobility_only": e_mobility_only,
}

def generate(n, seed, edge_fraction=0.25):
    rng = random.Random(seed)
    names = list(EDGE_CASES)
    rows = []
    for i in range(n):
        p = base_profile(rng, i)
        if rng.random() < edge_fraction:
            name = names[i % len(names)]          # even spread across edge cases
            EDGE_CASES[name](p, rng)
            p["edge_case"] = name
        set_bmi(p, clip(calc_bmi(p["weight_lb"], p["height_in"]), 16.5, 45))
        rows.append({"profile": p, "features": compute_features(p)})
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=8000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/profiles.jsonl")
    a = ap.parse_args()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    rows = generate(a.n, a.seed)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(rows)} profiles -> {a.out}")
