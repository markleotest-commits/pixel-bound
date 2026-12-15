# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Seamless 32x32 wall/roof textures for 3D buildings -> place/assets/custom/manifest_textures.json"""
import json
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "place" / "assets" / "custom"
K = (22, 16, 28, 255)
man = {}

def save(n, im):
    im.save(OUT / f"{n}.png"); man[n] = {"file": f"custom/{n}.png", "size": list(im.size), "ppu": 16}

def plaster():
    im = Image.new("RGBA", (32, 32), (232, 214, 170, 255))
    px = im.load()
    for y in range(32):
        for x in range(32):
            if (x * 7 + y * 13) % 17 == 0: px[x, y] = (214, 194, 148, 255)
            if (x * 5 + y * 3) % 29 == 0: px[x, y] = (244, 230, 192, 255)
    beam, bd = (120, 84, 56, 255), (88, 60, 42, 255)
    for i in range(32):  # timber frame: border + cross
        for t in (0, 1, 30, 31): px[i, t] = beam; px[t, i] = beam
        px[i, 2] = bd; px[2, i] = bd
    return im

def roof(base, dark, light):
    im = Image.new("RGBA", (32, 32), base); px = im.load()
    for r in range(4):  # 4 shingle rows of 8px
        y0 = r * 8; off = 8 if r % 2 else 0
        for x in range(32):
            px[x, y0 + 7] = K; px[x, y0 + 6] = dark
            px[x, y0] = light
        for x in range(off, 32, 16):
            for y in range(y0, y0 + 7): px[x % 32, y] = dark
    return im

save("tile_plaster", plaster())
save("tile_roof_red", roof((190, 64, 54, 255), (140, 42, 44, 255), (222, 98, 78, 255)))
save("tile_roof_blue", roof((70, 94, 186, 255), (48, 64, 140, 255), (104, 132, 218, 255)))
save("tile_roof_teal", roof((52, 148, 138, 255), (36, 104, 104, 255), (88, 184, 168, 255)))
save("tile_roof_grey", roof((92, 98, 116, 255), (62, 66, 84, 255), (124, 130, 150, 255)))
save("tile_roof_thatch", roof((204, 168, 78, 255), (150, 118, 52, 255), (236, 204, 112, 255)))

def water():
    im = Image.new("RGBA", (32, 32), (58, 132, 214, 255)); px = im.load()
    for y in range(32):
        for x in range(32):
            if (x + (y // 4) * 5) % 16 in (0, 1, 2): px[x, y] = (96, 170, 240, 255)
            if (x * 3 + y * 7) % 41 == 0: px[x, y] = (200, 232, 255, 255)
            if y % 8 == 6: px[x, y] = (40, 104, 190, 255)
    return im
save("tile_water", water())
(OUT / "manifest_textures.json").write_text(json.dumps(man, indent=1))
print(len(man))
