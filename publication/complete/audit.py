"""Recount raw paths and independently enumerate bounded approval sets."""

from collections import Counter, defaultdict
from pathlib import Path
from itertools import combinations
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

            def allowed(keys):
                exempt = {missing[h][0]["chain"] for h in keys}
                disputed = {p[0] for p in truth if chain(p) in faults.keys() - exempt}
                return {
                    p for p in stress if p[0] not in disputed or chain(p) not in changed
                }

            assert allowed(()) == cap

            def rank(keys):
                got = allowed(keys)
                return len(targets(got) - targets(cap)), len(got - cap), -len(keys)

            first = tuple(missing)[:1]
            singles = [(h,) for h in missing]
            best = max([(), *singles], key=rank)
            required = allowed(first) | allowed(best)
            # Enumerate using reference labels, independent of partition traversal.
            selections = [(), *singles, *combinations(missing, 2)]
            picked = max((s for s in selections if required <= allowed(s)), key=rank)
            expected = dict(
                base=(),
                fifo1=first,
                graph1=best,
                fifo2=tuple(missing)[:2],
                graph2=picked,
                fifo3=tuple(missing),
                graph3=min(
                    (
                        s
                        for n in range(4)
                        for s in combinations(missing, n)
                        if allowed(s) == allowed(missing)
                    ),
                    key=len,
                ),
            )
            evidence = {}
            actual = {}
            for arm, order in expected.items():
                rec = row["results"][arm]
                reqs = rec["requests"]
                assert tuple(rq["old"] for rq in reqs) == order, (i, arm)
                got = actual[arm] = paths(rec["paths"])
                credit = set()
                for req in reqs:
                    choice = req["old"]
                    x, y = missing[choice]
                    assert req["new"] == digest(y)
                    if available(c["patient"], choice):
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
                        credit.add(choice)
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
                    requests=len(reqs),
                    responses=len(credit),
                    improved=int(got != cap),
                )
                groups[i[2]].update(
                    {arm + "_withheld": len(lost), arm + "_missed": len(missed)}
                )

            assert actual["fifo1"] | actual["graph1"] <= actual["graph2"]
            assert (
                actual["graph2"] | actual["fifo2"]
                <= actual["graph3"]
                == actual["fifo3"]
            )
            for comparator in ("graph2", "fifo2", "fifo3"):
                prev = actual[comparator]
                for level, left, right in [
                    ("path", prev, got),
                    ("target", targets(prev), targets(got)),
                ]:
                    tag = comparator + "_" + level
                    stats[tag + "_only_old"] += len(left - right)
                    stats[tag + "_only_new"] += len(right - left)
                    stats[tag + "_fewer"] += int(len(right) < len(left))
                    stats[tag + "_more"] += int(len(right) > len(left))
                    stats[tag + "_equal_swap"] += int(
                        len(left) == len(right) and left != right
                    )
            stats.update(
                third_requested=int(len(reqs) == 3),
                three_required=int(
                    len(credit) == 3
                    and got != cap
                    and all(allowed(pair) == cap for pair in combinations(credit, 2))
                ),
                unsupported=len(got - allowed(credit)),
                eligible_held=len(allowed(credit) - got),
                affected=int(bool(lost)),
                adverse_misses=len(targets(truth) - targets(stress)),
                joint_only=int(
                    bool(got - cap) and all(allowed((h,)) == cap for h in credit)
                ),
            )
            for h in credit:
                del faults[missing[h][0]["chain"]]
            for p in sorted(lost):
                reason = faults.get(
                    chain(p), "eligible" if p in allowed(credit) else "connected"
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
    assert len(seen) == 40960 and groups == summary["families"]
    for arm, count in counts.items():
        assert count == Counter(summary["arms"][arm])
    assert counts["graph3"]["requests"] < counts["fifo3"]["requests"]
    return dict(histories=len(seen), holds=causes, stats=stats)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    print(json.dumps(audit(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True))
