"""Read-only, pinned aggregate checks. No authority to approve a clinical study."""

import hashlib, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "study": "78aa589ed8aa7fcb04b95c97f98091a31838ea4ee7cc6dc2f96dbc7f10f8dc5f",
    "experiments_collab": "942af0202c05aa5460ce06c9f7ba19c462b1d9d2a4c0eba72f938f820b699ee9",
}


def require(ok):
    if not ok:
        raise ValueError("Unverified research input")


def checked(name, expected):
    p = ROOT / name
    require(not p.is_symlink() and p.resolve() == p and p.stat().st_size < 8_000_000)
    data = p.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected)
    return data


def verify():
    inputs = {}
    for folder, h in PINS.items():
        for line in checked(folder + "/SHA256SUMS", h).decode().splitlines():
            expected, leaf = line.split("  ")
            require(Path(leaf).name == leaf)
            name = folder + "/" + leaf
            inputs[name] = checked(name, expected)
    summary = json.loads(inputs["study/results.json"])
    labels = json.loads(inputs["study/reference.json"])
    ledger = json.loads(inputs["study/errors.json"])
    require(len(labels) == 48 and len(ledger) == 48 * len(summary["results"]))
    arms = {}
    for k, v in summary["results"].items():
        rows = [r for r in ledger if r["arm"] == k]
        require(len(rows) == 48 and {r["id"] for r in rows} == set(labels))
        for r in rows:
            gold = {tuple(t) for t in labels[r["id"]]}
            hits, miss, extra = ({tuple(t) for t in r[q]} for q in ("tp", "fn", "fp"))
            require(hits | miss == gold and not hits & miss and not extra & gold)
        arms[k] = {
            field: sum(len(x[field]) for x in rows) for field in ("tp", "fp", "fn")
        }
        require(all(n == v["all"][f] for f, n in arms[k].items()))
    timeline = json.loads(
        checked(
            "publication/timeline.json",
            "4cca60921a3c5cdf555f5e570ae7c9ff9dba40ec1e734d3d338b102eba5adeb5",
        )
    )
    return dict(
        scope="authored synthetic examples only",
        counts=arms,
        model_calls=summary["attempts"],
        additional_review=summary["review"],
        timeline_variants=sum(map(len, timeline.values())),
        clinical_authorization=False,
        independent_validation=False,
        submission_ready=False,
    )


def staged():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)

    files = (
        git("diff", "--cached", "--name-only", "--no-renames", "-z")
        .decode()
        .split("\0")
    )
    for name in filter(None, files):
        path = Path(name)
        require(path.parts[0] not in PINS)
        if name == "publication/timeline.json":
            require(
                hashlib.sha256(git("show", ":" + name)).hexdigest()
                == "4cca60921a3c5cdf555f5e570ae7c9ff9dba40ec1e734d3d338b102eba5adeb5"
            )
        if not git("ls-files", "--stage", "--", name):
            continue
        require(
            path.suffix.lower()
            not in {
                ".pem",
                ".key",
                ".pfx",
                ".dcm",
                ".sqlite",
                ".sqlite3",
                ".db",
                ".ndjson",
            }
            and path.name.lower() not in {".env", ".env.local"}
        )
        require(b"PRIVATE " + b"KEY-----" not in git("show", ":" + name))


if __name__ == "__main__":
    try:
        if "--staged" in sys.argv:
            staged()
        print(json.dumps(verify()))
    except Exception:
        sys.exit(
            "Blocked: changed evidence, restricted file or failed check. Inspect the index locally."
        )
