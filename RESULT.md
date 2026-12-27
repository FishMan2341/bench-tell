# Result: pass
Run once on 2026-12-26, after the freeze (tag `test-freeze`). The model, rivals and features are unchanged since that tag.

**254 patent-type appeals argued January 2025 to March 2026. The appellant won something in 64.**

| Mark | Needed | Got | |
|---|---|---|---|
| Model AUC | 0.70 or more | **0.82** [0.76, 0.88] | pass |
| Gain over length + origin + judges' record | interval above 0 | +0.07 [+0.015, +0.130] | pass |
| Gain over length alone | interval above 0 | +0.07 [+0.019, +0.129] | pass |
| Gain over origin + judges' record | interval above 0 | +0.18 [+0.092, +0.269] | pass |

AUC is the chance that the model ranks a case the appellant won above one it lost. 0.50 is a coin flip.

## Promised either way
| Cases | n | Model | Best rival | Gain over best rival | Appellee's minutes alone |
|---|---|---|---|---|---|
| All | 254 | 0.82 [0.76, 0.88] | 0.75 | +0.07 [+0.02, +0.13] | 0.79 |
| District court | 97 | 0.83 [0.75, 0.90] | 0.76 | +0.07 [-0.02, +0.18] | 0.80 |
| Patent Office | 150 | 0.82 [0.72, 0.91] | 0.72 | +0.09 [-0.01, +0.20] | 0.78 |
| Undecided 10 days after argument | 187 | 0.78 [0.70, 0.85] | 0.69 | +0.09 [+0.02, +0.17] | 0.73 |
| District court, undecided after 10 days | 86 | 0.81 [0.72, 0.89] | 0.74 | +0.08 [-0.03, +0.18] | 0.77 |

**The three-number model does not clearly beat one number.** Timing the appellee's turn alone scores 0.79; the model's gain over it is +0.03 [-0.01, +0.07]. That clock still needs the voices told apart, but most of what matters is how long the judges keep the appellee standing.

District-court cases came out much better than in the exploration data (0.83 against 0.69). Neither number is precise, and the gain over the best rival is not significant in district-court cases on their own.

| Fifth of cases, by forecast | Forecast | Appellant won something |
|---|---|---|
| Lowest | 4% | 4% (2 of 51) |
| 2 | 9% | 4% (2 of 51) |
| 3 | 16% | 22% (11 of 51) |
| 4 | 33% | 37% (19 of 51) |
| Highest | 60% | 60% (30 of 50) |

Brier score 0.144, against 0.189 for always quoting the pre-2025 base rate (lower is better).

The original 8-feature model scored 0.79 [0.72, 0.85].

## What was left out
386 arguments were listed under DCT, PTO or ITC. Removed by rule: 72 where three circuit judges could not be read, 37 cross-appeals, 10 dismissals, 1 en banc, 1 unreadable disposition. Of the other 265:
- 4 had no ruling within 270 days. Counting them all as affirmed gives 0.81; all as won, 0.82.
- 7 recordings did not split into two sides. Put back at the median score: 0.82.

Another 5 arguments had no origin listed. No recording appeared twice, by checksum or by comparing timelines.

## With the 72 cases put back (Amendment 1)
Written down before any score was seen; see [AMENDMENTS.md](AMENDMENTS.md). On 322 cases the model scores 0.82 [0.76, 0.87], and beats the best rival by +0.06 [+0.01, +0.12]. District court: 0.81 [0.74, 0.87] on 134 cases.

## Found by an audit after the test: 10 trademark appeals
The registered filter took every appeal listed under the Patent Office, and that office also decides trademarks. 10 of the 254 cases (14 of the 333 with the visiting-judge cases, 12 of them scorable) come from the Trademark Trial and Appeal Board. 17 of the 344 fitting cases do too. This check was not registered.

| | n | Model | Best rival | Gain over best rival | Appellee's minutes alone |
|---|---|---|---|---|---|
| As registered | 254 | 0.82 [0.76, 0.88] | 0.75 | +0.07 [+0.02, +0.13] | 0.79 |
| Without trademark appeals | 244 | 0.83 [0.76, 0.89] | 0.78 | +0.05 [-0.01, +0.11] | 0.81 |
| The same, with visiting judges | 310 | 0.83 [0.77, 0.88] | 0.78 | +0.05 [0.00, +0.10] | 0.81 |

**The score holds. The gain over the best rival does not clearly hold:** without the trademark appeals its interval includes zero. The registered marks still decide pass or fail, but this is the more cautious reading. Files: `research/trademark.py`, `results/without_trademarks.json`.

The same audit read all 333 rulings again with separate code and found no wrong label, and rebuilt the turns from the saved timelines with a different method (score 0.82).

Files: `results/sealed_test.json`, `results/sealed_cases.csv`, and the `_plus_visiting` versions.
