"""Read-only research wrapper over the frozen timing reader."""

from copy import deepcopy
from publication.front.policy import (
    compare,
    validate_history,
    changes,
    pinned,
    digest,
    partition,
    receipt,
    time_pair,
    date_pair,
    joint_pair,
    ERRORS,
)
from publication.revision.policy import check_decisions


def adjudicate(scope, ticket, providers, old, new, rows, start):
    resolver, audit, dates, joint = providers
    missing = new.keys() - old.keys()
    extras = old.keys() - new.keys()
    direct = receipt(resolver, scope, "independent-resolution-v1", ticket)
    signed = {rec[1] for rec in direct}
    if not signed <= extras or not check_decisions(old, new, missing, signed, direct):
        raise ValueError("invalid disposition")
    # No key or forecast of a successor may be covered by two authorities.
    owners = {old[h]["key"] for h in signed}
    if len(owners) != len(signed):
        raise ValueError("ambiguous predecessor")
    if joint and not dates:
        raise ValueError("missing date review")
    layers = [(audit, "availability-audit-v1", ticket, "availability")]
    if dates:
        layers.append(
            (
                dates,
                "independent-event-day-v1",
                digest(["event-day-v1", ticket, audit(scope)]),
                "correct_event_day",
            )
        )
    if joint:
        layers.append(
            (
                joint,
                "independent-joint-time-v1",
                digest(["joint-time-v1", ticket, audit(scope), dates(scope)]),
                "correct_both_times",
            )
        )
    pairs = {}
    kinds = {}
    reviewed = [set(), set(), set()]
    for level, (fn, role, key, action) in enumerate(layers):
        for item in receipt(fn, scope, role, key):
            if type(item) is not list or len(item) != 3:
                raise ValueError("shape")
            tag, h, t = item
            if tag != action or h in reviewed[level]:
                raise ValueError("ambiguous decision")
            if level == 0:
                if h not in extras or t not in missing or old[h]["key"] in owners:
                    raise ValueError("overlap")
                kinds[h] = changes(old, new, h, t)
                pairs[h] = t
                owners.add(old[h]["key"])
            elif (
                h not in reviewed[level - 1]
                or pairs[h] != t
                or "day" not in kinds[h]
                or (level == 2 and "known" not in kinds[h])
            ):
                raise ValueError("incorrect revision binding")
            reviewed[level].add(h)
    valid = signed.copy()
    for h, t in pairs.items():
        x, y = old[h], new[t]
        if kinds[h] == {"known"}:
            ok = time_pair(x, y, rows)
        elif kinds[h] == {"day"}:
            ok = h in reviewed[1] and date_pair(x, y, rows, start)
        else:
            ok = h in reviewed[2] and joint_pair(x, y, rows, start)
        if ok:
            valid.add(h)
    return valid, extras - valid


def evaluate_packet(
    args, options, *, retry, issuer, resolver=None, auditor=None, dates=None, joint=None
):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer, resolver, auditor, dates, joint = map(
        pinned, (issuer, resolver, auditor, dates, joint)
    )
    prior = compare(
        args,
        opts,
        retry=retry,
        issuer=issuer,
        resolver=resolver,
        auditor=auditor,
        dates=dates,
        joint=joint,
    )[1]
    same = prior, prior
    if not (resolver and auditor and dates and issuer and prior["excluded"]) or prior[
        "state"
    ] in ("hold", "unconfirmed"):
        return same
    try:
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(path not in paths for path in prior["paths"]):
            return same
        old = {digest(x): x for x in args[0]["rows"]}
        new = {digest(x): x for x in retry[0]["rows"]}
        rows = [*old.values(), *new.values()]
        providers = resolver, auditor, dates, joint
        valid, pending = adjudicate(
            scope, ticket, providers, old, new, rows, args[0]["c"]["start"]
        )
        seeds = {old[h]["key"] for h in pending}
        blocked = partition(rows, seeds)
        if blocked is None:
            return same
        covered = {old[h]["key"] for h in valid}
        gained = []
        cleared = set()
        for path in paths:
            keys = {k for k, v in path[1]}
            if (
                path in prior["paths"]
                or keys & blocked
                or any(len(expected[k]) != 1 for k in keys)
            ):
                continue
            affected = keys.intersection(prior["excluded"])
            if not affected or not affected <= covered:
                continue
            gained.append(path)
            cleared.update(affected)
        if not gained:
            return same
        return prior, dict(
            prior,
            paths=sorted(prior["paths"] + gained),
            recovered=prior["recovered"] + gained,
            excluded=sorted(set(prior["excluded"]) - cleared),
            state="combined_review",
            flagged=True,
            trace=dict(
                binding=ticket,
                receipts=[digest(fn(scope)) for fn in providers if fn],
                cleared=sorted(cleared),
                eligible=sorted(covered),
                seeds=sorted(seeds),
                blocked=sorted(blocked),
            ),
        )
    except ERRORS:
        return same
