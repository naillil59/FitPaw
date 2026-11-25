"""Phase 4: turn model PREDICTIONS into a complete, validated weekly program.
The model never outputs a plan directly. It outputs numbers; this file does the planning.

preds = {"exercise": np.array(len(EXERCISE_IDS)) scores 0-1, "days": int 2-6,
         "volume": np.array(10) weekly sets per muscle (order = config.MUSCLES),
         "duration": float minutes, "completion": float 0-1}

build_plan(profile, preds) -> {"plan", "weekly_sets", "meta"}   (never returns an invalid plan silently)

Pipeline: pick exercises by model score -> sets from predicted volume -> trim only over-cap muscles ->
fit time -> fill unused time (lowest-volume muscles first, so arms/calves appear when there is room) -> validate -> fallback."""
import random
from collections import Counter
import numpy as np
from config import *
from exercise_db import EXERCISES, EXERCISE_IDS
from validator import validate_plan, allowed_exercises, session_minutes, weekly_volume, plan_stats
from plan_generation import SESSION_MUSCLES, LABELS, SPLIT_OPTIONS, mock_plan
from scheme import SCHEDULE, make_item

EX_INDEX = {e: i for i, e in enumerate(EXERCISE_IDS)}
RISK_HIGH, RISK_MED = 0.50, 0.65          # tune against real adherence later
BUILD_GOALS = {"build_muscle", "gain_weight", "build_strength"}

def _clamp(x, lo, hi): return max(lo, min(hi, x))

def _rationale(profile, days, comp):
    return (f"{days}-day plan matched to your goals ({', '.join(profile['goals'])}), equipment and "
            f"{profile['session_minutes']}-minute sessions. Predicted follow-through {float(comp):.0%}.")[:700]

def _contrib(ex, sets):
    c = {}
    if ex["primary"] in MUSCLES: c[ex["primary"]] = float(sets)
    for m in ex["secondary"]:
        if m in MUSCLES: c[m] = c.get(m, 0) + 0.5 * sets
    return c

# ---- short sessions (<=30 min): choose exercises that cover the most still-needed muscles per slot
def _greedy_slots(profile, days, allowed, score, n_slots):
    weekly_time = min(profile["days_available"], DAYS_RANGE[1]) * profile["session_minutes"]
    need = 3 if weekly_time >= 150 else 2 if weekly_time >= 90 else 1
    prim = {e["primary"] for e in allowed}
    rem = {m: float(need) for m in MAJOR_MUSCLES if m in prim}
    focus = set(profile["muscle_focus"])
    slots = []
    for _ in range(days):
        used, row = set(), []
        for _ in range(n_slots):
            best, best_v = None, -1
            for e in allowed:
                if e["id"] in used or e["primary"] not in MUSCLES:
                    continue
                c = _contrib(e, 2)
                gain = sum(min(rem.get(m, 0), v) for m, v in c.items())
                v = gain + 0.4 * score[e["id"]] + (0.5 if e["primary"] in focus else 0) + (0.2 if e["movement"] in COMPOUND_MOVEMENTS else 0)
                if v > best_v: best, best_v = e, v
            if best is None: break
            used.add(best["id"]); row.append((best["primary"], best))
            for m, v in _contrib(best, 2).items():
                if m in rem: rem[m] = max(0, rem[m] - v)
        slots.append(row)
    return slots

def _trim_volume(plan, profile):
    """Remove sets ONLY from muscles/weeks that exceed the caps. Returns True if anything changed."""
    exp = profile["experience"]; cap, tcap = MAX_WEEKLY_SETS_PER_MUSCLE[exp], MAX_WEEKLY_SETS_TOTAL[exp]
    items = [i for s in plan["sessions"] for i in s["exercises"]]
    changed = False
    for _ in range(300):
        vol = weekly_volume(plan)
        over = [m for m, v in vol.items() if v > cap]
        total = sum(i["sets"] for i in items)
        if over:
            m = max(over, key=lambda x: vol[x])
            pool = [i for i in items if i["sets"] > 1 and EXERCISES[i["exercise_id"]]["primary"] == m]
            pool = pool or [i for i in items if i["sets"] > 1 and m in EXERCISES[i["exercise_id"]]["secondary"]]
        elif total > tcap:
            pool = [i for i in items if i["sets"] > 1]
        else:
            return changed
        if not pool: return changed
        max(pool, key=lambda i: i["sets"])["sets"] -= 1
        changed = True
    return changed

def _fill_time(plan, types, profile, allowed, score, goal, frac, reserve):
    """Use unused session time: add exercises for the least-trained muscles that fit this session type."""
    exp, avail = profile["experience"], profile["session_minutes"]
    cap, tcap = MAX_WEEKLY_SETS_PER_MUSCLE[exp], MAX_WEEKLY_SETS_TOTAL[exp]
    focus = set(profile["muscle_focus"]); sets = 2 if exp == 0 else 3
    week_use = Counter(i["exercise_id"] for s in plan["sessions"] for i in s["exercises"])
    for s, st in zip(plan["sessions"], types):
        allowed_m = set(MUSCLES) if st == "FB" else set(SESSION_MUSCLES[st])
        for _ in range(6):
            if session_minutes(s) >= avail * frac or len(s["exercises"]) >= 8: break
            vol = weekly_volume(plan)
            have = {i["exercise_id"] for i in s["exercises"]}
            added = False
            for m in sorted((m for m in MUSCLES if m in allowed_m), key=lambda m: (m not in focus, vol[m])):
                cands = [e for e in allowed if e["primary"] == m and e["id"] not in have]
                for e in sorted(cands, key=lambda c: -score[c["id"]] * (0.6 ** week_use[c["id"]])):
                    it = make_item(e, sets, goal)
                    new = {k: vol[k] + _contrib(e, it["sets"]).get(k, 0) for k in MUSCLES}
                    tot = sum(i["sets"] for x in plan["sessions"] for i in x["exercises"]) + it["sets"]
                    if max(new.values()) > cap or tot > tcap: continue
                    if session_minutes({"exercises": s["exercises"] + [it]}) > avail - reserve: continue
                    s["exercises"].append(it); week_use[e["id"]] += 1; added = True; break
                if added: break
            if not added: break

def _fit_time(sess, limit):
    items = sess["exercises"]
    while len(items) > EX_PER_SESSION[0] and session_minutes(sess) > limit:
        items.pop()
    if session_minutes(sess) > limit:
        for it in items:
            it["sets"] = min(it["sets"], 2); it["rest_sec"] = min(it["rest_sec"], 45) if it["rest_sec"] > 45 else it["rest_sec"]
    if session_minutes(sess) > limit:
        for it in items: it["sets"] = 1

def model_plan(profile, preds):
    exp, goals, avail = profile["experience"], profile["goals"], profile["session_minutes"]
    goal = goals[0]
    allowed = allowed_exercises(profile)
    score = {e["id"]: float(preds["exercise"][EX_INDEX[e["id"]]]) for e in allowed}
    by_m = {}
    for e in allowed: by_m.setdefault(e["primary"], []).append(e)
    days = int(_clamp(preds["days"], DAYS_RANGE[0], min(profile["days_available"], DAYS_RANGE[1])))
    budget = _clamp(preds["duration"], 15, avail)
    n_slots = int(_clamp((budget - WARMUP_MIN) / 5.5, EX_PER_SESSION[0], 8))
    short = avail <= 30
    mobility_only = set(goals) <= {"improve_mobility"}

    # 1) exercise choice
    if short:
        types = ["FB"] * days
        slots = _greedy_slots(profile, days, allowed, score, min(n_slots, 4))
    else:
        types = SPLIT_OPTIONS[days][0] if days != 3 else ["FB"] * 3
        slots, week_use = [], Counter()
        for k, st in enumerate(types):
            base = list(SESSION_MUSCLES[st])
            if st == "FB":
                r = (k * 3) % len(base); base = base[r:] + base[:r]
            focus = [m for m in profile["muscle_focus"] if st == "FB" or m in SESSION_MUSCLES[st]]
            used, row = set(), []
            for m in (focus[:2] + base + focus[2:])[:n_slots]:
                cands = [e for e in by_m.get(m, []) if e["id"] not in used]
                if not cands: continue
                e = max(cands, key=lambda c: score[c["id"]] * (0.6 ** week_use[c["id"]]))
                used.add(e["id"]); week_use[e["id"]] += 1; row.append((m, e))
            slots.append(row)

    # 2) sets: short sessions use 2; otherwise from the model's PREDICTED weekly volume per muscle
    k_m = Counter(m for row in slots for m, _ in row)
    max_sets = 3 if exp == 0 else 4
    sessions = []
    for k, row in enumerate(slots):
        items = []
        for m, e in row:
            if short: n = 2
            else:
                v = float(preds["volume"][MUSCLES.index(m)]) if m in MUSCLES else 2 * k_m[m]
                n = int(_clamp(round(v / k_m[m]), 1, max_sets))
            items.append(make_item(e, n, goal))
        sess = {"day": SCHEDULE[days][k], "focus": LABELS[types[k]], "exercises": items}
        if "improve_mobility" in goals and by_m.get("mobility"):
            mob = sorted(by_m["mobility"], key=lambda c: -score[c["id"]])[:2 if mobility_only else 1]
            sess["exercises"] = [make_item(e, 2, "improve_mobility") for e in mob] + items
        sessions.append(sess)
    plan = {"days_per_week": days, "sessions": sessions, "rationale": _rationale(profile, days, preds["completion"])}

    # 3) fix over-cap volume surgically, then fit the clock, then use leftover time
    repaired = _trim_volume(plan, profile)
    wants_cardio = bool({"lose_fat", "improve_endurance"} & set(goals)) and any(e["mode"] == "cardio" for e in by_m.get("cardio", []))
    for s in sessions: _fit_time(s, avail * 1.05 - (6 if wants_cardio else 0))
    frac = 0.85 if (BUILD_GOALS & set(goals)) else 0.7
    _fill_time(plan, types, profile, allowed, score, goal, frac, 6 if wants_cardio else 0)

    # 4) cardio finisher (fat loss / endurance)
    if wants_cardio:
        cards = [e for e in by_m["cardio"] if e["mode"] == "cardio"]
        c = max(cards, key=lambda e: score[e["id"]])
        for s in sessions:
            for dur in (600, 300):
                it = make_item(c, 1, goal); it["duration_sec"] = dur
                if len(s["exercises"]) < EX_PER_SESSION[1] and session_minutes({"exercises": s["exercises"] + [it]}) <= avail * 1.05:
                    s["exercises"].append(it); break

    # 5) every non-mobility session needs a compound lift
    if not mobility_only:
        comps = sorted((e for e in allowed if e["movement"] in COMPOUND_MOVEMENTS), key=lambda e: -score[e["id"]])
        for s in sessions:
            if not any(EXERCISES[i["exercise_id"]]["movement"] in COMPOUND_MOVEMENTS for i in s["exercises"]):
                have = {i["exercise_id"] for i in s["exercises"]}
                pick = next((e for e in comps if e["id"] not in have), None)
                swap = next((j for j, i in enumerate(s["exercises"]) if EXERCISES[i["exercise_id"]]["primary"] in MUSCLES), None)
                if pick and swap is not None:
                    s["exercises"][swap] = make_item(pick, s["exercises"][swap]["sets"], goal)
    repaired = _trim_volume(plan, profile) or repaired
    return plan, repaired

def build_plan(profile, preds, fallback_seed=0):
    plan, repaired = model_plan(profile, preds)
    source, errs = ("model_repaired" if repaired else "model"), validate_plan(profile, plan)
    if errs:                                                       # last resort: rule-based plan (safety net)
        for k in range(30):
            alt = mock_plan(profile, random.Random(fallback_seed * 1000 + k))
            if not validate_plan(profile, alt):
                plan, source, errs = alt, "rule_fallback", []
                break
    comp = float(preds["completion"])
    risk = "high" if comp < RISK_HIGH else "medium" if comp < RISK_MED else "low"
    plan["rationale"] = plan.get("rationale") or _rationale(profile, plan["days_per_week"], comp)
    meta = {"source": source, "valid": not errs, "errors": errs, "predicted_completion": round(comp, 3),
            "pet_risk": risk, "suggested_days_if_risky": max(DAYS_RANGE[0], plan["days_per_week"] - 1) if risk == "high" else None}
    weekly = {m: round(v, 1) for m, v in plan_stats(plan)["weekly_volume"].items()} if not errs else {}
    return {"plan": plan, "weekly_sets": weekly, "meta": meta}
