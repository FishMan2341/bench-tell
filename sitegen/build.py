"""Build site/index.html and README.md from the results files. Every number on the page comes through here.

python sitegen/build.py          write both
python sitegen/build.py --check  fail if either is out of date
python sitegen/build.py --share  also write work/share.html; a 1200 x 627 screenshot of it is site/share.png"""
import csv, datetime as dt, html, json, math, re, statistics, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
COURT = "https://www.cafc.uscourts.gov"
REPO = "https://github.com/FishMan2341/bench-tell"
rows = lambda p: list(csv.DictReader(open(R / p, encoding="utf8")))
load = lambda p: json.load(open(R / p, encoding="utf8"))
esc = html.escape


def day(s, year=True):
    d = dt.date.fromisoformat(s)
    return f"{d.day} {d:%B}" + (f" {d.year}" if year else "")


def pct(x):
    return f"{100 * x:.0f}%"


def f3(x):
    return f"{x:.3f}".replace("-", "\u2212")


def span(v):
    return f"[{f3(v[1])}, {f3(v[2])}]"


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def plot(lo, hi, dot, a, b, mark=None, cls=""):
    """One row of a dot-and-interval chart, in percent of the axis from a to b."""
    x = lambda v: f"{100 * (v - a) / (b - a):.2f}%"
    m = f'<i class="mark" style="left:{x(mark)}"></i>' if mark is not None else ""
    return f'<div class="plot {cls}" aria-hidden="true"><i class="ci" style="left:{x(lo)};width:{100 * (hi - lo) / (b - a):.2f}%"></i>{m}<i class="dot" style="left:{x(dot)}"></i></div>'


def paths(case, line=60):
    """The argument as one SVG path per role, in units of seconds by lines."""
    d, t = {1: [], 2: [], 3: []}, 0.0
    for role, n in case["runs"]:
        end = t + n * case["step"]
        while role and t < end - 1e-6:
            row = int(t / line + 1e-9)
            stop = min(end, (row + 1) * line)
            d[role].append(f"M{t - row * line:.2f} {row}h{stop - t:.2f}v.66h-{stop - t:.2f}z")
            t = stop
        t = end
    return {k: "".join(v) for k, v in d.items()}


def sheet(c):
    """One argument for the share picture."""
    d = paths(c)
    long = (c["rebuttal"] - c["change"]) * c["step"] / 60
    return (f'<figure><div class="sheet"><svg viewBox="0 0 60 45" preserveAspectRatio="none"><path class="fj" d="{d[1]}"/><path class="fa" d="{d[2]}"/><path class="fe" d="{d[3]}"/></svg></div>'
            f'<figcaption><b>{"Ruling reversed" if c["won"] else "Ruling stood"}</b>{c["appellee"]} up for {long:.0f} minutes</figcaption></figure>')


def values():
    T, V = load("results/sealed_test.json"), load("results/sealed_test_plus_visiting.json")
    L, FJ = load("results/label_check.json"), load("results/forecast_2026-12-27.json")
    A, G = T["all"]["auc"], T["all"]["model_minus"]
    who = {r["appeal"]: r for r in rows("research/forecast_parties.csv")}
    done = {r["appeal"]: r for r in rows("results/forecast_outcomes.csv")}
    F = rows("results/forecast_2026-12-27.csv")
    S = [r for r in rows("results/sealed_cases.csv") if r["scored"] == "True" and r["in_time"] == "True"]
    assert len(S) == T["all"]["n"] and sum(int(r["y"]) for r in S) == T["all"]["appellant_wins"]
    base = T["all"]["appellant_wins"] / T["all"]["n"]

    names = ["Lowest", "Second", "Third", "Fourth", "Highest"]
    fifths = ""
    for nm, q in zip(names, T["fifths"]):
        lo, hi = wilson(q["wins"], q["n"])
        fifths += (f'<tr><th scope="row">{nm}</th><td class="num">{pct(q["forecast"])}</td><td class="pl">{plot(lo, hi, q["happened"], 0, 1, q["forecast"])}</td>'
                   f'<td class="num"><b>{pct(q["happened"])}</b></td><td class="num sub">{q["wins"]} of {q["n"]}</td><td class="num sub">{pct(lo)} to {pct(hi)}</td></tr>\n')
    label = {"model": "Bench Tell", "minB": "Stopwatch on the appellee only", "combined": "Argument length, origin of the case and the judges' records", "length": "Argument length only", "record": "Origin and the judges' records"}
    rivals = ""
    for k in sorted(label, key=lambda k: -A[k][0]):
        rivals += (f'<tr{" class=us" if k == "model" else ""}><th scope="row">{label[k]}</th><td class="pl">{plot(A[k][1], A[k][2], A[k][0], .5, 1, cls="us" if k == "model" else "")}</td>'
                   f'<td class="num"><b>{f3(A[k][0])}</b></td><td class="num sub">{f3(A[k][1])} to {f3(A[k][2])}</td></tr>\n')

    shown = [r for r in F if who[r["appeal"]]["shown"] == "yes"]
    split = [w for w in who.values() if w["shown"] == "yes" and w["change_of_sides_words_s"]]
    few = [w for w in who.values() if w["shown"] == "yes" and int(w["judges_recognised"]) < 3]
    table = ""
    for i, r in enumerate(shown):
        w, o, p = who[r["appeal"]], done[r["appeal"]], float(r["p_appellant_wins_something"])
        notes = []
        if w["change_of_sides_words_s"]:
            late = (int(w["change_of_sides_words_s"]) - int(w["change_of_sides_pipeline_s"])) / 60
            notes.append(f"Sides likely split wrongly: the appellee's side started {late:.0f} minutes later than counted.")
        if int(w["judges_recognised"]) < 3:
            notes.append(f"Only {w['judges_recognised']} of 3 judges recognised.")
        if w["heard_or_read"].startswith("inferred"):
            notes.append("Who appealed is inferred from the argument, not stated.")
        out = "Not ruled yet" if o["status"] == "waiting" else esc(f"{(o['disposition'] or o['status']).capitalize()}, {day(o['date'])}")
        d = dt.date.fromisoformat(r["argued"])
        table += (f'<tr{" class=more" if i >= 12 else ""} data-p="{p}" data-d="{r["argued"]}" data-n="{esc(w["appellant"].lower())}">'
                  f'<th scope="row"><b>{esc(w["appellant"])}</b> <span>against {esc(w["appellee"])}</span>' + (f'<small>{" ".join(notes)}</small>' if notes else "") + "</th>"
                  f'<td class="arg"><a href="{COURT}/oral-arguments/{r["appeal"]}_{d:%m%d%Y}.mp3" aria-label="{d.day} {d:%b}, recording of {r["appeal"]}">{d.day} {d:%b}</a> <span>{r["appeal"]}</span></td><td class="from">{w["came_from"].capitalize()}</td>'
                  f'<td class="ch"><b>{pct(p)}</b><i aria-hidden="true"><i style="width:{100 * p:.1f}%"></i></i></td><td class="out">{out}</td></tr>\n')

    info, cases = load("sitegen/replay_cases.json"), load("results/replays.json")
    for c in cases:
        c |= info[c["appeal"]]
        c["audio"], c["ruling"] = COURT + c["audio"], COURT + "/" + c["ruling"]
        c["argued_text"] = day(c["argued"])
        c["says"] = re.sub(r" \d+ [A-Z].*", "", c["disposition"]).capitalize()
    first, d1 = cases[0], paths(cases[0])
    ruled = [int(r["lag"]) for r in S]
    late = T["undecided_after_10_days"]
    P = L["phrases_by_period"]
    both = (P["both counsel"], P["both judge"])
    phrases = sum(b["n"] for b in both)
    wrong = sum(b["n"] * b["error"] for b in both) / phrases
    closed = [w for w in who.values() if w["why_not_shown"].startswith("already closed")]
    v = dict(
        n=T["all"]["n"], wins=T["all"]["appellant_wins"], base=pct(base), base_raw=f"{base:.4f}",
        auc=f3(A["model"][0]), auc_ci=span(A["model"]), auc_pct=pct(A["model"][0]), auc_lo=pct(A["model"][1]), auc_hi=pct(A["model"][2]),
        watch=f3(A["minB"][0]), watch_gain=f3(G["minB"][0]), watch_ci=span(G["minB"]), rival=f3(A["combined"][0]), rival_pct=pct(A["combined"][0]), rival_gain=f3(G["combined"][0]), rival_ci=span(G["combined"]),
        dc_n=T["district_court"]["n"], dc_gain=f3(T["district_court"]["model_minus"]["combined"][0]), dc_ci=span(T["district_court"]["model_minus"]["combined"]),
        late_n=late["n"], late_auc=f3(late["auc"]["model"][0]), late_ci=span(late["auc"]["model"]), median_days=f"{statistics.median(ruled):.0f}",
        fifths=fifths, rivals=rivals, forecast=table, shown=len(shown), listed=len(F), hidden=len(F) - len(shown), rest=len(shown) - 12, closed=len(closed), offtopic=len(F) - len(shown) - len(closed),
        inferred=sum(w["heard_or_read"].startswith("inferred") for w in who.values() if w["shown"] == "yes"), first_p=pct(first["p"]), first_says=first["says"], split=len(split), few=len(few), made=day(FJ["made_utc"][:10]), decided=sum(done[r["appeal"]]["status"] == "ruled" for r in shown),
        phrases=phrases, wrong=f"{100 * wrong:.1f}%", checked=len(L["handovers"]), visiting=T["counts"]["panel unreadable"], v_n=V["all"]["n"], v_auc=f3(V["all"]["auc"]["model"][0]), v_ci=span(V["all"]["auc"]["model"]),
        low=pct(T["fifths"][0]["happened"]), high=pct(T["fifths"][4]["happened"]), low_k=T["fifths"][0]["wins"], low_n=T["fifths"][0]["n"], high_k=T["fifths"][4]["wins"], high_n=T["fifths"][4]["n"],
        judge_path=d1[1], appellant_path=d1[2], appellee_path=d1[3], first_from=esc(first["from"]),
        cases=json.dumps([{k: c[k] for k in ("appeal", "button", "appellant", "appellee", "from", "argued_text", "ruled_after_days", "says", "won", "p", "step", "change", "rebuttal", "audio", "ruling", "runs")} for c in cases], separators=(",", ":")).replace("</", "<\\/"),
        sheets="".join(sheet(c) for c in sorted(cases[:2], key=lambda c: c["won"])), repo=REPO, court=COURT)
    return {k: str(x) for k, x in v.items()}


def fill(name, v):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]], (R / "sitegen" / name).read_text(encoding="utf8"))


def render():
    v = values()
    return {R / "site/index.html": fill("index.template.html", v), R / "README.md": fill("README.template.md", v)}


if __name__ == "__main__":
    stale = []
    for path, text in render().items():
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf8") != text:
                stale.append(path.name)
        else:
            path.write_text(text, encoding="utf8", newline="\n")
    if "--share" in sys.argv:
        (R / "work").mkdir(exist_ok=True)
        (R / "work/share.html").write_text(fill("share.template.html", values()), encoding="utf8", newline="\n")
    if stale:
        sys.exit("out of date: " + ", ".join(stale) + ". Run python sitegen/build.py")
