import numpy as np

class LSTMSpilloverModel:
    def __init__(self, input_dim):
        self.input_dim = input_dim
    def predict(self, seq):
        x = np.asarray(seq)
        s = float(x.mean())
        p = 1.0 / (1.0 + np.exp(-s))
        return p

def make_sequence(X, seq_len=28):
    n = X.shape[0]
    d = X.shape[1]
    if n < seq_len:
        pad = np.zeros((seq_len - n, d))
        Xp = np.vstack([X, pad])
    else:
        Xp = X[-seq_len:]
    return Xp