import numpy as np

class AnomalyDetector:
    def __init__(self):
        self.mu = None
        self.sigma = None
    def fit(self, X):
        x = np.asarray(X)
        self.mu = x.mean(axis=0)
        self.sigma = x.std(axis=0) + 1e-8
    def score(self, X):
        if self.mu is None:
            return 0.0
        x = np.asarray(X)
        z = np.abs((x[-1] - self.mu) / self.sigma).mean()
        p = 1.0 / (1.0 + np.exp(-z))
        return float(p)