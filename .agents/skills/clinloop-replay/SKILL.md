---
name: clinloop-replay
description: Reproduce ClinLoopAI frozen synthetic study and graph results, investigate an evidence mismatch, or audit target-level coverage without running new inference.
---
Start at the research checkout. Record git status and commit. Use python -B publication/gate.py to check the pins, then bash publication/reproduce.sh to replay the committed source in a scratch directory. Never regenerate study/final.log in place. Stop on mismatches, keep both expected and observed hashes, and report the affected cohort. Preserve original denominators, unavailable responses and ambiguous targets. Compare publication/timeline.json with python -B -m publication.timeline output. A sampling milestone never proves the whole pathway complete. Use bash publication/run.sh for the separate regression suite.
