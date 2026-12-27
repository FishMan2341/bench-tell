# Bench Tell

Guess how a patent appeal will be decided without hearing a word.

![Two court arguments drawn as lines of coloured bars, one minute to a line. In the shorter one the ruling stood. In the longer one it was reversed.](site/share.png)

These are two real arguments between Home Depot and Lynk Labs, heard on the same day by the same three judges. Black is the judges talking, blue is the lawyer for the side that appealed (the appellant), and amber is the lawyer for the side that won before (the appellee).

If the judges let the appellee sit down early, the ruling usually stands. If they keep the appellee standing, the ruling is in danger. Bench Tell measures this from the sound of the recording alone, with no transcript.

## Result

The model was fixed and published to this repository, then scored once on 254 appeals argued from January 2025 to March 2026 that it had never seen. Given one case the appellant won something in and one it lost, it ranks them correctly **82% of the time** (AUC 0.820, 95% interval [0.757, 0.879]).

| Method | Score |
|---|---|
| Bench Tell | 0.820 |
| Stopwatch on the appellee only | 0.793 |
| Argument length, origin of the case and the judges' records | 0.751 |
| A coin | 0.5 |

In the fifth of cases it scored highest, the appellant won something in 30 of 50. In the lowest fifth, 2 of 51.

## Limits

- **A stopwatch does nearly as well.** The model's gain over timing the appellee is 0.028 [−0.012, 0.071], which could be nothing.
- **District courts are unproven.** Over all 254 cases it beats the best method that skips telling voices apart by 0.070 [0.015, 0.130]. For the 97 from district courts alone, the gain is 0.074 [−0.019, 0.175].
- **It mishears who is speaking.** In 25 arguments checked against the words, 8.5% of 437 telltale phrases were on the wrong side. With several lawyers on one side it can get the whole case wrong ([LABEL_CHECK.md](LABEL_CHECK.md)).
- **"Wins something" includes partial wins.** Any part of the ruling reversed, vacated or sent back counts.
- **72 arguments were left out because the panel could not be read**, most of them with a visiting judge. An amendment written before any score puts them back: 0.818 [0.764, 0.867] on 322 appeals ([AMENDMENTS.md](AMENDMENTS.md)).
- **The effect itself is old news.** Studies of the US Supreme Court have counted questions and words (Epstein, Landes and Posner 2010; Johnson and others 2009) and measured vocal pitch (Dietrich, Enos and Sen 2019). [Christine Venter (2017)](https://scholarship.law.nd.edu/law_faculty_scholarship/1331/) counted questions by hand in 100 Seventh Circuit arguments, and the side asked more usually lost. We found no earlier version that works at the Federal Circuit from sound alone and is tested on arguments it had not heard.

No litigation funder, patent counsel or insurer has been asked whether they would use this.

## Live forecast

On 27 December 2026 the model put a dated probability on 46 appeals it took to be undecided. It is an experiment. 38 are company-against-company patent appeals, and the site shows those with who appealed (1 of them is inferred from the argument, the rest are confirmed). The other 8 stay in [research/forecast_parties.csv](research/forecast_parties.csv) with the reason: 5 had already been closed by a court order that the filter missed, and 3 are not about patents. In 6 of the 38, the pipeline probably split the two sides wrongly. No probability has been changed. See [FORECAST.md](FORECAST.md).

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

The first command reads the court's public list of rulings and writes `results/forecast_outcomes.csv`. It never touches a probability. If it cannot read a ruling it says `read by hand`; correct the row, put `yes` in `by_hand`, and later runs will leave it alone.

To see the site, run `python -m http.server -d site` and open http://localhost:8000.

## Reproduce

Every number on the site and in this file is written by `sitegen/build.py` from `results/`. The tests fail if either is out of date.

1. The court's public MP3 is streamed. Audio stays in memory and is not saved.
2. Speech is found and voices are sampled. A judge is the voice that recurs in the cases whose panel lists that judge.
3. Every 0.32 seconds gets a label, and each side's turn is measured.

The judges' voice prints are not published because they are biometric data. `benchtell/judges.py` learns them again from public recordings.

| File | What it holds |
|---|---|
| [PREREG.md](PREREG.md) | The test, written before the data was opened |
| [RESULT.md](RESULT.md) | Every number, including the weak ones |
| [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md) | Everything tried, including what failed |
| `results/` | Scores by case, forecasts and outcomes |
| `site/` | The site, plain HTML, CSS and JavaScript |

## Sources

Recordings, calendars and rulings: [US Court of Appeals for the Federal Circuit](https://www.cafc.uscourts.gov/home/oral-argument/listen-to-oral-arguments/), which has no part in this. Speech detection: [Silero VAD](https://github.com/snakers4/silero-vad) (MIT). Voice prints: WeSpeaker CAM++ trained on VoxCeleb ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), in the ONNX build from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). Both models are downloaded at run time. Fonts: Courier Prime and Public Sans (SIL Open Font License). Code: MIT.

AI agents did the research and coding. This is not legal or investment advice.
