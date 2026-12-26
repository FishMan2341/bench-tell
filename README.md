# Bench Tell
You can hear who is about to lose a patent appeal without understanding a word. If the judges let the side that won below sit down early, it is probably over. If they keep grilling it, the ruling is in danger.

This tool listens to argument recordings from the US Court of Appeals for the Federal Circuit, works out who is speaking, and scores how likely the appellant is to win something.

**Status:** the test on 2025-26 arguments is described in [PREREG.md](PREREG.md). The result will be in RESULT.md, pass or fail. Everything tried is in [RESEARCH_LEDGER.md](RESEARCH_LEDGER.md).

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
