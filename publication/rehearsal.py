"""Synthetic planning sensitivity. No enrollment, approval or restart interface."""

import json
import numpy as np
from scipy.stats import t
from .triage import audit

INCIDENTS = frozenset(
    (
        "unauthorized_access",
        "wrong_patient",
        "unsupported_completion",
        "reached_care",
        "integrity_failure",
    )
)
FLOW = frozenset(("eligible", "paired", "incomplete", "failed", "unprocessed"))


def monitor(batches):
    """Replay a complete ordered synthetic ledger. A stop is sticky."""
    result = dict(
        stop=True,
        restart_authorized=False,
        clinical_use=False,
        reason="incomplete_ledger",
    )
    if type(batches) is not list or not batches:
        return result
    for seq, b in enumerate(batches, 1):
        if type(b) is not dict or b.keys() != INCIDENTS | FLOW | {"seq"}:
            return result
        if any(type(v) is not int or v < 0 for v in b.values()) or b["seq"] != seq:
            return result
        if any(b[k] for k in INCIDENTS):
            return dict(result, reason="safety_incident")
        if not b["eligible"] or b["eligible"] != sum(b[k] for k in FLOW - {"eligible"}):
            return result
        if b["eligible"] != b["paired"]:
            return dict(result, reason="hold_for_missingness")
    return dict(result, stop=False, reason="synthetic_rehearsal_only")


def sensitivity():
    # Patient paired contrast +1/-1/0. Discordance 20%, site direction heterogeneity.
    rng = np.random.default_rng(719)
    reps = 5000
    rows = []
    for sites in (8, 16):
        for delta in (0.0, 0.05):
            for spread in (0.0, 0.04):
                shift = rng.choice([-spread, spread], size=(reps, sites))
                n = rng.binomial(100, 0.85, size=shift.shape)
                discord = rng.binomial(n, 0.2)
                plus = rng.binomial(discord, 0.5 + (delta + shift) / 0.4)
                contrast = (2 * plus - discord) / n
                cutoff = (
                    t.ppf(0.975, sites - 1)
                    * contrast.std(axis=1, ddof=1)
                    / np.sqrt(sites)
                )
                hits = (np.abs(contrast.mean(axis=1)) > cutoff) & (cutoff > 0)
                rows.append(
                    dict(
                        sites=sites,
                        delta=delta,
                        site_shift=spread,
                        rejected=int(hits.sum()),
                        replicates=reps,
                    )
                )
    return rows


def run():
    return dict(audit=audit(), planning=sensitivity(), clinical_use=False)


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
