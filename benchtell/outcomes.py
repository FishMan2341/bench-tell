"""Fill in what happened to the forecast appeals. Reads the court's public list of rulings; never touches a probability."""
import csv, html, json, re, time
from . import fetch, model, rulings, sealed

COLUMNS = ["appeal", "status", "date", "disposition", "appellant_won_something", "document", "by_hand"]
CLOSED = re.compile(r"above-captioned appeals? (?:is|are) (?:dismissed|remanded)|\bthe appeals? (?:is|are) dismissed|motion to remand is granted", re.I)


def closes(text):
    """True if an order ends the whole appeal, as after a settlement."""
    return bool(CLOSED.search(re.sub(r"\s+", " ", text)))


COMMON = set("THE AND FOR INC LLC LTD CORP CORPORATION COMPANY LIMITED USA TECHNOLOGY TECHNOLOGIES PHARMACEUTICAL PHARMACEUTICALS INDUSTRIES HOLDINGS SYSTEMS INTERNATIONAL GROUP LABS LABORATORIES EUROPE GMBH".split())


def words(s):
    return set(re.findall(r"[A-Z0-9]{3,}", html.unescape(re.sub(r"<[^>]*>|\[.*?\]", " ", s)).upper())) - COMMON


def in_caption(number, head):
    """True if a ruling's caption lists this appeal (2025-1377). A citation in the text has a two-digit year and does not count."""
    y, k = number.split("-")
    return bool(re.search(rf"(?<!\d)20{y}-{k}(?!\d)", re.sub(r"\s", "", head).replace("\u2013", "-")))


def fill(forecast, listing, made, read, old=None):
    """One row per forecast appeal. listing is the court's table, newest first; read(path) gives (first pages, full text).

    The court files one ruling on joined appeals under the lead number only, so rulings with a party's name in the title are opened too."""
    old, out = old or {}, []
    for r in forecast:
        n, argued = r["appeal"], sealed.day(r["argued"]) if "/" in r["argued"] else sealed.dt.date.fromisoformat(r["argued"])
        if old.get(n, {}).get("by_hand") == "yes":
            out.append(old[n])
            continue
        row = dict.fromkeys(COLUMNS, "") | dict(appeal=n, status="waiting")
        names = words(r["case"])
        docs = sorted((sealed.day(x[0]), x[3], x[6], x[1] == n) for x in listing if sealed.day(x[0]) >= argued and (x[1] == n or names & words(x[4])))
        for day, kind, path, own in docs:
            head, full = read(path)
            if not own and not in_caption(n, head):
                continue
            if kind in ("OPINION", "RULE 36 JUDGMENT"):
                d = rulings.disposition(full)
                o = rulings.outcome(d)
                row |= dict(status="ruled" if o in ("affirm", "reverse", "partial") else "closed by order" if o == "dismiss" else "read by hand",
                            date=str(day), disposition=(d or "").split(" See ")[0], document=path, appellant_won_something={"affirm": 0, "reverse": 1, "partial": 1}.get(o, ""))
                if day <= made and row["status"] == "ruled":
                    row["status"] = "ruled before the forecast"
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
    alive = [r for r in rows if not r["status"].startswith("closed") and r["status"] != "ruled before the forecast"]
    done = [(int(won[f["appeal"]]), float(f["p_appellant_wins_something"])) for f in forecast if f["appeal"] in won]
    auc = float(model.auc([y for y, _ in done], [p for _, p in done])) if 0 < sum(y for y, _ in done) < len(done) else None
    return dict(decided=len(done), can_be_decided=len(alive), due=len(done) >= 0.8 * len(alive), auc=auc)


def run(out):
    f = sorted(out.glob("forecast_2*.csv"))[-1]
    forecast = list(csv.DictReader(open(f, encoding="utf8")))
    made = sealed.dt.date.fromisoformat(json.load(open(f.with_suffix(".json")))["made_utc"][:10])
    g = out / "forecast_outcomes.csv"
    old = {r["appeal"]: r for r in csv.DictReader(open(g, encoding="utf8"))} if g.exists() else {}

    seen = {}

    def read(path):
        if path not in seen:
            time.sleep(2)
            seen[path] = rulings.read_pdf(fetch.get(fetch.SITE + "/" + path))
        return seen[path]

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
