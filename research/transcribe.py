"""Transcribe a share of the 25 randomly drawn label-check arguments with a small speech-to-text model. Knows nothing about the voice pipeline.

The draw (seed 25): 12 from the 2021-24 arguments, 13 from the 2025-26 arguments in the registered test."""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
from faster_whisper import WhisperModel

UA = "Mozilla/5.0 (compatible; research-script/1.0)"
share, shares = int(sys.argv[1]), int(sys.argv[2])
os.makedirs("text", exist_ok=True)
m = WhisperModel("base.en", device="cpu", compute_type="int8")
for key, mp3 in json.load(open("research/label_cases.json"))[share::shares]:
    t = time.time()
    b = urllib.request.urlopen(urllib.request.Request("https://www.cafc.uscourts.gov" + mp3, headers={"User-Agent": UA}), timeout=180).read()
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"], input=b, stdout=subprocess.PIPE, check=True)
    seg, info = m.transcribe(np.frombuffer(p.stdout, np.float32), language="en", beam_size=1, word_timestamps=True, condition_on_previous_text=False)
    with open(f"text/{key}.jsonl", "w", encoding="utf8") as f:
        for s in seg:
            f.write(json.dumps(dict(start=round(s.start, 2), end=round(s.end, 2), text=s.text.strip(), words=[[round(w.start, 2), round(w.end, 2), w.word.strip()] for w in s.words])) + "\n")
    print(key, round(info.duration / 60), "min of audio in", round(time.time() - t), "s", flush=True)
