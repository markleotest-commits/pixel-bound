# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Pixel weather sprites -> manifest_fx.json (fx_fog, fx_smoke, fx_leaf, fx_mote, fx_rain)"""
import json, random
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parent.parent / "place" / "assets" / "custom"
man = {}
def save(n, im):
    im.save(OUT / f"{n}.png"); man[n] = {"file": f"custom/{n}.png", "size": list(im.size), "ppu": 16}
def puff(w, h, col, seed, steps=4):
    r = random.Random(seed); im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); px = im.load()
    blobs = [(r.uniform(w*.2, w*.8), r.uniform(h*.35, h*.65), r.uniform(h*.22, h*.42)) for _ in range(6)]
    for y in range(h):
        for x in range(w):
            v = sum(max(0, 1 - ((x-bx)**2 + (y-by)**2) ** .5 / br) for bx, by, br in blobs)
            if v > 0:
                a = min(steps, int(v * steps)) / steps
                if a > 0: px[x, y] = (*col, int(150 * a))
    return im
save("fx_fog", puff(48, 20, (225, 230, 240), 1))
save("fx_smoke", puff(24, 24, (120, 116, 130), 2))
im = Image.new("RGBA", (4, 4), (0, 0, 0, 0)); p = im.load()
for x, y, c in [(1,0,(110,170,60)),(2,0,(110,170,60)),(0,1,(80,140,50)),(1,1,(150,200,70)),(2,1,(110,170,60)),(1,2,(80,140,50)),(2,2,(80,140,50)),(3,3,(60,110,40))]: p[x, y] = (*c, 255)
save("fx_leaf", im)
im = Image.new("RGBA", (2, 2), (255, 236, 170, 255)); save("fx_mote", im)
im = Image.new("RGBA", (2, 6), (0, 0, 0, 0)); p = im.load()
for y in range(6): p[0, y] = (170, 200, 255, 120 + y * 20); p[1, y] = (170, 200, 255, 60 + y * 15)
save("fx_rain", im)
(OUT / "manifest_fx.json").write_text(json.dumps(man, indent=1)); print(len(man))
