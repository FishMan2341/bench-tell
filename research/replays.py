"""Who holds the floor, 0.32 seconds at a time, for the arguments replayed on the site. Roles only: no judge is named and no voice print leaves this machine.

Chosen by hand from the clean cases in the registered test (two lawyers, three recognised judges): the same two companies on the same
morning with opposite results, the highest forecast that came true, and a well-known name the model got wrong."""
import csv, json, sys
import numpy as np
sys.path.insert(0, ".")
from benchtell import features as F, model
from benchtell.voice import STEP

PICK = ["23-2151", "23-2185", "24-2088", "23-2177"]
prints = dict(np.load("work/voiceprints.npz"))
cases = {c["num"]: c for c in json.load(open("work/cases_ruled.json"))["cases"]}
sealed = {r["num"]: r for r in csv.DictReader(open("results/sealed_cases.csv"))}
out = []
for n in PICK:
    c, r = cases[n], sealed[n]
    t = dict(np.load(f"work/timelines/{n}_{c['date']}.npz"))
    p = F.podium(t, prints, c["panel"])
    dl, names = t["dl"], p["names"]
    judge = np.array([x is not None for x in names] + [False] * (256 - len(names)))
    side = np.zeros(len(dl), int)
    side[p["appellee"][0]:p["appellee"][1]] = 1
    role = np.where(dl == 255, 0, np.where(judge[dl], 1, 2 + side))  # 0 nobody, 1 judge, 2 appellant's lawyer, 3 appellee's lawyer
    cut = np.r_[0, np.where(np.diff(role))[0] + 1, len(role)]
    x = F.features(t, prints, c["panel"])
    assert abs(x["minB"] - float(r["minB"])) < 0.01 and abs(x["jB"] - float(r["jB"])) < 0.001
    out.append(dict(appeal=n, argued=c["date"], origin=c["origin"], ruled_after_days=int(r["lag"]), disposition=r["disposition"], won=int(r["y"]),
                    p=round(float(model.prob(float(r["model"]))), 4), judge_share_appellee=round(float(x["jB"]), 4), appellee_minutes=round(float(x["minB"]), 2),
                    step=STEP, change=int(p["appellee"][0]), rebuttal=int(p["rebuttal"][0]) if p["rebuttal"] else None,
                    audio=c["mp3"], ruling=c["pdf"], runs=[[int(role[a]), int(b - a)] for a, b in zip(cut[:-1], cut[1:])]))
    print(n, len(out[-1]["runs"]), "runs", out[-1]["p"], out[-1]["disposition"], round(len(dl) * STEP / 60, 1), "min")
json.dump(out, open("results/replays.json", "w"), separators=(",", ":"))
