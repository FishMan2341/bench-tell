# Forecasts made 27 December 2026
Made at 05:14 UTC (00:14 in Washington), with rulings published up to 23 December 2026. 46 appeals argued but not decided. Table: `results/forecast_2026-12-27.csv`, with its SHA-256 in the `.json` next to it.

The model expects the appellant to win something in about 15 of the 46. It puts 12 above one half.

`p_appellant_wins_something` is the forecast to judge. It allows for how long the court has already taken. `p_on_argument_day` is the frozen model alone.

## Correction, later on 27 December 2026
The opening and the change of sides of each argument were transcribed by machine and read to see who appealed, and the court's calendar and orders were checked where they exist. An independent audit then searched the court's rulings since April for the 46 appeal numbers. No probability was changed. Row by row: `research/forecast_parties.csv`.

- **7 of the 46 were already over when the forecast was made.** They are not forecasts, and they drop out of the scoring.
  - 5 had been closed by a court order: 24-2203, 24-2281, 24-2330, 25-1037 and 25-1936. The pipeline looked only for opinions and Rule 36 judgments.
  - 2 had been decided in an opinion filed under the number of a joined appeal. 25-1377 (Intel v. BeSang) was affirmed on 30 October 2026 under 25-1320. 23-2298 (VLSI v. Patent Quality Assurance) was affirmed in part and dismissed in part on 3 December 2026 under 23-2158. The pipeline looked only under each appeal's own number. `benchtell outcomes` now checks joined appeals too.
- **3 are not about patents:** 25-1645 and 25-2052 are trademark appeals, and 25-1713 is about legal fees in a trade-secret case. The registered rule still counts them, so they stay in the scoring, but the site does not show them.
- **36 remain.** Who appealed is confirmed for all of them from the recording, the calendar or an order.
- **5 of the 36 were probably split wrongly between the two sides:** 25-1355, 25-1875, 26-1581, 25-1840 and 25-1659. The site lists them apart from the other 31. They stay in the scoring.

To fill in rulings as they arrive, run `python -m benchtell outcomes` and then `python sitegen/build.py`. Outcomes go to `results/forecast_outcomes.csv`.

## Read this before using the table
- **"Appellant" means whoever argued first, which may not be the first name in the caption.** The court often keeps the trial caption. The forecast table does not say which company appealed; `research/forecast_parties.csv` does.
- **Some may not be patent cases.** The court lists an appeal's origin only when it rules. For 39 of the 46 the table says "DCT or PTO", and a few of those could be trademark or other appeals. The test had the same district-court and Patent Office mix.
- **Cross-appeals cannot be spotted yet.** The test left them out.
- **25-1355 (Heron v. Fresenius) is suspect.** The pipeline gave the first speaker 2 of 30 minutes, which looks like the failure described in [LABEL_CHECK.md](LABEL_CHECK.md). The score stands as the frozen model gave it.
- **In 17 of the 46, fewer than three judges' voices were recognised.** A judge who is missed may be counted as a lawyer. On earlier cases the same method missed about one judge in seven.
- The three Nuhn v. Bazooka-Farmstar appeals, and others between the same companies, may be decided together.

## Left out
37 were not company against company: private individuals, governments and others. 4 had been open for more than a year, 3 had a same-named companion already decided, and 2 came from elsewhere. In 1 (25-1702, Finjan v. Palo Alto Networks) two sides could not be found in the recording.

## How it will be judged
By AUC, once 80% of the listed cases are decided or on 30 September 2027, whichever comes first. Settled or dismissed cases drop out. This was fixed in [PREREG.md](PREREG.md).

Not legal or investment advice.
