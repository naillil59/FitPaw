"""Loads the trained PyTorch model and turns a profile into the `preds` dict that assembler.build_plan expects."""
import json
import numpy as np
from config import *
from features import compute_features, feature_vector
from common import apply_scaler

class TorchPredictor:
    def __init__(self, model_dir="model", data_dir="data"):
        import torch
        from train_nn import PlanNet
        self.torch = torch
        meta = json.load(open(f"{data_dir}/meta.json"))
        self.sc = json.load(open(f"{model_dir}/scaler.json"))
        self.model = PlanNet(len(meta["feature_names"]), len(meta["exercise_ids"]))
        self.model.load_state_dict(torch.load(f"{model_dir}/model.pt", map_location="cpu"))
        self.model.eval()

    def predict(self, profile):
        x = np.array([feature_vector(profile, compute_features(profile))], dtype=np.float32)
        x = apply_scaler(x, self.sc)
        with self.torch.no_grad():
            o = self.model(self.torch.tensor(x))
        return {
            "exercise": self.torch.sigmoid(o["exercise"])[0].numpy(),
            "days": int(o["freq"].argmax(1).item()) + DAYS_RANGE[0],
            "volume": np.clip(o["volume"][0].numpy() * np.array(self.sc["vol_std"]) + np.array(self.sc["vol_mean"]), 0, None),
            "duration": float(o["duration"][0].item() * self.sc["dur_std"] + self.sc["dur_mean"]),
            "completion": float(self.torch.sigmoid(o["completion"])[0].item()),
        }
