"""The frozen model, the rivals it has to beat, and the statistics."""
import json
from importlib.resources import files
import numpy as np
from scipy.stats import rankdata


def load(name):
    return json.loads(files("benchtell").joinpath("data", name).read_text(encoding="utf8"))


def logit_score(m, f):
    """Log-odds that the appellant wins something."""
    return m["w"][0] + sum(w * (f[c] - a) / s for c, a, s, w in zip(m["cols"], m["mean"], m["sd"], m["w"][1:]))


def prob(z):
    return 1 / (1 + np.exp(-np.asarray(z, float)))


def record(rates, origin, panel):
    """Log-odds from the case's origin and the three judges' pre-2025 record."""
    b = rates["base"]
    return rates["origin"].get(origin, b) + sum(rates["judge"].get(j, b) - b for j in panel)


def fit(X, y, C=0.1):
    X = np.asarray(X, float)
    mean, sd = X.mean(0), X.std(0) + 1e-9
    X1 = np.c_[np.ones(len(X)), (X - mean) / sd]
    R = np.eye(X1.shape[1]) / C
    R[0, 0] = 1e-6
    w = np.zeros(X1.shape[1])
    for _ in range(60):
        p = prob(X1 @ w)
        d = np.linalg.solve((X1 * (p * (1 - p))[:, None]).T @ X1 + R, X1.T @ (p - y) + R @ w)
        w -= d
        if abs(d).max() < 1e-6:
            break
    return dict(mean=mean.tolist(), sd=sd.tolist(), w=w.tolist())


def auc(y, s):
    y = np.asarray(y)
    n = y.sum()
    return (rankdata(s)[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n))


def bootstrap(y, days, scores, draws=10000, seed=20261226):
    """Resample whole sitting days, so cases heard together stay together. One column of AUCs per score."""
    y, days = np.asarray(y), np.asarray(days)
    u = np.unique(days)
    ix = [np.where(days == d)[0] for d in u]
    rg, out = np.random.default_rng(seed), []
    for _ in range(draws):
        i = np.concatenate([ix[k] for k in rg.integers(len(u), size=len(u))])
        if 0 < y[i].sum() < len(i):
            out.append([auc(y[i], np.asarray(s)[i]) for s in scores])
    return np.array(out)


def interval(v):
    return [round(float(q), 3) for q in np.percentile(v, [2.5, 97.5])]
