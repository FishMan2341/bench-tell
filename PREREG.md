# Frozen test, written before any sealed audio or outcome was opened

**Claim.** In a Federal Circuit patent appeal, who talks and for how long tells you whether the appellant will win something, better than anything you can know without telling the voices apart.

**Frozen model.** `simple3` in `benchtell/data/model.json`: judges' share of the talk in the appellant's opening, judges' share in the appellee's turn, and the appellee's minutes. Fitted on 344 appeals argued September 2021 to December 2024. No refitting.

| File | sha256 |
|---|---|
| benchtell/data/model.json | bb8fb441e6c65df3bb11f463d9f69d986089b186b1ff72dc7317b9bdb1a862bc |
| benchtell/data/rivals.json | e78928c8f832772b139328bacf9fc440098231a8deaabd85bb9ac81457c8cd57 |
| voiceprints.npz (kept private) | ae14e32f5e484a8d921a3305391bc68d830f7ceec2859191b1b8e5121f4dd8b0 |

Judges' voice prints also come only from those 2021-2024 recordings. A judge without a print counts as an unknown voice.

## Cases
All of them, so there is no random draw. Every argument dated **2025-01-01 to 2026-03-31** that the court lists under DCT, PTO or ITC (386 before the filters below; decision types not looked at). Processing order is shuffled with seed 0, and nothing is scored until all are done. Filters, applied by code in `benchtell/sealed.py` and `rulings.py`:
- the same recording under several numbers (equal Content-MD5): keep the lowest number
- en banc: the ruling names more than three judges
- cross-appeals, dismissals, unreadable dispositions, and rulings where three judges cannot be read: dropped, as in the exploration data
- no origin listed: dropped and counted

**Outcome.** The first opinion or Rule 36 judgment on or after the argument. The appellant "wins something" if anything is reversed, vacated or remanded.

**Avoiding a bias toward fast rulings.** Affirmances come faster, so recent arguments would be full of them. Every case gets the same 270 days, which is what the last eligible argument has had by today (2026-12-26). In 2021-2024, 98% of rulings came within 270 days. Cases without a ruling by then are left out of the main result, then added back twice: as if all were affirmed, and as if all were won.

## Pass marks (all must hold)
1. AUC of at least **0.70**.
2. AUC above each of three rivals that need no speaker separation, with the lower end of the paired 95% interval above zero:
   - length of the recording
   - case origin plus the three judges' pre-2025 record (712 appeals)
   - both combined in a logistic model fitted on the same 344 appeals. In cross-validation this was the best of the three (0.72)

Intervals: 10,000 bootstrap draws of whole sitting days, seed 20261226. Expected from resampling the exploration cases at a 25% win rate with 300 cases: gain over the combined rival 0.11, standard error 0.03.

## Reported whatever happens, and unable to rescue a failure
District-court cases alone. Cases still undecided 10 days after argument, and district-court cases among those. Patent Office cases alone. Appellee's minutes alone. The original 8-feature model. Forecast against outcome by fifths, and Brier score against the pre-2025 base rate. Recordings where two sides cannot be found: counted, and added back at the median score.

## What was already seen of the sealed period
Names, dates and numbers of the arguments. Counts by origin. The raw listing of rulings, which includes their type, was downloaded with the older years; a total of ruling types pooled over all years 2018-2026 and a few December 2026 rows were printed. No ruling was joined to a sealed argument, and no sealed recording was opened.

## If a bug appears
Fix it, say so in RESULT.md, and report both numbers.

## Forward test, only if this passes
`benchtell/forecast.py` scores arguments heard but undecided: district-court or Patent Office appeals, a company on each side, no government party, open for at most a year. It uses the frozen model without a panel list (on 343 exploration cases this gave the same AUC, and scores correlated at 0.999). It adds a frozen correction for how long the court has taken. Judge it with AUC once 80% of the listed cases are decided, or on 2027-09-30, whichever is first. Settled or dismissed cases drop out.
