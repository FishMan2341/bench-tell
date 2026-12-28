import csv
import datetime as dt
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from benchtell import outcomes

R = Path(__file__).resolve().parent.parent


def test_closing_orders():
    assert outcomes.closes("The parties having so agreed, the above-captioned\n appeal is dismissed.")
    assert outcomes.closes("The motion to remand is granted.")
    assert not outcomes.closes("The motion for an extension of time is granted.")


def case(n, p):
    return dict(appeal=n, case=f"Party {n.replace('-', '')} Inc. v. Other LLC", argued="2026-10-05", p_appellant_wins_something=p)


def test_fill_keeps_probabilities_and_hand_edits(monkeypatch):
    texts = {"a.pdf": "AFFIRMED", "b.pdf": "The appeal is dismissed.", "c.pdf": "The appeal is dismissed."}
    monkeypatch.setattr(outcomes.rulings, "disposition", lambda t: t)
    row = lambda day, n, kind, path: [day, n, "", kind, "", "", path]
    listing = [row("12/30/2026", "26-1", "OPINION", "a.pdf"), row("12/30/2026", "26-2", "ORDER", "b.pdf"), row("11/02/2026", "26-3", "ORDER", "c.pdf"), row("09/01/2026", "26-4", "ORDER", "b.pdf")]
    forecast = [case(f"26-{i}", "0.5") for i in range(1, 6)]
    hand = dict.fromkeys(outcomes.COLUMNS, "") | dict(appeal="26-5", status="ruled", appellant_won_something="1", by_hand="yes")
    rows = outcomes.fill(forecast, listing, dt.date(2026, 12, 27), lambda p: (texts[p], texts[p]), {"26-5": hand})
    assert [r["status"] for r in rows] == ["ruled", "closed by order", "closed before the forecast", "waiting", "ruled"]
    assert rows[0]["appellant_won_something"] == 0 and rows[4] is hand
    assert all(f["p_appellant_wins_something"] == "0.5" for f in forecast)


def test_ruling_filed_under_a_joined_appeal(monkeypatch):
    monkeypatch.setattr(outcomes.rulings, "disposition", lambda t: "AFFIRMED")
    heads = {"lead.pdf": "MICRON v. BESANG 2025-1320 --- INTEL v. BESANG 2025 -\n1377", "cites.pdf": "See Intel v. BeSang, No. 25-1377 (Fed. Cir. 2026)"}
    row = lambda day, n, path: [day, n, "PTO", "OPINION", "<a>MICRON TECHNOLOGY, INC. v. BESANG INC. [OPINION]</a>", "", path]
    f = [dict(appeal="25-1377", case="Intel Corporation v. BeSang Inc.", argued="2026-10-06", p_appellant_wins_something="0.2")]
    go = lambda *docs, made: outcomes.fill(f, list(docs), made, lambda p: (heads[p], heads[p]))[0]["status"]
    lead = row("10/30/2026", "25-1320", "lead.pdf")
    assert go(lead, made=dt.date(2026, 12, 27)) == "ruled before the forecast"
    assert go(lead, made=dt.date(2026, 10, 10)) == "ruled"
    assert go(row("10/30/2026", "25-1320", "cites.pdf"), made=dt.date(2026, 10, 10)) == "waiting"


def test_score_waits_for_four_in_five():
    forecast = [case(str(i), str(i / 10)) for i in range(5)]
    rows = [dict(appeal=str(i), status="ruled", appellant_won_something=str(int(i > 1))) for i in range(4)] + [dict(appeal="4", status="waiting", appellant_won_something="")]
    s = outcomes.score(forecast, rows)
    assert s["due"] and s["auc"] == 1.0
    rows[3]["status"] = "waiting"
    assert not outcomes.score(forecast, rows)["due"]


def test_every_forecast_is_listed_once():
    ids = lambda p: [r["appeal"] for r in csv.DictReader(open(R / p, encoding="utf8"))]
    want = sorted(ids("results/forecast_2026-12-27.csv"))
    assert sorted(ids("results/forecast_outcomes.csv")) == want and sorted(ids("research/forecast_parties.csv")) == want


def test_site_and_readme_match_the_results():
    subprocess.run([sys.executable, str(R / "sitegen/build.py"), "--check"], check=True)


def visible(page):
    """The words a reader sees, screen by screen. Hidden scripts and picture descriptions are left out."""
    body = re.sub(r"(?s)<(script|svg|picture)\b.*?</\1>", " ", page[page.index("<body"):])
    parts = re.split(r"(?=<section\b|<footer\b)", body)
    return [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p))).strip() for p in parts]


def test_front_page_is_short():
    page = (R / "site/index.html").read_text(encoding="utf8")
    screens = [len([w for w in t.split() if re.search(r"\w", w)]) for t in visible(page)]
    assert sum(screens) <= 250 and max(screens) <= 60, screens
    line = re.search(r"<h1>(.*?)</h1>", page)[1]
    assert len(line.split()) <= 10
    assert visible(page)[0] == f"Bench Tell {line} Scroll"


def test_front_page_numbers_come_from_the_data():
    """No digit is typed into the template or the script's sentences; the build fills them from the results."""
    for text in visible((R / "sitegen/index.template.html").read_text(encoding="utf8")):
        assert not re.search(r"\d", re.sub(r"{{\w+}}", "", text)), text
    T = json.loads((R / "results/sealed_test.json").read_text(encoding="utf8"))["all"]
    page = " ".join(visible((R / "site/index.html").read_text(encoding="utf8")))
    assert f"{100 * T['auc']['model'][0]:.0f}%" in page and f"{100 * T['auc']['minB'][0]:.0f}%" in page and f"{T['n']} new cases" in page


def test_game_pairs_match_the_scored_cases():
    data = json.loads(re.search(r'id="data">(.*?)</script>', (R / "site/index.html").read_text(encoding="utf8"))[1])
    scored = {r["num"]: r for r in csv.DictReader(open(R / "results/sealed_cases.csv", encoding="utf8"))}
    info = json.loads((R / "sitegen/front_cases.json").read_text(encoding="utf8"))["pairs"]
    longer_fell = []
    for shown, pair in zip(data["pairs"], info, strict=True):
        for a, b in zip(shown, pair, strict=True):
            r = scored[b["appeal"]]
            assert (a["who"], a["min"], a["fell"]) == (b["winner"], round(float(r["minB"])), int(r["y"]))
        longer_fell.append(max(shown, key=lambda k: k["min"])["fell"])
    assert 0 in longer_fell and 1 in longer_fell


def test_links_and_old_addresses_work():
    pages = {p: (R / "site" / p).read_text(encoding="utf8") for p in ("index.html", "details/index.html")}
    ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in pages.items()}
    for p, t in pages.items():
        links = re.findall(r'(?:href|src)="([^"]+)"', t) + [u.split()[0] for s in re.findall(r'srcset="([^"]+)"', t) for u in s.split(",")]
        for link in links:
            if link.startswith(("http", "mailto")):
                continue
            path, _, anchor = link.partition("#")
            target = ((R / "site" / p).parent / path).resolve() if path else R / "site" / p
            target = target / "index.html" if target.is_dir() else target
            assert target.exists(), (p, link)
            if anchor:
                assert anchor in ids[target.relative_to(R / "site").as_posix()], (p, link)
    old = re.search(r"\^#\(([\w|]+)\)", pages["index.html"])[1].split("|")
    assert set(old) == {"play", "test", "forecast", "who", "limits"} <= ids["details/index.html"]
