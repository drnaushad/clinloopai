"""Offline request prioritization. Only the frozen reader can return proof credit."""

from copy import deepcopy
from publication.branches.policy import (
    review,
    verify_root,
    digest,
    validate_history,
    partition,
    joint_pair,
    pinned,
    ERRORS,
    reconcile,
)


def select(args, opts, kw, roots, base):
    if not roots or not base["excluded"] or base["state"] in ("hold", "unconfirmed"):
        return None
    scope, ticket, paths, expected = validate_history(
        args, opts, kw["retry"], kw["issuer"]
    )
    old = {digest(x): x for x in args[0]["rows"]}
    new = {digest(x): x for x in kw["retry"][0]["rows"]}
    rows = [*old.values(), *new.values()]
    start = args[0]["c"]["start"]
    used = set()
    unresolved = old.keys() - new.keys()
    possible = []
    for i, branch in enumerate(roots):
        h, ok, _ = verify_root(branch, scope, ticket, old, new, rows, start)
        key = old[h]["key"]
        if key in used:
            return None
        used.add(key)
        if ok:
            unresolved.remove(h)
        elif branch[2] is None:
            t = branch[0](scope)["decisions"][0][2]
            if joint_pair(old[h], new[t], rows, start):
                possible.append((i, h, t))
    # Counterfactual removes one uncertainty seed, never a source observation.
    known = {p[0] for p in base["paths"]}
    best = (0, 0)
    choice = None
    for i, h, t in possible:
        key = old[h]["key"]
        blocked = partition(rows, {old[z]["key"] for z in unresolved - {h}})
        component = partition(rows, {key})
        if blocked is None or component is None:
            return None
        gain = []
        for p in paths:
            keys = {k for k, v in p[1]}
            if (
                p not in base["paths"]
                and keys & component
                and not keys & blocked
                and keys.intersection(base["excluded"])
                and all(len(expected[k]) == 1 for k in keys)
            ):
                gain.append(p)
        rank = (len({p[0] for p in gain} - known), len(gain))
        if rank > best:
            best = rank
            choice = (i, h, t)
    return choice


def assess(args, opts, kw, roots):
    if not roots:
        return reconcile(args, opts, [], **kw)[1]
    return review(args, opts, roots=roots, **kw)[1]


def compare(args, opts, kw, roots, respond):
    if type(roots) not in (list, tuple) or len(roots) > 16:
        raise ValueError("root budget")
    args, opts, kw = deepcopy((args, opts, kw))
    for field in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[field] = pinned(opts.get(field))
    kw["issuer"] = pinned(kw["issuer"])
    roots = [tuple(map(pinned, b)) for b in roots]
    base = assess(args, opts, kw, roots)
    scope = digest(args[0]["c"])
    try:
        chosen = select(args, opts, kw, roots, base)
    except ERRORS:
        return base, (base, None), (base, None)
    # FIFO is a research comparator. Both strategies are simulated independently.
    fifo = None
    if chosen is not None or (
        base["excluded"] and base["state"] not in ("hold", "unconfirmed")
    ):
        for i, (a, d, j) in enumerate(roots):
            if j is None:
                try:
                    _, h, t = a(scope)["decisions"][0]
                    old = {digest(x): x for x in args[0]["rows"]}
                    new = {digest(x): x for x in kw["retry"][0]["rows"]}
                    if old[h]["known"] != new[t]["known"]:
                        fifo = (i, h, t)
                        break
                except ERRORS:
                    break
    cache = {}

    def replay(choice):
        if choice is None:
            return base, None
        if choice in cache:
            return cache[choice]
        i, h, t = choice
        trace = dict(old=h, new=t, response=None)
        try:
            doc = deepcopy(respond(scope, h, t))
            if doc is None:
                cache[choice] = base, trace
                return base, trace
            trace["response"] = digest(doc)
            revised = list(roots)
            a, d, j = roots[i]
            from publication.lineage.policy import bind

            ticket = bind(args[0], opts["replacement"][0], kw["retry"][0], args[3])
            expected = dict(
                role="independent-joint-time-v1",
                binding=digest(["joint-time-v1", ticket, a(scope), d(scope)]),
                decisions=[["correct_both_times", h, t]],
            )
            if type(doc) is not dict or doc != expected:
                return base, trace
            if j is not None:
                return base, trace
            revised[i] = (a, d, lambda s: doc if s == scope else None)
            result = assess(args, opts, kw, revised)
            if (
                result["clinical_use"]
                or not result["flagged"]
                or any(p not in result["paths"] for p in base["paths"])
            ):
                return base, trace
            cache[choice] = result, trace
            return result, trace
        except ERRORS:
            return base, trace

    return base, replay(fifo), replay(chosen)
