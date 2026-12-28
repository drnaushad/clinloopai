"""Offline fictional timing review. The previous decision remains a lower bound."""

from copy import deepcopy
from publication.lineage.policy import (
    read,
    validate_history,
    receipt,
    digest,
    pinned,
    time_pair,
    date_pair,
    partition,
    ERRORS,
)


def joint_pair(x, y, rows, start):
    if (
        not x["valid"]
        or x["v"] is None
        or y["v"] is None
        or x["v"] >= y["v"]
        or x["day"] == y["day"]
        or x["known"] == y["known"]
        or dict(x, v=y["v"], day=y["day"], known=y["known"]) != y
    ):
        return False
    # Check all combinations, not only the two reported endpoints.
    if min(x["known"], y["known"]) < max(x["day"], y["day"]):
        return False
    return date_pair(dict(x, known=y["known"]), y, rows, start) and time_pair(
        dict(x, day=y["day"]), y, rows
    )


def compare(
    args, options, *, retry, issuer, resolver=None, auditor=None, dates=None, joint=None
):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer, auditor, dates = map(pinned, (issuer, auditor, dates))
    old = read(
        args,
        opts,
        retry=retry,
        issuer=issuer,
        resolver=resolver,
        auditor=auditor,
        dates=dates,
    )[2]
    unchanged = (old, old, old)
    if (
        not dates
        or not auditor
        or resolver
        or not old["excluded"]
        or old["state"]
        not in ("reconcile", "partial_reconciliation", "timing_reconciled")
    ):
        return unchanged
    try:
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(p not in paths for p in old["paths"]):
            return unchanged
        before = {digest(z): z for z in args[0]["rows"]}
        current = {digest(z): z for z in retry[0]["rows"]}
        rows = [*before.values(), *current.values()]
        extras = before.keys() - current.keys()
        missing = current.keys() - before.keys()
        start = args[0]["c"]["start"]
        pairs = {}
        accepted = set()
        for rec in receipt(auditor, scope, "availability-audit-v1", ticket):
            if type(rec) is not list or len(rec) != 3:
                return unchanged
            tag, h, t = rec
            if (
                tag != "availability"
                or h in pairs
                or h not in extras
                or t not in missing
                or before[h]["key"] != current[t]["key"]
            ):
                return unchanged
            pairs[h] = t
            if time_pair(before[h], current[t], rows):
                accepted.add(h)
        date_token = digest(["event-day-v1", ticket, auditor(scope)])
        reviewed = set()
        for rec in receipt(dates, scope, "independent-event-day-v1", date_token):
            if type(rec) is not list or len(rec) != 3:
                return unchanged
            tag, h, t = rec
            if (
                tag != "correct_event_day"
                or h not in pairs
                or t != pairs[h]
                or h in reviewed
                or h in accepted
            ):
                return unchanged
            reviewed.add(h)
            if date_pair(before[h], current[t], rows, start):
                accepted.add(h)
        token = digest(["joint-time-v1", ticket, auditor(scope), dates(scope)])
        versions = {}
        for h in extras:
            x = before[h]
            versions.setdefault((x["key"], x["v"]), set()).add(h)
        forks = {k for (k, v), group in versions.items() if len(group) > 1}

        def promote(approved):
            supported = accepted | approved
            unresolved = {before[h]["key"] for h in extras - supported}
            blocked = partition(rows, unresolved | forks)
            if blocked is None:
                return old
            resolved = {before[h]["key"] for h in supported}
            gained = []
            cleared = set()
            for path in paths:
                keys = {k for k, v in path[1]}
                if (
                    path in old["paths"]
                    or keys & blocked
                    or not keys & resolved
                    or any(len(expected[k]) != 1 for k in keys)
                ):
                    continue
                affected = keys.intersection(old["excluded"])
                if not affected:
                    continue
                gained.append(path)
                cleared.update(affected)
            if not gained:
                return old
            return dict(
                old,
                state="date_components_checked",
                paths=sorted(old["paths"] + gained),
                recovered=old["recovered"] + gained,
                flagged=True,
                excluded=sorted(set(old["excluded"]) - cleared),
                component_review=dict(
                    binding=token,
                    accepted=sorted(supported),
                    joint=sorted(approved),
                    blocked=sorted(blocked),
                    cleared=sorted(cleared),
                ),
            )

        split = promote(set())
    except ERRORS:
        return unchanged
    default = old, split, split
    if not joint:
        return default
    try:
        approved = set()
        for rec in receipt(joint, scope, "independent-joint-time-v1", token):
            if type(rec) is not list or len(rec) != 3:
                return default
            tag, h, t = rec
            if (
                tag != "correct_both_times"
                or h not in reviewed
                or h in approved
                or h in accepted
                or t != pairs[h]
                or not joint_pair(before[h], current[t], rows, start)
            ):
                return default
            approved.add(h)
        return old, split, promote(approved)
    except ERRORS:
        return default
