# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""4x nearest-neighbour copies of ground tiles, used as opaque Textures (keeps pixels crisp under bilinear filtering)."""
import json
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parent.parent / "place" / "assets" / "custom"
man = {}
for n in ["tile_grass_rich", "tile_cobble_a", "tile_cobble_b", "tile_plaza", "tile_grass"]:
    im = Image.open(OUT / f"{n}.png").convert("RGBA")
    big = im.resize((im.width * 4, im.height * 4), Image.NEAREST)
    k = n + "_x4"; big.save(OUT / f"{k}.png")
    man[k] = {"file": f"custom/{k}.png", "size": list(big.size), "ppu": 16}
(OUT / "manifest_ground4.json").write_text(json.dumps(man, indent=1)); print(list(man))
