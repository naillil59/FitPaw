"""Step 7: constraint checker. Used for synthetic data AND (Phase 4) on final plans before users see them.

Plan JSON schema:
{
  "days_per_week": 3,
  "sessions": [
    {"day": 1, "focus": "Full body", "exercises": [
        {"exercise_id": "goblet_squat", "sets": 3, "reps_min": 8, "reps_max": 12, "rest_sec": 75},   # mode=reps
        {"exercise_id": "plank", "sets": 3, "duration_sec": 30, "rest_sec": 45},                       # mode=hold
        {"exercise_id": "stationary_bike", "sets": 1, "duration_sec": 600, "rest_sec": 0}              # mode=cardio
    ]}
  ],
  "rationale": "1-3 sentences"
}"""
from config import *
from exercise_db import EXERCISES

def allowed_exercises(profile):
    lim = set(profile["limitations"])
    max_diff = MAX_DIFFICULTY[profile["experience"]]
    if profile["age"] >= 60:
        max_diff = min(max_diff, MAX_DIFFICULTY_AGE60)
    return [e for e in EXERCISES.values()
            if e["equipment"] <= profile["equipment"]
            and not (lim & set(e["contraindications"]))
            and e["difficulty"] <= max_diff]

def exercise_minutes(item, ex):
    sets = item["sets"]
    if ex["mode"] == "reps":
        work = min(60, max(20, (item["reps_min"] + item["reps_max"]) / 2 * 3))
    else:
        work = item["duration_sec"]
    return (sets * (work + item.get("rest_sec", 0)) + 30) / 60.0   # +30s setup

def session_minutes(session):
    return WARMUP_MIN + sum(exercise_minutes(i, EXERCISES[i["exercise_id"]]) for i in session["exercises"])

def weekly_volume(plan):
    """Fractional weekly sets per muscle (primary=1, secondary=0.5). Cardio/mobility excluded."""
    vol = {m: 0.0 for m in MUSCLES}
    for s in plan["sessions"]:
        for it in s["exercises"]:
            ex = EXERCISES[it["exercise_id"]]
            if ex["primary"] in vol:
                vol[ex["primary"]] += it["sets"]
            for m in ex["secondary"]:
                if m in vol:
                    vol[m] += 0.5 * it["sets"]
    return vol

def plan_stats(plan):
    mins = [session_minutes(s) for s in plan["sessions"]]
    items = [i for s in plan["sessions"] for i in s["exercises"]]
    hard = sum(1 for i in items if EXERCISES[i["exercise_id"]]["difficulty"] == 3)
    return {
        "weekly_volume": weekly_volume(plan),
        "total_sets": sum(i["sets"] for i in items),
        "avg_session_min": sum(mins) / len(mins), "max_session_min": max(mins),
        "hard_share": hard / len(items), "n_exercises": len(items),
    }

def _is_int(x): return isinstance(x, int) and not isinstance(x, bool)
def _in(x, rng): return rng[0] <= x <= rng[1]

def validate_plan(profile, plan):
    """Returns list of error strings; empty list == valid."""
    errs = []
    if not isinstance(plan, dict):
        return ["plan is not a JSON object"]
    days, sessions = plan.get("days_per_week"), plan.get("sessions")
    if not _is_int(days) or not _in(days, DAYS_RANGE):
        return [f"days_per_week must be an int in {DAYS_RANGE}"]
    if not isinstance(sessions, list) or len(sessions) != days:
        return ["sessions must be a list with exactly days_per_week entries"]
    if days > profile["days_available"]:
        errs.append(f"days_per_week={days} exceeds days_available={profile['days_available']}")
    rat = plan.get("rationale")
    if not isinstance(rat, str) or not rat.strip() or len(rat) > 700:
        errs.append("rationale must be a non-empty string under 700 chars")

    allowed_ids = {e["id"] for e in allowed_exercises(profile)}
    limit_min = profile["session_minutes"] * SESSION_TIME_TOLERANCE
    structurally_ok = True
    day_nums = set()

    for si, s in enumerate(sessions):
        tag = f"session {si + 1}"
        if not isinstance(s, dict) or not isinstance(s.get("exercises"), list):
            return errs + [f"{tag}: malformed"]
        if not _is_int(s.get("day")) or not _in(s["day"], (1, 7)) or s["day"] in day_nums:
            errs.append(f"{tag}: 'day' must be a unique int 1-7")
        else:
            day_nums.add(s["day"])
        exs = s["exercises"]
        if not _in(len(exs), EX_PER_SESSION):
            errs.append(f"{tag}: needs {EX_PER_SESSION[0]}-{EX_PER_SESSION[1]} exercises, has {len(exs)}")
        seen = set()
        for it in exs:
            eid = it.get("exercise_id") if isinstance(it, dict) else None
            if eid not in EXERCISES:
                errs.append(f"{tag}: unknown exercise_id {eid!r}"); structurally_ok = False; continue
            ex = EXERCISES[eid]
            if eid in seen:
                errs.append(f"{tag}: duplicate exercise {eid}")
            seen.add(eid)
            if eid not in allowed_ids:
                if ex["equipment"] > profile["equipment"]:
                    errs.append(f"{tag}: {eid} needs equipment level {ex['equipment']}, user has {profile['equipment']}")
                elif set(ex["contraindications"]) & set(profile["limitations"]):
                    errs.append(f"{tag}: {eid} contraindicated by {sorted(set(ex['contraindications']) & set(profile['limitations']))}")
                else:
                    errs.append(f"{tag}: {eid} is too difficult for this user")
            if not _is_int(it.get("sets")) or not _in(it["sets"], SETS_RANGE):
                errs.append(f"{tag}: {eid} sets must be int in {SETS_RANGE}"); structurally_ok = False; continue
            rest = it.get("rest_sec", 0)
            if ex["mode"] == "reps":
                rmin, rmax = it.get("reps_min"), it.get("reps_max")
                if not (_is_int(rmin) and _is_int(rmax) and _in(rmin, REPS_RANGE) and _in(rmax, REPS_RANGE) and rmin <= rmax):
                    errs.append(f"{tag}: {eid} needs int reps_min<=reps_max within {REPS_RANGE}"); structurally_ok = False; continue
                if not (_is_int(rest) and _in(rest, REST_RANGE_REPS)):
                    errs.append(f"{tag}: {eid} rest_sec must be int in {REST_RANGE_REPS}"); structurally_ok = False; continue
            else:
                rng_ = HOLD_SECONDS if ex["mode"] == "hold" else CARDIO_SECONDS
                dur = it.get("duration_sec")
                if not (_is_int(dur) and _in(dur, rng_)):
                    errs.append(f"{tag}: {eid} ({ex['mode']}) needs duration_sec int in {rng_}"); structurally_ok = False; continue
                if not (_is_int(rest) and _in(rest, REST_RANGE_OTHER)):
                    errs.append(f"{tag}: {eid} rest_sec must be int in {REST_RANGE_OTHER}"); structurally_ok = False; continue
        # session-level rules that need valid items
        if structurally_ok and exs:
            mins = session_minutes(s)
            if mins > limit_min:
                errs.append(f"{tag}: estimated {mins:.0f} min exceeds the user's {profile['session_minutes']} min")
            mobility_only = set(profile["goals"]) <= {"improve_mobility"}
            if not mobility_only and not any(EXERCISES[i["exercise_id"]]["movement"] in COMPOUND_MOVEMENTS for i in exs):
                errs.append(f"{tag}: needs at least one compound movement (push/pull/squat/hinge/lunge)")

    if not structurally_ok:
        return errs

    # ---- weekly-level rules ----
    vol = weekly_volume(plan)
    exp = profile["experience"]
    for m, v in vol.items():
        if v > MAX_WEEKLY_SETS_PER_MUSCLE[exp]:
            errs.append(f"weekly volume for {m} is {v:.1f} sets, max {MAX_WEEKLY_SETS_PER_MUSCLE[exp]} for this experience")
    total = sum(i["sets"] for s in sessions for i in s["exercises"])
    if total > MAX_WEEKLY_SETS_TOTAL[exp]:
        errs.append(f"total weekly sets {total} exceeds {MAX_WEEKLY_SETS_TOTAL[exp]}")

    if not set(profile["goals"]) <= {"improve_mobility"}:
        weekly_time = min(profile["days_available"], DAYS_RANGE[1]) * profile["session_minutes"]
        need = 3 if weekly_time >= 150 else 2 if weekly_time >= 90 else 1
        primaries = {e["primary"] for e in allowed_exercises(profile)}
        for m in MAJOR_MUSCLES:
            if m in primaries and vol[m] < need:
                errs.append(f"muscle coverage: {m} gets {vol[m]:.1f} weekly sets, needs >= {need}")
        if weekly_time >= 150:
            for m in profile["muscle_focus"]:
                if m in primaries and vol[m] < 6:
                    errs.append(f"focus muscle {m} gets {vol[m]:.1f} weekly sets, needs >= 6")
    return errs
