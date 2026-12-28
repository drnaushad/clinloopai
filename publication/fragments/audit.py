"""Independent denominator recount and conservative timeline replay."""

from collections import Counter, defaultdict
from pathlib import Path
import json, sys
from publication.mixed.recount import paths, targets
from publication.transfer.experiment import evaluate
from publication.revision.run import digest, fixture, bind
from .cases import cases


def audit(root, output):
    summary = json.loads((root / "summary.json").read_text())["fresh"]
    counts = defaultdict(Counter)
    groups = defaultdict(Counter)
    reasons = Counter()
    stats = Counter()
    seen = set()
    with (root / "fresh.jsonl").open() as raw, output.open("x") as out:
        print("history,target,chain,reason,target_missed", file=out)
        for line, (ident, *data, truth, cap, stress) in zip(raw, cases(), strict=True):
            row = json.loads(line)
            assert (
                row["id"] == ident
                and row["source"] == digest(data)
                and row["source"] not in seen
            )
            seen.add(row["source"])
            c, full, observed, q, r, signed, times, dates, joint = data
            assert (truth, cap, stress) == tuple(
                paths(row[name]) for name in ("truth", "ceiling", "stress")
            )
            worst = {x["key"]: x.copy() for x in full}
            causes = {}
            for x, y in times:
                z = worst[x["key"]]
                z["day"] = min(x["day"], y["day"])
                z["known"] = max(x["known"], y["known"])
                assert max(x["day"], y["day"]) <= min(x["known"], y["known"])
                if (
                    x["known"] != y["known"]
                    and x["day"] != y["day"]
                    and (x, y) not in joint
                ):
                    causes[z["chain"]] = "unsigned"
            for z in worst.values():
                if z["parent"] and worst[z["parent"][0]]["known"] > z["day"]:
                    causes[z["chain"]] = (
                        "early"
                        if any(
                            x["key"] == z["key"] and x["day"] < y["day"]
                            for x, y in times
                        )
                        else "late"
                    )
            void = [
                x
                for x in observed
                if not x["valid"] and ("artifact", x, dict(x, valid=True)) not in signed
            ]
            for x in void:
                causes[x["chain"]] = "withdrawal"
            assert evaluate(c, list(worst.values()) + void) == stress
            singles = [paths(p) for p in row["singles"]]
            union = paths(row["prior"])
            final = paths(row["candidate"])
            assert len(singles) == max(len(joint), 1) and set.union(*singles) == union
            assert union <= final <= cap <= stress <= truth
            if singles[0] != final:
                rc = row["receipt"]
                assert row["flag"] and len(set(rc["sources"])) == len(joint) >= 2
                args, opts, kw = fixture(c, full, observed, q, r, signed, "en")
                ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
                assert ticket == rc["ticket"]
                audit_doc = dict(
                    role="availability-audit-v1",
                    binding=ticket,
                    decisions=[
                        ["availability", digest(x), digest(y)] for x, y in times
                    ],
                )
                date_doc = dict(
                    role="independent-event-day-v1",
                    binding=digest(["event-day-v1", ticket, audit_doc]),
                    decisions=[
                        ["correct_event_day", digest(x), digest(y)] for x, y in dates
                    ],
                )
                joint_key = digest(["joint-time-v1", ticket, audit_doc, date_doc])
                docs = [
                    dict(
                        role="independent-joint-time-v1",
                        binding=joint_key,
                        decisions=[["correct_both_times", digest(x), digest(y)]],
                    )
                    for x, y in joint
                ]
                assert list(map(digest, docs)) == rc["sources"]
                assert (
                    digest(
                        dict(docs[0], decisions=sorted(d["decisions"][0] for d in docs))
                    )
                    == rc["view"]
                )
            for arm, p in [
                ("first", singles[0]),
                ("prior", union),
                ("candidate", final),
            ]:
                miss = len(targets(truth) - targets(p))
                counts[arm].update(
                    cases=1,
                    paths=len(truth),
                    targets=len(targets(truth)),
                    retained=len(p),
                    withheld=len(truth - p),
                    missed_targets=miss,
                    flags=int(row["flag"]),
                    eligible_held=len(cap - p),
                )
                groups[ident[2]].update(
                    {arm + "_missed": miss, arm + "_withheld": len(truth - p)}
                )
            stats.update(
                fragmented=int(len(joint) > 1),
                improved=int(final != union),
                extra_paths=len(final - union),
                extra_targets=len(targets(final) - targets(union)),
                unsupported=len(final - stress),
                lost=len(union - final),
                adverse_target_loss=len(targets(truth) - targets(stress)),
                other_missed=len(targets(stress) - targets(final)),
            )
            for t, path in sorted(truth - final):
                chain = worst[path[0][0]]["chain"]
                reason = causes.get(
                    chain, "eligible" if (t, path) in cap else "connected"
                )
                assert ((t, path) not in stress) == (
                    reason in ("early", "late", "withdrawal")
                )
                reasons[reason] += 1
                print(
                    ident[0],
                    t,
                    chain,
                    reason,
                    int(t not in targets(final)),
                    sep=",",
                    file=out,
                )
    assert len(seen) == 30720 and groups == summary["families"]
    for arm, val in counts.items():
        assert val == Counter(summary["arms"][arm])
    return dict(histories=len(seen), holds=reasons, stats=stats)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
