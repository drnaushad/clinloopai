"""Run from checkout with PYTHONPATH=. python -B experiments_collab/infer.py."""

import json, time
from specialists import ROOT, ROLE, FOCUS, PINS, binding, digest
from src.clinloop_engine import public_model_gateway as g, catalogue_instances as reader
from src.clinloop_engine.local_llm_engine import _ollama_json

CASES = "effba8c31acdc681a0223f30cfd6d662c0672c330bab7b66e3daee65a7fe2919"


def check():
    tags = {r["name"]: r["digest"] for r in _ollama_json("GET", "/api/tags")["models"]}
    if (
        set(PINS) != set(ROLE)
        or set(PINS) != set(g.PUBLIC_MODELS)
        or any(tags.get(n) != d for n, d in PINS.items())
    ):
        raise RuntimeError("Installation mismatch")


def run():
    start = time.monotonic()
    docs = json.loads((ROOT / "cases.json").read_text())
    if digest(docs) != CASES:
        raise ValueError("Unapproved cohort")
    check()
    with (ROOT / "outputs.jsonl").open("x") as log:
        for name in ROLE:
            check()
            for doc in docs:
                if time.monotonic() - start > 10800:
                    raise TimeoutError
                t = time.monotonic()
                row = dict(
                    id=doc["id"], name=name, binding=binding(doc, name), ok=False
                )
                try:
                    adapter = g.model_adapter(name)

                    def call(prompt, system):
                        focus = FOCUS[ROLE[name]]
                        if focus:
                            system += "\n" + focus
                        row["prompt"] = digest([system, prompt])
                        res = adapter(prompt, system)
                        row.update(
                            raw=res.get("text", ""),
                            tokens=res.get("tokens_generated"),
                            stop=res.get("done_reason"),
                        )
                        return res

                    call.compact_catalogue = adapter.compact_catalogue
                    b = reader.read_instances(doc["text"], call)
                    row.update(
                        ok=bool(
                            b.get("available")
                            and b.get("model") == name
                            and not b.get("authorizes_closure", True)
                            and b.get("human_review_required")
                            and b.get("clinical_use_authorized") is False
                        ),
                        reason=b.get("reason"),
                        incomplete=b.get("verification_incomplete"),
                    )
                except Exception as exc:
                    row["error"] = type(exc).__name__
                row["seconds"] = round(time.monotonic() - t, 4)
                row["checksum"] = digest(row)
                print(json.dumps(row), file=log, flush=True)
        check()


if __name__ == "__main__":
    run()
