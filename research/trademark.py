"""Checked after the test: how much of the result rests on trademark appeals?

The registered filter took every appeal the court lists under a district court, the Patent Office or the trade commission.
The Patent Office also decides trademarks, so a few of the 254 are not about patents. Found by an audit on 27 December 2026
from the first page of each ruling ("Trademark Trial and Appeal Board"). Writes results/without_trademarks.json.
This was not registered and does not change the registered result."""
import csv, json, sys
import numpy as np
sys.path.insert(0, ".")
from benchtell import model as M

TRADEMARK = "23-1539 23-2050 23-2131 23-2140 23-2143 23-2198 23-2401 24-1118 24-1155 24-1197 24-1212 24-1407 24-1460 25-1071".split()
KEYS = ["model", "minB", "combined", "length", "record"]


def measure(path):
    rows = [r for r in csv.DictReader(open(path, encoding="utf8")) if r["in_time"] == "True" and r["scored"] == "True"]
    kept = [r for r in rows if r["num"] not in TRADEMARK]
    y, s = np.array([int(r["y"]) for r in kept]), {k: np.array([float(r[k]) for r in kept]) for k in KEYS}
    B = M.bootstrap(y, [r["date"] for r in kept], [s[k] for k in KEYS])
    auc = {k: round(float(M.auc(y, s[k])), 3) for k in KEYS}
    return dict(trademark=len(rows) - len(kept), n=len(kept), appellant_wins=int(y.sum()), auc={k: [auc[k]] + M.interval(B[:, i]) for i, k in enumerate(KEYS)},
                model_minus={k: [round(float(M.auc(y, s["model"]) - M.auc(y, s[k])), 3)] + M.interval(B[:, 0] - B[:, i]) for i, k in enumerate(KEYS) if i})


if __name__ == "__main__":
    out = dict(registered=measure("results/sealed_cases.csv"), plus_visiting=measure("results/sealed_cases_plus_visiting.csv"))
    json.dump(out, open("results/without_trademarks.json", "w", newline="\n"), indent=1)
    print(json.dumps(out, indent=1))
