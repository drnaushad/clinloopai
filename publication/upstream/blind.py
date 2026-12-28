"""Export challenge inputs only. No seeds, condition names, gold or code."""

import json, zipfile, secrets, hashlib
from pathlib import Path

root = Path(__file__).parent


def export(dest):
    entries = [
        json.loads(line)["inputs"]
        for line in (root / "packets.jsonl").read_text().splitlines()
    ]
    if len(entries) != 864:
        raise ValueError("incomplete")
    secrets.SystemRandom().shuffle(entries)
    lines = []
    for entry in entries:
        if set(entry) != {"c", "epoch", "ledger", "primary", "pins", "rows"}:
            raise ValueError("fields")
        lines.append(
            json.dumps(
                dict(
                    id=hashlib.sha256(
                        json.dumps(entry, sort_keys=True).encode()
                    ).hexdigest(),
                    **entry
                ),
                sort_keys=True,
            )
        )
    with zipfile.ZipFile(dest, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("inputs.jsonl", "\n".join(lines) + "\n")
        z.write(root / "METHODS.md", "METHODS.md")


if __name__ == "__main__":
    import sys

    export(sys.argv[1])
