"""Offline matched two- and three-request planning. Planning state never becomes clinical evidence."""

from itertools import combinations
from copy import deepcopy
from publication.priority.policy import (
    compare,
    assess,
    validate_history,
    pinned,
    digest,
    partition,
    verify_root,
    joint_pair,
    ERRORS,
)


def schedule(args, opts, kw, roots, base, first, best):
    if not roots or not base["excluded"] or base["state"] in ("hold", "unconfirmed"):
        return (), (), {}, (), False
    scope, ticket, paths, expected = validate_history(
        args, opts, kw["retry"], kw["issuer"]
    )
    old = {digest(x): x for x in args[0]["rows"]}
    new = {digest(x): x for x in kw["retry"][0]["rows"]}
    rows = [*old.values(), *new.values()]
    start = args[0]["c"]["start"]
    disputed = old.keys() - new.keys()
    missing = {}
    used = set()
    feasible = []
    for idx, branch in enumerate(roots):
        h, ok, _ = verify_root(branch, scope, ticket, old, new, rows, start)
        key = old[h]["key"]
        if key in used:
            raise ValueError("multiple approval roots for event")
        used.add(key)
        if ok:
            disputed.remove(h)
        elif branch[2] is None:
            a, d, _ = branch
            t = a(scope)["decisions"][0][2]
            if old[h]["known"] == new[t]["known"]:
                continue
            missing[h] = (
                idx,
                t,
                dict(
                    role="independent-joint-time-v1",
                    binding=digest(["joint-time-v1", ticket, a(scope), d(scope)]),
                    decisions=[["correct_both_times", h, t]],
                ),
            )
            if joint_pair(old[h], new[t], rows, start):
                feasible.append(h)
    # Require all dispute seeds in a connected component. Compute each closure once.
    seeds = {h: partition(rows, {old[h]["key"]}) for h in disputed}
    if any(s is None for s in seeds.values()):
        raise ValueError("unscoped graph")
    needs = []
    for path in paths:
        keys = {k for k, v in path[1]}
        if (
            path in base["paths"]
            or not keys.intersection(base["excluded"])
            or any(len(expected[k]) != 1 for k in keys)
        ):
            continue
        required = frozenset(h for h, s in seeds.items() if s & keys)
        if required and required.issubset(feasible):
            needs.append((required, path[0]))
    known = {p[0] for p in base["paths"]}

    def rank(choice):
        gained = [target for req, target in needs if req.issubset(choice)]
        return len(set(gained) - known), len(gained), -len(choice)

    reserve = {h for h in (first, best) if h and rank((h,))[1]}
    selections = (
        s for n in range(3) for s in combinations(feasible, n) if reserve.issubset(s)
    )
    paired = max(selections, key=rank)
    needed = set().union(*(req for req, target in needs))
    conflict = len(needed) > 3
    chosen = paired if conflict else tuple(h for h in missing if h in needed)
    return tuple(missing)[:2], paired, missing, chosen, conflict


def experiment(args, opts, kw, roots, respond):
    """Matched simulation only. Each policy sees the same pinned responses."""
    if type(roots) not in (list, tuple) or len(roots) > 16:
        raise ValueError("root budget")
    args, opts, kw = deepcopy((args, opts, kw))
    for field in ("registry", "custody", "fetch", "authority", "adjudicator"):
        opts[field] = pinned(opts.get(field))
    kw["issuer"] = pinned(kw["issuer"])
    roots = [tuple(map(pinned, b)) for b in roots]
    scope = digest(args[0]["c"])
    docs = {}

    def once(s, h, t):
        if s != scope:
            return None
        if (h, t) not in docs:
            try:
                docs[h, t] = deepcopy(respond(s, h, t))
            except ERRORS:
                docs[h, t] = None
        return deepcopy(docs[h, t])

    base, f, g = compare(args, opts, kw, roots, once)

    def ident(arm):
        return arm[1]["old"] if arm[1] else None

    results = {
        "base": (base, []),
        "fifo1": (f[0], [f[1]] if f[1] else []),
        "graph1": (g[0], [g[1]] if g[1] else []),
    }
    try:
        fifo, choice, missing, selected, conflict = schedule(
            args, opts, kw, roots, base, ident(f), ident(g)
        )
    except ERRORS:
        fifo, choice, missing, selected, conflict = (), (), {}, (), True
    cache = {(): base}

    def replay(order):
        updated = roots.copy()
        traces = []
        accepted = []
        for h in order:
            idx, t, expected = missing[h]
            doc = once(scope, h, t)
            trace = dict(old=h, new=t, response=None)
            traces.append(trace)
            if type(doc) is not dict or doc != expected:
                continue
            trace["response"] = digest(doc)
            accepted.append(h)
            a, d, _ = roots[idx]
            updated[idx] = (a, d, lambda s, v=doc: v if s == scope else None)
        key = tuple(accepted)
        if key not in cache:
            result = assess(args, opts, kw, updated)
            if (
                result["clinical_use"]
                or not result["flagged"]
                or any(p not in result["paths"] for p in base["paths"])
            ):
                return base, traces
            cache[key] = result
        return cache[key], traces

    results["fifo2"] = replay(fifo)
    results["graph2"] = replay(choice)
    results["fifo3"] = replay(tuple(missing)[:3])
    result, traces = replay(selected)
    results["graph3"] = (dict(result, budget_conflict=conflict), traces)
    return results
