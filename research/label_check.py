"""Compare hand-overs read from transcripts, and speakers given away by what they say, with the voice pipeline. Needs local timelines and prints."""
import csv, json, re, sys
from pathlib import Path
import numpy as np
from benchtell import features as F, model
from benchtell.voice import STEP

B = Path(sys.argv[1])
P = dict(np.load("work/voiceprints.npz"))
old = {r["num"] + "_" + r["date"]: r["panel"] for r in json.load(open(B / "labeled.json"))}
new = {c["num"] + "_" + c["date"]: c.get("panel") for c in json.load(open("work/cases_ruled.json"))["cases"]}
COUNSEL = [r"your honou?rs?", r"may it please", r"i(?:'d| would) like to (?:reserve|address)", r"on behalf of"]
JUDGE = [r"your (?:position|argument|client|brief|theory)", r"you're (?:saying|arguing)", r"please proceed", r"hear from", r"thank you,? (?:counsel|mr|ms)", r"you have (?:some|your|two|three) (?:rebuttal|minutes)", r"do you agree"]
hand, says = [], []
for m in csv.DictReader(open("research/label_marks.csv")):
    k = m["case"]
    f = Path(f"work/timelines/{k}.npz")
    period = "2025-26" if f.exists() else "2021-24"
    t = dict(np.load(f if f.exists() else B / f"seg/{k}.npz"))
    p = F.podium(t, P, new.get(k) if period == "2025-26" else old[k])
    if p is None:
        hand.append(dict(case=k, period=period, note="pipeline found no two sides"))
        continue
    a, r = p["opening"][1] * STEP, p["rebuttal"][0] * STEP if p["rebuttal"] else None
    row = dict(case=k, period=period, appellee_words=float(m["appellee_starts"]), appellee_pipeline=round(a), rebuttal_words=float(m["rebuttal_starts"]) if m["rebuttal_starts"] else None, rebuttal_pipeline=round(r) if r else None, note=m["note"])
    # appellee minutes by the marks, and the score the marks would have given
    s, e = int(row["appellee_words"] / STEP), int((row["rebuttal_words"] or len(t["dl"]) * STEP) / STEP)
    A, Bt = F.turn(t, p["names"], (0, s)), F.turn(t, p["names"], (s, min(e, len(t["dl"]))))
    x = F.features(t, P, new.get(k) if period == "2025-26" else old[k])
    z = model.load("model.json")["models"]["simple3"]
    if x:
        row |= dict(p_pipeline=round(float(model.prob(model.logit_score(z, x))), 3), p_marks=round(float(model.prob(model.logit_score(z, dict(jA=A["jshare"], jB=Bt["jshare"], minB=Bt["min"])))), 3))
    hand.append(row)
    is_judge = np.array([n is not None for n in p["names"]] + [False] * (256 - len(p["names"])))
    W = [w for r_ in map(json.loads, open(f"work/text/{k}.jsonl", encoding="utf8")) for w in r_["words"]]
    text, at = "", []
    for w in W:
        at += [w] * (len(w[2]) + 1)
        text += re.sub("’", "'", w[2].lower()) + " "
    for who, pats in (("counsel", COUNSEL), ("judge", JUDGE)):
        for pat in pats:
            for q in re.finditer(r"\b" + pat, text):
                mid = (at[q.start()][0] + at[min(q.end(), len(at) - 1)][1]) / 2
                i = int(mid / STEP)
                v = t["dl"][max(0, i - 1):i + 2]
                v = v[v < 255]
                if len(v):
                    says.append((k, period, who, pat, bool(is_judge[v].mean() > 0.5) == (who == "judge")))
for h in hand:
    print({a: b for a, b in h.items() if b not in (None, "")})
for which in ("appellee", "rebuttal"):
    d = np.array([abs(h[which + "_words"] - h[which + "_pipeline"]) for h in hand if h.get(which + "_words") and h.get(which + "_pipeline")])
    miss = [h["case"] for h in hand if h.get(which + "_words") and not h.get(which + "_pipeline")]
    print(which, "n", len(d), "median error", np.median(d), "s; within 15 s", int((d <= 15).sum()), "; within 30 s", int((d <= 30).sum()), "; not found", miss)
out = {}
for per in ("2021-24", "2025-26", "both"):
    for who in ("counsel", "judge"):
        v = [s[4] for s in says if s[2] == who and per in (s[1], "both")]
        out[per + " " + who] = [len(v), round(1 - float(np.mean(v)), 3)]
print("said by, number of phrases, error rate:", out)
for pat in COUNSEL + JUDGE:
    v = [s[4] for s in says if s[3] == pat]
    print("  ", pat, len(v), round(1 - float(np.mean(v)), 3) if v else "")
c = sorted({s[0] for s in says})
print("by case", {k: (len(v := [s[4] for s in says if s[0] == k]), round(1 - float(np.mean(v)), 2)) for k in c})
q = [(h["p_pipeline"], h["p_marks"]) for h in hand if "p_marks" in h]
print("score with pipeline turns vs marked turns: correlation", round(float(np.corrcoef(np.log(np.array(q) / (1 - np.array(q))).T)[0, 1]), 3), "largest change", max(abs(a - b) for a, b in q))
json.dump(dict(handovers=hand, phrases_by_period={k: dict(n=v[0], error=v[1]) for k, v in out.items()}), open("results/label_check.json", "w"), indent=1)
