# Research ledger
Everything tried in this lane, failures included. All exploration used arguments from September 2021 to December 2024.

This idea is one of several scouted in the same round, and it follows five earlier rounds of other projects. It was picked because it looked strong here, so its exploration numbers are flattered by selection. The sealed test is the number to trust.

## Looks at the outcomes
| Step | Cases | Result |
|---|---|---|
| Metadata only: origin | 712 | AUC 0.56 |
| Metadata only: origin plus judges' record | 712 | 0.63 |
| Look 1: 8 features written down in advance | 153 | 0.77 |
| Look 1: 19 single features | 153 | best: judges' share of the appellee's turn 0.80, judge turns per minute 0.81 |
| Froze three models after look 1, scored once on cases not yet processed | 186 | 8 features 0.74, one feature 0.74, three features 0.80 |
| All cases, 8 features | 343 | 0.76 |
| All cases, 3 features (chosen after look 1) | 344 | 0.82 |
| Combined rival, no speaker separation | 344 | 0.72 |
| Outcomes shuffled within sitting day, 300 times | 344 | mean 0.61, highest 0.69 |

## Single features, 343 cases (0.50 is useless; below 0.50 means it points the other way)
| Feature | AUC |
|---|---|
| Judges' share of the appellee's turn | 0.77 |
| Appellee's minutes | 0.76 |
| Judge turns per minute, appellee | 0.76 |
| Length of argument | 0.71 |
| Appellee's minutes over appellant's | 0.71 |
| Judges' share, appellant minus appellee (the planned lead feature) | 0.29 |
| Judge turns per minute, appellant minus appellee | 0.30 |
| Time to first question, appellee | 0.36 |
| Judges speaking, appellant minus appellee | 0.37 |
| Longest uninterrupted run, gap | 0.59 |
| Time to first question, gap | 0.58 |
| Judges' share of the appellant's opening | 0.58 |
| Appellant's opening minutes | 0.57 |
| Pause after a judge stops, gap | 0.41 |
| Silence, appellant / appellee | 0.40 / 0.44 |
| Time to first question, appellant | 0.45 |
| Judge turns per minute, appellant | 0.54 |
| Rebuttal minutes | 0.50 |
| No rebuttal | 0.51 |
| Number of advocates | 0.50 |

## Weak spots found
- District-court appeals: 0.69 [0.59, 0.79]. Still open after 10 days: 0.65 [0.52, 0.77].
- Patent Office appeals: 0.88 [0.83, 0.92].

## Methods dropped
- CourtListener's API: needs an account.
- Speaker embeddings every half second: too slow without a graphics card. Replaced by sparse embeddings plus a small classifier trained on each recording.
- A separate waiting-time correction past 90 days: 98 cases, too few.
- Never tried: pitch, overlap, transcripts, judge-by-judge baselines.

## Correction
The scouting report said 22-1253 was part of the en banc LKQ v. GM argument. It is an ordinary three-judge case. Only 21-2348 was en banc; it is in the fitting data and stayed there, because the model was already frozen.

## The sealed test, 26 December 2026
- Scored once after the freeze: 0.82 on 254 cases. Every mark passed. See RESULT.md.
- Before any score, 72 cases turned out to be dropped because a visiting judge sat. The registered test stayed as written and a second result with them put back was added (AMENDMENTS.md): 0.82 on 322.
- 132 of 386 recordings carry no checksum, so the duplicate check could not cover them. Comparing the finished timelines found no duplicates.
- Appellee's minutes alone: 0.79. The other two numbers add little that can be proved.

## Speaker labels, checked afterwards
- 25 arguments against speech-to-text. Appellee's start more than 30 s off in 4 of 25, rebuttal off or missing in 5 of 24, telling phrases on the wrong side 8.5% of the time. See LABEL_CHECK.md.
- Found: with several appellants, the second lawyer can be taken for the appellee. Not fixed, because the model is frozen.
- Local transcription was too slow and starved the main run. It moved to GitHub's runners; the first two runs there failed on an audio library, the third worked.

## Forecasts
- Judges are recognised without the panel list, since undecided cases have none. On 343 earlier cases this changed nothing: same AUC (0.83), scores correlate 0.999.
- Undecided recordings were processed on the laptop, not on GitHub: the timelines hold voice centres and scoring needs the private voice prints.
- Checked afterwards who appealed in all 46. 7 were already over: 5 closed by order, and 2 decided under the number of a joined appeal, which an audit found. 3 are not patent appeals. 5 of the remaining 36 look mis-split between the sides. The probabilities stand. See FORECAST.md.
- The transcripts used for that check are not published. The court says the recording is the only record.

## Independent audit, 27 December 2026
- 10 of the 254 test cases are trademark appeals. Without them the score is 0.83 and the gain over the best rival is no longer clear. See RESULT.md.
- No wrong outcome label in 333 rulings read again.

## Prior work read
- Venter 2017 (Seventh Circuit, 100 arguments, hand counts) shows the basic effect outside the Supreme Court. Any claim to have discovered it would be wrong.
- One Arizona-hosted journal blocks automated readers and was not read.
