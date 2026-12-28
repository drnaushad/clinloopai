"""Offline mixed timing reconciliation. No default authority or workflow."""

from copy import deepcopy
from publication.bounds.policy import (
    resolve,
    validate_history,
    pinned,
    digest,
    partition,
    receipt,
    joint_pair,
    ERRORS,
)
from publication.lineage.policy import time_pair, date_pair


def changes(before, current, old, new):
    x, y = before[old], current[new]
    if (
        not x["valid"]
        or x["v"] is None
        or y["v"] is None
        or x["v"] >= y["v"]
        or dict(x, day=y["day"], known=y["known"], v=y["v"]) != y
    ):
        raise ValueError("unrelated revision")
    fields = frozenset(k for k in ("day", "known") if x[k] != y[k])
    if not fields:
        raise ValueError("unchanged timing")
    return fields


def match_receipts(scope, ticket, providers, before, current):
    auditor, dates, joint = providers
    layers = [
        (auditor, "availability-audit-v1", ticket, "availability"),
        (
            dates,
            "independent-event-day-v1",
            digest(["event-day-v1", ticket, auditor(scope)]),
            "correct_event_day",
        ),
        (
            joint,
            "independent-joint-time-v1",
            digest(["joint-time-v1", ticket, auditor(scope), dates(scope)]),
            "correct_both_times",
        ),
    ]
    pairs = {}
    fields = {}
    reviewed = None
    for level, (provider, role, key, tag) in enumerate(layers):
        group = set()
        for item in receipt(provider, scope, role, key):
            if type(item) is not list or len(item) != 3:
                raise ValueError("item")
            label, h, t = item
            if label != tag or h in group:
                raise ValueError("tag or duplicate")
            if level == 0:
                if h in current or t in before:
                    raise ValueError("not a revision")
                fields[h] = changes(before, current, h, t)
                pairs[h] = t
            elif (
                h not in reviewed
                or pairs[h] != t
                or "day" not in fields[h]
                or (level == 2 and "known" not in fields[h])
            ):
                raise ValueError("receipt ancestry")
            group.add(h)
        reviewed = group
        if level == 1:
            day_group = group
    if len(set(pairs.values())) != len(pairs):
        raise ValueError("ambiguous predecessors")
    return pairs, fields, day_group, reviewed


def compare(
    args, options, *, retry, issuer, resolver=None, auditor=None, dates=None, joint=None
):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer, auditor, dates, joint = map(pinned, (issuer, auditor, dates, joint))
    base = resolve(
        args,
        opts,
        retry=retry,
        issuer=issuer,
        resolver=resolver,
        auditor=auditor,
        dates=dates,
        joint=joint,
    )[1]
    unchanged = base, base
    if (
        resolver
        or not (issuer and auditor and dates and joint)
        or len(base["excluded"]) < 2
        or base["state"] in ("hold", "unconfirmed")
    ):
        return unchanged
    try:
        before = {digest(z): z for z in args[0]["rows"]}
        current = {digest(z): z for z in retry[0]["rows"]}
        extras = before.keys() - current.keys()
        # Uniform batches stay entirely with the historical verifier.
        if not any(
            z["key"] == before[h]["key"]
            and ((z["day"] == before[h]["day"]) != (z["known"] == before[h]["known"]))
            for h in extras
            for z in current.values()
        ):
            return unchanged
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(p not in paths for p in base["paths"]):
            return unchanged
        providers = auditor, dates, joint
        pairs, fields, day_group, both = match_receipts(
            scope, ticket, providers, before, current
        )
        if len(set(fields.values())) < 2:
            return unchanged
        rows = [*before.values(), *current.values()]
        start = args[0]["c"]["start"]
        valid = set()
        for h, t in pairs.items():
            x, y = before[h], current[t]
            if fields[h] == {"known"}:
                ok = time_pair(x, y, rows)
            elif fields[h] == {"day"}:
                ok = h in day_group and date_pair(x, y, rows, start)
            else:
                ok = h in both and joint_pair(x, y, rows, start)
            if ok:
                valid.add(h)
        seeds = {before[h]["key"] for h in extras - valid}
        blocked = partition(rows, seeds)
        if blocked is None:
            return unchanged
        eligible = {before[h]["key"] for h in valid}
        gained = []
        cleared = set()
        for path in paths:
            keys = {k for k, v in path[1]}
            if (
                path in base["paths"]
                or keys & blocked
                or any(len(expected[k]) != 1 for k in keys)
            ):
                continue
            affected = keys.intersection(base["excluded"])
            if not affected or not affected <= eligible:
                continue
            gained.append(path)
            cleared.update(affected)
        if not gained:
            return unchanged
        return base, dict(
            base,
            paths=sorted(base["paths"] + gained),
            state="mixed_timing_review",
            flagged=True,
            excluded=sorted(set(base["excluded"]) - cleared),
            recovered=base["recovered"] + gained,
            mixed_receipt=dict(
                binding=ticket,
                receipts=[digest(fn(scope)) for fn in providers],
                eligible=sorted(eligible),
                seeds=sorted(seeds),
                blocked=sorted(blocked),
                cleared=sorted(cleared),
            ),
        )
    except ERRORS:
        return unchanged
