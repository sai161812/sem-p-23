# Automated Test Report

Date: 2026-09-23

Final command:

```powershell
python -m pytest -q
```

Regression result: **44 passed in 0.72s; 0 failed.**

Post-documentation final result: **44 passed in 0.76s; 0 failed.**

Final rights/synthetic-metadata regression: **46 passed in 0.91s; 0 failed.**

Final release-metadata assertion regression: **46 passed in 0.81s; 0 failed.**

Hardening tests only:

```powershell
python -m pytest -q tests/test_hardening.py
```

Result: **24 passed in 0.42s; 0 failed.** The original 20 tests remain and pass as part of the full suite.

Final hardening-only result: **26 passed in 0.41s; 0 failed.** The original 20 tests remain and pass as part of the 46-test suite.

Coverage includes valid starter/full synthetic packs; duplicate entity and region IDs; dangling references; region ownership; blank/whitespace required fields; stale normalization; image hash/dimensions/bounds/path/existence; derivative notes/cycles; Tamil grapheme bounds; unclear-marker coverage; unavailable/omitted semantics; synthetic/real metadata mismatches; runtime gold/decision leakage; demo-ready blocking; gold-key structure; and non-mutating/refusing freeze behavior.
