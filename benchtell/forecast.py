"""Score arguments the court has heard but not decided. Companies against companies only."""
import csv, datetime as dt, hashlib, html, json, re, time
from collections import Counter
import numpy as np
from . import features, fetch, model, sealed, voice

ENTITY = re.compile(r"\b(Inc|Incorporated|LLC|L\.L\.C|Corp|Corporation|Ltd|Limited|Co|Company|LP|L\.P|LLP|GmbH|AG|S\.?A|S\.?A\.?S|S\.?p\.?A|S\.?r\.?l|B\.?V|N\.?V|PLC|plc|KG|AB|A/S|Oy|K\.?K|Pty|PBC|S\.?E|Holdings|Technologies|Pharmaceuticals|Laboratories)\b")
STATE = re.compile(r"\b(US|USA?|United States|ITC|International Trade Commission|HHS|DOJ|MSPB|Commissioner|Secretary|Department|Director|Vidal|Stewart|Squires|Collins)\b\.?\s*$")
MAX_WAIT = 365  # 99.8% of 2021-2024 patent rulings came sooner; older open cases are probably settled, stayed or decided under another number


def company_case(name):
    s = re.split(r"\s+v\.?\s+", name)
    return len(s) == 2 and all(ENTITY.search(p) and not STATE.search(p) for p in s)


def waiting_prob(table, z, days):
    r = [t for t in table if days >= t["after"]][-1]
    return float(model.prob(r["a"] + r["b"] * z))


def pending(args, ops, today):
    norm = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\[.*?\]", "", html.unescape(s)).lower())
    out, count, ruled, names, origin = [], Counter(), {}, set(), {}
    for r in ops:
        d = sealed.day(r[0])
        origin.setdefault(r[1], set()).add(r[2])
        if r[3] in ("OPINION", "RULE 36 JUDGMENT"):
            ruled.setdefault(r[1], []).append(d)
            names.add((norm(re.search(r">(.*?)</a>", r[4]).group(1)), d))
    for a in args:
        d = dt.date.fromisoformat(a["date"])
        o = origin.get(a["num"], set())
        if any(x >= d for x in ruled.get(a["num"], [])):
            why = "decided"
        elif o and not o & {"DCT", "PTO"}:
            why = "not a district-court or Patent Office appeal"
        elif not company_case(a["name"]):
            why = "not company against company"
        elif (today - d).days > MAX_WAIT:
            why = "open more than a year"
        elif any(n == norm(a["name"]) and x >= d for n, x in names):
            why = "same-named companion case decided"
        else:
            out.append(dict(a, origin="/".join(sorted(o & {"DCT", "PTO"})) or "DCT or PTO"))
            continue
        count[why] += 1
    return out, count


def run(work, models, prints, out):
    now = dt.datetime.now(dt.timezone.utc)
    ops = fetch.decisions(2024)
    cases, count = pending(sealed.parse_args(fetch.arguments(2025)), ops, now.date())
    prints = dict(np.load(prints))
    Z, W = model.load("model.json")["models"]["simple3"], model.load("rivals.json")["waiting"]
    m = fetch.models(models)
    vad, spk = voice.session(m / "silero_vad.onnx"), voice.session(m / "campp.onnx")
    (work / "timelines").mkdir(exist_ok=True)
    rows, seen = [], set()
    for c in sorted(cases, key=lambda c: (c["date"], c["num"])):
        f = work / "timelines" / f"{c['num']}_{c['date']}.npz"
        try:
            md5 = fetch.get(fetch.SITE + c["mp3"], method="HEAD").get("Content-MD5")
            if md5 and md5 in seen:
                count["duplicate recording"] += 1
                continue
            seen.add(md5)
            if not f.exists():
                np.savez_compressed(f, **voice.timeline(fetch.get(fetch.SITE + c["mp3"]), vad, spk))
        except Exception as e:
            count["audio failed"] += 1
            print("error", c["num"], repr(e)[:100], flush=True)
            continue
        x = features.features(dict(np.load(f)), prints)
        if x is None:
            count["two sides not found"] += 1
            continue
        z, wait = model.logit_score(Z, x), (now.date() - dt.date.fromisoformat(c["date"])).days
        rows.append(dict(appeal=c["num"], case=c["name"], argued=c["date"], origin=c["origin"], days_waiting=wait, judge_share_appellant=round(float(x["jA"]), 3), judge_share_appellee=round(float(x["jB"]), 3),
                         appellee_minutes=round(float(x["minB"]), 1), p_on_argument_day=round(float(model.prob(z)), 3), p_appellant_wins_something=round(waiting_prob(W, z, wait), 3)))
        time.sleep(0.2)
    rows.sort(key=lambda r: -r["p_appellant_wins_something"])
    f = out / f"forecast_{now.date()}.csv"
    with open(f, "w", newline="", encoding="utf8") as h:
        w = csv.DictWriter(h, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    json.dump(dict(made_utc=now.isoformat(timespec="seconds"), newest_ruling_seen=ops[0][0], cases=len(rows), left_out=dict(count), sha256=hashlib.sha256(f.read_bytes()).hexdigest()), open(out / f"forecast_{now.date()}.json", "w"), indent=1)
    print(len(rows), dict(count))
