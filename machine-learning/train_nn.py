"""Phase 3: multi-output neural network (shared trunk + 5 heads).
  pip3 install torch
  python3 train_nn.py            # ~1-3 min on a laptop CPU
Saves: model/model.pt, model/scaler.json (feature + target scaling, needed at serving time), model/metrics.json"""
import argparse, json
from pathlib import Path
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
from common import *

class PlanNet(nn.Module):
    def __init__(self, n_in, n_ex, hidden=256, drop=0.15):
        super().__init__()
        self.trunk = nn.Sequential(nn.Linear(n_in, hidden), nn.ReLU(), nn.Dropout(drop),
                                   nn.Linear(hidden, hidden), nn.ReLU(), nn.Dropout(drop))
        self.exercise = nn.Linear(hidden, n_ex)          # logits -> sigmoid score per exercise
        self.freq = nn.Linear(hidden, 5)                 # logits over 2..6 days
        self.volume = nn.Linear(hidden, len(MUSCLES))    # weekly sets per muscle (standardized)
        self.duration = nn.Linear(hidden, 1)             # minutes (standardized)
        self.completion = nn.Linear(hidden, 1)           # logit -> sigmoid probability

    def forward(self, x):
        h = self.trunk(x)
        return {"exercise": self.exercise(h), "freq": self.freq(h), "volume": self.volume(h),
                "duration": self.duration(h).squeeze(-1), "completion": self.completion(h).squeeze(-1)}

LOSS_WEIGHTS = {"exercise": 1.0, "freq": 0.5, "volume": 0.5, "duration": 0.5, "completion": 1.0}

def total_loss(out, b):
    parts = {
        "exercise": F.binary_cross_entropy_with_logits(out["exercise"], b["exercise"]),
        "freq": F.cross_entropy(out["freq"], b["freq"]),
        "volume": F.smooth_l1_loss(out["volume"], b["volume"]),
        "duration": F.smooth_l1_loss(out["duration"], b["duration"]),
        "completion": F.binary_cross_entropy_with_logits(out["completion"], b["completion"]),
    }
    return sum(LOSS_WEIGHTS[k] * v for k, v in parts.items()), parts

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=80)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--patience", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="model")
    a = ap.parse_args()
    torch.manual_seed(a.seed); np.random.seed(a.seed)

    d = load(); tr, va, te = split_idx(d)
    sc = fit_scaler(d["X"], d["meta"], tr)
    X = apply_scaler(d["X"], sc)
    sc["vol_mean"] = d["y_volume"][tr].mean(0).tolist(); sc["vol_std"] = (d["y_volume"][tr].std(0) + 1e-6).tolist()
    sc["dur_mean"] = float(d["y_duration"][tr].mean());  sc["dur_std"] = float(d["y_duration"][tr].std() + 1e-6)

    def tensors(idx):
        return {"x": torch.tensor(X[idx]),
                "exercise": torch.tensor(d["y_exercise"][idx]),
                "freq": torch.tensor(d["y_freq"][idx]),
                "volume": torch.tensor((d["y_volume"][idx] - sc["vol_mean"]) / sc["vol_std"], dtype=torch.float32),
                "duration": torch.tensor((d["y_duration"][idx] - sc["dur_mean"]) / sc["dur_std"], dtype=torch.float32),
                "completion": torch.tensor(d["y_completion"][idx])}
    T = {"tr": tensors(tr), "va": tensors(va), "te": tensors(te)}

    model = PlanNet(X.shape[1], d["y_exercise"].shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=a.lr, weight_decay=1e-5)

    def val_loss():
        model.eval()
        with torch.no_grad():
            return total_loss(model(T["va"]["x"]), T["va"])[0].item()

    best, best_state, bad = 1e9, None, 0
    n = len(tr)
    for ep in range(1, a.epochs + 1):
        model.train()
        perm = torch.randperm(n)
        run = 0.0
        for i in range(0, n, a.batch):
            ix = perm[i:i + a.batch]
            b = {k: v[ix] for k, v in T["tr"].items()}
            loss, _ = total_loss(model(b["x"]), b)
            opt.zero_grad(); loss.backward(); opt.step()
            run += loss.item() * len(ix)
        vl = val_loss()
        print(f"epoch {ep:3d}  train {run / n:.4f}  val {vl:.4f}")
        if vl < best - 1e-4:
            best, bad = vl, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= a.patience:
                print("early stop"); break
    model.load_state_dict(best_state); model.eval()

    with torch.no_grad():
        o = model(T["te"]["x"])
    pred = {"exercise": torch.sigmoid(o["exercise"]).numpy(),
            "freq": o["freq"].argmax(1).numpy(),
            "volume": np.clip(o["volume"].numpy() * np.array(sc["vol_std"]) + np.array(sc["vol_mean"]), 0, None),
            "duration": o["duration"].numpy() * sc["dur_std"] + sc["dur_mean"],
            "completion": torch.sigmoid(o["completion"]).numpy()}
    res = {"naive": metrics(naive_predictions(d, tr, te), d, te), "neural_net": metrics(pred, d, te)}
    print_table(res, "TEST SET: neural net")
    out = Path(a.out); out.mkdir(exist_ok=True)
    torch.save(best_state, out / "model.pt")
    json.dump(sc, open(out / "scaler.json", "w"))
    json.dump(res, open(out / "metrics.json", "w"), indent=1)
    print(f"\nsaved to {out}/")
