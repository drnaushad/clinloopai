"""Read-only latest-version projection after a synthetic bulk load."""

import hashlib, json, sqlite3, time, resource
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from .cohort import histories, TRUTH

QUERY = """
WITH page AS (SELECT * FROM obligation WHERE id>? ORDER BY id LIMIT ?),
matches AS (
 SELECT o.id,e.target,e.episode,
 NOT EXISTS (SELECT 1 FROM event v WHERE v.site=o.site AND v.patient=o.patient
   AND v.logical=e.logical AND v.revision>e.revision AND v.recorded<=o.due) AS current
 FROM page o JOIN event e ON e.site=o.site AND e.patient=o.patient
 WHERE e.kind='sample' AND e.recorded<=o.due AND e.occurred BETWEEN o.start AND o.due
)
SELECT id, max(target IS NOT NULL),
 max(coalesce(episode=1 AND target='A',0))+2*max(coalesce(episode=1 AND target='B',0)),
 max(coalesce(current AND episode=1 AND target='A',0))+2*max(coalesce(current AND episode=1 AND target='B',0))
FROM page LEFT JOIN matches USING(id) GROUP BY id ORDER BY id
"""


def scan(db, size, refs):
    last = -1
    h = hashlib.sha256()
    counts = {k: Counter() for k in ("window", "union", "current")}
    errors = Counter()
    pages = []
    while True:
        t = time.perf_counter()
        rows = db.execute(QUERY, (last, size)).fetchall()
        if not rows:
            break
        pages.append(time.perf_counter() - t)
        for i, any_event, union, current in rows:
            if i != last + 1:
                raise ValueError("page gap")
            last = i
            gold = TRUTH[refs[i]]
            for name, pred in zip(counts, (any_event == 1, union == 3, current == 3)):
                counts[name][
                    ("t" if pred == (gold == 3) else "f") + ("p" if pred else "n")
                ] += 1
            if current != gold:
                errors[refs[i]] += 1
            h.update(bytes([any_event, union, current]))
    if last + 1 != len(refs):
        raise ValueError("incomplete")
    return dict(
        counts=counts,
        target_errors=errors,
        pages=len(pages),
        sha256=h.hexdigest(),
        p95_page_ms=round(1000 * sorted(pages)[int(0.95 * len(pages))], 3),
    )


def run(n=100000):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "synthetic.db"
        db = sqlite3.connect(path)
        db.executescript("""
        CREATE TABLE obligation(id INTEGER PRIMARY KEY,site,patient,start,due,UNIQUE(site,patient));
        CREATE TABLE event(site,patient,logical,revision,recorded,occurred,episode,kind,target,
           PRIMARY KEY(site,patient,logical,revision)) WITHOUT ROWID;
        """)
        refs = []
        start = time.perf_counter()
        with db:
            for ob, family, events in histories(n):
                db.execute("INSERT INTO obligation VALUES(?,?,?,?,?)", ob)
                db.executemany("INSERT INTO event VALUES(?,?,?,?,?,?,?,?,?)", events)
                refs.append(family)
        loaded = time.perf_counter()
        a = scan(db, 500, refs)
        end = time.perf_counter()
        db.close()
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        b = scan(db, 347, refs)
        elapsed = time.perf_counter() - end
        count = db.execute("SELECT count(*) FROM event").fetchone()[0]
        check = db.execute("PRAGMA integrity_check").fetchone()[0]
        db.close()
        return dict(
            obligations=n,
            events=count,
            bytes=path.stat().st_size,
            integrity=check,
            families=Counter(refs),
            write_s=round(loaded - start, 3),
            scan_s=round(end - loaded, 3),
            restart_s=round(elapsed, 3),
            first=a,
            reopen=b,
            rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
