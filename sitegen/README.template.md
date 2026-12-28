# Bench Tell

**{{line}}**

![{{share_alt}}](site/share.png)

In a patent fight, one side wins first. The other side can then ask a higher court to undo that win, and three judges question both lawyers. When those judges keep the winner up for a long time, the win is more often undone, fully or partly.

Bench Tell measures this from the court's own recordings, on {{n}} cases it had never heard. It is mostly a stopwatch: shown one win that fell and one that stood, it picks the right one {{auc_pct}} of the time, and just timing the winner gets {{watch_pct}}.

**[See the short version](https://fishman2341.github.io/bench-tell/)** or [all the details](https://fishman2341.github.io/bench-tell/details/).

## How it works

The court is the US Court of Appeals for the Federal Circuit. The side that appealed is the appellant, and the side that won before is the appellee. If the judges let the appellee sit down early, the ruling usually stands. If they keep the appellee standing, the ruling is in danger. Bench Tell hears this in the sound of the recording alone, with no transcript.

The site's story is two real arguments between Home Depot and Lynk Labs, heard on the same day by the same three judges. The details page draws both of them minute by minute.

## Result

The model uses three numbers: how long the appellee's turn lasts, and how much of the talking the judges do in each side's turn. A turn includes the judges' questions.

The model was fixed and committed to this repository, which was private at the time, then scored once on {{n}} appeals argued from January 2025 to March 2026 that it had never seen. Given one case the appellant won something in and one it lost, it ranks them correctly **{{auc_pct}} of the time** (AUC {{auc}}, 95% interval {{auc_ci}}).

| Method | Score |
|---|---|
| Bench Tell | {{auc}} |
| Stopwatch on the appellee only | {{watch}} |
| Argument length, origin of the case and the judges' records | {{rival}} |
| A coin | 0.5 |

In the fifth of cases it scored highest, the appellant won something in {{high_k}} of {{high_n}}. In the lowest fifth, {{low_k}} of {{low_n}}.

## Limits

- **A stopwatch does nearly as well.** The model's gain over timing the appellee is {{watch_gain}} {{watch_ci}}, which could be nothing.
- **{{tm}} of the {{n}} are trademark appeals.** The registered filter took everything from the Patent Office, which also decides trademarks. An audit found this after the test. On the other {{pat_n}} the score is {{pat_auc}} {{pat_ci}}.
- **Its edge over the basic facts is not settled.** Over all {{n}} cases it beats the best method that skips telling voices apart by {{rival_gain}} {{rival_ci}}, which passed the registered mark. Without the trademark appeals the gain is {{pat_gain}} {{pat_gain_ci}}. For the {{dc_n}} from district courts alone it is {{dc_gain}} {{dc_ci}}. Both of those could be nothing.
- **Quick rulings are the easy ones.** Among the {{late_n}} appeals still undecided ten days after argument it scores {{late_auc}} {{late_ci}}.
- **It mishears who is speaking.** In {{checked}} arguments checked against the words, {{wrong}} of {{phrases}} telltale phrases were on the wrong side. With several lawyers on one side it can get the whole case wrong ([LABEL_CHECK.md](LABEL_CHECK.md)). In the two Home Depot and Lynk Labs arguments, its length for the appellee's turn was off by 24 and 7 seconds when checked by transcript.
- **"Wins something" includes partial wins.** Any part of the ruling reversed, vacated or sent back counts.
- **{{visiting}} arguments were left out because the panel could not be read**, most of them with a visiting judge. An amendment written before any score puts them back: {{v_auc}} {{v_ci}} on {{v_n}} appeals ([AMENDMENTS.md](AMENDMENTS.md)).
- **The effect itself is old news.** Studies of the US Supreme Court have counted questions and words (Epstein, Landes and Posner 2010; Johnson and others 2009) and measured vocal pitch (Dietrich, Enos and Sen 2019). [Christine Venter (2017)](https://scholarship.law.nd.edu/law_faculty_scholarship/1331/) counted questions by hand in 100 Seventh Circuit arguments, and the side asked more usually lost. We found no earlier version that works at the Federal Circuit from sound alone and is tested on arguments it had not heard.

No litigation funder, patent counsel or insurer has been asked whether they would use this.

## Live forecast

On {{made}} the model put a dated probability on {{listed}} appeals it took to be undecided. It is an experiment, and no probability has been changed since. Checking the list afterwards sorted it into three groups:

- **{{shown}} are on the site**, each with who appealed.
- **{{apart}} are set aside on the site**, because the pipeline probably mixed up the two sides.
- **{{hidden}} are left out.** {{closed}} were already over when the forecast was made ({{closed_order}} closed by a court order, {{closed_joined}} decided under the number of a joined appeal), and {{offtopic}} are not about patents.

Every row and its reason is in [research/forecast_parties.csv](research/forecast_parties.csv). See [FORECAST.md](FORECAST.md).

## Use

Needs Python 3.11 or newer. Reading new recordings also needs ffmpeg.

```
pip install -e .[test]
pytest
```

When the court rules, fill in the outcomes and rebuild the site and this page:

```
python -m benchtell outcomes
python sitegen/build.py
```

The first command reads the court's public list of rulings and writes `results/forecast_outcomes.csv`. It never touches a probability. It also opens rulings on related cases, because the court files one ruling on joined appeals under a single number. If it cannot read a ruling it says `read by hand`; correct the row, put `yes` in `by_hand`, and later runs will leave it alone.

To see the site, run `python -m http.server -d site` and open http://localhost:8000.

## Reproduce

Every number on the site and in this file is written by `sitegen/build.py` from `results/`. The tests fail if anything is out of date.

1. The court's public MP3 is streamed. Audio stays in memory and is not saved.
2. Speech is found and voices are sampled. A judge is the voice that recurs in the cases whose panel lists that judge.
3. Every 0.32 seconds gets a label, and each side's turn is measured.

The judges' voice prints are not published because they are biometric data. `benchtell/judges.py` learns them again from public recordings.

`benchtell/data/rivals.json` holds the past reversal rates that the comparison methods need, by judge and by origin. They are inputs to a baseline, not a ranking of judges.

| File | What it holds |
|---|---|
| [PREREG.md](PREREG.md) | The test, written before the data was opened |
| [RESULT.md](RESULT.md) | Every number, including the weak ones |
| [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md) | Everything tried, including what failed |
| `results/` | Scores by case, forecasts and outcomes |
| `site/` | The site, plain HTML, CSS and JavaScript: the short page, and the full one in `site/details/` |
| [site/img/SOURCE.md](site/img/SOURCE.md) | Where the photograph comes from |

## Sources

Recordings, calendars and rulings: [US Court of Appeals for the Federal Circuit]({{court}}/home/oral-argument/listen-to-oral-arguments/), which has no part in this. Speech detection: [Silero VAD](https://github.com/snakers4/silero-vad) (MIT). Voice prints: WeSpeaker CAM++ trained on VoxCeleb ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), in the ONNX build from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). Both models are downloaded at run time. Photograph: the court's own courtroom, by Carol M. Highsmith, Library of Congress, no known restrictions on publication ([source](site/img/SOURCE.md)). Fonts: Courier Prime and Public Sans (SIL Open Font License). Code: MIT.

AI agents did the research and coding. This is not legal or investment advice.
