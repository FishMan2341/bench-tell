"""Fill in what happened to the forecast appeals. Reads the court's public list of rulings; never touches a probability."""
import csv, json, re, time
from . import fetch, model, rulings, sealed

COLUMNS = ["appeal", "status", "date", "disposition", "appellant_won_something", "document", "by_hand"]
CLOSED = re.compile(r"above-captioned appeals? (?:is|are) (?:dismissed|remanded)|\bthe appeals? (?:is|are) dismissed|motion to remand is granted", re.I)


def closes(text):
    """True if an order ends the whole appeal, as after a settlement."""
    return bool(CLOSED.search(re.sub(r"\s+", " ", text)))


def fill(forecast, listing, made, read, old=None):
    """One row per forecast appeal. listing is the court's table, newest first; read(path) gives (first pages, full text)."""
    old, out = old or {}, []
    for r in forecast:
        n, argued = r["appeal"], sealed.day(r["argued"]) if "/" in r["argued"] else sealed.dt.date.fromisoformat(r["argued"])
        if old.get(n, {}).get("by_hand") == "yes":
            out.append(old[n])
            continue
        row = dict.fromkeys(COLUMNS, "") | dict(appeal=n, status="waiting")
        docs = sorted((sealed.day(x[0]), x[3], x[6]) for x in listing if x[1] == n and sealed.day(x[0]) >= argued)
        for day, kind, path in docs:
            head, full = read(path)
            if kind in ("OPINION", "RULE 36 JUDGMENT"):
                d = rulings.disposition(full)
                o = rulings.outcome(d)
                row |= dict(status="ruled" if o in ("affirm", "reverse", "partial") else "closed by order" if o == "dismiss" else "read by hand",
                            date=str(day), disposition=(d or "").split(" See ")[0], document=path, appellant_won_something={"affirm": 0, "reverse": 1, "partial": 1}.get(o, ""))
                break
            if closes(full):
                row |= dict(status="closed before the forecast" if day <= made else "closed by order", date=str(day), document=path,
                            disposition="REMANDED ON MOTION" if "remand is granted" in re.sub(r"\s+", " ", full) else "DISMISSED BY AGREEMENT" if "parties, having so agreed" in re.sub(r"\s+", " ", full) else "DISMISSED")
                break
        out.append(row)
    return out


def score(forecast, rows):
    """The registered check: AUC once 80% of the listed cases that can still be decided are decided."""
    won = {r["appeal"]: r["appellant_won_something"] for r in rows if r["status"] == "ruled"}
    alive = [r for r in rows if not r["status"].startswith("closed")]
    done = [(int(won[f["appeal"]]), float(f["p_appellant_wins_something"])) for f in forecast if f["appeal"] in won]
    auc = float(model.auc([y for y, _ in done], [p for _, p in done])) if 0 < sum(y for y, _ in done) < len(done) else None
    return dict(decided=len(done), can_be_decided=len(alive), due=len(done) >= 0.8 * len(alive), auc=auc)


def run(out):
    f = sorted(out.glob("forecast_2*.csv"))[-1]
    forecast = list(csv.DictReader(open(f, encoding="utf8")))
    made = sealed.dt.date.fromisoformat(json.load(open(f.with_suffix(".json")))["made_utc"][:10])
    g = out / "forecast_outcomes.csv"
    old = {r["appeal"]: r for r in csv.DictReader(open(g, encoding="utf8"))} if g.exists() else {}

    def read(path):
        time.sleep(2)
        return rulings.read_pdf(fetch.get(fetch.SITE + "/" + path))

    rows = fill(forecast, fetch.decisions(min(int(r["argued"][:4]) for r in forecast)), made, read, old)
    with open(g, "w", newline="", encoding="utf8") as h:
        w = csv.DictWriter(h, COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r["status"] != "waiting":
            print(r["appeal"], r["status"], r["date"], r["disposition"])
    s = score(forecast, rows)
    print(f"{s['decided']} of {s['can_be_decided']} decided.", f"AUC {s['auc']:.3f}" if s["due"] and s["auc"] else "The registered check waits for 80%, or 30 September 2027.")
