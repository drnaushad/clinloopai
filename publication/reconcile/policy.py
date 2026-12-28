"""Offline fictional comparison only. No external authority is configured."""

from copy import deepcopy
from publication.scoped.policy import (
    compare,
    partition,
    pinned,
    bind,
    binding,
    checked,
    confirm,
    review,
    digest,
    inventory,
)
from publication.revision.policy import check_decisions


def time_pair(x, y, rows):
    # A corrected availability timestamp cannot make a premature child feasible.
    if (
        not x["valid"]
        or x["v"] is None
        or y["v"] is None
        or x["v"] >= y["v"]
        or x["known"] == y["known"]
        or dict(x, v=y["v"], known=y["known"]) != y
    ):
        return False
    return all(
        max(x["known"], y["known"]) <= child["day"]
        for child in rows
        if child["parent"] and child["parent"][0] == y["key"]
    )


def receipt(fn, scope, role, ticket):
    doc = deepcopy(fn(scope))
    if (
        type(doc) is not dict
        or set(doc) != {"role", "binding", "decisions"}
        or doc["binding"] != ticket
        or doc["role"] != role
        or type(doc["decisions"]) is not list
        or not 1 <= len(doc["decisions"]) <= 256
    ):
        raise ValueError("invalid receipt")
    return doc["decisions"]


def assess(args, options, *, retry, issuer, resolver=None, auditor=None):
    args, retry = deepcopy((args, retry))
    opts = dict(options)
    opts["replacement"] = deepcopy(opts.get("replacement"))
    for k in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[k] = pinned(opts.get(k))
    resolver, issuer = pinned(resolver), pinned(issuer)
    prior = compare(args, opts, retry=retry, issuer=issuer, resolver=resolver)[1]
    unchanged = (prior, prior, prior)
    if (
        not prior["excluded"]
        or not issuer
        or not (resolver or auditor)
        or prior["state"] not in ("reconcile", "partial_reconciliation")
    ):
        return unchanged
    try:
        p, _, lang, log = args
        c = p["c"]
        scope = digest(c)
        q, nq = opts["replacement"]
        r, nr = retry
        ticket = bind(p, q, r, log)
        pin = opts["custody"](scope)["current"]
        expected = checked(c, p["epoch"], log, pin)
        if (
            opts["registry"](scope)["manifest"]["keys"] != expected
            or review(**p)["state"] != "consistent_views"
        ):
            return unchanged
        for i, (pkt, text, fn, role, key) in enumerate(
            (
                (
                    q,
                    nq,
                    opts["authority"],
                    "independent-reissue-v1",
                    binding(p, q, log),
                ),
                (r, nr, issuer, "independent-retry-v1", ticket),
            ),
            1,
        ):
            doc = fn(scope)
            if (
                type(doc) is not dict
                or set(doc) != {"role", "binding", "register", "custody"}
                or doc["role"] != role
                or doc["binding"] != key
                or digest(pkt["c"]) != scope
                or pkt["epoch"] != p["epoch"] + i
                or inventory(c, pkt["rows"])["keys"] != expected
                or digest(doc["custody"]["prior"]) != digest(pin)
            ):
                return unchanged
            out = confirm(
                pkt,
                text,
                lang,
                log,
                custody=lambda _: doc["custody"],
                registry=lambda _: doc["register"],
            )
            if out["state"] != "observations_agree" or out["flagged"]:
                return unchanged
            pin = doc["custody"]["current"]
            if i == 1:
                paths = out["paths"]
        if paths != out["paths"] or any(path not in paths for path in prior["paths"]):
            return unchanged
        old = {digest(z): z for z in p["rows"]}
        new = {digest(z): z for z in r["rows"]}
        missing = new.keys() - old.keys()
        extras = old.keys() - new.keys()
        rows = [*old.values(), *new.values()]
        # Multiple incompatible archived copies cannot resolve one another.
        versions = {}
        for h in extras:
            x = old[h]
            versions.setdefault((x["key"], x["v"]), set()).add(h)
        forks = {key for (key, v), variants in versions.items() if len(variants) > 1}
        if not extras:
            return unchanged
        signed = (
            receipt(resolver, scope, "independent-resolution-v1", ticket)
            if resolver
            else []
        )
        hashes = {rec[1] for rec in signed}
        if not hashes <= extras or not check_decisions(
            old, new, missing, hashes, signed
        ):
            return unchanged

        def credit(decisions):
            unresolved = {
                old[h]["key"] for h in extras - {item[1] for item in decisions}
            }
            blocked = partition(rows, unresolved | forks)
            if blocked is None:
                return prior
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
                if not keys.intersection(prior["excluded"]):
                    continue
                gained.append(path)
                cleared.update(keys.intersection(prior["excluded"]))
            if not gained:
                return prior
            return dict(
                prior,
                paths=sorted(prior["paths"] + gained),
                state="component_verified",
                flagged=True,
                excluded=sorted(set(prior["excluded"]) - cleared),
                recovered=prior["recovered"] + gained,
                component_receipt=dict(
                    binding=ticket,
                    decisions=decisions,
                    blocked=sorted(blocked),
                    cleared=sorted(cleared),
                    prior_excluded=prior["excluded"],
                ),
            )

        component = credit(signed) if signed else prior
    except (
        TypeError,
        KeyError,
        IndexError,
        OverflowError,
        ValueError,
        OSError,
        RuntimeError,
        RecursionError,
    ):
        return unchanged
    default = (prior, component, component)
    if not auditor:
        return default
    try:
        records = receipt(auditor, scope, "availability-audit-v1", ticket)
        for rec in records:
            if type(rec) is not list or len(rec) != 3:
                return default
            tag, h, t = rec
            if (
                tag != "availability"
                or h not in extras
                or h in hashes
                or t not in missing
                or not time_pair(old[h], new[t], rows)
            ):
                return default
            hashes.add(h)
        return prior, component, credit(signed + records)
    except (
        TypeError,
        KeyError,
        IndexError,
        ValueError,
        OverflowError,
        OSError,
        RuntimeError,
        RecursionError,
    ):
        return default
