"""Offline timing-only graph with one independently verified pair per audit root."""

from copy import deepcopy
from publication.front.policy import (
    validate_history,
    changes,
    pinned,
    digest,
    receipt,
    partition,
    joint_pair,
    date_pair,
    ERRORS,
)
from publication.fragments.policy import reconcile


def verify_root(branch, scope, ticket, old, new, rows, start):
    audit, day, joint = branch

    def single(fn, role, key, tag):
        items = receipt(fn, scope, role, key)
        if (
            len(items) != 1
            or type(items[0]) is not list
            or len(items[0]) != 3
            or items[0][0] != tag
        ):
            raise ValueError("not one typed decision")
        return items[0][1:]

    pair = single(audit, "availability-audit-v1", ticket, "availability")
    h, t = pair
    if h in new or t in old:
        raise ValueError("not a replacement")
    fields = changes(old, new, h, t)
    parent = digest(["event-day-v1", ticket, audit(scope)])
    if (
        "day" not in fields
        or single(day, "independent-event-day-v1", parent, "correct_event_day") != pair
    ):
        raise ValueError("date ancestry")
    x, y = old[h], new[t]
    if joint is not None:
        token = digest(["joint-time-v1", ticket, audit(scope), day(scope)])
        if (
            "known" not in fields
            or single(joint, "independent-joint-time-v1", token, "correct_both_times")
            != pair
        ):
            raise ValueError("joint ancestry")
        ok = joint_pair(x, y, rows, start)
    else:
        ok = "known" not in fields and date_pair(x, y, rows, start)
    return h, ok, [digest(fn(scope)) for fn in branch if fn is not None]


def review(args, opts, *, retry, issuer, roots):
    """Return the first-root result and candidate. No decision on malformed entry."""
    if type(roots) not in (tuple, list) or not 1 <= len(roots) <= 16:
        raise ValueError("root budget")
    args, opts, retry = deepcopy((args, opts, retry))
    for field in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[field] = pinned(opts.get(field))
    issuer = pinned(issuer)
    roots = [tuple(map(pinned, b)) for b in roots]
    a, d, j = roots[0]
    first = reconcile(
        args, opts, [], retry=retry, issuer=issuer, auditor=a, dates=d, joint=j
    )[1]
    same = first, first
    if (
        len(roots) == 1
        or first["state"] in ("hold", "unconfirmed")
        or not first["excluded"]
    ):
        return same
    try:
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(p not in paths for p in first["paths"]):
            return same
        old = {digest(x): x for x in args[0]["rows"]}
        new = {digest(x): x for x in retry[0]["rows"]}
        rows = [*old.values(), *new.values()]
        active = set()
        trail = {}
        for branch in roots:
            h, ok, source = verify_root(
                branch, scope, ticket, old, new, rows, args[0]["c"]["start"]
            )
            k = old[h]["key"]
            if k in trail:
                return same
            trail[k] = source
            if ok:
                active.add(h)
        pending = {old[h]["key"] for h in old.keys() - new.keys() - active}
        blocked = partition(rows, pending)
        if blocked is None:
            return same
        eligible = {old[h]["key"] for h in active}
        cleared = set()
        gained = []
        for path in paths:
            keys = {k for k, v in path[1]}
            affected = keys.intersection(first["excluded"])
            if (
                path in first["paths"]
                or keys & blocked
                or not affected
                or not affected <= eligible
                or any(len(expected[k]) != 1 for k in keys)
            ):
                continue
            gained.append(path)
            cleared.update(affected)
        if not gained:
            return same
        return first, dict(
            first,
            state="branch_review",
            flagged=True,
            clinical_use=False,
            paths=sorted(first["paths"] + gained),
            recovered=first["recovered"] + gained,
            excluded=sorted(set(first["excluded"]) - cleared),
            branches=dict(
                ticket=ticket,
                roots=trail,
                pending=sorted(pending),
                blocked=sorted(blocked),
                cleared=sorted(cleared),
            ),
        )
    except ERRORS:
        return same
