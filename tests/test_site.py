import csv
import datetime as dt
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
