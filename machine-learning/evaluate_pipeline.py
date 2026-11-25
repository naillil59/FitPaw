"""Phase 4 evaluation: run the FULL pipeline (profile -> model -> assembler -> validator) on the held-out test users.
  python3 evaluate_pipeline.py          # uses random forests (no torch needed)
  python3 evaluate_pipeline.py --nn     # uses the trained neural net in model/"""
import argparse, time
from collections import Counter, defaultdict
import numpy as np
from common import *
from assembler import build_plan
from validator import session_minutes

ap = argparse.ArgumentParser(); ap.add_argument("--nn", action="store_true"); ap.add_argument("--trees", type=int, default=60)
a = ap.parse_args()
d = load(); tr, va, te = split_idx(d)
sc = fit_scaler(d["X"], d["meta"], tr); X = apply_scaler(d["X"], sc)

if a.nn:
    from predictor import TorchPredictor
    P = TorchPredictor(); preds_for = lambda i: P.predict(d["profiles"][i])
else:
    from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
    rf = dict(n_estimators=a.trees, min_samples_leaf=3, n_jobs=-1, random_state=0)
    print("training random forests...")
    ex = RandomForestRegressor(**rf).fit(X[tr], d["y_exercise"][tr]); fr = RandomForestClassifier(**rf).fit(X[tr], d["y_freq"][tr])
    vo = RandomForestRegressor(**rf).fit(X[tr], d["y_volume"][tr]); du = RandomForestRegressor(**rf).fit(X[tr], d["y_duration"][tr])
    co = RandomForestRegressor(**rf).fit(X[tr], d["y_completion"][tr])
    pe, pf, pv, pd_, pc = ex.predict(X[te]), fr.predict(X[te]), vo.predict(X[te]), du.predict(X[te]), co.predict(X[te])
    pos = {int(i): k for k, i in enumerate(te)}
    preds_for = lambda i: {"exercise": pe[pos[i]], "days": int(pf[pos[i]]) + DAYS_RANGE[0], "volume": pv[pos[i]],
                           "duration": float(pd_[pos[i]]), "completion": float(pc[pos[i]])}

src, edge, risk, ex_used, repeats, days_match, nex = Counter(), defaultdict(Counter), Counter(), Counter(), [], [], []
fill, arms_calves, build_n = [], 0, 0
t0 = time.time()
for i in te:
    prof = d["profiles"][i]
    out = build_plan(prof, preds_for(int(i)), fallback_seed=int(i))
    s = out["meta"]["source"] if out["meta"]["valid"] else "FAILED"
    src[s] += 1; edge[prof["edge_case"]][s] += 1; risk[out["meta"]["pet_risk"]] += 1
    if out["meta"]["valid"]:
        ids = [it["exercise_id"] for x in out["plan"]["sessions"] for it in x["exercises"]]
        ex_used.update(set(ids)); nex.append(len(ids)); repeats.append(len(ids) - len(set(ids)))
        days_match.append(out["plan"]["days_per_week"] == d["y_freq"][i] + DAYS_RANGE[0])
        fill.append(np.mean([session_minutes(x) for x in out["plan"]["sessions"]]) / prof["session_minutes"])
        if {"build_muscle", "gain_weight", "build_strength"} & set(prof["goals"]) and prof["session_minutes"] >= 45:
            build_n += 1; w = out["weekly_sets"]; arms_calves += (w["biceps"] > 0 and w["calves"] > 0)
ms = (time.time() - t0) / len(te) * 1000
n = len(te)
print(f"\n=== FULL PIPELINE on {n} held-out users ({'neural net' if a.nn else 'random forest'}) ===")
print(f"plans valid on first model pass : {100 * (src['model'] + src['model_repaired']) / n:.1f}%   (repaired: {100 * src['model_repaired'] / n:.1f}%)")
print(f"needed rule-based fallback      : {100 * src['rule_fallback'] / n:.1f}%")
print(f"no valid plan at all            : {100 * src['FAILED'] / n:.1f}%")
print(f"final valid plans delivered     : {100 * (n - src['FAILED']) / n:.1f}%")
print(f"avg exercises/plan {np.mean(nex):.1f} | repeated exercises/plan {np.mean(repeats):.1f} | library used {len(ex_used)}/{len(EXERCISE_IDS)}")
print(f"days/week same as mock-label plan: {100 * np.mean(days_match):.1f}%")
print(f"avg session length used : {100 * np.mean(fill):.0f}% of the user's available minutes")
print(f"muscle-building plans (>=45 min) that include biceps AND calves: {100 * arms_calves / max(build_n, 1):.0f}%  (n={build_n})")
print(f"pet risk flags: {dict(risk)}")
print(f"speed: {ms:.1f} ms/plan (assembly + validation)")
print("\nmodel-valid rate by edge case:")
for k in sorted(edge, key=str):
    t = sum(edge[k].values()); ok = edge[k]["model"] + edge[k]["model_repaired"]
    print(f"  {str(k):28s} {ok}/{t}  ({100 * ok / t:.0f}%)")
