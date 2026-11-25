"""Join profiles + valid plans, add labels, write dataset.jsonl and a training-ready dataset.npz.
  python build_dataset.py --profiles data/profiles.jsonl --plans data/plans.jsonl --out data"""
import argparse, hashlib, json, random
from pathlib import Path
import numpy as np
from config import *
from exercise_db import EXERCISE_IDS
from features import feature_vector, FEATURE_NAMES, NUMERIC_FEATURES
from validator import plan_stats, validate_plan
from labels import heuristic_completion_prob, build_targets

def split_of(pid):                      # deterministic 80/10/10 split by profile id (no leakage, stable across reruns)
    h = int(hashlib.md5(pid.encode()).hexdigest(), 16) % 100
    return 0 if h < 80 else 1 if h < 90 else 2

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", default="data/profiles.jsonl")
    ap.add_argument("--plans", default="data/plans.jsonl")
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    profiles = {}
    for l in open(a.profiles):
        r = json.loads(l); profiles[r["profile"]["profile_id"]] = r
    ex_idx = {e: i for i, e in enumerate(EXERCISE_IDS)}
    X, Yex, Yfreq, Yvol, Ydur, Ycomp, split, ids, rows = [], [], [], [], [], [], [], [], []
    for l in open(a.plans):
        rec = json.loads(l); pid = rec["profile_id"]
        prof, feats, plan = profiles[pid]["profile"], profiles[pid]["features"], rec["plan"]
        assert not validate_plan(prof, plan), f"{pid} failed re-validation"      # safety net
        st = plan_stats(plan); tg = build_targets(prof, plan, st)
        p = heuristic_completion_prob(prof, plan, st, rng)
        rows.append({"profile_id": pid, "profile": prof, "features": feats, "plan": plan, "targets": tg,
                     "completion_prob": p, "plan_source": rec["source"]})
        X.append(feature_vector(prof, feats))
        y = np.zeros(len(EXERCISE_IDS), dtype=np.float32)
        for e in tg["exercise_ids"]: y[ex_idx[e]] = 1.0
        Yex.append(y); Yfreq.append(tg["days_per_week"] - DAYS_RANGE[0])        # class 0..4 == 2..6 days
        Yvol.append([tg["weekly_sets_per_muscle"][m] for m in MUSCLES])
        Ydur.append(tg["session_minutes"]); Ycomp.append(p); split.append(split_of(pid)); ids.append(pid)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with open(out / "dataset.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    np.savez_compressed(out / "dataset.npz",
        X=np.array(X, dtype=np.float32), y_exercise=np.stack(Yex), y_freq=np.array(Yfreq, dtype=np.int64),
        y_volume=np.array(Yvol, dtype=np.float32), y_duration=np.array(Ydur, dtype=np.float32),
        y_completion=np.array(Ycomp, dtype=np.float32), split=np.array(split, dtype=np.int8), profile_id=np.array(ids))
    json.dump({"feature_names": FEATURE_NAMES, "numeric_features": NUMERIC_FEATURES, "exercise_ids": EXERCISE_IDS,
               "muscles": MUSCLES, "split_codes": {"0": "train", "1": "val", "2": "test"}},
              open(out / "meta.json", "w"), indent=1)
    sp = np.bincount(split, minlength=3)
    print(f"{len(rows)} examples | X{np.array(X).shape} | train/val/test = {sp.tolist()}")
    print(f"completion_prob mean={np.mean(Ycomp):.2f} min={np.min(Ycomp):.2f} max={np.max(Ycomp):.2f}")
