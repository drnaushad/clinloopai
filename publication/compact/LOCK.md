# Compact projection experiment, synthetic only
Parent d5f0e4decce69081c35f4e254734b2acc5a4a8c0. Development limited to historical workloads (including 323072) and up to four iterations. Preserve all failures. No held-out tuning.
Freeze generator publication.validation.cases.generate with seeds base+n, bases 600000,700000,800000, n=1024,4096,6144. Primary at 6144 targets across three streams. Secondary dense 2048 alternatives and discordant as in frontier. Reuse frontier.dev.measure with 4 warmups, 9 timed rotations, prebuilt input, median wall time. Compare old frontier, ordered tables and candidate. Primary requires median paired peak ratio <=1 and streaming time ratio <1 versus ordered tables, using indexed.bench.memory Python allocation peak. Report prior graph comparison, final-only and witness costs separately. No universal speed or RSS claim.
Require exact prefix support, final witnesses and snapshots, masks and history. Replay frontier.check cases plus seeds 850000..866383 inclusive with prefix witness, SQL final, masks and reverse duplicate checks. Safety regressions block acceptance. Single writer only.
3a5272fb579ea79db53d901a7e85a4837e0ccf6de4910475c7e4b32fdc601cbc  publication/validation/cases.py
7e430b0481e039842228417f6a33e96b8411360a088c9a184f6a24cb28b2e5e0  publication/frontier/dev.py
abf7dd0aed8dc75be47e2efbdcacd39e37ea56380d6f3da2875e308e592b1c74  publication/frontier/engine.py
95b8d595fd887b0503f79a19042b3e814fd4c0cdbf1332150e037605213ccf41  publication/indexed/engine.py
16bb0bd7870e7cacc2f1834f97a8f3664bb3f8f6ee798df6cf137a9d223e0b10  publication/indexed/bench.py
4ab13ebb83a0281961814162be694cbd50d59c4c80fe943e0b9fdff40ff2ade7  publication/indexed/check.py
