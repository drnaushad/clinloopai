"""Regenerate source, derive adverse timing world and classify every lost proof."""

import json, sys
from pathlib import Path
from collections import Counter
from publication.front.cases import cases as historical
from publication.front.recount import paths, targets
from publication.transfer.experiment import evaluate
from publication.revision.run import digest
from .cases import cases


def check(path, previous, ledger=None):
    if ledger:
        print(
            "history,target,chain,reason,target_missed,unresolved_chains", file=ledger
        )
    counts = Counter()
    reasons = Counter()
    groups = Counter()
    with path.open() as f:
        for line, data in zip(f, historical() if previous else cases(), strict=True):
            if previous:
                data = (*data[:6], [], *data[6:])
            i, c, full, seen, q, r, signed, audit, dates, joint, truth, cap, stress = (
                data
            )
            row = json.loads(line)
            assert i == row["id"] and row["source"] == digest(list(data[1:-3]))
            assert (
                truth == paths(row["truth"])
                and cap == paths(row["ceiling"])
                and stress == paths(row["stress"])
            )
            old, new = paths(row["prior"]), paths(row["candidate"])
            assert old <= new <= cap <= stress <= truth
            if previous:
                assert not signed and new == cap
            worst = {x["key"]: x.copy() for x in full}
            assert len(worst) == len(full)
            causes = {}
            for x, y in audit:
                z = worst[x["key"]]
                z["day"] = min(x["day"], y["day"])
                z["known"] = max(x["known"], y["known"])
                assert max(x["day"], y["day"]) <= min(x["known"], y["known"])
                if (
                    x["day"] != y["day"]
                    and x["known"] != y["known"]
                    and (x, y) not in joint
                ):
                    causes[x["chain"]] = "unverified_joint"
            for z in worst.values():
                if z["parent"]:
                    parent = worst[z["parent"][0]]
                    if parent["known"] > z["day"]:
                        cause = (
                            "premature"
                            if any(
                                x["key"] == z["key"] and x["day"] < y["day"]
                                for x, y in audit
                            )
                            else "delayed"
                        )
                        causes[z["chain"]] = cause
            # Remove only exact same-version artifact copies explicitly adjudicated.
            rejected = {
                digest(x)
                for kind, x, y in signed
                if kind == "artifact" and dict(x, valid=True) == y
            }
            withdrawals = [
                x for x in seen if not x["valid"] and digest(x) not in rejected
            ]
            for x in withdrawals:
                causes[x["chain"]] = "withdrawal"
            assert evaluate(c, list(worst.values()) + withdrawals) == stress
            assert new <= stress
            impact = targets(truth) - targets(new)
            counts.update(
                histories=1,
                affected=int(bool(truth - new)),
                withheld=len(truth - new),
                missed=len(impact),
                direct_target_loss=len(targets(truth) - targets(stress)),
                valid_world_missed=len(targets(stress) - targets(new)),
                unsupported=len(new - stress),
                unchanged=int(old == new),
                gained=len(new - old),
            )
            reason_targets = {t for t, p in truth if worst[p[0][0]]["chain"] in causes}
            for proof in sorted(truth - new):
                t, p = proof
                cause = causes.get(worst[p[0][0]]["chain"])
                if not cause:
                    cause = "connected" if t in reason_targets else "eligible"
                assert (proof not in stress) == (
                    cause in {"premature", "delayed", "withdrawal"}
                )
                assert (proof in cap) == (cause == "eligible")
                reasons[cause] += 1
                if ledger:
                    related = sorted(
                        worst[edges[0][0]]["chain"]
                        for target, edges in truth
                        if target == t and worst[edges[0][0]]["chain"] in causes
                    )
                    print(
                        i[0],
                        t,
                        worst[p[0][0]]["chain"],
                        cause,
                        int(t in impact),
                        "+".join(related),
                        sep=",",
                        file=ledger,
                    )
            groups[i[2]] += len(new - old)
    assert counts["histories"] == (23040 if previous else 25200)
    if previous:
        assert (counts["withheld"], counts["missed"]) == (28800, 19200)
    return dict(totals=counts, holds=reasons, gains_by_pattern=groups)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with Path(sys.argv[3]).open("x", encoding="utf-8") as sink:
        print(
            json.dumps(
                check(Path(sys.argv[1]), sys.argv[2] == "previous", sink),
                sort_keys=True,
            )
        )
