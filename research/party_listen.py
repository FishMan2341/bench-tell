"""Write out the first minutes of each forecast argument, and the minutes around the change of sides, to hear who says they appealed.

Runs on a GitHub runner. The transcripts are read once and not published; the reading is in research/forecast_parties.csv."""
import json, os, subprocess, sys, time, urllib.request
import numpy as np
from faster_whisper import WhisperModel

UA = "Mozilla/5.0 (compatible; research-script/1.0)"
share, shares = int(sys.argv[1]), int(sys.argv[2])
WHOLE = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else []  # appeals to write out from start to end
os.makedirs("text", exist_ok=True)
m = WhisperModel("base.en", device="cpu", compute_type="int8")
for num, name, mp3, change in [c for c in json.load(open("research/party_cases.json", encoding="utf8")) if not WHOLE or c[0] in WHOLE][share::shares]:
    b = urllib.request.urlopen(urllib.request.Request("https://www.cafc.uscourts.gov" + mp3, headers={"User-Agent": UA}), timeout=180).read()
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", "16000", "-f", "f32le", "pipe:1"], input=b, stdout=subprocess.PIPE, check=True)
    x = np.frombuffer(p.stdout, np.float32)
    with open(f"text/{num}.txt", "w", encoding="utf8") as f:
        f.write(f"## {num} {name}\n")
        for a, e in ((0, len(x) // 16000),) if WHOLE else ((0, 200), (max(200, change - 60), change + 120)):
            seg, _ = m.transcribe(x[a * 16000:e * 16000], language="en", beam_size=5, condition_on_previous_text=False, initial_prompt=f"Oral argument in {name}, on appeal. Counsel for the appellant. Counsel for the appellee.")
            f.write(f"[from {a} s]\n" + "\n".join(f"{a + s.start:.0f} {s.text.strip()}" for s in seg) + "\n")
    print(num, flush=True)
    time.sleep(3)
