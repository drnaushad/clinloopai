"""Optional fictional retry on a fixed source snapshot. No configured providers."""

from copy import deepcopy
from publication.reissue.policy import binding, verify
from publication.confirmation.policy import confirm
from publication.origin.policy import digest, inventory, checked
from publication.upstream.policy import review


def bind(p, q, r, log):
    return digest(["retry-v1", p, q, r, log])


def check_decisions(old, current, missing, extras, decisions):
    # Every discarded observation needs a disposition tied to exact content.
    if type(decisions) is not list or len(decisions) != len(extras):
        return False
    used = set()
    for item in decisions:
        if type(item) is not list or len(item) != 3:
            return False
        kind, h, new = item
        if h not in extras or h in used or new not in current:
            return False
        used.add(h)
        x, y = old[h], current[new]
        if not y["valid"] or x["v"] is None or y["v"] is None:
            return False
        if kind == "artifact":
            if x["valid"] or dict(x, valid=True) != y or new not in old:
                return False
        elif kind == "superseded":
            if new not in missing or x["v"] >= y["v"] or dict(x, v=y["v"]) != y:
                return False
        else:
            return False
    return used == extras


def reconcile(args, options, *, retry=None, issuer=None, resolver=None):
    p, notes, lang, log = deepcopy(args)

    def pin(fn):
        cache = {}

        def get(scope):
            if scope not in cache:
                cache[scope] = deepcopy(fn(scope))
            return cache[scope]

        return get if fn else None

    opts = dict(options)
    for k in ("custody", "registry", "authority", "adjudicator", "fetch"):
        opts[k] = pin(opts.get(k))
    opts["replacement"] = deepcopy(opts.get("replacement"))
    base = verify(p, notes, lang, log, **opts)
    if base["state"] != "reconcile" or not base["excluded"] or not issuer or not retry:
        return base
    try:
        c = p["c"]
        scope = digest(c)
        q, first_text = opts["replacement"]
        r, text = deepcopy(retry)
        anchor = bind(p, q, r, log)
        prior = opts["authority"](scope)
        renewal = deepcopy(issuer(scope))
        expected = checked(c, p["epoch"], log, opts["custody"](scope)["current"])
        if expected != opts["registry"](scope)["manifest"]["keys"]:
            return base
        if review(**p)["state"] != "consistent_views":
            return base
        last = opts["custody"](scope)["current"]
        for index, (pkt, words, authority, role, ticket) in enumerate(
            (
                (q, first_text, prior, "independent-reissue-v1", binding(p, q, log)),
                (r, text, renewal, "independent-retry-v1", anchor),
            ),
            1,
        ):
            if (
                type(authority) is not dict
                or set(authority) != {"role", "binding", "custody", "register"}
                or authority["role"] != role
                or authority["binding"] != ticket
                or digest(pkt["c"]) != scope
                or pkt["epoch"] != p["epoch"] + index
            ):
                return base
            custody = authority["custody"]
            reg = authority["register"]
            if (
                digest(custody["prior"]) != digest(last)
                or reg["manifest"]["keys"] != expected
            ):
                return base
            answer = confirm(
                pkt, words, lang, log, custody=lambda _: custody, registry=lambda _: reg
            )
            if (
                answer["state"] not in ("observations_agree", "reconcile")
                or review(**pkt)["state"] != "consistent_views"
            ):
                return base
            last = custody["current"]
        if answer["state"] != "observations_agree" or answer["flagged"]:
            return base
        current = {digest(x): x for x in r["rows"]}
        old = {digest(x): x for x in p["rows"]}
        if inventory(c, r["rows"])["keys"] != expected or any(
            digest(x) not in current for x in q["rows"]
        ):
            return base
        missing = current.keys() - old.keys()
        extras = old.keys() - current.keys()
        if not missing and not extras:
            return base
        decisions = []
        if extras:
            if not resolver:
                return base
            proof = deepcopy(resolver(scope))
            if (
                type(proof) is not dict
                or set(proof) != {"role", "binding", "decisions"}
                or proof["role"] != "independent-resolution-v1"
                or proof["binding"] != anchor
            ):
                return base
            decisions = proof["decisions"]
            if not check_decisions(old, current, missing, extras, decisions):
                return base
        for key in base["excluded"]:
            rows = [x for x in current.values() if x["key"] == key]
            if len(rows) != 1 or not rows[0]["valid"] or rows[0]["v"] is None:
                return base
        fresh = answer["paths"]
        gained = [path for path in fresh if path not in base["paths"]]
        if not gained or any(path not in fresh for path in base["paths"]):
            return base
        return dict(
            base,
            paths=fresh,
            recovered=gained,
            excluded=[],
            deferred=[],
            flagged=True,
            state="verified_retry",
            receipt=dict(
                binding=anchor,
                epoch=r["epoch"],
                added=sorted(missing),
                decisions=decisions,
            ),
        )
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        RecursionError,
        OverflowError,
        OSError,
        RuntimeError,
    ):
        return base
