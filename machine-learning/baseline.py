"""Phase 3 baseline: random forests (no GPU, no PyTorch). Gives the number the neural net must beat.
  python3 baseline.py"""
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from common import *

d = load()
tr, va, te = split_idx(d)
sc = fit_scaler(d["X"], d["meta"], tr)
X = apply_scaler(d["X"], sc)
print(f"train/val/test = {len(tr)}/{len(va)}/{len(te)}  features={X.shape[1]}")

rf = dict(n_estimators=120, min_samples_leaf=3, n_jobs=-1, random_state=0)
print("training random forests...")
ex = RandomForestRegressor(**rf).fit(X[tr], d["y_exercise"][tr])
fr = RandomForestClassifier(**rf).fit(X[tr], d["y_freq"][tr])
vo = RandomForestRegressor(**rf).fit(X[tr], d["y_volume"][tr])
du = RandomForestRegressor(**rf).fit(X[tr], d["y_duration"][tr])
co = RandomForestRegressor(**rf).fit(X[tr], d["y_completion"][tr])

pred = {"exercise": ex.predict(X[te]), "freq": fr.predict(X[te]), "volume": vo.predict(X[te]),
        "duration": du.predict(X[te]), "completion": co.predict(X[te])}
print_table({"naive": metrics(naive_predictions(d, tr, te), d, te), "random_forest": metrics(pred, d, te)},
            "TEST SET: baseline")
