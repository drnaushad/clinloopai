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
            assert len(singles) == max(len(times), 1) and set.union(*singles) == union
            assert union <= final <= cap <= stress <= truth
            if singles[0] != final:
                rc = row["receipt"]
                assert row["flag"] and len(set(rc["roots"])) == len(times) >= 2
                args, opts, kw = fixture(c, full, observed, q, r, signed, "en")
                ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
                assert ticket == rc["ticket"]
                for x, y in times:
                    pair = [digest(x), digest(y)]
                    root_doc = dict(
                        role="availability-audit-v1",
                        binding=ticket,
                        decisions=[["availability", *pair]],
                    )
                    day_doc = dict(
                        role="independent-event-day-v1",
                        binding=digest(["event-day-v1", ticket, root_doc]),
                        decisions=[["correct_event_day", *pair]],
                    )
                    lineage = [digest(root_doc), digest(day_doc)]
                    if (x, y) in joint:
                        decision = dict(
                            role="independent-joint-time-v1",
                            binding=digest(
                                ["joint-time-v1", ticket, root_doc, day_doc]
                            ),
                            decisions=[["correct_both_times", *pair]],
                        )
                        lineage.append(digest(decision))
                    assert rc["roots"][x["key"]] == lineage
                seeds = {
                    x["key"] for x in observed if x["chain"] in causes and x not in full
                }
                assert seeds == set(rc["pending"])
                disputed = {x["target"] for x in full if x["chain"] in causes}
                blocked = {x["key"] for x in full if x["target"] in disputed}
                assert blocked == set(rc["blocked"])
                assert set(rc["cleared"]) <= set(rc["roots"]) - blocked
                for t, p in final - singles[0]:
                    assert t not in disputed and set(rc["cleared"]).intersection(
                        k for k, v in p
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
                fragmented=int(len(times) > 1),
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
    assert len(seen) == 33280 and groups == summary["families"]
    for arm, val in counts.items():
        assert val == Counter(summary["arms"][arm])
    return dict(histories=len(seen), holds=reasons, stats=stats)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
