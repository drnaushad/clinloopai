"""Optional historical barrier for a fixed source partition and cutoff.

Issued checkpoints must come from external trusted storage, never packet fields.
No provider is configured by default. The local fixtures simulate these inputs.
"""

from copy import deepcopy
from .policy import checked, digest
from .notices import read


def guarded_read(packet, notes, lang, log, *, custody=None):
    hold = dict(state="hold", flagged=True, excluded=[], paths=[], clinical_use=False)
    if custody is None:
        return hold
    try:
        packet, notes, log = deepcopy((packet, notes, log))
        epoch = packet["epoch"]
        c = packet["c"]
        # The custodian owns the expected epoch, not the recipient.
        record = deepcopy(custody(digest(c)))
        if (
            type(record) is not dict
            or set(record) != {"current", "prior", "provenance"}
            or record["provenance"] != "independent_pre_export"
        ):
            return hold
        current = record["current"]
        checked(c, epoch, log, current)
        prior = record["prior"]
        if prior is not None:
            # Same as-of snapshot across re-exports. No inferred mapping to a
            # different patient, cutoff or version scheme.
            if (
                type(prior) is not dict
                or prior["epoch"] >= epoch
                or prior["count"] > len(log)
            ):
                return hold
            checked(c, prior["epoch"], log[: prior["count"]], prior)
        elif epoch != 1:
            # Require continuity except for explicitly identified genesis.
            return hold
        return read(packet, notes, lang, log, current)
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        OSError,
        RuntimeError,
    ):
        return hold
