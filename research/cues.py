"""Print lines around hand-over phrases, for marking hand-overs blind. Shows nothing from the voice pipeline."""
import json, re, sys
STRONG = re.compile(r"may it please|hear from|rebuttal|submitted|good (morning|afternoon)|reserv|thank you,? (counsel|mr|ms|miss|mrs|your honor)|^thank you|time is up|out of time|next case|restore", re.I)
for k in sys.argv[1:]:
    R = [json.loads(x) for x in open(f"work/text/{k}.jsonl", encoding="utf8")]
    show = sorted({j for i, r in enumerate(R) if STRONG.search(r["text"]) for j in range(max(0, i - 1), min(len(R), i + 2))})
    print("\n##", k, "ends", round(R[-1]["end"]))
    last = -9
    for j in show:
        if j != last + 1:
            print("   ..")
        print("%6d %s" % (R[j]["start"], R[j]["text"][:110]))
        last = j
