"""Bounded composition of individually issued research joint-time receipts."""

from copy import deepcopy
from publication.mixed.policy import (
    evaluate_packet,
    pinned,
    digest,
    receipt,
    validate_history,
    changes,
    ERRORS,
)


def reconcile(args, opts, additional, **kw):
    args = deepcopy(args)
    opts = dict(opts, replacement=deepcopy(opts.get("replacement")))
    for field in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[field] = pinned(opts.get(field))
    kw = {k: deepcopy(v) if k == "retry" else pinned(v) for k, v in kw.items()}
    first = evaluate_packet(args, opts, **kw)[1]
    same = first, first
    if (
        type(additional) not in (list, tuple)
        or not 1 <= len(additional) <= 15
        or not all(kw.get(k) for k in ("issuer", "auditor", "dates", "joint"))
        or first["state"] in ("hold", "unconfirmed")
    ):
        return same
    try:
        scope, ticket, paths, _ = validate_history(
            args, opts, kw["retry"], kw["issuer"]
        )
        audit, dates = kw["auditor"](scope), kw["dates"](scope)
        key = digest(["joint-time-v1", ticket, audit, dates])
        role = "independent-joint-time-v1"
        old = {digest(x): x for x in args[0]["rows"]}
        new = {digest(x): x for x in kw["retry"][0]["rows"]}
        sources = []
        decisions = []
        keys = set()
        for fn in (kw["joint"], *additional):
            doc = deepcopy(fn(scope))
            group = receipt(lambda _: doc, scope, role, key)
            sources.append(digest(doc))
            for item in group:
                if type(item) is not list or len(item) != 3:
                    return same
                tag, h, t = item
                if (
                    tag != "correct_both_times"
                    or changes(old, new, h, t) != {"day", "known"}
                    or old[h]["key"] in keys
                    or len(decisions) >= 256
                ):
                    return same
                keys.add(old[h]["key"])
                decisions.append(item)
        # Internal view only. Preserve each provider document hash separately.
        view = dict(role=role, binding=key, decisions=sorted(decisions))
        result = evaluate_packet(
            args, opts, **dict(kw, joint=lambda s: view if s == scope else None)
        )[1]
        if (
            not (
                len(first["paths"]) < len(result["paths"])
                and all(p in result["paths"] for p in first["paths"])
                and all(p in paths for p in result["paths"])
            )
            or result["clinical_use"]
            or not result["flagged"]
        ):
            return same
        return first, dict(
            result, fragments=dict(ticket=ticket, sources=sources, view=digest(view))
        )
    except ERRORS:
        return same
