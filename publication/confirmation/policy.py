"""Offline fictional confirmation only. No provider configured; no clinical use."""

from copy import deepcopy
from publication.origin.continuity import guarded_read
from publication.origin.policy import digest, checked, inventory
from publication.upstream.policy import review
from publication.transfer.guard import reconcile

ROLE = "independent-revision-register/v1"


def register(c, rows, epoch):
    # Simulation only. A register stores exact event commitments, never outcomes.
    return dict(role=ROLE, epoch=epoch, manifest=inventory(c, rows))


def restore(c, key, missing, rows, fetch):
    # All absent bytes must match the independently pinned log. A fork,
    # a missing current fact or uncertain ordering cannot be resolved here.
    if not missing or fetch is None:
        return False
    by_version = {}
    for r in rows:
        if r["v"] is None:
            return False
        by_version.setdefault(r["v"], set()).add(digest(r))
    if not by_version or any(len(x) != 1 for x in by_version.values()):
        return False
    high = max(by_version)
    for h in sorted(missing):
        r = deepcopy(fetch(h))
        if (
            type(r) is not dict
            or digest(r) != h
            or inventory(c, [r])["keys"] != {key: [h]}
        ):
            return False
        v = r["v"]
        if v is None or v >= high or v in by_version:
            return False
        by_version[v] = {h}
    return True


def confirm(packet, notes, lang, log, *, custody=None, registry=None, fetch=None):
    hold = dict(
        state="hold",
        paths=[],
        flagged=True,
        clinical_use=False,
        excluded=[],
        restored=[],
        deferred=[],
    )
    try:
        packet, notes, log = deepcopy((packet, notes, log))
        c = packet["c"]
        scope = digest(c)
        record = deepcopy(custody(scope)) if custody else None
        base = guarded_read(packet, notes, lang, log, custody=lambda _: record)
        if base["state"] == "hold":
            return hold
        epoch = packet["epoch"]
        # The provider and epoch are custody inputs, never accepted from notices.
        fallback = dict(
            hold, state="unconfirmed", excluded=base["excluded"], deferred=base["paths"]
        )
        if registry is None:
            return fallback
        proof = deepcopy(registry(scope))
        if (
            type(proof) is not dict
            or set(proof) != {"role", "epoch", "manifest"}
            or proof["role"] != ROLE
            or type(proof["epoch"]) is not int
            or proof["epoch"] != epoch
        ):
            return fallback
        manifest = proof["manifest"]
        if (
            type(manifest) is not dict
            or set(manifest) != {"context", "keys", "schema"}
            or manifest["schema"] != "fictional-v1"
            or manifest["context"] != scope
            or type(manifest["keys"]) is not dict
            or reconcile(c, [], manifest, digest(manifest))["state"] == "hold"
        ):
            return fallback
        expected = checked(c, epoch, log, record["current"])
        seen = inventory(c, packet["rows"])["keys"]
        registered = manifest["keys"]
        transport = review(**packet)
        if transport["state"] == "hold":
            return hold
        blocked = set(transport["excluded"])
        repaired = set()
        for key in expected.keys() | registered.keys() | seen.keys():
            need = expected.get(key)
            if key in blocked or not need or registered.get(key) != need:
                blocked.add(key)
            elif need != seen.get(key):
                present = set(seen.get(key, []))
                wanted = set(need)
                ok = False
                if present and present < wanted:
                    try:
                        ok = restore(
                            c,
                            key,
                            wanted - present,
                            [r for r in packet["rows"] if r["key"] == key],
                            fetch,
                        )
                    except (
                        KeyError,
                        TypeError,
                        ValueError,
                        RuntimeError,
                        OSError,
                        OverflowError,
                        RecursionError,
                    ):
                        ok = False
                if ok:
                    repaired.add(key)
                else:
                    blocked.add(key)
        kept = []
        deferred = []
        for p in transport["paths"]:
            keys = {k for k, v in p[1]}
            if keys & blocked or (p not in base["paths"] and not (keys & repaired)):
                deferred.append(p)
            else:
                kept.append(p)
        return dict(
            state="reconcile" if blocked or repaired else "observations_agree",
            flagged=bool(blocked or repaired),
            paths=kept,
            clinical_use=False,
            excluded=sorted(blocked),
            restored=sorted(repaired),
            deferred=deferred,
        )
    except (
        ValueError,
        KeyError,
        TypeError,
        OverflowError,
        RecursionError,
        OSError,
        RuntimeError,
    ):
        return hold
