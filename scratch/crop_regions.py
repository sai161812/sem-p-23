from pathlib import Path
from PIL import Image
import json

ROOT = Path("d:/SEMPATHIPPU")
manifest = json.loads((ROOT / "real_pack/manifest.json").read_text(encoding="utf-8"))

assets = {a["asset_id"]: Image.open(ROOT / "real_pack" / a["path"]) for a in manifest["assets"]}
out_dir = ROOT / "scratch/crops"
out_dir.mkdir(parents=True, exist_ok=True)

for reg in manifest["regions"]:
    img = assets[reg["asset_id"]]
    box = (reg["x"], reg["y"], reg["x"] + reg["width"], reg["y"] + reg["height"])
    crop = img.crop(box)
    crop_path = out_dir / f"{reg['region_id']}.jpg"
    crop.save(crop_path, quality=95)
    print(f"Saved {crop_path} for {reg['region_id']} ({reg['width']}x{reg['height']})")

print("All crops saved successfully.")
