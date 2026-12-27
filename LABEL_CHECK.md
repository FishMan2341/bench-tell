# Are the speaker labels right?
Checked on 25 arguments drawn at random: 12 from 2021-24, 13 from 2025-26. A small speech-to-text model (Whisper base.en) wrote out the words. The hand-overs were marked from the words alone and committed before they were compared with the pipeline. The pipeline was not changed afterwards.

## When does each side start?
| | Appellee's turn | Rebuttal |
|---|---|---|
| Hand-overs in the words | 25 | 24 |
| Pipeline found one | 25 | 22 |
| Median gap | 9 s | 11 s |
| Within 30 s | 21 | 19 |
| **Off by more than 30 s, or missing** | **4 of 25 (16%)** | **5 of 24 (21%)** |

The pipeline marks where the earlier turn ends; the words mark where the next speaker starts. Three of the four appellee misses (34 to 68 s) are that gap: a computer being moved, a seating question, a judge calling the next lawyer. I read those passages after seeing the comparison, so treat that as an explanation, not as part of the score.

**The fourth is a real failure.** In 20-2229 three appellants' lawyers spoke one after another. The pipeline took the second for the appellee, 14.6 minutes early. It gave 0.67; the right turns give 0.08. Appeals with several lawyers on one side can be badly wrong.

In the other 24, using the marked times instead of the pipeline's moves the forecast by at most 0.03.

## Is it a judge or a lawyer talking?
Some phrases give the speaker away. Lawyers say "your honor" and "may it please"; judges say "your argument", "please proceed", "we'll hear from".

| | Phrases | Labelled as the wrong side |
|---|---|---|
| Lawyers' phrases | 305 | 8.2% |
| Judges' phrases | 132 | 9.1% |
| 2021-24 | 235 | 8.9% |
| 2025-26 | 202 | 7.9% |
| **All** | **437** | **8.5%** |

Phrases are an imperfect answer key. Many last under a second, near a change of speaker, where a label every 0.32 seconds is weakest, and either side can say some of them. The check cannot say which judge was speaking, and it does not cover long stretches without a telling phrase.

Files: `research/label_marks.csv`, `research/label_check.py`, `results/label_check.json`. Transcripts are not published.
