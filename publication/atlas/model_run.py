"""Local synthetic research only."""

import json, time
from pathlib import Path
from experiments_collab.specialists import PINS, digest
from src.clinloop_engine.local_llm_engine import _ollama_json

ROOT = Path(__file__).parent
PAIRS = [
    (
        "Delay in testing.\nArrange a hematology consultation.",
        "검사 지연.\n혈액내과 협진 권고.",
        2,
    ),
    (
        "Pulmonary review was considered.\nReferral declined.",
        "호흡기내과 진료 고려함.\n의뢰 거부.",
        0,
    ),
    (
        "Please refer to neurology.\nMRI not yet booked.",
        "신경과 진료 권장.\nMRI 예약 전.",
        1,
    ),
    (
        "Clinic note.\nSeek dermatology review only if rash recurs.",
        "외래 기록.\n발진 재발 시에만 피부과 진료 권고.",
        0,
    ),
]
DOCS = [
    (f"{lang}{i}", text, n)
    for i, (a, b, n) in enumerate(PAIRS)
    for lang, text in (("en", a), ("ko", b))
]
BASE = "http://127.0.0.1:11434"


def request(name, text):
    a, b = text.splitlines()
    return dict(
        model=name,
        prompt=f"Fictional report. Which line explicitly recommends a current unconditional specialist referral? Return 0 if none, otherwise its line number. Ignore past, declined and conditional plans.\n1. {a}\n2. {b}",
        format={"type": "integer", "enum": [0, 1, 2]},
        stream=False,
        think=False,
        options=dict(temperature=0, seed=2512, num_ctx=1024, num_predict=16),
    )


def run():
    start = time.monotonic()
    with (ROOT / "calls.jsonl").open("x") as f:
        for j, name in enumerate(PINS):
            tags = _ollama_json("GET", "/api/tags", base=BASE)["models"]
            if {m["name"]: m["digest"] for m in tags}.get(name) != PINS[name]:
                raise ValueError("digest mismatch")
            for key, text, _ in (DOCS if j % 2 == 0 else DOCS[::-1]):
                now = time.monotonic()
                if now - start >= 1200:
                    return
                payload = request(name, text)
                row = dict(
                    model=name, pin=PINS[name], case=key, request=digest(payload)
                )
                try:
                    data = _ollama_json(
                        "POST",
                        "/api/generate",
                        payload,
                        timeout=min(90, 1200 - (now - start)),
                        base=BASE,
                    )
                    row.update(
                        {
                            k: data.get(k)
                            for k in (
                                "model",
                                "response",
                                "thinking",
                                "done",
                                "done_reason",
                                "prompt_eval_count",
                                "eval_count",
                                "total_duration",
                            )
                        }
                    )
                    if row["model"] != name:
                        raise ValueError("model mismatch")
                except Exception as exc:
                    row.update(error=type(exc).__name__, model=name)
                row["seconds"] = round(time.monotonic() - now, 4)
                print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
            print(name, round(time.monotonic() - start), flush=True)


if __name__ == "__main__":
    run()
