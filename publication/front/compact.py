"""Lossless per-reference membership flags. Full observations remain in ledgers."""

from pathlib import Path
import json, sys


def write(raw):
    print("study,id,pattern,truth,stress,ceiling,prior,candidate,flag")
    for study in ("historical", "fresh"):
        with (raw / (study + ".jsonl")).open() as stream:
            for line in stream:
                r = json.loads(line)
                reference = r["truth"]
                if len(reference) != 3:
                    raise ValueError("expected three paths")
                masks = [
                    sum(1 << i for i, p in enumerate(reference) if p in r[a])
                    for a in ("truth", "stress", "ceiling", "prior", "candidate")
                ]
                print(study[0], r["id"][0], r["id"][2], *masks, int(r["flag"]), sep=",")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
