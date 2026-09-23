import json
from pathlib import Path
from PIL import Image

ROOT = Path("d:/SEMPATHIPPU")
manifest = json.loads((ROOT / "real_pack/manifest.json").read_text(encoding="utf-8"))

print("=== READINGS IN REAL_PACK ===")
for r in manifest["readings"]:
    print(f"Reading ID: {r['reading_id']} | Passage: {r['passage_id']} | Witness: {r['witness_id']}")
    print(f"  original_text:   {r['original_text']}")
    print(f"  comparison_text: {r['comparison_text']}")
    print(f"  regions: {r['region_ids']}")
    print()

print("=== REGIONS ===")
for reg in manifest["regions"]:
    print(f"Region: {reg['region_id']} | Asset: {reg['asset_id']} | Box: ({reg['x']}, {reg['y']}, {reg['width']}, {reg['height']}) | Granularity: {reg['granularity']}")
