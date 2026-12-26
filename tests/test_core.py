import datetime as dt
import json
import numpy as np
from benchtell import features, forecast, judges, model, rulings, sealed


def tl(script, dur=None):
    """script: list of (voice, seconds)."""
    dl = np.concatenate([np.full(int(s / 0.32), v, np.uint8) for v, s in script])
    return dict(dl=dl, cen=np.eye(4, dtype=np.float32), dur=np.float32(len(dl) * 0.32))


PRINTS = {"MOORE": np.eye(4, dtype=np.float32)[2], "DYK": np.eye(4, dtype=np.float32)[3]}
ARG = [(2, 8), (0, 400), (2, 60), (0, 300), (1, 100), (3, 200), (1, 200), (0, 150)]


def test_turns_and_shares():
    f = features.features(tl(ARG), PRINTS)
    assert abs(f["minA"] - 768 / 60) < 0.3
    assert abs(f["minB"] - 500 / 60) < 0.3
    assert abs(f["jB"] - 0.4) < 0.03
    assert abs(f["rebut"] - 2.5) < 0.3


def test_one_advocate_is_refused():
    assert features.features(tl([(0, 600), (2, 60)]), PRINTS) is None


def test_judges_named_by_roster_overlap():
    rg = np.random.default_rng(0)
    v = {k: judges.unit(rg.normal(size=64)) for k in "ABCD"}
    cases = []
    for i in range(12):
        p = list(rg.choice(list("ABCD"), 3, replace=False))
        cases.append((judges.unit(np.array([v[k] + rg.normal(size=64) * 0.02 for k in p] + [rg.normal(size=64)])), p))
    pr = judges.learn(cases)
    assert all(pr[k] @ v[k] > 0.95 for k in "ABCD")
    c, p = cases[0]
    assert judges.assign(c, pr) == p + [None]


def test_outcomes():
    o = rulings.outcome
    assert o("AFFIRMED") == "affirm" and o("VACATED AND REMANDED") == "reverse"
    assert o("AFFIRMED-IN-PART, REVERSED-IN-PART, AND REMANDED") == "partial" and o("DISMISSED") == "dismiss" and o(None) is None


def test_en_banc_and_cross_appeal():
    assert not rulings.en_banc("Before MOORE, Chief Judge, PROST and TARANTO, Circuit Judges.")
    assert rulings.en_banc("Before MOORE, Chief Judge, LOURIE, DYK, PROST and TARANTO, Circuit Judges.")
    assert rulings.panel("Before LOURIE, DYK, and HUGHES, Circuit Judges.") == ["LOURIE", "DYK", "HUGHES"]
    assert rulings.cross_appeal("argued for defendant-cross-appellant.")


def test_link_equal_follow_up():
    ops = [["06/01/2025", "25-1", "PTO", "OPINION", "", "", "a.pdf"], ["12/30/2025", "25-2", "DCT", "OPINION", "", "", "b.pdf"], ["02/01/2025", "25-3", "CFC", "OPINION", "", "", "c.pdf"]]
    a = [dict(date="2025-01-10", num=n, mp3="", name="") for n in ("25-1", "25-2", "25-3", "25-4")]
    c, n = sealed.link(a, ops, dt.date(2025, 1, 1), dt.date(2025, 3, 1))
    assert [(x["num"], x["in_time"]) for x in c] == [("25-1", True), ("25-2", False)]
    assert n == {"not DCT, PTO or ITC": 1, "no origin listed": 1}


def test_auc_and_fit():
    y = np.array([0, 0, 1, 1])
    assert model.auc(y, [1, 2, 3, 4]) == 1 and model.auc(y, [1, 1, 1, 1]) == 0.5
    m = dict(model.fit(np.c_[[0.0, 1, 2, 3]], y), cols=["a"])
    assert model.logit_score(m, dict(a=3)) > model.logit_score(m, dict(a=0))


def test_frozen_files():
    m = model.load("model.json")["models"]["simple3"]
    assert m["cols"] == ["jA", "jB", "minB"] and np.allclose(np.round(m["w"], 2), [-1.11, -0.19, 0.92, 0.75])
    assert model.load("rivals.json")["combined"]["cols"] == ["record", "dur"]


def test_score_runs_on_made_up_cases(tmp_path):
    rg, cases = np.random.default_rng(0), []
    (tmp_path / "timelines").mkdir()
    for i in range(60):
        hot = i % 3 == 0
        c = dict(num=f"25-{i}", date=f"2025-01-{1 + i % 20:02d}", origin="DCT" if i % 2 else "PTO", lag=5 + i, in_time=i != 59, doc="OPINION", disposition="", cls="reverse" if hot else "affirm", panel=["MOORE", "DYK", "CHEN"])
        cases.append(c)
        q = 200 + rg.normal() * 60 if hot else 80 + rg.normal() * 40
        np.savez(tmp_path / "timelines" / f"{c['num']}_{c['date']}.npz", **tl([(0, 500), (2, 90), (0, 200), (1, 200), (3, max(q, 10)), (1, 200), (0, 150)]))
    json.dump(dict(cases=cases, count={}), open(tmp_path / "cases_ruled.json", "w"))
    np.savez(tmp_path / "vp.npz", **PRINTS)
    sealed.step_score(tmp_path, tmp_path, tmp_path / "vp.npz")
    r = json.load(open(tmp_path / "sealed_test.json"))
    assert r["all"]["n"] == 59 and r["all"]["auc"]["model"][0] > 0.8 and r["no_ruling_in_time"]["n"] == 1 and sum(q["n"] for q in r["fifths"]) == 59


def test_forecast_keeps_only_company_against_company():
    k = forecast.company_case
    assert k("Broadcom Corporation v. Netflix, Inc.") and k("Omni MedSci, Inc. v. Apple Inc.")
    for n in ("In Re Gesture Technology Partners, LLC", "Smith v. Apple Inc.", "Nice North America LLC v. ITC", "Vanda Pharmaceuticals Inc. v. US", "Acme Inc. v. Squires", "Acme, LLC v. Jones"):
        assert not k(n)


def test_waiting_raises_the_odds():
    w = model.load("rivals.json")["waiting"]
    assert forecast.waiting_prob(w, -1.0, 40) > model.prob(-1.0)


def test_loose_panel_reads_visiting_judge_panels():
    k = {"MOORE", "CHEN", "REYNA", "STOLL", "CUNNINGHAM", "DYK"}
    assert rulings.loose_panel("PER CURIAM (MOORE, Chief Judge, CHEN, Circuit \nJudge, and BARNETT, Judge1). \nAFFIRMED.", k) == ["CHEN", "MOORE"]
    assert rulings.loose_panel("PER CURIAM (R EYNA , STOLL , and CUNNINGHAM , Cir- \ncuit Judges ). \nAFFIRMED.", k) == ["CUNNINGHAM", "REYNA", "STOLL"]
