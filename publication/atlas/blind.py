"""Offline coordinator exercise. No identity, delivery or adjudication service."""

import csv, random, secrets, sys
from pathlib import Path
from .cohort import reports
from .model_run import DOCS
from .review import ROOT
import json


def material():
    seen = set()
    for i, lang, f, s, text, _ in reports():
        if (lang, f, s) in seen:
            continue
        seen.add((lang, f, s))
        yield f"form-{i}-{lang}", lang, text.split("\n", 1)[1]
    for key, text, _ in DOCS:
        yield "model-" + key, key[:2], text
    for i, (a, b, _) in enumerate(json.loads((ROOT / "challenge.json").read_text())):
        for lang, text in (("en", a), ("ko", b)):
            yield f"contrast-{i}-{lang}", lang, text


def export(path):
    path.mkdir(mode=0o700)
    cases = list(material())
    with (path / "coordinator.csv").open("x") as key:
        links = csv.writer(key)
        links.writerow(["reviewer", "handle", "source"])
        for reader in ("A", "B"):
            random.SystemRandom().shuffle(cases)
            with (path / f"reader-{reader}.csv").open("x") as output:
                writer = csv.writer(output)
                writer.writerow(
                    [
                        "handle",
                        "language",
                        "fictional_text",
                        "explicit_current_referral",
                        "quote",
                        "uncertainty",
                        "comment",
                    ]
                )
                for source, lang, text in cases:
                    handle = "r" + secrets.token_hex(10)
                    writer.writerow([handle, lang, text, "", "", "", ""])
                    links.writerow([reader, handle, source])


if __name__ == "__main__":
    export(Path(sys.argv[1]))
