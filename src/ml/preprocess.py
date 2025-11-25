import numpy as np

class DataPreprocessor:
    def __init__(self):
        self.mean = None
        self.std = None
        self.feature_cols = None
    def fit_transform(self, dfs):
        rows = []
        for df in dfs:
            rows.extend(df)
        feats = sorted({(r["source"], r["metric"]) for r in rows})
        self.feature_cols = feats
        keys = sorted({(r["timestamp"], r.get("location", "global")) for r in rows}, key=lambda k: (k[0], k[1]))
        key_to_vec = {k: np.zeros(len(feats), dtype=float) for k in keys}
        feat_index = {f: i for i, f in enumerate(feats)}
        for r in rows:
            k = (r["timestamp"], r.get("location", "global"))
            i = feat_index[(r["source"], r["metric"])]
            key_to_vec[k][i] = float(r["value"])
        X = np.vstack([key_to_vec[k] for k in keys])
        self.mean = X.mean(axis=0)
        self.std = X.std(axis=0) + 1e-8
        Xs = (X - self.mean) / self.std
        idx = [f"{k[0].isoformat()}|{k[1]}" for k in keys]
        return Xs, idx
    def transform(self, dfs):
        rows = []
        for df in dfs:
            rows.extend(df)
        feats = self.feature_cols
        feat_index = {f: i for i, f in enumerate(feats)}
        keys = sorted({(r["timestamp"], r.get("location", "global")) for r in rows}, key=lambda k: (k[0], k[1]))
        key_to_vec = {k: np.zeros(len(feats), dtype=float) for k in keys}
        for r in rows:
            f = (r["source"], r["metric"])
            if f in feat_index:
                k = (r["timestamp"], r.get("location", "global"))
                i = feat_index[f]
                key_to_vec[k][i] = float(r["value"])
        X = np.vstack([key_to_vec[k] for k in keys])
        Xs = (X - self.mean) / self.std
        idx = [f"{k[0].isoformat()}|{k[1]}" for k in keys]
        return Xs, idx