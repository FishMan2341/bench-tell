"""Name judges without labels: a judge is the voice that recurs in the cases whose panel lists them and nowhere else."""
import numpy as np

MATCH = 0.75


def unit(c):
    c = np.asarray(c, np.float32)
    return c / np.linalg.norm(c, axis=-1, keepdims=True)


def learn(cases, rounds=8):
    """cases: list of (unit-length voice centres, panel names). Returns one voice print per judge heard in 3+ cases."""
    prints = {}
    for j in sorted({j for _, p in cases for j in p}):
        on = [c for c, p in cases if j in p]
        off = [c for c, p in cases if j not in p]
        if len(on) < 3:
            continue
        best = (-9, None)
        for n, c in enumerate(on[:40]):
            for v in c:
                a = np.sort([(e @ v).max() for m, e in enumerate(on) if m != n])[::-1]
                a = a[: max(2, int(len(a) * 0.6))].mean()
                b = np.mean([(e @ v).max() for e in off]) if off else 0
                if a - b > best[0]:
                    best = (a - b, v)
        v = best[1]
        for _ in range(rounds):
            m = [e[(e @ v).argmax()] for e in on if (e @ v).max() > 0.65]
            if m:
                v = unit(np.mean(m, 0))
        prints[j] = v
    return prints


def assign(centres, prints, panel=None):
    """Judge name, or None, for each voice. Without a panel every known judge is a candidate."""
    names = [j for j in (panel if panel is not None else sorted(prints)) if j in prints]
    out = [None] * len(centres)
    if names:
        S = np.array([prints[j] @ centres.T for j in names])
        for i in range(len(centres)):
            k = S[:, i].argmax()
            if S[k, i] > MATCH:
                out[i] = names[k]
    return out
