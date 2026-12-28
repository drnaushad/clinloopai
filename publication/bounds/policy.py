"""Offline research. No credentials or configured provider."""

from copy import deepcopy
from publication.joint.policy import (
    compare,
    joint_pair,
    validate_history,
    pinned,
    digest,
    partition,
    receipt,
    ERRORS,
)


def resolve(
    args, options, *, retry, issuer, resolver=None, auditor=None, dates=None, joint=None
):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer, auditor, dates, joint = map(pinned, (issuer, auditor, dates, joint))
    old = compare(
        args,
        opts,
        retry=retry,
        issuer=issuer,
        resolver=resolver,
        auditor=auditor,
        dates=dates,
        joint=joint,
    )[2]
    unchanged = (old, old)
    if (
        not (auditor and dates and joint)
        or resolver
        or len(old["excluded"]) < 2
        or old["state"] != "reconcile"
    ):
        return unchanged
    try:
        scope = digest(args[0]["c"])
        document = joint(scope)
        if type(document) is not dict or len(document["decisions"]) < 2:
            return unchanged
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(path not in paths for path in old["paths"]):
            return unchanged
        before = {digest(z): z for z in args[0]["rows"]}
        current = {digest(z): z for z in retry[0]["rows"]}
        extras = before.keys() - current.keys()
        missing = current.keys() - before.keys()
        rows = [*before.values(), *current.values()]
        token = digest(["joint-time-v1", ticket, auditor(scope), dates(scope)])
        # Validate all three envelopes and every pair before separating decisions.
        layers = (
            (auditor, "availability-audit-v1", ticket, "availability"),
            (
                dates,
                "independent-event-day-v1",
                digest(["event-day-v1", ticket, auditor(scope)]),
                "correct_event_day",
            ),
            (joint, "independent-joint-time-v1", token, "correct_both_times"),
        )
        pairs = None
        for provider, role, key, tag in layers:
            batch = {}
            for item in receipt(provider, scope, role, key):
                if type(item) is not list or len(item) != 3:
                    return unchanged
                label, h, t = item
                if (
                    tag != label
                    or h in batch
                    or h not in extras
                    or t not in missing
                    or (pairs is not None and pairs.get(h) != t)
                ):
                    return unchanged
                x, y = before[h], current[t]
                # Only a uniform group of actual two-field time changes is eligible.
                if (
                    not x["valid"]
                    or x["v"] is None
                    or y["v"] is None
                    or x["v"] >= y["v"]
                    or x["day"] == y["day"]
                    or x["known"] == y["known"]
                    or dict(x, day=y["day"], known=y["known"], v=y["v"]) != y
                ):
                    return unchanged
                batch[h] = t
            pairs = batch
        if len(set(pairs.values())) != len(pairs):
            return unchanged
        eligible = {
            h
            for h, t in pairs.items()
            if joint_pair(before[h], current[t], rows, args[0]["c"]["start"])
        }
        if not eligible or len(eligible) == len(pairs):
            return unchanged
        unresolved = {before[h]["key"] for h in extras - eligible}
        blocked = partition(rows, unresolved)
        if blocked is None:
            return unchanged
        resolved = {before[h]["key"] for h in eligible}
        gained = []
        cleared = set()
        for path in paths:
            keys = {k for k, v in path[1]}
            if (
                path in old["paths"]
                or keys & blocked
                or any(len(expected[k]) != 1 for k in keys)
            ):
                continue
            changed = keys.intersection(old["excluded"])
            if not changed or not changed <= resolved:
                continue
            gained.append(path)
            cleared.update(changed)
        if not gained:
            return unchanged
        return old, dict(
            old,
            state="partial_joint_review",
            flagged=True,
            paths=sorted(old["paths"] + gained),
            recovered=old["recovered"] + gained,
            excluded=sorted(set(old["excluded"]) - cleared),
            joint_review=dict(
                binding=token,
                receipt=digest(document),
                blocked=sorted(blocked),
                cleared=sorted(cleared),
                ineligible=sorted(pairs.keys() - eligible),
            ),
        )
    except ERRORS:
        return unchanged
