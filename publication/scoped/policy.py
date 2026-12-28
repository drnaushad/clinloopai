"""Fictional fixed-snapshot reconciliation. No clinical workflow actions."""

from copy import deepcopy
from publication.revision.policy import (
    reconcile,
    bind,
    binding,
    confirm,
    review,
    checked,
    digest,
    inventory,
)


def partition(rows, disputes):
    """Transitive isolation over event identity, parentage, target and chain."""
    links = {}
    for row in rows:
        if not row["target"]:
            return None
        nodes = [
            ("key", row["key"]),
            ("target", row["target"]),
            ("chain", row["chain"]),
        ]
        if row["parent"]:
            nodes.append(("key", row["parent"][0]))
        for node in nodes:
            links.setdefault(node, set()).update(nodes)
    queue = [("key", k) for k in disputes]
    blocked = set()
    while queue:
        n = queue.pop()
        if n not in blocked:
            blocked.add(n)
            queue.extend(links[n] - blocked)
    return {v for tag, v in blocked if tag == "key"}


def pinned(fn):
    if fn is None:
        return None
    cache = {}

    def get(k):
        if k not in cache:
            cache[k] = deepcopy(fn(k))
        return cache[k]

    return get


def compare(args, options, *, retry, issuer, resolver=None):
    """Return original and scoped results from identical provider snapshots."""
    args, opts, retry = deepcopy(args), dict(options), deepcopy(retry)
    for k in ("custody", "registry", "authority", "adjudicator", "fetch"):
        opts[k] = pinned(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    issuer = pinned(issuer)
    base = reconcile(args, opts, retry=retry, issuer=issuer, resolver=resolver)
    same = (base, base)
    if base["state"] != "reconcile" or len(base["excluded"]) < 2 or not issuer:
        return same
    try:
        p, _, lang, log = args
        c = p["c"]
        scope = digest(c)
        q, nq = opts["replacement"]
        r, nr = retry
        current = opts["custody"](scope)["current"]
        expected = checked(c, p["epoch"], log, current)
        if (
            opts["registry"](scope)["manifest"]["keys"] != expected
            or review(**p)["state"] != "consistent_views"
        ):
            return same
        before = {digest(x): x for x in p["rows"]}
        after = {digest(x): x for x in r["rows"]}
        disputes = {before[h]["key"] for h in before.keys() - after.keys()}
        absent = {after[h]["key"] for h in after.keys() - before.keys()} - {
            x["key"] for x in before.values()
        }
        if not disputes or not absent or disputes | absent != set(base["excluded"]):
            return same
        blocked = partition([*before.values(), *after.values()], disputes)
        if blocked is None or not absent - blocked:
            return same
        ticket = bind(p, q, r, log)
        for i, (pkt, notes, provider, role, token) in enumerate(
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
            cert = provider(scope)
            if (
                type(cert) is not dict
                or set(cert) != {"role", "binding", "custody", "register"}
                or cert["role"] != role
                or cert["binding"] != token
                or digest(pkt["c"]) != scope
                or pkt["epoch"] != p["epoch"] + i
                or inventory(c, pkt["rows"])["keys"] != expected
            ):
                return same
            custody = cert["custody"]
            if digest(custody["prior"]) != digest(current):
                return same
            decision = confirm(
                pkt,
                notes,
                lang,
                log,
                custody=lambda _: custody,
                registry=lambda _: cert["register"],
            )
            if decision["state"] != "observations_agree" or decision["flagged"]:
                return same
            current = custody["current"]
            if i == 1:
                first = decision["paths"]
        if first != decision["paths"] or any(
            path not in first for path in base["paths"]
        ):
            return same
        gained = []
        recovered = set()
        for path in first:
            keys = {key for key, v in path[1]}
            if not keys & absent or keys & blocked or path in base["paths"]:
                continue
            if any(len(expected[key]) != 1 for key in keys):
                continue
            gained.append(path)
            recovered.update(keys & absent)
        if not gained:
            return same
        return base, dict(
            base,
            paths=sorted(base["paths"] + gained),
            recovered=gained,
            state="partial_reconciliation",
            flagged=True,
            excluded=sorted(set(base["excluded"]) - recovered),
            receipt=dict(
                binding=ticket,
                restored=sorted(recovered),
                disputed=sorted(disputes),
                blocked=sorted(blocked),
            ),
        )
    except (
        ValueError,
        TypeError,
        IndexError,
        KeyError,
        OverflowError,
        OSError,
        RuntimeError,
        RecursionError,
    ):
        return same
