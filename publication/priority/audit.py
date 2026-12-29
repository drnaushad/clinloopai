"""Recount raw paths and independently enumerate possible single approvals."""

from collections import Counter, defaultdict
from pathlib import Path
import json, sys
from publication.revision.run import digest, bind, fixture
from publication.mixed.recount import paths, targets
from publication.transfer.experiment import evaluate
from .cases import cases, available


def audit(root, out):
    counts = defaultdict(Counter)
    groups = defaultdict(Counter)
    stats = Counter()
    causes = Counter()
    seen = set()
    with (root / "fresh.jsonl").open() as raw, out.open("x") as dest:
        print("history,target,chain,reason,target_missed", file=dest)
        for line, (i, *data, truth, cap, stress) in zip(raw, cases(), strict=True):
            row = json.loads(line)
            assert (
                row["id"] == i
                and row["source"] == digest(data)
                and row["source"] not in seen
            )
            seen.add(row["source"])
            c, full, observed, q, r, signed, times, dates, joint = data
            adverse = {x["key"]: x.copy() for x in full}
            faults = {}
            missing = {}
            changed = set()
            for x, y in times:
                z = adverse[x["key"]]
                changed.add(x["chain"])
                z["day"] = min(x["day"], y["day"])
                z["known"] = max(x["known"], y["known"])
                assert max(x["day"], y["day"]) <= min(x["known"], y["known"])
                if x["known"] != y["known"] and (x, y) not in joint:
                    missing[digest(x)] = (x, y)
                    faults[x["chain"]] = "unsigned"
            for z in adverse.values():
                if z["parent"] and adverse[z["parent"][0]]["known"] > z["day"]:
                    faults[z["chain"]] = (
                        "early"
                        if any(x["key"] == z["key"] for x, y in times)
                        else "late"
                    )
            void = [x for x in observed if not x["valid"]]
            for x in void:
                faults[x["chain"]] = "withdrawal"
            assert evaluate(c, list(adverse.values()) + void) == stress

            def chain(p):
                return adverse[p[1][0][0]]["chain"]

            def allowed(key):
                exempt = missing[key][0]["chain"] if key else None
                disputed = {
                    t
                    for t, p in truth
                    if chain((t, p)) in faults and chain((t, p)) != exempt
                }
                return {
                    p for p in stress if p[0] not in disputed or chain(p) not in changed
                }

            assert allowed(None) == cap

            def benefit(key):
                got = allowed(key)
                return (len(targets(got) - targets(cap)), len(got - cap))

            # Exhaustive reference uses synthetic labels, never called by planner.
            best = max([None, *missing], key=benefit)
            expected = dict(first=None, prior=next(iter(missing), None), candidate=best)
            evidence = {}
            for arm, choice in expected.items():
                rec = row["results"][arm]
                req = rec["request"]
                got = paths(rec["paths"])
                assert (req["old"] if req else None) == choice, (i, arm)
                credit = None
                if choice:
                    x, y = missing[choice]
                    assert req["new"] == digest(y)
                    if available(c["patient"]):
                        if choice not in evidence:
                            a, o, k = fixture(c, full, observed, q, r, signed, "en")
                            ticket = bind(
                                a[0], o["replacement"][0], k["retry"][0], a[3]
                            )
                            pair = [digest(x), digest(y)]
                            doc = dict(
                                role="availability-audit-v1",
                                binding=ticket,
                                decisions=[["availability", *pair]],
                            )
                            day = dict(
                                role="independent-event-day-v1",
                                binding=digest(["event-day-v1", ticket, doc]),
                                decisions=[["correct_event_day", *pair]],
                            )
                            evidence[choice] = digest(
                                dict(
                                    role="independent-joint-time-v1",
                                    binding=digest(["joint-time-v1", ticket, doc, day]),
                                    decisions=[["correct_both_times", *pair]],
                                )
                            )
                        assert req["response"] == evidence[choice]
                        credit = choice
                    else:
                        assert req["response"] is None
                assert cap <= got <= allowed(credit) <= stress <= truth, (i, arm)
                lost = truth - got
                missed = targets(truth) - targets(got)
                counts[arm].update(
                    cases=1,
                    paths=len(truth),
                    targets=len(targets(truth)),
                    retained=len(got),
                    withheld=len(lost),
                    missed_targets=len(missed),
                    flags=int(row["flag"]),
                    requests=int(bool(req)),
                    responses=int(bool(credit)),
                    improved=int(got != cap),
                )
                groups[i[2]].update(
                    {arm + "_withheld": len(lost), arm + "_missed": len(missed)}
                )
                if arm == "prior":
                    fifo = got
                if arm == "candidate":
                    stats.update(
                        gained_paths=len(got - fifo),
                        lost_paths=len(fifo - got),
                        gained_targets=len(targets(got) - targets(fifo)),
                        lost_targets=len(targets(fifo) - targets(got)),
                        unsupported=len(got - allowed(credit)),
                        eligible_held=len(allowed(credit) - got),
                        adverse_misses=len(targets(truth) - targets(stress)),
                        affected=int(bool(lost)),
                    )
                    if credit:
                        del faults[missing[credit][0]["chain"]]
                    for p in sorted(lost):
                        reason = faults.get(
                            chain(p),
                            "eligible" if p in allowed(credit) else "connected",
                        )
                        causes[reason] += 1
                        print(
                            i[0],
                            p[0],
                            chain(p),
                            reason,
                            int(p[0] in missed),
                            sep=",",
                            file=dest,
                        )
    summary = json.loads((root / "summary.json").read_text())["fresh"]
    assert len(seen) == 35840 and groups == summary["families"]
    for arm, count in counts.items():
        assert count == Counter(summary["arms"][arm])
    assert counts["candidate"]["requests"] <= counts["prior"]["requests"]
    return dict(histories=len(seen), holds=causes, stats=stats)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
