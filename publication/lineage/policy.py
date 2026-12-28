"""Offline, single-snapshot review. No real authority or workflow."""

from copy import deepcopy
from publication.reconcile.policy import (
    assess,
    receipt,
    pinned,
    partition,
    time_pair,
    digest,
    bind,
    binding,
    checked,
    review,
    confirm,
    inventory,
)

ERRORS = (
    KeyError,
    IndexError,
    TypeError,
    ValueError,
    OverflowError,
    RecursionError,
    OSError,
    RuntimeError,
)


def validate_history(args, opts, retry, issuer):
    p, _, lang, log = args
    scope = digest(p["c"])
    pin = opts["custody"](scope)["current"]
    expected = checked(p["c"], p["epoch"], log, pin)
    if (
        opts["registry"](scope)["manifest"]["keys"] != expected
        or review(**p)["state"] != "consistent_views"
    ):
        raise ValueError("original")
    q, nq = opts["replacement"]
    r, nr = retry
    ticket = bind(p, q, r, log)
    paths = None
    for i, (pkt, words, provider, role, key) in enumerate(
        (
            (q, nq, opts["authority"], "independent-reissue-v1", binding(p, q, log)),
            (r, nr, issuer, "independent-retry-v1", ticket),
        ),
        1,
    ):
        cert = provider(scope)
        if (
            type(cert) is not dict
            or set(cert) != {"role", "binding", "custody", "register"}
            or cert["binding"] != key
            or cert["role"] != role
            or digest(pkt["c"]) != scope
            or pkt["epoch"] != p["epoch"] + i
            or inventory(pkt["c"], pkt["rows"])["keys"] != expected
            or digest(cert["custody"]["prior"]) != digest(pin)
        ):
            raise ValueError("lineage")
        decision = confirm(
            pkt,
            words,
            lang,
            log,
            custody=lambda _: cert["custody"],
            registry=lambda _: cert["register"],
        )
        if (
            decision["state"] != "observations_agree"
            or decision["flagged"]
            or (paths is not None and paths != decision["paths"])
        ):
            raise ValueError("uncorroborated")
        paths = decision["paths"]
        pin = cert["custody"]["current"]
    return scope, ticket, paths, expected


def date_pair(x, y, rows, start):
    # Both dates must be feasible, including the original parent's availability.
    if (
        not x["valid"]
        or x["v"] is None
        or y["v"] is None
        or x["v"] >= y["v"]
        or x["day"] == y["day"]
        or dict(x, v=y["v"], day=y["day"]) != y
    ):
        return False
    earliest = min(x["day"], y["day"])
    if earliest < start:
        return False
    parents = [z for z in rows if y["parent"] and z["key"] == y["parent"][0]]
    return (not y["parent"] or bool(parents)) and all(
        z["known"] <= earliest for z in parents
    )


def read(args, options, *, retry, issuer, resolver=None, auditor=None, dates=None):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer, auditor = pinned(issuer), pinned(auditor)
    prior = assess(
        args, opts, retry=retry, issuer=issuer, resolver=resolver, auditor=auditor
    )[2]
    unchanged = (prior, prior, prior)
    if (
        not auditor
        or resolver
        or not prior["excluded"]
        or prior["state"] not in ("partial_reconciliation", "reconcile")
    ):
        return unchanged
    try:
        scope, ticket, paths, expected = validate_history(args, opts, retry, issuer)
        if any(p not in paths for p in prior["paths"]):
            return unchanged
        old = {digest(x): x for x in args[0]["rows"]}
        new = {digest(x): x for x in retry[0]["rows"]}
        rows = [*old.values(), *new.values()]
        extras = old.keys() - new.keys()
        missing = new.keys() - old.keys()
        records = receipt(auditor, scope, "availability-audit-v1", ticket)
        pairs = {}
        clocks = set()
        for rec in records:
            if type(rec) is not list or len(rec) != 3:
                return unchanged
            tag, h, t = rec
            if (
                tag != "availability"
                or h not in extras
                or t not in missing
                or h in pairs
                or old[h]["key"] != new[t]["key"]
            ):
                return unchanged
            pairs[h] = t
            if time_pair(old[h], new[t], rows):
                clocks.add(h)
        # A fork or unreviewed row remains an unresolved seed.
        versions = {}
        for h in extras:
            z = old[h]
            versions.setdefault((z["key"], z["v"]), set()).add(h)
        forks = {k for (k, v), group in versions.items() if len(group) > 1}

        def recover(accepted, date_record=None):
            unresolved = {old[h]["key"] for h in extras - accepted}
            blocked = partition(rows, unresolved | forks)
            if blocked is None:
                return prior
            resolved = {old[h]["key"] for h in accepted}
            gained = []
            cleared = set()
            for path in paths:
                keys = {k for k, v in path[1]}
                if (
                    path in prior["paths"]
                    or keys & blocked
                    or not keys & resolved
                    or any(len(expected[k]) != 1 for k in keys)
                ):
                    continue
                if not keys.intersection(prior["excluded"]):
                    continue
                gained.append(path)
                cleared.update(keys.intersection(prior["excluded"]))
            if not gained:
                return prior
            return dict(
                prior,
                paths=sorted(prior["paths"] + gained),
                state="timing_reconciled",
                flagged=True,
                recovered=prior["recovered"] + gained,
                excluded=sorted(set(prior["excluded"]) - cleared),
                timing_receipt=dict(
                    binding=ticket,
                    audit=digest(auditor(scope)),
                    accepted=sorted(accepted),
                    blocked=sorted(blocked),
                    cleared=sorted(cleared),
                    date_record=date_record,
                ),
            )

        isolated = recover(clocks)
    except ERRORS:
        return unchanged
    default = (prior, isolated, isolated)
    if not dates:
        return default
    try:
        supersedes = digest(["event-day-v1", ticket, auditor(scope)])
        revisions = receipt(dates, scope, "independent-event-day-v1", supersedes)
        approved = set()
        for rec in revisions:
            if type(rec) is not list or len(rec) != 3:
                return default
            tag, h, t = rec
            if (
                tag != "correct_event_day"
                or h not in pairs
                or pairs[h] != t
                or h in approved
                or h in clocks
                or not date_pair(old[h], new[t], rows, args[0]["c"]["start"])
            ):
                return default
            approved.add(h)
        return prior, isolated, recover(clocks | approved, revisions)
    except ERRORS:
        return default
