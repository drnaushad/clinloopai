"""Offline synthetic experiment. Fixed prompts only."""

import json, re, time
from pathlib import Path
from publication.atlas.model_run import BASE, PINS, digest, _ollama_json, request

ROOT = Path(__file__).parent
CASES = json.loads((ROOT / "probe.json").read_text())
DOCS = {
    f"{lang}{i}": ("\n".join(row[j : j + 2]), row[4])
    for i, row in enumerate(CASES)
    for j, lang in [(0, "en"), (2, "ko")]
}
EXAMPLES = [
    ("Refer to endocrinology.\nTreatment plan pending.", 1),
    ("Only if symptoms worsen\nArrange a pulmonology review.", 0),
    ("Examination today.\nA hepatology opinion is requested.", 2),
    ("내분비내과 진료 권장.\n계획 미정.", 1),
    ("증상 악화 시에만\n호흡기내과 진료 권고.", 0),
    ("오늘 검사.\n간담도내과 전문의 소견 요청.", 2),
]


def payload(name, key, arm):
    text = DOCS[key][0]
    d = request(name, text)
    if arm == "retrieval":
        pool = EXAMPLES[:3] if key.startswith("en") else EXAMPLES[3:]

        def grams(x):
            s = re.sub(r"\s+", " ", x.lower())
            return set(zip(s, s[1:]))

        t = grams(text)

        def score(x):
            v = grams(x[0])
            return len(t & v) / len(t | v)

        example, label = max(pool, key=score)
        d["prompt"] = (
            f"Example (first line, second line):\n{example}\nAnswer: {label}\n\n"
            + d["prompt"]
        )
    return d


def run():
    start = time.monotonic()
    with (ROOT / "raw.jsonl").open("x") as log:
        for j, name in enumerate(PINS):
            tags = _ollama_json("GET", "/api/tags", base=BASE)["models"]
            if {m["name"]: m["digest"] for m in tags}.get(name) != PINS[name]:
                raise ValueError("pin")
            for i in range(len(CASES)):
                for lang in (["en", "ko"] if (j + i) % 2 == 0 else ["ko", "en"]):
                    key = f"{lang}{i}"
                    for arm in (
                        ["direct", "retrieval"]
                        if (j + i) % 2 == 0
                        else ["retrieval", "direct"]
                    ):
                        p = payload(name, key, arm)
                        row = dict(
                            model=name,
                            pin=PINS[name],
                            case=key,
                            arm=arm,
                            request=digest(p),
                        )
                        t = time.monotonic()
                        if t - start >= 1500:
                            return
                        try:
                            r = _ollama_json(
                                "POST",
                                "/api/generate",
                                p,
                                timeout=min(90, 1500 - (t - start)),
                                base=BASE,
                            )
                            if r.get("model") != name:
                                raise ValueError("returned model")
                            row.update(
                                {
                                    k: r.get(k)
                                    for k in (
                                        "response",
                                        "thinking",
                                        "done",
                                        "done_reason",
                                        "eval_count",
                                        "prompt_eval_count",
                                        "total_duration",
                                    )
                                }
                            )
                        except Exception as exc:
                            row["error"] = type(exc).__name__
                        row["seconds"] = round(time.monotonic() - t, 5)
                        print(json.dumps(row, ensure_ascii=False), file=log, flush=True)
            print(name, round(time.monotonic() - start), flush=True)


if __name__ == "__main__":
    run()
