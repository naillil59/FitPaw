"""Phase 3 shared code: loading, scaling, metrics."""
import json
import numpy as np
from config import *
from exercise_db import EXERCISE_IDS
from validator import allowed_exercises

def load(data_dir="data"):
    z = np.load(f"{data_dir}/dataset.npz")
    meta = json.load(open(f"{data_dir}/meta.json"))
    profiles = [json.loads(l)["profile"] for l in open(f"{data_dir}/dataset.jsonl")]
    assert [str(i) for i in z["profile_id"]] == [p["profile_id"] for p in profiles], "row order mismatch"
    idx = {e: i for i, e in enumerate(EXERCISE_IDS)}
    mask = np.zeros((len(profiles), len(EXERCISE_IDS)), dtype=np.float32)   # 1 = user may legally do it
    for r, p in enumerate(profiles):
        for e in allowed_exercises(p):
            mask[r, idx[e["id"]]] = 1
    d = {k: z[k] for k in z.files}
    d.update(mask=mask, meta=meta, profiles=profiles)
    return d

def split_idx(d):
    return [np.where(d["split"] == k)[0] for k in (0, 1, 2)]   # train, val, test

def fit_scaler(X, meta, train_idx):
    cols = [meta["feature_names"].index(n) for n in meta["numeric_features"]]
    sub = X[train_idx][:, cols]
    return {"cols": cols, "mean": sub.mean(0).tolist(), "std": (sub.std(0) + 1e-6).tolist()}

def apply_scaler(X, sc):
    X = X.copy()
    X[:, sc["cols"]] = (X[:, sc["cols"]] - np.array(sc["mean"], dtype=np.float32)) / np.array(sc["std"], dtype=np.float32)
    return X

def topk_precision(scores, y, mask=None):
    """Per user: take the top-k scored exercises (k = number in the true plan); share that are in the true plan."""
    if mask is not None:
        scores = np.where(mask > 0, scores, -1e9)
    out = []
    for s, t in zip(scores, y):
        k = int(t.sum())
        out.append(t[np.argsort(-s)[:k]].mean())
    return float(np.mean(out))

def forbidden_rate(scores, y, mask):
    """Share of unmasked top-k picks the user cannot legally do (equipment/limitations)."""
    bad = []
    for s, t, m in zip(scores, y, mask):
        k = int(t.sum())
        bad.append(1 - m[np.argsort(-s)[:k]].mean())
    return float(np.mean(bad))

def naive_predictions(d, tr, te):
    """Reference points: majority class / train mean / popularity among allowed exercises."""
    n = len(te)
    return {
        "exercise": np.tile(d["y_exercise"][tr].mean(0), (n, 1)),
        "freq": np.full(n, np.bincount(d["y_freq"][tr]).argmax()),
        "volume": np.tile(d["y_volume"][tr].mean(0), (n, 1)),
        "duration": np.full(n, d["y_duration"][tr].mean()),
        "completion": np.full(n, d["y_completion"][tr].mean()),
    }

def metrics(pred, d, idx):
    y = lambda k: d[k][idx]
    m = d["mask"][idx]
    return {
        "exercise top-k precision (masked)": topk_precision(pred["exercise"], y("y_exercise"), m),
        "exercise top-k precision (unmasked)": topk_precision(pred["exercise"], y("y_exercise")),
        "unmasked picks user can't do": forbidden_rate(pred["exercise"], y("y_exercise"), m),
        "days/week accuracy": float((pred["freq"] == y("y_freq")).mean()),
        "days/week MAE (days)": float(np.abs(pred["freq"] - y("y_freq")).mean()),
        "weekly sets/muscle MAE": float(np.abs(pred["volume"] - y("y_volume")).mean()),
        "session minutes MAE": float(np.abs(pred["duration"] - y("y_duration")).mean()),
        "completion prob MAE": float(np.abs(pred["completion"] - y("y_completion")).mean()),
    }

def print_table(results, title):
    names = list(results)
    keys = list(next(iter(results.values())))
    print(f"\n=== {title} ===")
    print(f"{'metric':40s}" + "".join(f"{n:>16s}" for n in names))
    for k in keys:
        print(f"{k:40s}" + "".join(f"{results[n][k]:16.3f}" for n in names))
