"""The one-shot test on arguments from 2025 on. Steps: list, rulings, audio, score. Each writes to a work folder and prints no outcomes before `score`."""
import csv, datetime as dt, html, json, re, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from . import features, fetch, model, rulings, voice

START, END, FOLLOW = dt.date(2025, 1, 1), dt.date(2026, 3, 31), 270
day = lambda s: dt.datetime.strptime(s, "%m/%d/%Y").date()


def parse_args(rows):
    out = []
    for d, n, link in rows:
        out.append(dict(date=str(day(d)), num=n, mp3=re.search(r'href="([^"]+)"', link).group(1), name=html.unescape(re.search(r">(.*?) \(mp3", link).group(1))))
    return out


def link(args, ops, start, end, follow=FOLLOW):
    """Attach origin and the first ruling on or after the argument. Rulings later than `follow` days count as undecided."""
    by, origin = defaultdict(list), defaultdict(set)
    for r in ops:
        origin[r[1]].add(r[2])
        if r[3] in ("OPINION", "RULE 36 JUDGMENT"):
            by[r[1]].append(r)
    out, count = [], Counter()
    for a in args:
        d = dt.date.fromisoformat(a["date"])
        if not start <= d <= end:
            continue
        o = origin.get(a["num"], set())
        if not o:
            count["no origin listed"] += 1
            continue
        if not o & set(rulings.PATENT):
            count["not DCT, PTO or ITC"] += 1
            continue
        a = dict(a, origin=sorted(o & set(rulings.PATENT))[0])
        c = sorted((r for r in by[a["num"]] if day(r[0]) >= d), key=lambda r: day(r[0]))
        if c:
            a |= dict(lag=(day(c[0][0]) - d).days, pdf=c[0][6], doc=c[0][3])
        a["in_time"] = bool(c) and a["lag"] <= follow
        out.append(a)
    return out, count


def step_list(work):
    a, o = fetch.arguments(2025), fetch.decisions(2025)
    json.dump(dict(fetched=str(dt.datetime.now(dt.timezone.utc)), ops=o, args=a), open(work / "listing.json", "w"))
    cases, count = link(parse_args(a), o, START, END)
    seen, keep = {}, []
    for c in sorted(cases, key=lambda c: (c["date"], c["num"])):  # same recording posted under several numbers: keep the lowest
        try:
            c["md5"] = fetch.get(fetch.SITE + c["mp3"], method="HEAD").get("Content-MD5")
        except Exception:
            count["recording missing"] += 1
            continue
        if c["md5"] and c["md5"] in seen:
            count["duplicate recording"] += 1
            continue
        seen[c["md5"]] = 1
        keep.append(c)
        time.sleep(0.2)
    json.dump(dict(cases=keep, count=count), open(work / "cases.json", "w"))
    print("patent-type arguments", len(cases), "kept", len(keep), dict(count), "no ruling within the window", sum(not c["in_time"] for c in keep))


def step_rulings(work):
    d = json.load(open(work / "cases.json"))
    count, out = Counter(d["count"]), []
    for c in d["cases"]:
        if "pdf" in c:
            head, full = rulings.read_pdf(fetch.get(fetch.SITE + "/" + c["pdf"]))
            c["disposition"] = rulings.disposition(full) if c["doc"] == "OPINION" else "AFFIRMED"
            c["cls"], c["panel"] = rulings.outcome(c["disposition"]), rulings.panel(head)
            why = ("en banc" if rulings.en_banc(head) else "cross-appeal" if rulings.cross_appeal(head) else "dismissed" if c["cls"] == "dismiss"
                   else "disposition unreadable" if c["cls"] is None else "panel unreadable" if len(c["panel"]) != 3 else None)
            if why:
                count[why] += 1
                c["drop"] = why
            time.sleep(0.4)
        out.append(c)
    json.dump(dict(cases=out, count=count), open(work / "cases_ruled.json", "w"))
    k = [c for c in out if "drop" not in c]
    print("dropped", dict(count), "| to score", sum(c["in_time"] for c in k), "| no ruling in time", sum(not c["in_time"] for c in k))


def step_extra(work):
    """Amendment 1: read circuit judges' names loosely where a visiting judge made the strict reader give up."""
    known = set(model.load("rivals.json")["rates"]["judge"])
    d = json.load(open(work / "cases_ruled.json"))
    out = {}
    for c in d["cases"]:
        if c.get("drop") == "panel unreadable":
            head, _ = rulings.read_pdf(fetch.get(fetch.SITE + "/" + c["pdf"]))
            out[c["num"] + "_" + c["date"]] = rulings.loose_panel(head, known)
            time.sleep(0.4)
    json.dump(out, open(work / "extra.json", "w"))
    print(len(out), "cases,", Counter(len(v) for v in out.values()), "circuit judges read")


def step_audio(work, models, shard=0, shards=1):
    m = fetch.models(models)
    vad, spk = voice.session(m / "silero_vad.onnx"), voice.session(m / "campp.onnx")
    (work / "timelines").mkdir(exist_ok=True)
    cases = [c for c in json.load(open(work / "cases_ruled.json"))["cases"] if c.get("drop", "panel unreadable") == "panel unreadable"]
    cases = [cases[i] for i in np.random.default_rng(0).permutation(len(cases))]
    for c in cases[shard::shards]:
        f = work / "timelines" / f"{c['num']}_{c['date']}.npz"
        if f.exists():
            continue
        try:
            np.savez_compressed(f, **voice.timeline(fetch.get(fetch.SITE + c["mp3"]), vad, spk))
        except Exception as e:
            print("error", c["num"], repr(e)[:120], flush=True)


def step_score(work, out, prints, extra=False):
    prints = dict(np.load(prints))
    Z, V = model.load("model.json")["models"], model.load("rivals.json")
    d = json.load(open(work / "cases_ruled.json"))
    rows, count = [], Counter(d["count"])
    loose = json.load(open(work / "extra.json")) if extra else {}
    for c in d["cases"]:
        if c["num"] + "_" + c["date"] in loose:
            c = dict(c, panel=None, read=loose[c["num"] + "_" + c["date"]])  # voices named without a panel list; rival still gets the names
        elif "drop" in c:
            continue
        f = work / "timelines" / f"{c['num']}_{c['date']}.npz"
        if not f.exists():
            count["audio failed"] += 1
            continue
        t = dict(np.load(f))
        x = features.features(t, prints, c.get("panel"))
        dur = float(t["dur"]) / 60
        rec = model.record(V["rates"], c["origin"], c.get("panel") or c.get("read") or [])
        r = dict(c, y=int(c["cls"] != "affirm") if "cls" in c else None, scored=x is not None, length=dur, record=rec, combined=model.logit_score(V["combined"], dict(record=rec, dur=dur)))
        if x:
            r |= dict(x, model=model.logit_score(Z["simple3"], x), prereg8=model.logit_score(Z["prereg8"], x))
        rows.append(r)
    main = [r for r in rows if r["in_time"] and r["scored"]]
    y, days = np.array([r["y"] for r in main]), np.array([r["date"] for r in main])
    names = ["model", "combined", "length", "record", "minB", "prereg8"]
    S = {n: np.array([r[n] for r in main]) for n in names}

    def block(mask):
        if min(y[mask].sum(), (1 - y[mask]).sum()) < 5:
            return dict(n=int(mask.sum()), appellant_wins=int(y[mask].sum()))
        B = model.bootstrap(y[mask], days[mask], [S[n][mask] for n in names])
        q = dict(n=int(mask.sum()), appellant_wins=int(y[mask].sum()), auc={n: [round(float(model.auc(y[mask], S[n][mask])), 3)] + model.interval(B[:, i]) for i, n in enumerate(names)})
        q["model_minus"] = {n: [round(float((B[:, 0] - B[:, i]).mean()), 3)] + model.interval(B[:, 0] - B[:, i]) for i, n in enumerate(names) if i}
        return q
    lag, org = np.array([r["lag"] for r in main]), np.array([r["origin"] for r in main])
    R = dict(counts=dict(count), unscorable=sum(r["in_time"] and not r["scored"] for r in rows), all=block(lag >= 0), district_court=block(org == "DCT"), patent_office=block(org == "PTO"),
             undecided_after_10_days=block(lag > 10), district_court_undecided_after_10_days=block((org == "DCT") & (lag > 10)))
    p = model.prob(S["model"])
    o = np.argsort(p, kind="stable")
    R["fifths"] = [dict(n=len(i), forecast=round(float(p[i].mean()), 3), happened=round(float(y[i].mean()), 3), wins=int(y[i].sum())) for i in np.array_split(o, 5)]
    b = float(model.prob(V["rates"]["base"]))
    R["brier"] = dict(model=round(float(((p - y) ** 2).mean()), 4), pre2025_base_rate=round(float(((b - y) ** 2).mean()), 4))
    late = [r for r in rows if not r["in_time"] and r["scored"]]
    ext = lambda v: [round(float(model.auc(np.r_[y, v], np.r_[S[n], [r[n] for r in late]])), 3) for n in ("model", "combined", "length")]
    R["no_ruling_in_time"] = dict(n=len(late), columns=["model", "combined", "length"], all_affirmed=ext(np.zeros(len(late), int)), all_won=ext(np.ones(len(late), int))) if late else dict(n=0)
    un = [r for r in rows if r["in_time"] and not r["scored"]]
    yy = np.r_[y, [r["y"] for r in un]].astype(int)
    R["unscorable_given_median"] = {n: round(float(model.auc(yy, np.r_[S[n], [np.median(S[n]) if n == "model" else r[n] for r in un]])), 3) for n in ("model", "combined", "length")}
    a, g = R["all"]["auc"]["model"][0], R["all"]["model_minus"]
    R["marks"] = dict(auc_at_least_070=bool(a >= 0.70), **{f"beats_{n}": bool(g[n][1] > 0) for n in ("combined", "length", "record")})
    R["PASS"] = all(R["marks"].values())
    json.dump(R, open(out / f"sealed_test{'_plus_visiting' if extra else ''}.json", "w"), indent=1)
    cols = ["num", "date", "origin", "doc", "lag", "in_time", "scored", "disposition", "cls", "y", "jA", "jB", "minB", "length", "record", "combined", "model", "prereg8"]
    with open(out / f"sealed_cases{'_plus_visiting' if extra else ''}.csv", "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    print(json.dumps(R, indent=1))
