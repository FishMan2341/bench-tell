import argparse
from pathlib import Path


def main(argv=None):
    p = argparse.ArgumentParser(prog="bench-tell", description="Score Federal Circuit patent arguments from the sound of the courtroom.")
    s = p.add_subparsers(dest="cmd", required=True)
    for c in ("list", "rulings", "audio", "score", "extra", "score-extra", "forecast", "outcomes"):
        q = s.add_parser(c, help=f"{c} step")
        q.add_argument("--work", type=Path, default=Path("work"))
        q.add_argument("--models", type=Path, default=Path("models"))
        q.add_argument("--prints", type=Path, default=Path("work/voiceprints.npz"))
        q.add_argument("--out", type=Path, default=Path("results"))
        q.add_argument("--shard", type=int, default=0)
        q.add_argument("--shards", type=int, default=1)
    a = p.parse_args(argv)
    from . import sealed
    a.work.mkdir(exist_ok=True)
    a.out.mkdir(exist_ok=True)
    if a.cmd == "list":
        sealed.step_list(a.work)
    elif a.cmd == "rulings":
        sealed.step_rulings(a.work)
    elif a.cmd == "audio":
        sealed.step_audio(a.work, a.models, a.shard, a.shards)
    elif a.cmd == "extra":
        sealed.step_extra(a.work)
    elif a.cmd == "score-extra":
        sealed.step_score(a.work, a.out, a.prints, extra=True)
    elif a.cmd == "outcomes":
        from . import outcomes
        outcomes.run(a.out)
    elif a.cmd == "forecast":
        from . import forecast
        forecast.run(a.work, a.models, a.prints, a.out)
    else:
        sealed.step_score(a.work, a.out, a.prints)


if __name__ == "__main__":
    main()
