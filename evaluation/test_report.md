# Automated Test Report

Date: 2026-09-23

## 1. Complete Pytest Suite

Command:
```powershell
python -m pytest -q
```

**Result:** `50 passed in 0.73s; 0 failed.` (100% pass rate)

### Test Suites Breakdown:
- `tests/test_data_tooling.py`: 20 passed
- `tests/test_hardening.py`: 26 passed
- `tests/test_acquired_data.py`: 4 passed

---

## 2. Standalone Validation Commands & Results

1. **Runtime Real Pack Structural Validation:**
   ```powershell
   python scripts/validate_pack.py real_pack/manifest.json
   ```
   **Output:** `STRUCTURALLY VALID` / `VALID` (Exit Code 0)
   - 2 witnesses, 5 passages, 3 assets, 10 regions, 10 readings.

2. **Runtime Real Pack Demo-Readiness Gate:**
   ```powershell
   python scripts/validate_pack.py real_pack/manifest.json --demo-ready
   ```
   **Output:** `STRUCTURALLY VALID` / `DEMO READY (MACHINE CHECKS); HUMAN CHECKS STILL REQUIRED` (Exit Code 0, 0 blockers)

3. **Evaluation Gold Validation:**
   ```powershell
   python scripts/validate_gold.py evaluation/gold.json
   ```
   **Output:** `GOLD VALID` (Exit Code 0, 2 student-provisional cases)

4. **Synthetic Test Packs Regression:**
   ```powershell
   python scripts/validate_pack.py synthetic/manifest.json
   python scripts/validate_pack.py synthetic/full_test_pack/manifest.json
   ```
   **Output:** Both `STRUCTURALLY VALID` / `VALID` (Exit Code 0)

5. **Holdout Pack Validation:**
   ```powershell
   python scripts/validate_pack.py evaluation/holdout/manifest.json
   ```
   **Output:** `STRUCTURALLY VALID` / `VALID` (Exit Code 0)

6. **Release Freeze Tooling:**
   ```powershell
   python scripts/freeze_pack.py real_pack/manifest.json --demo-ready
   ```
   **Output:** `FROZEN METADATA: reports\releases\CICT_TIRUKKURAL_PROTOTYPE_v1` (Exit Code 0)
