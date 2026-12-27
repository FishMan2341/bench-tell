"""Print the lines around hand-over phrases, for blind marking. Shows nothing from the voice pipeline."""
import json, re, sys
CUE = re.compile(r"may it please|thank you,? (counsel|mr|ms|miss|mrs|your honor)|hear from|rebuttal|good (morning|afternoon)|reserve|remaining time|save the|mr\. |ms\. |time is up|submitted|next case", re.I)
for k in sys.argv[1:]:
    R = [json.loads(x) for x in open(f"work/text/{k}.jsonl", encoding="utf8") if x.startswith("{")]
    strong = re.compile(r"may it please|hear from|rebuttal|thank you|submitted|good (morning|afternoon)|reserve|time is up", re.I)
    show = sorted({j for i, r in enumerate(R) if strong.search(r["text"]) for j in range(max(0, i - 1), min(len(R), i + 3))})
    print("\n##", k, "ends", R[-1]["end"] // 1000)
    last = -9
    for j in show:
        if j != last + 1:
            print("   ..")
        print("  %5d %s" % (R[j]["start"] // 1000, R[j]["text"]))
        last = j
