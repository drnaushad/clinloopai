"""Offline research only. Trust inputs must come from independent custody."""

from copy import deepcopy
from publication.confirmation.policy import confirm
from publication.origin.policy import digest, inventory, checked
from publication.upstream.policy import review


def binding(packet, renewed, log):
    return digest(["reissue-v1", packet, renewed, log])


def verify(
    packet,
    notes,
    lang,
    log,
    *,
    custody,
    registry,
    fetch=None,
    replacement=None,
    authority=None,
    adjudicator=None
):
    p, n, l = deepcopy((packet, notes, log))

    def snapshot(callback):
        cache = {}

        def get(k):
            if k not in cache:
                cache[k] = deepcopy(callback(k))
            return cache[k]

        return get

    old = snapshot(custody) if custody else None
    reg = snapshot(registry) if registry else None
    base = confirm(p, n, lang, l, custody=old, registry=reg, fetch=fetch)
    result = dict(base, recovered=[], prior_exclusions=base["excluded"], receipt=None)
    if (
        not base["excluded"]
        or base["state"] != "reconcile"
        or not authority
        or not replacement
    ):
        return result
    try:
        new, text = deepcopy(replacement)
        c = p["c"]
        scope = digest(c)
        ticket = binding(p, new, l)
        record = deepcopy(authority(scope))
        if (
            new["c"] != c
            or new["epoch"] != p["epoch"] + 1
            or set(record) != {"role", "binding", "custody", "register"}
            or record["role"] != "independent-reissue-v1"
            or record["binding"] != ticket
        ):
            return result
        renewed = record["custody"]
        if digest(renewed["prior"]) != digest(old(scope)["current"]):
            return result
        # Same immutable snapshot. A changed source is a new clinical question.
        expected = checked(c, p["epoch"], l, old(scope)["current"])
        if (
            expected != reg(scope)["manifest"]["keys"]
            or inventory(c, new["rows"])["keys"] != expected
        ):
            return result
        after = confirm(
            new,
            text,
            lang,
            l,
            custody=lambda _: renewed,
            registry=lambda _: record["register"],
        )
        if after["state"] != "observations_agree" or after["flagged"]:
            return result
        if review(**p)["state"] != "consistent_views":
            return result
        original = {digest(r): r for r in p["rows"]}
        current = {digest(r): r for r in new["rows"]}
        extras = original.keys() - current.keys()
        if extras:
            # An omitted withdrawal is potentially real. Require independent,
            # explicit transport-error disposition for this exact artifact.
            if not adjudicator:
                return result
            proof = deepcopy(adjudicator(scope))
            if proof != dict(
                role="transport-error-v1", binding=ticket, rejected=sorted(extras)
            ):
                return result
            for h in extras:
                r = original[h]
                if (
                    r["valid"]
                    or r["v"] is None
                    or digest(dict(r, valid=True)) not in current
                ):
                    return result
        missing = current.keys() - original.keys()
        seen = {r["key"] for r in original.values()}
        # A changed or competing head under a present key remains unresolved.
        if any(current[h]["key"] in seen for h in missing):
            return result
        if not extras and not missing:
            return result
        for key in base["excluded"]:
            rows = [r for r in current.values() if r["key"] == key]
            if len(rows) != 1 or rows[0]["v"] is None or not rows[0]["valid"]:
                return result
        fresh = after["paths"]
        if any(path not in fresh for path in base["paths"]):
            return result
        gained = [path for path in fresh if path not in base["paths"]]
        if not gained:
            return result
        return dict(
            result,
            paths=fresh,
            recovered=gained,
            excluded=[],
            deferred=[],
            flagged=True,
            state="verified_reissue",
            receipt=dict(
                binding=ticket,
                added=sorted(missing),
                rejected=sorted(extras),
                epoch=new["epoch"],
            ),
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OverflowError,
        RecursionError,
        OSError,
        RuntimeError,
    ):
        return result
