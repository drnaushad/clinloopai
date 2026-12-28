"""Recount exact proofs from ledgers only, independent of graph and generators."""

from pathlib import Path
from publication.bounds.ledger import fresh
import json
from collections import Counter, defaultdict


def paths(raw):
    keys = {(t, tuple(map(tuple, p))) for t, p in raw}
    assert len(keys) == len(raw)
    return keys


def targets(proofs):
    return {t for t, p in proofs}


def run(root, raw):
    summary = json.loads((root / "summary.json").read_text())
    original = {}
    with fresh() as stream:
        for line in stream:
            row = json.loads(line)
            if paths(row["truth"]) - paths(row["extra"]):
                original[row["id"][0]] = paths(row["extra"])
    for study, n in (("historical", 15552), ("fresh", 23040)):
        seen = set()
        hashes = set()
        totals = defaultdict(Counter)
        groups = defaultdict(Counter)
        with (raw / (study + ".jsonl")).open() as stream:
            for line in stream:
                row = json.loads(line)
                i, f, *_ = row["id"]
                assert i not in seen and row["source"] not in hashes
                seen.add(i)
                hashes.add(row["source"])
                truth, stress, cap, a, b = (
                    paths(row[k])
                    for k in ("truth", "stress", "ceiling", "prior", "candidate")
                )
                assert a <= b <= cap <= stress <= truth
                if study == "historical":
                    assert original[i] == a == b
                if a != b:
                    receipt = row["receipt"]
                    assert row["flag"] and set(receipt["seeds"]) <= set(
                        receipt["blocked"]
                    )
                    assert set(receipt["cleared"]) <= set(receipt["eligible"])
                    for t, path in b - a:
                        keys = {k for k, v in path}
                        assert (
                            not keys.intersection(row["holds"])
                            and not keys.intersection(receipt["blocked"])
                            and keys.intersection(receipt["cleared"])
                        )
                for arm, got in (("prior", a), ("candidate", b)):
                    withheld = len(truth - got)
                    missed = len(targets(truth) - targets(got))
                    totals[arm].update(
                        cases=1,
                        paths=len(truth),
                        targets=len(targets(truth)),
                        retained=len(got),
                        withheld=withheld,
                        missed_targets=missed,
                        flags=int(row["flag"]),
                        retained_under_stress=len(got & stress),
                        direct_invalid=len(truth - stress),
                        connected_holds=len(stress - cap),
                        eligible_held=len(cap - got),
                    )
                    groups[f].update(
                        {arm + "_withheld": withheld, arm + "_missed": missed}
                    )
        assert len(seen) == n and groups == summary[study]["families"]
        for arm, t in totals.items():
            assert t == Counter(summary[study]["arms"][arm])
        if study == "historical":
            assert (
                seen == original.keys()
                and totals["prior"]["withheld"] == 24768
                and totals["prior"]["missed_targets"] == 16128
            )
        print(study, n, "verified")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    import sys

    run(Path(__file__).parent / "evidence", Path(sys.argv[1]))
