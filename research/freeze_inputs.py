"""Built the frozen inputs from the 2021-2024 exploration files. Needs those local files; kept as a record of how the numbers arose."""
import csv, glob, json, os, sys
from collections import defaultdict
import numpy as np
from benchtell import features as F, judges as J, model as M, rulings as R

B = sys.argv[1]
L = {r["num"] + "_" + r["date"]: r for r in json.load(open(B + "/labeled.json"))}
allc = [r for r in L.values() if r["panel"] and len(r["panel"]) == 3 and not r["cross"] and r["cls"] in ("affirm", "reverse", "partial")]
seg = {os.path.basename(f)[:-4]: dict(np.load(f)) for f in sorted(glob.glob(B + "/seg/*.npz"))}
prints = {k: v for k, v in np.load(B + "/voiceprints.npz").items()}
Z = json.load(open(B + "/frozen_final.json"))["models"]
win = lambda r: int(r["cls"] != "affirm")


def rates(T):
    b = np.mean([win(r) for r in T])
    lo = lambda v, k: float(np.log((sum(v) + k * b) / (len(v) - sum(v) + k * (1 - b))))
    o, j = defaultdict(list), defaultdict(list)
    for r in T:
        o[r["origin"]].append(win(r))
        for n in r["panel"]:
            j[n].append(win(r))
    return dict(base=float(np.log(b / (1 - b))), origin={k: lo(v, 10) for k, v in sorted(o.items())}, judge={k: lo(v, 30) for k, v in sorted(j.items())})


rows = []
for k, s in seg.items():
    a, b = F.features(s, prints, L[k]["panel"]), F.features(s, prints, None)
    rows.append((L[k], a, b))
print("no structure: with panel", sum(a is None for _, a, _ in rows), " without panel", sum(b is None for _, _, b in rows))
ok = [r for r in rows if r[1]]
y, days = np.array([win(r[0]) for r in ok]), np.array([r[0]["date"] for r in ok])
u = np.random.default_rng(0).permutation(np.unique(days))
fold = {d: i % 10 for i, d in enumerate(u)}
g = np.array([fold[d] for d in days])
rec = np.zeros(len(ok))
for h in range(10):
    q = rates([r for r in allc if fold.get(r["date"], -1) != h])
    for i in np.where(g == h)[0]:
        rec[i] = M.record(q, ok[i][0]["origin"], ok[i][0]["panel"])
X = np.c_[rec, [r[1]["dur"] for r in ok]]
s = np.array([M.logit_score(Z["simple3"], r[1]) for r in ok])
c = np.zeros(len(ok))
for h in range(10):
    m = M.fit(X[g != h], y[g != h])
    c[g == h] = [M.logit_score(dict(m, cols=["r", "d"]), dict(r=a, d=b)) for a, b in X[g == h]]
print("in-sample model AUC %.3f; rival combined, cross-fitted %.3f" % (M.auc(y, s), M.auc(y, c)))
both = [(win(r), M.logit_score(Z["simple3"], a), M.logit_score(Z["simple3"], b)) for r, a, b in rows if a and b]
print("panel known vs unknown on the same", len(both), "cases: AUC %.3f vs %.3f, correlation %.3f" % (M.auc([t[0] for t in both], [t[1] for t in both]), M.auc([t[0] for t in both], [t[2] for t in both]), np.corrcoef([t[1] for t in both], [t[2] for t in both])[0, 1]))
m = M.fit(X, y)
m["w"][0] += float(np.log(177 / 535))
os.makedirs("benchtell/data", exist_ok=True)
# the longer the court takes, the likelier the appellant wins something: re-fit intercept and slope on cases still open after d days
lag, wt, wait = np.array([r[0]["lag"] for r in ok]), np.where(y == 1, 1.0, 535 / 177), []
for t in (0, 10, 30, 60):  # 90+ days has only 98 cases, too few for a slope
    k, q = lag > t if t else lag >= 0, np.zeros(2)
    Q = np.c_[np.ones(k.sum()), s[k]]
    for _ in range(50):
        p = M.prob(Q @ q)
        q -= np.linalg.solve((Q * (wt[k] * p * (1 - p))[:, None]).T @ Q + np.eye(2) * 1e-3, Q.T @ (wt[k] * (p - y[k])))
    wait.append(dict(after=t, n=int(k.sum()), a=float(q[0]), b=float(q[1])))
    print("waiting", wait[-1])
json.dump(dict(waiting=wait, rates=rates(allc), combined=dict(m, cols=["record", "dur"])), open("benchtell/data/rivals.json", "w"), indent=1)
with open("research/explore_features.csv", "w", newline="") as f:
    w = csv.writer(f)
    cols = list(ok[0][1])
    w.writerow(["appeal", "argued", "origin", "outcome", "days_to_ruling", "ruling_type"] + cols)
    for r, a, _ in ok:
        w.writerow([r["num"], r["date"], r["origin"], r["cls"], r["lag"], r["doc"]] + [round(float(a[c]), 4) for c in cols])
# expected power: natural 25% base rate, 300 cases, by resampling the exploration cases
rg, P, N = np.random.default_rng(1), np.where(y == 1)[0], np.where(y == 0)[0]
d = []
for _ in range(2000):
    i = np.r_[rg.choice(P, 75), rg.choice(N, 225)]
    d.append((M.auc(y[i], s[i]), M.auc(y[i], s[i]) - M.auc(y[i], c[i])))
d = np.array(d)
print("300 cases: AUC sd %.3f; gain over combined rival mean %.3f sd %.3f" % (d[:, 0].std(), d[:, 1].mean(), d[:, 1].std()))
