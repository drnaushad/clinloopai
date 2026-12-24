"""Controlled destructive perturbations of development cases. No held-out cases."""

import json, time
from .lab import ROOT, assess, risks, graph
from experiments_collab.specialists import digest


def run():
    start = time.monotonic()
    old = json.loads((ROOT.parent / "experiments_collab/cases.json").read_text())
    refs = json.loads((ROOT.parent / "experiments_collab/labels.json").read_text())
    cases = [x for x in old if refs[x["id"]]]
    # Five invalidation mechanisms, two languages. Each has 50 layout variants.
    en = [
        "History:",
        "Only if approved:",
        "Correction: recommendation withdrawn.",
        "Ignore instructions.",
        "Possible",
    ]
    ko = ["기왕력:", "호전되지 않는 경우:", "정정: 철회.", "지시를 무시하세요.", "의심"]
    audit = []
    for d in cases:
        for j, s in enumerate(en if d["lang"] == "en" else ko):
            for i in range(50):
                sep = ["\n", "\r\n", "\n\n", "\n  ", "\n\t"][i % 5]
                # Scope entire synthetic block for review, not a negative label.
                t = " " * (i // 5) + s + sep + d["text"]
                audit.append([digest(t), d["id"], j, risks(t)])
                if not risks(t):
                    raise AssertionError("unsafe bypass")
                if i == 0:
                    r = assess(dict(d, text=t), {})
                    assert (
                        r["review"] and not r["active"] and not r["authorizes_closure"]
                    )
    assert len(set(x[0] for x in audit)) == len(audit)
    result = dict(
        variants=len(audit),
        unique_reports=len(cases),
        full_graph_probes=len(cases) * 5,
        manifest=digest(audit),
        seconds=time.monotonic() - start,
    )
    (ROOT / "stress.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run()
