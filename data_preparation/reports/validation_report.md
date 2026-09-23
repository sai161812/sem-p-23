# Validation Report

Date: 2026-09-23

## Automated suite

```powershell
python -m pytest -q
```

Regression result before final documentation: **44 passed in 0.72s; 0 failed.**

Post-documentation final result: **44 passed in 0.76s; 0 failed.**

Final rights/synthetic-metadata regression: **46 passed in 0.91s; 0 failed.**

Final release-metadata assertion regression: **46 passed in 0.81s; 0 failed.**

Branch-integration command `python -m pytest -q data_preparation/tests`: **46 passed in 1.00s; 0 failed.**

```powershell
python -m pytest -q tests/test_hardening.py
```

Result: **24 passed in 0.42s; 0 failed.**

Final hardening-only regression: **26 passed in 0.41s; 0 failed.**

## Synthetic starter

```powershell
python scripts/validate_pack.py synthetic/manifest.json
```

Result: **STRUCTURALLY VALID / VALID** — 2 witnesses, 1 passage, 0 assets, 0 regions, 2 readings. This remains the exact text-only PRD starter.

## Full synthetic behavior pack

```powershell
python scripts/validate_pack.py synthetic/full_test_pack/manifest.json
```

Result: **STRUCTURALLY VALID / VALID** — 2 witnesses, 15 passages, 0 assets, 0 regions, 30 readings. It is generated software-test data with no historical claim.

## Empty real template

```powershell
python scripts/validate_pack.py real_pack/manifest.json
```

Result: **STRUCTURALLY INVALID** — `witnesses: empty real pack is a template, not a ready verified historical dataset`.

```powershell
python scripts/validate_pack.py real_pack/manifest.json --demo-ready
```

Result: **DEMO BLOCKED** — 0 passages against the minimum 3. Output also requires human confirmation of source independence, complete passage coverage, transcription/evidence, rights scope, and offline application behavior.

## Gold key

```powershell
python scripts/validate_gold.py evaluation/gold.json
python scripts/validate_gold.py evaluation/gold.example.synthetic.json
```

Result: **GOLD VALID** for both the empty real key and separate synthetic structure example.

## Freeze refusal check

```powershell
python scripts/freeze_pack.py real_pack/manifest.json
```

Result: **FREEZE REFUSED** because the real template is structurally invalid. No release directory or historical claim was generated.

## Conclusion

Tooling is ready for real data collection. The real historical dataset and final demo data are not ready.

The PRD Appendix A schema exactness check, Python compilation, and parse audit of all 19 JSON files also passed.
