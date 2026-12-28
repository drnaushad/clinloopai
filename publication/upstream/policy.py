"""Offline synthetic counterfactual. No trust establishment or clinical actions."""

from copy import deepcopy
from publication.transfer.guard import reconcile, digest, inventory
from publication.edges.engine import DirectGraph


def seal(c, rows, origin, epoch):
    return dict(origin=origin, epoch=epoch, manifest=inventory(c, rows))


def review(c, rows, primary, ledger, *, epoch, pins):
    hold = dict(state="hold", flagged=True, excluded=[], paths=[], clinical_use=False)
    try:
        c, rows, pair, pins = deepcopy((c, rows, [primary, ledger], pins))
        if (
            type(epoch) is not int
            or epoch <= 0
            or type(pins) is not dict
            or set(pins) != {"export", "journal"}
        ):
            return hold
        exclude = set()
        for source, env in zip(("export", "journal"), pair):
            if (
                type(env) is not dict
                or set(env) != {"origin", "epoch", "manifest"}
                or env["origin"] != source
                or type(env["epoch"]) is not int
                or env["epoch"] != epoch
                or digest(env) != pins[source]
            ):
                return hold
            ref = env["manifest"]
            if type(ref) is not dict or set(ref) != {"schema", "context", "keys"}:
                return hold
            decision = reconcile(c, rows, ref, digest(ref))
            if decision["state"] == "hold":
                return hold
            exclude.update(decision["keys"])
        # Apply the union before winner selection. Never delete just a void.
        graph = DirectGraph(c)
        for row in rows:
            if row["key"] not in exclude:
                graph.add(row)
        paths = sorted(
            [t, [list(v) for v in proof]]
            for t, group in graph.paths.items()
            for proof in group
        )
        return dict(
            state="reconcile" if exclude else "consistent_views",
            flagged=bool(exclude),
            excluded=sorted(exclude),
            paths=paths,
            clinical_use=False,
        )
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
        return hold
