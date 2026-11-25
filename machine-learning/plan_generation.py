"""Steps 6-7: generate a plan per profile with an LLM (or --mock), validate, retry with error feedback, keep clean ones.

  python3 plan_generation.py --mock                                   # no API; rule-based labels (placeholder quality)
  ANTHROPIC_API_KEY=... python3 plan_generation.py --model claude-haiku-5-5
  GEMINI_API_KEY=...  python3 plan_generation.py --provider openai --base-url https://generativelanguage.googleapis.com/v1beta/openai/ \\
        --api-key-env GEMINI_API_KEY --model <model name from the provider's docs> --concurrency 2
  (--provider openai works with any OpenAI-compatible endpoint; needs `pip3 install openai`)

Resumable: re-running skips profile_ids already in plans.jsonl / rejects.jsonl.
Writes: data/plans.jsonl (valid), data/rejects.jsonl (failed after all attempts)."""
import argparse, asyncio, json, os, random, re, sys
from pathlib import Path
from config import *
from exercise_db import EXERCISES
from validator import validate_plan, allowed_exercises, session_minutes
from scheme import REP_SCHEME, SCHEDULE, make_item

# ------------------------------------------------------------------ prompts
SYSTEM_PROMPT = f"""You are a certified strength & conditioning coach writing weekly training programs.
Your programs are used as training labels for a recommendation model, so they must be sensible, varied, and strictly valid.

Return ONLY one JSON object (no markdown, no commentary) with this exact shape:
{{
  "days_per_week": <int {DAYS_RANGE[0]}-{DAYS_RANGE[1]}>,
  "sessions": [
    {{"day": <unique int 1-7>, "focus": "<short label>", "exercises": [
      {{"exercise_id": "<id from the allowed list>", "sets": <int>, "reps_min": <int>, "reps_max": <int>, "rest_sec": <int>}},
      {{"exercise_id": "<hold exercise>", "sets": <int>, "duration_sec": <int>, "rest_sec": <int>}},
      {{"exercise_id": "<cardio exercise>", "sets": <int>, "duration_sec": <int>, "rest_sec": <int>}}
    ]}}
  ],
  "rationale": "<1-3 sentences, max 400 chars, why this plan fits THIS person>"
}}

Hard rules (a validator rejects violations):
- Use ONLY exercise ids from the allowed list in the user message. Never repeat an exercise within a session.
- Use reps_min/reps_max/rest_sec for mode=reps; use duration_sec/rest_sec (no reps) for mode=hold and mode=cardio.
- sets per exercise {SETS_RANGE[0]}-{SETS_RANGE[1]}; reps {REPS_RANGE[0]}-{REPS_RANGE[1]}; rest_sec {REST_RANGE_REPS[0]}-{REST_RANGE_REPS[1]} for reps (0-{REST_RANGE_OTHER[1]} otherwise);
  hold duration {HOLD_SECONDS[0]}-{HOLD_SECONDS[1]}s; cardio duration {CARDIO_SECONDS[0]}-{CARDIO_SECONDS[1]}s.
- {EX_PER_SESSION[0]}-{EX_PER_SESSION[1]} exercises per session, at least one compound (push/pull/squat/hinge/lunge) unless the only goal is mobility.
- days_per_week <= the user's days available. Each session must fit the user's minutes. Estimate session time as
  {WARMUP_MIN} min warm-up + per exercise: sets x (work + rest) + 30s setup, where work = clamp(avg_reps x 3s, 20, 60s) for reps, or duration_sec otherwise.
- Weekly volume: count primary muscle = 1 set per set, secondary = 0.5. Hit chest, back, shoulders, quads, hamstrings, glutes at least ~3 weekly sets
  (when exercises for them are allowed), unless the only goal is mobility. Stay under {MAX_WEEKLY_SETS_PER_MUSCLE[0]}/{MAX_WEEKLY_SETS_PER_MUSCLE[1]}/{MAX_WEEKLY_SETS_PER_MUSCLE[2]} weekly sets per muscle
  for beginner/intermediate/advanced. Listed focus muscles should get >= 6 weekly sets when the user has >= 150 min/week.

Coaching guidance (be personalized, avoid a one-size-fits-all template):
- build_strength: 3-6 reps, 120-180s rest. build_muscle: 6-12 reps, 60-90s. lose_fat/general_fitness: 8-15 reps, 45-60s, add cardio.
  improve_endurance: 12-20 reps, 30-45s, more cardio. improve_mobility: include mobility exercises.
  gain_weight (user wants to gain body weight, mainly muscle): heavy compound lifts, 6-10 reps, 90-120s rest, minimal cardio, volume toward the top of the allowed range.
- Vary prescriptions by exercise type: compounds get lower reps and longer rest; isolation/core get higher reps, shorter rest and at most 3 sets.
- Use most of the user's available time (sessions should usually fill 75-100% of their minutes). When time allows, add arm and calf work for muscle-building goals.
- Beginners: fewer sets/day, simpler lifts, more rest days. Advanced: more volume and frequency, harder lifts.
- Prefer splits that match days: 2-3 days full body (or push/pull/legs), 4 upper/lower, 5-6 push/pull/legs or similar.
"""

def build_user_prompt(profile, features, allowed, prev=None, errors=None):
    lines = ["| id | primary | secondary | movement | difficulty | mode |", "|---|---|---|---|---|---|"]
    for e in sorted(allowed, key=lambda e: (e["primary"], e["id"])):
        lines.append(f"| {e['id']} | {e['primary']} | {','.join(e['secondary']) or '-'} | {e['movement']} | {e['difficulty']} | {e['mode']} |")
    p = profile
    desc = {
        "sex": "male" if p["gender"] else "female", "age": p["age"],
        "height_in": p["height_in"], "weight_lb": p["weight_lb"], "bmi": features["bmi"], "tdee_kcal": features["tdee"],
        "activity_level_0_to_4": p["activity_level"], "experience": EXPERIENCE[p["experience"]],
        "equipment": EQUIPMENT[p["equipment"]], "goals": p["goals"], "muscle_focus": p["muscle_focus"] or "none (balanced)",
        "limitations": p["limitations"] or "none", "days_available": p["days_available"],
        "minutes_per_session": p["session_minutes"],
    }
    msg = f"User profile:\n{json.dumps(desc, indent=2)}\n\nAllowed exercises (use ONLY these ids):\n" + "\n".join(lines)
    if errors:
        msg += ("\n\nYour previous attempt failed validation:\n" + "\n".join(f"- {e}" for e in errors[:12])
                + f"\n\nPrevious attempt:\n{prev}\n\nReturn a corrected, complete JSON object.")
    return msg

def parse_json(text):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise ValueError("no JSON object found")
    return json.loads(text[a:b + 1])

# ------------------------------------------------------------------ mock generator (rule-based placeholder labels)
SPLIT_OPTIONS = {2: [["FB", "FB"]], 3: [["FB"] * 3, ["PUSH", "PULL", "LEGS"]],
                 4: [["UP", "LOW", "UP", "LOW"], ["PUSH", "PULL", "LEGS", "FB"]],
                 5: [["PUSH", "PULL", "LEGS", "UP", "LOW"], ["UP", "LOW", "PUSH", "PULL", "LEGS"]],
                 6: [["PUSH", "PULL", "LEGS"] * 2]}
SESSION_MUSCLES = {
    "FB": ["quads", "chest", "back", "hamstrings", "shoulders", "glutes", "core"],
    "UP": ["chest", "back", "shoulders", "biceps", "triceps", "core"],
    "LOW": ["quads", "hamstrings", "glutes", "calves", "core"],
    "PUSH": ["chest", "shoulders", "triceps", "chest", "shoulders"],
    "PULL": ["back", "back", "biceps", "core", "shoulders"],
    "LEGS": ["quads", "hamstrings", "glutes", "calves", "core"]}
LABELS = {"FB": "Full body", "UP": "Upper body", "LOW": "Lower body", "PUSH": "Push", "PULL": "Pull", "LEGS": "Legs"}
BUILD_GOALS = {"build_muscle", "gain_weight", "build_strength", "general_fitness"}

def _clamp(x, lo, hi): return max(lo, min(hi, x))

def mock_plan(profile, rng):
    allowed = allowed_exercises(profile)
    by_m = {}
    for e in allowed:
        by_m.setdefault(e["primary"], []).append(e)
    exp, goals, minutes = profile["experience"], profile["goals"], profile["session_minutes"]
    goal = goals[0] if rng.random() < .7 else rng.choice(goals)
    days = max(2, min(profile["days_available"], 6, (3, 4, 5)[exp] + rng.choice([-1, 0, 0, 1])))
    split = rng.choice(SPLIT_OPTIONS[days]) if minutes > 30 else ["FB"] * days
    n_ex = int(_clamp((minutes - 5) / rng.uniform(4.5, 6.5), 3, 8))
    base_sets = rng.choice([2, 2, 3]) if exp == 0 else rng.choice([2, 3, 3, 4])
    if minutes <= 30 or days >= 5:
        base_sets = 2
    accessories = [m for m in ("biceps", "triceps", "calves") if rng.random() < .6] if BUILD_GOALS & set(goals) else []
    sessions = []
    for k, st in enumerate(split):
        base = list(SESSION_MUSCLES[st])
        if st == "FB":
            r = (k * 3) % len(base); base = base[r:] + base[:r]
        focus = [m for m in profile["muscle_focus"] if st == "FB" or m in SESSION_MUSCLES[st]]
        acc = [m for m in accessories if st == "FB" or m in SESSION_MUSCLES[st]]
        targets = focus[:2] + base + focus[2:] + acc
        used, items = set(), []
        if "improve_mobility" in goals and by_m.get("mobility"):
            for e in rng.sample(by_m["mobility"], min(len(by_m["mobility"]), 2 if set(goals) <= {"improve_mobility"} else 1)):
                used.add(e["id"]); items.append(make_item(e, 2, "improve_mobility"))
        for m in targets:
            cands = [e for e in by_m.get(m, []) if e["id"] not in used]
            if not cands or len(items) >= n_ex:
                continue
            e = rng.choices(cands, [3 if x["movement"] in COMPOUND_MOVEMENTS else 1 for x in cands])[0]
            used.add(e["id"]); items.append(make_item(e, base_sets, goal))
        sess = {"day": SCHEDULE[days][k], "focus": LABELS[st], "exercises": items}
        while len(items) > 3 and session_minutes(sess) > minutes * 1.05:
            items.pop()
        if session_minutes(sess) > minutes * 1.05:
            for it in items:
                it["sets"], it["rest_sec"] = 2, min(it["rest_sec"], 45)
        if {"lose_fat", "improve_endurance"} & set(goals):
            cards = [e for e in by_m.get("cardio", []) if e["mode"] == "cardio"]
            if cards and len(items) < EX_PER_SESSION[1]:
                cit = make_item(rng.choice(cards), 1, goal)
                if session_minutes({"exercises": items + [cit]}) <= minutes * 1.05:
                    items.append(cit)
        sessions.append(sess)
    if sum(i["sets"] for x in sessions for i in x["exercises"]) > MAX_WEEKLY_SETS_TOTAL[exp] * .9:
        for x in sessions:
            for i in x["exercises"]:
                i["sets"] = min(i["sets"], 2)
    return {"days_per_week": days, "sessions": sessions,
            "rationale": f"Rule-based {days}-day plan for a {EXPERIENCE[exp]} targeting {', '.join(goals)}. (mock)"}

# ------------------------------------------------------------------ runners
def done_ids(*paths):
    ids = set()
    for p in paths:
        if Path(p).exists():
            for line in open(p):
                ids.add(json.loads(line)["profile_id"])
    return ids

def load_profiles(path, skip, limit):
    rows = [json.loads(l) for l in open(path)]
    rows = [r for r in rows if r["profile"]["profile_id"] not in skip]
    return rows[:limit] if limit else rows

def run_mock(rows, plans_f, rejects_f, attempts, seed):
    rng = random.Random(seed)
    for row in rows:
        p = row["profile"]
        for a in range(1, attempts + 1):
            plan = mock_plan(p, rng)
            errs = validate_plan(p, plan)
            if not errs:
                plans_f.write(json.dumps({"profile_id": p["profile_id"], "plan": plan, "attempts": a, "source": "mock"}) + "\n"); break
        else:
            rejects_f.write(json.dumps({"profile_id": p["profile_id"], "errors": errs, "plan": plan, "attempts": attempts}) + "\n")

def make_completer(args):
    """Returns (async complete(system, user) -> text, error_types_tuple) for the chosen provider."""
    if args.provider == "anthropic":
        import anthropic
        client = anthropic.AsyncAnthropic(max_retries=5)
        async def complete(system, user):
            r = await client.messages.create(model=args.model, max_tokens=3000, system=system,
                                             messages=[{"role": "user", "content": user}])
            return "".join(b.text for b in r.content if b.type == "text")
        return complete, (anthropic.APIError,)
    import openai   # any OpenAI-compatible endpoint (Gemini, Groq, OpenRouter, local servers, ...)
    client = openai.AsyncOpenAI(base_url=args.base_url, api_key=os.environ[args.api_key_env], max_retries=5)
    async def complete(system, user):
        r = await client.chat.completions.create(model=args.model, max_tokens=3000,
              messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        return r.choices[0].message.content or ""
    return complete, (openai.APIError,)

async def run_llm(rows, plans_f, rejects_f, args):
    complete, api_errors = make_completer(args)
    sem = asyncio.Semaphore(args.concurrency)
    stats = {"ok": 0, "rejected": 0, "api_error": 0}

    async def one(row):
        p, f = row["profile"], row["features"]
        allowed, prev, errs = allowed_exercises(p), None, None
        async with sem:
            for a in range(1, args.attempts + 1):
                try:
                    text = await complete(SYSTEM_PROMPT, build_user_prompt(p, f, allowed, prev, errs))
                except api_errors as e:
                    stats["api_error"] += 1; print("API error:", type(e).__name__, str(e)[:120], file=sys.stderr); return
                try:
                    plan = parse_json(text)
                except Exception:
                    prev, errs = text[:1500], ["response was not valid JSON; return only a JSON object"]; continue
                errs = validate_plan(p, plan)
                if not errs:
                    stats["ok"] += 1
                    plans_f.write(json.dumps({"profile_id": p["profile_id"], "plan": plan, "attempts": a, "source": args.model}) + "\n"); plans_f.flush(); return
                prev = json.dumps(plan)
            stats["rejected"] += 1
            rejects_f.write(json.dumps({"profile_id": p["profile_id"], "errors": errs, "plan": prev, "attempts": args.attempts}) + "\n"); rejects_f.flush()

    tasks = [asyncio.create_task(one(r)) for r in rows]
    for i, t in enumerate(asyncio.as_completed(tasks), 1):
        await t
        if i % 50 == 0 or i == len(tasks):
            print(f"{i}/{len(tasks)}  {stats}", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", default="data/profiles.jsonl")
    ap.add_argument("--plans", default="data/plans.jsonl")
    ap.add_argument("--rejects", default="data/rejects.jsonl")
    ap.add_argument("--provider", choices=["anthropic", "openai"], default="anthropic")
    ap.add_argument("--model", default="claude-haiku-5-5", help="verify the model name in the provider's docs")
    ap.add_argument("--base-url", default=None, help="for --provider openai")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY", help="env var holding the key, for --provider openai")
    ap.add_argument("--concurrency", type=int, default=8)
    ap.add_argument("--attempts", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    rows = load_profiles(a.profiles, done_ids(a.plans, a.rejects), a.limit)
    print(f"{len(rows)} profiles to process ({'mock' if a.mock else a.provider + ':' + a.model})")
    with open(a.plans, "a") as pf, open(a.rejects, "a") as rf:
        if a.mock:
            run_mock(rows, pf, rf, a.attempts, a.seed)
        else:
            asyncio.run(run_llm(rows, pf, rf, a))
