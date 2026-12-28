"""Read the byte-preserved original ledger from its compressed package."""
import gzip
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent


def fresh():
    return gzip.open(ROOT / "evidence/fresh.jsonl.gz", "rt", encoding="utf-8")


if __name__ == "__main__":
    pins = dict(line.split()[::-1] for line in (ROOT / "ORIGINAL.sha256").read_text().splitlines())
    with gzip.open(ROOT / "evidence/fresh.jsonl.gz", "rb") as stream:
        if sha256(stream.read()).hexdigest() != pins["evidence/fresh.jsonl"]:
            raise ValueError("original ledger mismatch")
