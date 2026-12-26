"""Find who holds the podium, then measure each side's turn."""
import numpy as np
from .judges import assign, unit
from .voice import STEP as DT, viterbi


def podium(tl, prints, panel=None):
    """Split an argument into appellant's opening, appellee's turn and rebuttal. None if two advocates cannot be found."""
    dl, names = tl["dl"], assign(unit(tl["cen"]), prints, panel)
    n = np.bincount(dl[dl < 255], minlength=len(names))
    adv = [i for i in range(len(names)) if names[i] is None and n[i] * DT > 75]
    if len(adv) < 2:
        return None
    hold = np.array(adv)[viterbi(np.array([(dl == i).astype(float) for i in adv]).T, 45)]
    ch = np.r_[0, np.where(np.diff(hold))[0] + 1, len(hold)]
    seg = [(int(hold[s]), int(s), int(e)) for s, e in zip(ch[:-1], ch[1:])]
    if len(seg) < 2:
        return None
    A = seg[0][0]
    while len(seg) > 3 and (seg[-1][2] - seg[-1][1]) * DT < 60 and seg[-1][0] != A:
        seg.pop()  # trailing "thank you" from the other table
    last = max(i for i, s in enumerate(seg) if s[0] == A)
    opening = seg[0][1:]
    rebuttal = seg[last][1:] if last >= 2 and last == len(seg) - 1 else None
    return dict(names=names, seg=seg, opening=opening, appellee=(opening[1], rebuttal[0] if rebuttal else len(dl)), rebuttal=rebuttal)


def turn(tl, names, span):
    s, e = span
    x = tl["dl"][s:e]
    is_judge = np.zeros(256, bool)
    is_judge[: len(names)] = [n is not None for n in names]
    talk = x < 255
    J = is_judge[x] & talk
    st = np.where(J, 1, np.where(talk, 0, -1))
    c = np.r_[0, np.where(np.diff(st))[0] + 1, len(st)]
    t = []
    for a, b in zip(c[:-1], c[1:]):
        if st[a] < 0:
            continue
        if t and t[-1][0] == st[a]:
            t[-1][2] = b
        else:
            t.append([st[a], a, b])
    m = []
    for q in t:
        if q[2] - q[1] < 3:
            continue
        if m and m[-1][0] == q[0]:
            m[-1][2] = q[2]
        else:
            m.append(list(q))
    k0 = next((i for i, q in enumerate(m) if q[0] == 0 and (q[2] - q[1]) * DT >= 4), 0)
    t0 = m[k0][1] if m else 0
    m = m[k0:]  # drop the presiding judge's introduction
    jt, at = [q for q in m if q[0] == 1], [q for q in m if q[0] == 0]
    mins = (e - s) * DT / 60
    gaps = [(m[i + 1][1] - m[i][2]) * DT for i in range(len(m) - 1) if m[i][0] == 1]
    share = {}
    for k in np.unique(x[J]):
        share[names[k]] = share.get(names[k], 0) + (x == k).sum() * DT
    return dict(min=mins, jshare=J.sum() / max(1, talk.sum()), tpm=len(jt) / max(mins, 0.5), first=min((jt[0][1] - t0) * DT if jt else (e - s) * DT, 300),
                maxrun=max([(q[2] - q[1]) * DT for q in at], default=0), pause=float(np.mean(gaps)) if gaps else 0.0, nj=sum(v > 8 for v in share.values()), share=share)


def features(tl, prints, panel=None):
    p = podium(tl, prints, panel)
    if p is None:
        return None
    A, B = turn(tl, p["names"], p["opening"]), turn(tl, p["names"], p["appellee"])
    if A["min"] < 2 or B["min"] < 1:
        return None
    return dict(jA=A["jshare"], jB=B["jshare"], minB=B["min"], heat_gap=A["jshare"] - B["jshare"], tpm_gap=A["tpm"] - B["tpm"],
                first_gap=np.log1p(A["first"]) - np.log1p(B["first"]), len_ratio=np.log(B["min"] / A["min"]),
                rebut=(p["rebuttal"][1] - p["rebuttal"][0]) * DT / 60 if p["rebuttal"] else 0.0,
                maxrun_gap=np.log1p(A["maxrun"]) - np.log1p(B["maxrun"]), pause_gap=A["pause"] - B["pause"], nj_gap=A["nj"] - B["nj"],
                minA=A["min"], dur=float(tl["dur"]) / 60)
