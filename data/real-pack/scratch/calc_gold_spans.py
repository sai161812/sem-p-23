import json
from pathlib import Path
import sys

ROOT = Path("d:/SEMPATHIPPU")
sys.path.insert(0, str(ROOT / "scripts"))

from normalize_text import graphemes, grapheme_count
from validate_gold import validate_gold_data

manifest = json.loads((ROOT / "real_pack/manifest.json").read_text(encoding="utf-8"))
readings = {r["reading_id"]: r for r in manifest["readings"]}

# Let's inspect R_CICT_3 and R_POPE_3
cict_3 = readings["R_CICT_3"]["original_text"]
pope_3 = readings["R_POPE_3"]["original_text"]

print("cict_3 graphemes:", graphemes(cict_3))
print("pope_3 graphemes:", graphemes(pope_3))

# Find 'யெகிநான்' in cict_3
target_cict_3 = "யெகிநான்"
start_cict_3 = cict_3.find(target_cict_3)
start_g_cict_3 = grapheme_count(cict_3[:start_cict_3])
end_g_cict_3 = start_g_cict_3 + grapheme_count(target_cict_3)
print(f"TK_003 CICT '{target_cict_3}' span: [{start_g_cict_3}, {end_g_cict_3}) -> excerpt: {graphemes(cict_3)[start_g_cict_3:end_g_cict_3]}")

# Find 'யேகினான்' in pope_3
target_pope_3 = "யேகினான்"
start_pope_3 = pope_3.find(target_pope_3)
start_g_pope_3 = grapheme_count(pope_3[:start_pope_3])
end_g_pope_3 = start_g_pope_3 + grapheme_count(target_pope_3)
print(f"TK_003 Pope '{target_pope_3}' span: [{start_g_pope_3}, {end_g_pope_3}) -> excerpt: {graphemes(pope_3)[start_g_pope_3:end_g_pope_3]}")

# Let's inspect TK_008
cict_8 = readings["R_CICT_8"]["original_text"]
pope_8 = readings["R_POPE_8"]["original_text"]

print("\ncict_8 graphemes:", graphemes(cict_8))
print("pope_8 graphemes:", graphemes(pope_8))

# Find 'அரிது' in cict_8
target_cict_8 = "அரிது"
start_cict_8 = cict_8.rfind(target_cict_8)
start_g_cict_8 = grapheme_count(cict_8[:start_cict_8])
end_g_cict_8 = start_g_cict_8 + grapheme_count(target_cict_8)
print(f"TK_008 CICT '{target_cict_8}' span: [{start_g_cict_8}, {end_g_cict_8}) -> excerpt: {graphemes(cict_8)[start_g_cict_8:end_g_cict_8]}")

# Find 'லரிது' in pope_8
target_pope_8 = "லரிது"
start_pope_8 = pope_8.rfind(target_pope_8)
start_g_pope_8 = grapheme_count(pope_8[:start_pope_8])
end_g_pope_8 = start_g_pope_8 + grapheme_count(target_pope_8)
print(f"TK_008 Pope '{target_pope_8}' span: [{start_g_pope_8}, {end_g_pope_8}) -> excerpt: {graphemes(pope_8)[start_g_pope_8:end_g_pope_8]}")
