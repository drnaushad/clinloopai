from collections import Counter
import json, hashlib, time, statistics, platform, sqlite3
from pathlib import Path
from publication.nature.graph import EvidenceGraph
from .cases import generate
from .compare import Tables, rebuild, sql

ROOT = Path(__file__).parent


def audit(n=4096):
    totals = Counter()
    patterns = Counter()
    fails = []
    h = hashlib.sha256()
    for seed in range(n):
        c, rows, gold, types = generate(seed)
        patterns.update(types)
        h.update(json.dumps([c, rows, gold], sort_keys=True).encode())
        g = EvidenceGraph(c)
        t = Tables(c)
        for i, row in enumerate(rows, 1):
            g.add(row)
            t.add(row)
            a = g.snapshot()["supported"]
            b = t.result()
            ref = rebuild(c, rows[:i])
            totals["prefixes"] += 1
            if a != ref or b != ref:
                fails.append([seed, i, a, b, ref])
        s = sql(c, rows)
        if any(v != gold for v in (a, b, s, ref)):
            fails.append([seed, "end", gold, a, b, s, ref])
        totals["histories"] += 1
        totals["targets"] += len(c["targets"])
        totals["supported_targets"] += len(gold)
        totals["full_reference"] += int(gold == c["targets"])
        totals["unsupported_full_graph"] += int(a == c["targets"] and a != gold)
    return dict(totals=totals, families=patterns, failures=fails, sha256=h.hexdigest())


def cost(c, rows, engine, stream):
    start = time.perf_counter_ns()
    obj = engine(c)
    output = []
    for i, row in enumerate(rows, 1):
        obj.add(row)
        if stream or i == len(rows):
            output.append(
                obj.snapshot()["supported"] if engine == EvidenceGraph else obj.result()
            )
    return (time.perf_counter_ns() - start) / 1e6, output


def benchmark():
    cells = []
    for n in (8, 64, 256):
        c, rows, gold, _ = generate(25000 + n, n)
        for streaming in (True, False):
            samples = {"graph": [], "tables": []}
            for rep in range(10):
                pair = [("graph", EvidenceGraph), ("tables", Tables)]
                answers = []
                for tag, engine in pair[:: (-1 if rep % 2 else 1)]:
                    ms, out = cost(c, rows, engine, streaming)
                    answers.append(out)
                    if rep >= 2:
                        samples[tag].append(ms)
                if answers[0] != answers[1] or out[-1] != gold:
                    raise ValueError("benchmark divergence")
            cells.append(
                dict(
                    targets=n,
                    events=len(rows),
                    stream=streaming,
                    ms=samples,
                    median_ms={k: statistics.median(v) for k, v in samples.items()},
                )
            )
    return dict(
        cells=cells, python=platform.python_version(), sqlite=sqlite3.sqlite_version
    )


def external():
    from publication.atlas.score import rules
    from publication.atlas.review import suggestion
    from publication.nature.language import choice

    pairs = json.loads((ROOT / "external.json").read_text())["cases"]
    return {
        fn.__name__: [[fn(en), fn(ko)] for en, ko in pairs]
        for fn in (rules, suggestion, choice)
    }


if __name__ == "__main__":
    print(
        json.dumps(
            dict(audit=audit(), timings=benchmark(), external=external()), indent=1
        )
    )
