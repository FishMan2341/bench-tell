# Bench Tell
You can hear who is about to lose a patent appeal without understanding a word. If the judges let the side that won below sit down early, it is probably over. If they keep grilling it, the ruling is in danger.

This tool listens to argument recordings from the US Court of Appeals for the Federal Circuit, works out who is speaking, and scores how likely the appellant is to win something.

**It passed its test.** The model was frozen and published to this repository, then scored once on 254 arguments from January 2025 to March 2026. Take one case the appellant won and one it lost: the model ranks them correctly 82% of the time [76%, 88%]. A rival that uses argument length, the origin of the case and the judges' records manages 75%.

- [RESULT.md](RESULT.md): every number, including the weak ones. Timing the appellee's turn alone gets 79%, and the model does not clearly beat that.
- [PREREG.md](PREREG.md): the test as written before the data was opened. [AMENDMENTS.md](AMENDMENTS.md): one addition, made before any score.
- [LABEL_CHECK.md](LABEL_CHECK.md): how often it mistakes who is speaking.
- [FORECAST.md](FORECAST.md): dated forecasts for 46 company-against-company appeals, mostly patent, that were argued but not decided on 27 December 2026.
- [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md): everything tried, including what failed.

## What is new, and what is not
That judges press the side about to lose is well known. Studies of the US Supreme Court have counted questions and words (Epstein, Landes and Posner 2010; Johnson and others 2009) and measured vocal pitch (Dietrich, Enos and Sen 2019). In a federal appeals court, Christine Venter listened to 100 Seventh Circuit arguments and counted questions by hand: the side asked more questions usually lost ("The Case Against Oral Argument", 2017).

What we did not find anywhere is an automatic version: speaking time measured from sound alone, no transcript, at the Federal Circuit, with the forecast tested on arguments the model had never seen.

## How it works
1. Stream the court's public MP3. Audio stays in memory and is not saved.
2. Find speech and sample voice prints. A judge is the voice that recurs in the cases whose panel lists that judge.
3. Label every 0.32 seconds, find who holds the podium, and measure each side's turn.

## Run
Needs Python 3.11+ and ffmpeg.
```
pip install -e .[test]
pytest
```
The judges' voice prints are not published, because they are biometric data. `benchtell/judges.py` learns them again from public recordings.

## Credits
Recordings and opinions: US Court of Appeals for the Federal Circuit. Speech detection: [Silero VAD](https://github.com/snakers4/silero-vad) (MIT). Voice prints: WeSpeaker CAM++ trained on VoxCeleb ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), in the ONNX build from [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx). Both models are downloaded at run time and are not included here. Code: MIT.

Not legal or investment advice.
