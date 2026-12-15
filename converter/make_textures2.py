#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""
Texture kit 2: seamless wall/roof/cloth/wood tiles, gables, doors, windows, signs,
stall goods and orange brazier fire.  Palette + outline style follow make_buildings.py.
Writes PNGs + manifest_textures2.json into ../place/assets/custom, sheets into ../place/.cache
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "place" / "assets" / "custom"
CACHE = HERE.parent / "place" / ".cache"
OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

K = (22, 16, 28, 255)


def C(r, g, b):
    return (r, g, b, 255)


PLA, PLA_D, PLA_H = C(228, 210, 172), C(188, 166, 132), C(246, 236, 206)
WOOD, WOOD_D, WOOD_H = C(128, 94, 62), C(92, 66, 44), C(166, 124, 82)
STN, STN_D, STN_H = C(150, 152, 166), C(106, 108, 128), C(190, 192, 204)
RED, RED_D, RED_H = C(178, 70, 58), C(128, 48, 46), C(212, 108, 82)
BLU, BLU_D, BLU_H = C(70, 102, 164), C(48, 70, 124), C(108, 144, 200)
SLT, SLT_D, SLT_H = C(88, 98, 120), C(62, 70, 92), C(124, 136, 160)
THA, THA_D, THA_H = C(200, 164, 84), C(150, 116, 60), C(232, 204, 120)
TEAL, TEAL_D, TEAL_H = C(70, 150, 140), C(46, 104, 104), C(120, 196, 178)
GOLD, GOLD_D, GOLD_H = C(240, 196, 72), C(184, 136, 46), C(255, 230, 140)
GLASS, GLASS_D, GLASS_H = C(122, 178, 208), C(78, 120, 164), C(210, 240, 250)
LIT, LIT_D = C(255, 214, 110), C(236, 150, 70)
DOOR, DOOR_D = C(122, 80, 50), C(84, 54, 38)
WHITE = C(246, 242, 232)
GRN, GRN_D, GRN_H = C(78, 150, 70), C(50, 106, 60), C(130, 190, 90)
DARK = C(40, 30, 40)
PUR, PUR_D, PUR_H = C(130, 76, 150), C(92, 52, 116), C(168, 116, 186)
YEL, YEL_D, YEL_H = C(236, 190, 60), C(190, 140, 40), C(250, 222, 110)
CRM, CRM_D, CRM_H = C(246, 240, 224), C(214, 204, 180), C(255, 252, 244)
IRON, IRON_D, IRON_H = C(86, 88, 104), C(56, 58, 74), C(130, 134, 152)
BUR, BUR_D, BUR_H = C(200, 164, 100), C(156, 120, 70), C(228, 198, 132)
BONE, BONE_D = C(236, 228, 204), C(186, 174, 146)

OUTS = {}  # name -> Image


# ---------------------------------------------------------------- primitives (as make_buildings)
def shape(im, draw, fill, tex=None, outline=True):
    m = Image.new("L", im.size, 0)
    draw(ImageDraw.Draw(m))
    m = m.point(lambda v: 255 if v > 127 else 0)
    if outline:
        im.paste(K, (0, 0), m.filter(ImageFilter.MaxFilter(3)))
    layer = Image.new("RGBA", im.size, fill)
    if tex:
        bb = m.getbbox()
        tex(ImageDraw.Draw(layer), (bb[0], bb[1], bb[2] - 1, bb[3] - 1))
    im.paste(layer, (0, 0), m)


def rect(im, box, fill, tex=None, outline=True):
    shape(im, lambda d: d.rectangle(box, fill=255), fill, tex, outline)


def poly(im, pts, fill, tex=None, outline=True):
    shape(im, lambda d: d.polygon(pts, fill=255), fill, tex, outline)


def ell(im, box, fill, tex=None, outline=True):
    shape(im, lambda d: d.ellipse(box, fill=255), fill, tex, outline)


def rrect(im, box, r, fill, tex=None, outline=True):
    shape(im, lambda d: d.rounded_rectangle(box, r, fill=255), fill, tex, outline)


def plain(im, box, fill):
    x0, y0, x1, y1 = box
    if x1 < x0 or y1 < y0:
        return
    ImageDraw.Draw(im).rectangle(box, fill=fill)


def line(im, pts, fill, w=1):
    ImageDraw.Draw(im).line(pts, fill=fill, width=w)


def px(im, x, y, fill):
    ImageDraw.Draw(im).point((x, y), fill=fill)


def trim(im):
    bb = im.getchannel("A").getbbox()
    return im.crop(bb)


def new(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def save(name, im):
    OUTS[name] = im


def blend(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


# ---------------------------------------------------------------- tile helpers (wrap-around)
class Tile:
    def __init__(self, w=32, h=32, fill=None):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w, h), fill or (0, 0, 0, 255))
        self.p = self.im.load()

    def put(self, x, y, c):
        self.p[x % self.w, y % self.h] = c

    def get(self, x, y):
        return self.p[x % self.w, y % self.h]

    def fill(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)


def speckle(t, rnd, n, colors, region=None, pair=False):
    for _ in range(n):
        x, y = rnd.randrange(32), rnd.randrange(32)
        if region and not region(x, y):
            continue
        c = rnd.choice(colors)
        t.put(x, y, c)
        if pair:
            t.put(x + 1, y, c)


# ---------------------------------------------------------------- A. tiles
def tex_plaster():
    t = Tile(fill=PLA)
    r = random.Random(11)
    speckle(t, r, 34, [PLA_D], pair=True)
    speckle(t, r, 22, [PLA_H], pair=True)
    speckle(t, r, 10, [PLA_D])
    return t.im


def tex_timber():
    t = Tile(fill=PLA)
    r = random.Random(5)
    inner = lambda x, y: x >= 5 and y >= 5
    speckle(t, r, 26, [PLA_D], region=inner, pair=True)
    speckle(t, r, 16, [PLA_H], region=inner, pair=True)
    # shadow under beams
    t.fill(4, 4, 31, 4, PLA_D)
    t.fill(4, 4, 4, 31, PLA_D)
    # diagonal brace (bottom-left to top-right of panel 4..31)
    for i in range(28):
        x, y = 4 + i, 31 - i
        for dy, c in ((-2, WOOD_D), (-1, WOOD_H), (0, WOOD), (1, WOOD), (2, WOOD_D)):
            xx, yy = x, y + dy
            if xx >= 4 and 4 <= yy <= 31:
                t.put(xx, yy, c)
    # beams: vertical cols 0..3, horizontal rows 0..3
    for y in range(32):
        for x, c in ((0, WOOD_D), (1, WOOD_H), (2, WOOD), (3, WOOD_D)):
            t.put(x, y, c)
    for x in range(32):
        for y, c in ((0, WOOD_H), (1, WOOD), (2, WOOD), (3, WOOD_D)):
            t.put(x, y, c)
    t.fill(0, 0, 3, 3, WOOD)
    t.put(0, 0, WOOD_H)
    t.fill(3, 0, 3, 3, WOOD_D)
    t.fill(0, 3, 3, 3, WOOD_D)
    # wood grain
    for y in (9, 20, 27):
        t.put(1, y, WOOD)
        t.put(2, y + 1, WOOD_D)
    for x in (8, 17, 25):
        t.put(x, 1, WOOD_H)
        t.put(x + 1, 2, WOOD_D)
    return t.im


def tex_brick():
    t = Tile(fill=STN)
    r = random.Random(7)
    joints = [[0, 11, 21], [5, 16, 27], [0, 11, 21], [5, 16, 27]]
    tints = [STN, STN, blend(STN, STN_D, .35), blend(STN, STN_H, .3)]
    for row in range(4):
        y0 = row * 8
        js = joints[row]
        for i, jx in enumerate(js):
            nx = js[(i + 1) % 3] + (32 if i == 2 else 0)
            body = r.choice(tints)
            for x in range(jx, nx):
                t.put(x, y0, SLT_D)
                t.put(x, y0 + 1, STN_H)
                for y in range(y0 + 2, y0 + 7):
                    t.put(x, y, body)
                t.put(x, y0 + 7, STN_D)
            for y in range(y0, y0 + 8):
                t.put(jx, y, SLT_D)
            for y in range(y0 + 1, y0 + 8):
                t.put(jx + 1, y, STN_H if y < y0 + 7 else STN_D)
            # chips
            for _ in range(2):
                cx, cy = r.randrange(jx + 2, nx - 1), r.randrange(y0 + 2, y0 + 6)
                t.put(cx, cy, STN_D if r.random() < .5 else STN_H)
    return t.im


def tex_block():
    t = Tile(fill=C(206, 206, 214))
    BL, BH, BS, MO = C(206, 206, 214), C(232, 232, 238), C(170, 170, 184), C(128, 128, 148)
    r = random.Random(3)
    for row in range(2):
        y0 = row * 16
        off = 8 * row
        for i in range(2):
            x0 = off + i * 16
            for y in range(16):
                for x in range(16):
                    c = BL
                    if y == 0 or x == 0:
                        c = MO
                    elif y == 1 or x == 1:
                        c = BH
                    elif y >= 14:
                        c = BS
                    elif x >= 14:
                        c = BS
                    t.put(x0 + x, y0 + y, c)
            for _ in range(5):
                t.put(x0 + r.randrange(3, 13), y0 + r.randrange(3, 13), BS if r.random() < .6 else BH)
            # hairline crack
            if (row + i) % 2 == 0:
                cx, cy = x0 + 5, y0 + 5
                for k in range(4):
                    t.put(cx + k, cy + k // 2 + (k % 2), BS)
    return t.im


def tex_plank():
    t = Tile(fill=WOOD)
    SEAM = C(58, 40, 32)
    r = random.Random(9)
    for i in range(4):
        x0 = i * 8
        for y in range(32):
            t.put(x0, y, SEAM)
            t.put(x0 + 1, y, WOOD_H)
            for x in range(2, 7):
                t.put(x0 + x, y, WOOD)
            t.put(x0 + 7, y, WOOD_D)
        # grain strokes
        for _ in range(7):
            gx, gy = x0 + r.randrange(2, 7), r.randrange(32)
            ln = r.randrange(3, 8)
            c = WOOD_D if r.random() < .6 else WOOD_H
            for k in range(ln):
                t.put(gx, gy + k, c)
        # knot
        kx, ky = x0 + 3 + (i % 2), 6 + i * 7
        t.put(kx, ky, WOOD_D)
        t.put(kx + 1, ky, WOOD_D)
        t.put(kx, ky + 1, SEAM)
        t.put(kx + 1, ky + 1, WOOD_D)
        t.put(kx, ky + 2, WOOD_D)
        # butt joint offset per plank
        jy = (i * 13 + 5) % 32
        for x in range(1, 8):
            t.put(x0 + x, jy, SEAM if x != 1 else WOOD_D)
        t.put(x0 + 3, jy + 2, WOOD_D)
        t.put(x0 + 5, jy + 2, WOOD_D)
    return t.im


def tex_roof(base, dark, hi, thatch=False):
    if thatch:
        return tex_thatch()
    t = Tile(fill=base)
    alt = blend(base, dark, .3)
    mid = blend(base, dark, .55)
    r = random.Random(base[0] + base[1])
    for row in range(4):
        y0 = row * 8
        off = 4 if row % 2 else 0
        for i in range(4):
            x0 = off + i * 8
            body = alt if r.random() < .3 else base
            for dx in range(8):
                x = x0 + dx
                t.put(x, y0, hi)
                for y in range(1, 6):
                    t.put(x, y0 + y, body)
                t.put(x, y0 + 6, mid)
                t.put(x, y0 + 7, dark)
            # rounded bottom corners / left joint
            for y in range(0, 6):
                t.put(x0, y0 + y, dark)
            t.put(x0 + 1, y0, hi)
            t.put(x0, y0 + 6, dark)
            t.put(x0 + 7, y0 + 7, dark)
            t.put(x0 + 7, y0 + 6, dark)
            t.put(x0 + 1, y0 + 7, dark)
            t.put(x0 + 2, y0 + 2, hi if body == base else body)
    return t.im


def tex_thatch():
    t = Tile(fill=THA)
    DD = C(112, 84, 44)
    r = random.Random(21)
    for row in range(4):
        y0 = row * 8
        off = 4 if row % 2 else 0
        for x in range(32):
            bx = (x - off) % 8
            # strand colours
            for y in range(0, 6):
                n = r.random()
                c = THA
                if bx in (1, 5):
                    c = THA_H if n < .75 else THA
                elif bx in (3, 7):
                    c = THA_D if n < .5 else THA
                elif n < .2:
                    c = THA_H
                t.put(x, y0 + y, c)
            t.put(x, y0, THA_H if bx not in (0,) else THA_D)
            # ragged bottom
            ln = r.choice((1, 2, 2))
            t.put(x, y0 + 6, THA_D)
            t.put(x, y0 + 7, DD)
            if ln == 1 and bx not in (0,):
                t.put(x, y0 + 7, THA_D)
        for dx in range(8):
            pass
        # bundle separators
        for i in range(4):
            x0 = off + i * 8
            for y in range(0, 7):
                t.put(x0, y0 + y, DD if y > 1 else THA_D)
            t.put(x0 + 1, y0 + 1, THA_H)
    # tie bands (every other bundle row) as dark dashes
    return t.im


def tex_cloth(main, dark, hi, cream=CRM, cream_d=CRM_D, cream_h=CRM_H):
    t = Tile(fill=main)
    for y in range(32):
        shift = int(round(1.0 * math.sin(2 * math.pi * y / 32.0)))
        for x in range(32):
            col_main = (x % 8) < 4
            ph = (x + shift) % 16
            # fold levels: 0 hi, 1 base, 2 dark
            if ph in (3, 4):
                lv = 0
            elif ph in (13, 14):
                lv = 2
            elif ph == 15 or ph == 12:
                lv = 2 if (x + y) % 2 == 0 else 1
            elif ph == 2 or ph == 5:
                lv = 0 if (x + y) % 2 == 0 else 1
            else:
                lv = 1
            pal = (hi, main, dark) if col_main else (cream_h, cream, cream_d)
            t.put(x, y, pal[lv])
    # weave threads
    r = random.Random(4)
    for _ in range(26):
        x, y = r.randrange(32), r.randrange(32)
        c = t.get(x, y)
        d = dark if (x % 8) < 4 else cream_d
        if c != d:
            t.put(x, y, d)
    return t.im


def tex_cloth_brown():
    base, dark, hi = C(150, 112, 76), C(112, 80, 54), C(182, 140, 98)
    t = Tile(fill=base)
    for y in range(32):
        shift = int(round(1.0 * math.sin(2 * math.pi * y / 32.0)))
        for x in range(32):
            ph = (x + shift) % 16
            lv = 1
            if ph in (3, 4):
                lv = 0
            elif ph in (13, 14):
                lv = 2
            elif ph in (12, 15):
                lv = 2 if (x + y) % 2 == 0 else 1
            c = (hi, base, dark)[lv]
            if y % 4 == 3 and (x + y) % 3 != 0:
                c = (base, dark, dark)[lv] if lv != 0 else base
            t.put(x, y, c)
    # patch
    P, PD, PH = C(110, 126, 90), C(78, 94, 66), C(142, 156, 112)
    for y in range(11, 21):
        for x in range(9, 20):
            t.put(x, y, P)
    for x in range(9, 20):
        t.put(x, 11, PH)
        t.put(x, 20, PD)
    for y in range(11, 21):
        t.put(9, y, PD if y > 11 else PH)
    # stitches
    for x in range(10, 19, 2):
        t.put(x, 12, PD)
        t.put(x, 19, PD)
    for y in range(13, 19, 2):
        t.put(10, y, PD)
        t.put(18, y, PD)
    # frayed hole
    t.put(24, 6, dark)
    t.put(25, 6, dark)
    t.put(25, 7, dark)
    t.put(5, 25, dark)
    t.put(6, 25, dark)
    return t.im


def tex_wood(base, dark, hi, seam, seed):
    t = Tile(fill=base)
    r = random.Random(seed)
    for row in range(4):
        y0 = row * 8
        jx = (row * 11 + 5) % 32
        for x in range(32):
            t.put(x, y0, seam)
            t.put(x, y0 + 1, hi)
            for y in range(2, 7):
                t.put(x, y0 + y, base)
            t.put(x, y0 + 7, dark)
        for _ in range(9):
            gx, gy = r.randrange(32), y0 + r.randrange(2, 7)
            ln = r.randrange(3, 9)
            c = dark if r.random() < .65 else hi
            for k in range(ln):
                t.put(gx + k, gy, c)
        for y in range(1, 8):
            t.put(jx, y0 + y, seam)
        t.put(jx + 1, y0 + 2, hi)
        t.put(jx - 3, y0 + 3, dark)
        t.put(jx + 4, y0 + 4, dark)
        # nails
        t.put(jx - 2, y0 + 4, seam)
        t.put(jx + 3, y0 + 4, seam)
    return t.im


def build_tiles():
    save("wall_plaster", tex_plaster())
    save("wall_timber", tex_timber())
    save("wall_brick", tex_brick())
    save("wall_block", tex_block())
    save("wall_plank", tex_plank())
    save("roof_red", tex_roof(RED, RED_D, RED_H))
    save("roof_blue", tex_roof(BLU, BLU_D, BLU_H))
    save("roof_teal", tex_roof(TEAL, TEAL_D, TEAL_H))
    save("roof_grey", tex_roof(SLT, SLT_D, SLT_H))
    save("roof_thatch", tex_thatch())
    save("cloth_red", tex_cloth(RED, RED_D, RED_H))
    save("cloth_blue", tex_cloth(BLU, BLU_D, BLU_H))
    save("cloth_green", tex_cloth(GRN, GRN_D, GRN_H))
    save("cloth_purple", tex_cloth(PUR, PUR_D, PUR_H))
    save("cloth_yellow", tex_cloth(YEL, YEL_D, YEL_H))
    save("cloth_plain_brown", tex_cloth_brown())
    save("wood_counter", tex_wood(C(104, 72, 48), C(72, 48, 34), C(136, 98, 64), C(46, 32, 28), 31))
    save("wood_light", tex_wood(C(178, 136, 90), C(142, 102, 66), C(212, 172, 118), C(98, 68, 46), 32))


# ---------------------------------------------------------------- B. parts
def gable(tile, ox, oy):
    im = new(64, 32)
    p = im.load()
    for y in range(32):
        xl, xr = 31 - y, 32 + y
        for x in range(xl, xr + 1):
            if x == xl or x == xr:
                p[x, y] = K
            else:
                p[x, y] = tile.getpixel(((x - ox) % 32, (y - oy) % 32))
    # soft shading near edges for depth
    return im


def door_wood():
    im = new(22, 44)
    x0, w, y0, h = 3, 16, 3, 40
    x1 = x0 + w - 1
    # stone frame arch
    shape(im, lambda d: (d.rectangle((x0 - 2, y0 + w // 2, x1 + 2, y0 + h - 1), fill=255),
                         d.ellipse((x0 - 2, y0 - 2, x1 + 2, y0 + w + 2), fill=255)),
          STN, lambda d, b: (T_brick_small(d, b)))
    # door leaf
    shape(im, lambda d: (d.rectangle((x0, y0 + w // 2, x1, y0 + h - 1), fill=255),
                         d.ellipse((x0, y0, x1, y0 + w - 1), fill=255)), DOOR, T_plank(DOOR_D, WOOD_H, 4))
    plain(im, (x1 - 1, y0 + 8, x1, y0 + h - 1), DOOR_D)
    # iron hinges + bands
    for hy in (y0 + 10, y0 + 26):
        plain(im, (x0, hy, x0 + 9, hy + 1), IRON_D)
        px(im, x0 + 1, hy, IRON_H)
        px(im, x0 + 9, hy, IRON_H)
        px(im, x0 + 6, hy, IRON)
    # handle ring + plate
    plain(im, (x1 - 5, y0 + 21, x1 - 3, y0 + 23), IRON_D)
    px(im, x1 - 4, y0 + 22, GOLD)
    px(im, x1 - 4, y0 + 24, GOLD_D)
    # threshold
    plain(im, (x0 - 1, y0 + h - 1, x1 + 1, y0 + h - 1), STN_D)
    return im


def T_brick_small(d, b):
    x0, y0, x1, y1 = b
    for r, y in enumerate(range(y0, y1 + 1, 5)):
        d.line((x0, y, x1, y), fill=STN_D)
        off = 6 if r % 2 else 0
        for x in range(x0 + off, x1 + 1, 12):
            d.line((x, y, x, y + 4), fill=STN_D)
        d.line((x0, y + 1, x1, y + 1), fill=STN_H)


def T_plank(dark, hi, pw=4):
    def f(d, b):
        x0, y0, x1, y1 = b
        for x in range(x0, x1 + 1, pw):
            d.line((x, y0, x, y1), fill=dark)
            d.line((x + 1, y0, x + 1, y1), fill=hi)
    return f


def door_double():
    im = new(40, 48)
    x0, x1, y0 = 4, 35, 4
    w = 32
    yb = 46
    shape(im, lambda d: (d.rectangle((1, y0 + 16, 38, yb), fill=255), d.ellipse((1, y0 - 3, 38, y0 + w + 3), fill=255)),
          STN, lambda d, b: T_brick_small(d, b))
    # keystone
    rect(im, (18, 1, 21, 5), STN_H)
    shape(im, lambda d: (d.rectangle((x0, y0 + 16, x1, yb), fill=255), d.ellipse((x0, y0, x1, y0 + w - 1), fill=255)),
          DOOR, T_plank(DOOR_D, WOOD_H, 4))
    # centre split
    plain(im, (19, y0 + 1, 20, yb), K)
    # leaf shading
    plain(im, (x0, y0 + 16, x0, yb), DOOR_D)
    plain(im, (x1, y0 + 16, x1, yb), DOOR_D)
    # iron bands (curved top band follows arch loosely)
    for by in (20, 31, 40):
        plain(im, (x0, by, x1, by + 1), IRON_D)
        plain(im, (x0, by, x1, by), IRON)
        plain(im, (19, by, 20, by + 1), K)
        for rx in (6, 12, 27, 33):
            px(im, rx, by, IRON_H)
    # arched band
    for x in range(x0 + 3, x1 - 2):
        yy = int(y0 + 16 - math.sqrt(max(0, 16 ** 2 - (x - 19.5) ** 2)) + 4)
        if x not in (19, 20):
            px(im, x, yy + 1 if yy > y0 + 1 else yy, IRON_D)
    # ring handles
    for hx in (16, 22):
        plain(im, (hx, 33, hx + 1, 35), GOLD_D)
        px(im, hx, 33, GOLD_H)
        px(im, hx + (0 if hx == 16 else 1), 34, K)
    return im


def door_barn():
    im = new(40, 40)
    # outer frame posts + lintel
    rect(im, (0, 0, 39, 39), WOOD, T_plank(WOOD_D, WOOD_H, 5))
    # dark opening
    OP, OP2, OP3 = C(30, 22, 34), C(44, 32, 44), C(58, 44, 52)
    plain(im, (7, 7, 32, 39), K)
    plain(im, (8, 8, 31, 39), OP)
    plain(im, (8, 8, 31, 10), C(20, 14, 26))
    plain(im, (8, 33, 31, 39), OP2)
    plain(im, (8, 33, 31, 33), OP3)
    # rafters / hay inside
    for hx, hy in ((10, 30), (13, 28), (24, 31), (27, 29)):
        plain(im, (hx, hy, hx + 5, 38), THA_D if (hx // 3) % 2 else THA)
        px(im, hx + 1, hy, THA_H)
        px(im, hx + 3, hy + 1, THA_H)
    plain(im, (8, 36, 31, 39), THA_D)
    for hx in range(9, 31, 3):
        px(im, hx, 36, THA)
        px(im, hx + 1, 38, THA_H)
    # light bar at the far end
    plain(im, (18, 14, 21, 20), C(70, 60, 70))
    plain(im, (19, 14, 20, 20), C(110, 96, 90))
    # swung-open leaves (left and right)
    for lx0, lx1 in ((1, 6), (33, 38)):
        plain(im, (lx0, 1, lx1, 38), K)
        plain(im, (lx0 + 1, 2, lx1 - 1, 37), DOOR)
        for yy in range(2, 38):
            px(im, lx0 + 1, yy, WOOD_H)
            px(im, lx1 - 1, yy, DOOR_D)
        # X brace
        for i in range(35):
            xx = lx0 + 1 + (i * 3) // 35 * 1
        line(im, (lx0 + 1, 3, lx1 - 1, 36), DOOR_D)
        line(im, (lx1 - 1, 3, lx0 + 1, 36), DOOR_D)
        plain(im, (lx0 + 1, 8, lx1 - 1, 9), IRON_D)
        plain(im, (lx0 + 1, 30, lx1 - 1, 31), IRON_D)
    # lintel shading
    plain(im, (7, 1, 32, 2), WOOD_H)
    plain(im, (7, 5, 32, 6), WOOD_D)
    # lintel beam
    plain(im, (7, 3, 32, 4), WOOD)
    # sill
    plain(im, (0, 39, 39, 39), K)
    return im


def window(shut=BLU, shut_d=BLU_D, shut_h=BLU_H, g=GLASS, gd=GLASS_D, gh=GLASS_H, lit=False):
    im = new(14, 18)
    plain(im, (0, 0, 13, 17), K)
    # shutters
    for sx in (1, 11):
        plain(im, (sx, 1, sx + 1, 14), shut)
        plain(im, (sx + (1 if sx == 1 else 0), 1, sx + (1 if sx == 1 else 0), 14), shut_d)
        px(im, sx + (0 if sx == 1 else 1), 1, shut_h)
        for yy in (4, 7, 10):
            px(im, sx + (0 if sx == 1 else 1), yy, shut_h)
    # frame
    plain(im, (3, 1, 10, 14), WOOD)
    plain(im, (3, 1, 10, 1), WOOD_H)
    # glass
    plain(im, (4, 2, 9, 13), g)
    plain(im, (4, 11, 9, 13), gd)
    plain(im, (6, 2, 7, 13), WOOD)   # mullion
    plain(im, (4, 7, 9, 7), WOOD)
    if lit:
        plain(im, (4, 2, 5, 6), LIT)
        plain(im, (8, 2, 9, 6), LIT)
        plain(im, (4, 8, 5, 12), LIT_D)
        plain(im, (8, 8, 9, 12), LIT_D)
        px(im, 4, 2, C(255, 240, 180))
        px(im, 8, 2, C(255, 240, 180))
        px(im, 4, 8, LIT)
        px(im, 8, 8, LIT)
    else:
        px(im, 4, 2, gh)
        px(im, 5, 2, gh)
        px(im, 4, 3, gh)
        px(im, 8, 8, gh)
        px(im, 9, 8, gh)
    # sill
    plain(im, (1, 15, 12, 16), STN)
    plain(im, (1, 15, 12, 15), STN_H)
    plain(im, (2, 16, 11, 16), STN_D)
    return im


def win_arch():
    im = new(12, 22)
    shape(im, lambda d: (d.rectangle((0, 6, 11, 21), fill=255), d.ellipse((0, 0, 11, 11), fill=255)),
          STN, lambda d, b: T_brick_small(d, b))
    GL, GL2 = C(30, 38, 64), C(44, 56, 92)
    shape(im, lambda d: (d.rectangle((3, 7, 8, 18), fill=255), d.ellipse((3, 3, 8, 10), fill=255)), GL)
    plain(im, (4, 8, 7, 17), GL)
    plain(im, (4, 13, 7, 17), GL2)
    plain(im, (5, 4, 6, 18), K)       # mullion
    plain(im, (4, 11, 7, 11), K)
    px(im, 4, 5, GLASS_H)
    px(im, 4, 6, GLASS)
    px(im, 7, 9, GLASS)
    # sill
    plain(im, (0, 19, 11, 21), STN_H)
    plain(im, (0, 21, 11, 21), STN_D)
    plain(im, (0, 19, 0, 21), K)
    plain(im, (11, 19, 11, 21), K)
    plain(im, (0, 21, 11, 21), K)
    plain(im, (1, 20, 10, 20), STN)
    return im


def sign_board():
    im = new(36, 14)
    # chains
    for cx in (6, 29):
        for y in range(0, 5):
            plain(im, (cx - 1, y, cx + 1, y), K)
            px(im, cx, y, IRON_H if y % 2 == 0 else IRON)
    rect(im, (0, 4, 35, 13), WOOD, lambda d, b: [(d.line((b[0], y, b[2], y), fill=WOOD_D), d.line((b[0], y + 1, b[2], y + 1), fill=WOOD_H)) for y in (b[1] + 2, b[1] + 6)])
    plain(im, (1, 5, 34, 5), WOOD_H)
    plain(im, (1, 12, 34, 12), WOOD_D)
    for nx in (3, 32):
        for ny in (7, 10):
            px(im, nx, ny, IRON_H)
    # inner trim
    plain(im, (5, 7, 30, 7), WOOD_D)
    return im


def glyph(fn, fill):
    im = new(16, 16)
    fn(im, fill)
    return im


def ic_anvil(im, c):
    poly(im, [(1, 3), (14, 3), (14, 6), (11, 7), (10, 8), (10, 10), (12, 12), (12, 13), (3, 13), (3, 12), (5, 10), (5, 8), (4, 7), (1, 5)], c)
    plain(im, (3, 4, 12, 4), STN_H)


def ic_mug(im, c):
    shape(im, lambda d: (d.ellipse((8, 5, 14, 12), fill=255), d.ellipse((10, 7, 12, 10), fill=0)), c)
    rect(im, (2, 4, 10, 13), c)
    for fx in (2, 5, 8):
        ell(im, (fx - 1, 1, fx + 2, 4), WHITE)
    plain(im, (3, 4, 9, 4), WHITE)
    plain(im, (3, 7, 3, 12), GOLD_H)
    plain(im, (9, 7, 9, 12), GOLD_D)
    plain(im, (3, 9, 9, 9), GOLD_D)


def ic_coin(im, c):
    ell(im, (2, 2, 13, 13), c)
    shape(im, lambda d: (d.ellipse((4, 4, 11, 11), fill=255), d.ellipse((5, 5, 10, 10), fill=0)), GOLD_D, outline=False)
    plain(im, (7, 6, 8, 9), GOLD_D)
    px(im, 4, 3, GOLD_H)
    px(im, 3, 4, GOLD_H)


def ic_book(im, c):
    poly(im, [(1, 4), (7, 5), (7, 13), (1, 12)], c)
    poly(im, [(8, 5), (14, 4), (14, 12), (8, 13)], c)
    for yy in (7, 9, 11):
        plain(im, (2, yy - 1, 5, yy - 1), STN_D)
        plain(im, (10, yy - 1, 13, yy - 1), STN_D)
    plain(im, (7, 5, 8, 13), K)


def ic_horseshoe(im, c):
    shape(im, lambda d: (d.ellipse((1, 2, 14, 15), fill=255), d.ellipse((5, 2, 10, 11), fill=0), d.rectangle((5, 0, 10, 8), fill=0)), c)
    for (x, y) in ((2, 5), (2, 9), (13, 5), (13, 9), (4, 12), (11, 12)):
        px(im, x, y, K)
    px(im, 3, 7, STN_H)
    px(im, 4, 10, STN_H)


def ic_bed(im, c):
    rect(im, (1, 3, 3, 13), WOOD_H)
    rect(im, (3, 7, 14, 12), c)
    rect(im, (4, 5, 8, 8), WHITE)
    plain(im, (9, 8, 13, 8), RED_H)
    plain(im, (9, 9, 13, 11), RED)
    plain(im, (9, 11, 13, 11), RED_D)
    rect(im, (13, 10, 14, 14), WOOD_H)
    rect(im, (1, 12, 3, 14), WOOD_H)


def cloth_edge():
    im = new(32, 10)
    p = im.load()
    for x in range(32):
        u = x % 8
        d = abs(u - 3.5) / 4.0
        bot = 5 + int(round(4 * math.sqrt(max(0.0, 1 - d * d))))
        for y in range(0, bot + 1):
            c = CRM
            if y <= 2:
                c = RED
                if y == 0:
                    c = RED_H
                elif y == 2:
                    c = RED_D
            elif y == 3:
                c = CRM_H
            if y == bot:
                c = K if y > 2 else c
            elif y == bot - 1 and y > 3:
                c = CRM_D
            p[x, y] = c
        # fold line inside scallop
        if u in (0, 7) and bot > 4:
            for y in range(3, bot):
                p[x, y] = CRM_D
    for x in range(32):
        p[x, 0] = RED_H
    return im


def post_wood():
    im = new(6, 40)
    rect(im, (0, 1, 5, 39), WOOD, lambda d, b: (d.line((b[0] + 1, b[1], b[0] + 1, b[3]), fill=WOOD_H),
                                                   d.line((b[2] - 1, b[1], b[2] - 1, b[3]), fill=WOOD_D),
                                                   d.point((b[0] + 2, b[1] + 8), fill=WOOD_D),
                                                   d.point((b[0] + 2, b[1] + 22), fill=WOOD_D),
                                                   d.line((b[0] + 3, b[1] + 14, b[0] + 3, b[1] + 17), fill=WOOD_D),
                                                   d.line((b[0] + 2, b[1] + 28, b[0] + 2, b[1] + 31), fill=WOOD_D)))
    plain(im, (1, 0, 4, 0), K)
    plain(im, (1, 1, 4, 2), WOOD_H)
    plain(im, (1, 3, 4, 3), WOOD_D)
    return im



def wall_crenel():
    im = new(32, 14)
    BL, BH, BS, MO = C(206, 206, 214), C(232, 232, 238), C(170, 170, 184), C(128, 128, 148)
    for x0 in (3, 19):
        plain(im, (x0, 0, x0 + 9, 13), K)
        plain(im, (x0 + 1, 1, x0 + 8, 12), BL)
        plain(im, (x0 + 1, 1, x0 + 8, 1), BH)
        plain(im, (x0 + 1, 1, x0 + 1, 11), BH)
        plain(im, (x0 + 1, 11, x0 + 8, 12), BS)
        plain(im, (x0 + 8, 2, x0 + 8, 12), BS)
        plain(im, (x0 + 2, 6, x0 + 7, 6), MO)
        px(im, x0 + 5, 3, MO)
        px(im, x0 + 5, 4, MO)
        px(im, x0 + 4, 8, MO)
        px(im, x0 + 4, 9, MO)
        px(im, x0 + 3, 3, BS)
        px(im, x0 + 6, 9, BH)
    return im


def gate_portcullis():
    im = new(96, 28)
    xs = list(range(4, 93, 8))
    def mk(d):
        for x in xs:
            d.rectangle((x, 1, x + 2, 21), fill=255)
            d.polygon([(x, 21), (x + 2, 21), (x + 1, 27)], fill=255)
        for y in (4, 14):
            d.rectangle((0, y, 95, y + 2), fill=255)
    SB, SH, SD, RU = C(78, 72, 82), C(122, 114, 120), C(52, 48, 58), C(128, 80, 50)
    shape(im, mk, SB)
    for x in xs:
        plain(im, (x, 1, x, 21), SH)
        plain(im, (x + 2, 1, x + 2, 21), SD)
        px(im, x + 1, 23, SD)
    for y in (4, 14):
        plain(im, (0, y, 95, y), SH)
        plain(im, (0, y + 2, 95, y + 2), SD)
        for x in xs:
            px(im, x + 1, y + 1, RU if (x // 8 + y) % 3 else SH)
            plain(im, (x, y, x + 2, y), SH) if False else None
    rnd = random.Random(8)
    for _ in range(26):
        x = rnd.choice(xs) + 1
        y = rnd.randrange(6, 20)
        if im.getpixel((x, y))[3] and im.getpixel((x, y))[:3] != K[:3] and not (14 <= y <= 16):
            px(im, x, y, RU)
    return im


def road_edge():
    im = new(32, 8)
    BD, BH, BS, MO = C(112, 114, 132), C(142, 144, 162), C(84, 88, 108), C(62, 70, 92)
    joints = [0, 10, 21]
    for i, jx in enumerate(joints):
        nx = joints[(i + 1) % 3] + (32 if i == 2 else 0)
        for x in range(jx, nx):
            xx = x % 32
            px(im, xx, 0, K)
            px(im, xx, 1, BH)
            for y in range(2, 6):
                px(im, xx, y, BD)
            px(im, xx, 6, BS)
            px(im, xx, 7, MO)
        for y in range(1, 8):
            px(im, jx, y, MO)
        px(im, (jx + 3) % 32, 3, BS)
        px(im, (jx + 6) % 32, 4, BH)
    return im


# ---------------------------------------------------------------- C. goods
def sh_side(dark, hi):
    def f(d, b):
        x0, y0, x1, y1 = b
        w = x1 - x0 + 1
        d.rectangle((x1 - max(2, w // 4) + 1, y0, x1, y1), fill=dark)
        d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 2), fill=hi)
    return f


def sack(im, x0, y0, x1, y1, openm=False):
    w = x1 - x0
    cx = (x0 + x1) // 2
    if not openm:
        # neck + tie
        poly(im, [(cx - 2, y0), (cx + 2, y0), (cx + 4, y0 + 1), (cx + 2, y0 + 4), (cx - 2, y0 + 4), (cx - 4, y0 + 1)], BUR)
        ell(im, (x0, y0 + 3, x1, y1), BUR, sh_side(BUR_D, BUR_H))
        plain(im, (cx - 2, y0 + 3, cx + 2, y0 + 3), C(110, 76, 46))
        px(im, cx - 3, y0 + 4, C(110, 76, 46))
        px(im, cx + 3, y0 + 4, C(110, 76, 46))
    else:
        ell(im, (x0, y0 + 3, x1, y1), BUR, sh_side(BUR_D, BUR_H))
        ell(im, (x0 - 1, y0, x1 + 1, y0 + 6), BUR_H)
        shape(im, lambda d: d.ellipse((x0 + 1, y0 + 1, x1 - 1, y0 + 5), fill=255), THA_H, outline=False)
        for gx, gy in ((cx - 2, y0 + 2), (cx + 1, y0 + 3), (cx + 3, y0 + 2), (cx - 4, y0 + 3), (cx, y0 + 1)):
            px(im, gx, gy, THA_D if (gx + gy) % 2 else THA)
    # burlap weave dots
    for yy in range(y0 + 7, y1 - 1, 3):
        for xx in range(x0 + 3 + (yy % 2), x1 - 2, 4):
            px(im, xx, yy, BUR_D)


def goods_sacks():
    im = new(28, 24)
    sack(im, 1, 4, 12, 22)
    sack(im, 14, 6, 26, 22)
    sack(im, 8, 11, 20, 23, openm=True)
    return trim(im)


def crate(im, x0, y0, x1, y1):
    def tx(d, b):
        bx0, by0, bx1, by1 = b
        d.rectangle((bx0, by0, bx1, by0 + 2), fill=WOOD_H)
        d.line((bx0, by0 + 3, bx1, by0 + 3), fill=WOOD_D)
        d.line((bx0 + 1, by0 + 4, bx1 - 1, by1 - 1), fill=WOOD_D)
        d.line((bx1 - 1, by0 + 4, bx0 + 1, by1 - 1), fill=WOOD_D)
        d.rectangle((bx0, by0 + 3, bx0 + 1, by1), fill=WOOD_D)
        d.rectangle((bx1 - 1, by0 + 3, bx1, by1), fill=WOOD_D)
        d.line((bx0, by1, bx1, by1), fill=WOOD_D)
        d.line((bx0 + 1, by0 + 4, bx0 + 1, by1 - 1), fill=WOOD)
    rect(im, (x0, y0, x1, y1), WOOD, tx)


def goods_crates():
    im = new(28, 26)
    crate(im, 1, 13, 13, 25)
    crate(im, 14, 13, 26, 25)
    crate(im, 7, 3, 20, 14)
    # straw tuft in top crate
    for sx, sy, ln in ((8, 3, 3), (10, 2, 4), (12, 1, 3), (14, 2, 4), (16, 1, 3), (18, 3, 2), (9, 4, 2), (15, 3, 2)):
        line(im, (sx, sy, sx + (1 if sx % 2 else -1), sy - ln + 1), THA_H if sx % 3 else THA, 1)
    plain(im, (9, 2, 18, 3), THA)
    for sx in (9, 12, 15, 18):
        px(im, sx, 2, THA_H)
    px(im, 6, 18, THA)
    px(im, 5, 19, THA_H)
    return trim(im)


def apple(im, cx, cy, r, c, cd, ch, stalk=True):
    ell(im, (cx - r, cy - r, cx + r, cy + r), c, lambda d, b: (d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=cd),
                                                                d.rectangle((b[0], b[3], b[2], b[3]), fill=cd)))
    px(im, cx - r + 1, cy - r + 1, ch)
    px(im, cx - r + 1, cy - r + 2, ch)
    if stalk:
        px(im, cx, cy - r - 1, C(110, 76, 46))
        px(im, cx + 1, cy - r, GRN)


def goods_fruit():
    im = new(20, 16)
    apple(im, 6, 5, 3, RED, RED_D, RED_H)
    apple(im, 13, 5, 3, C(238, 142, 40), C(196, 98, 28), C(255, 196, 96), stalk=False)
    apple(im, 10, 3, 3, RED_H, RED, C(255, 170, 140))
    # basket
    def wv(d, b):
        x0, y0, x1, y1 = b
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if (x + y) % 4 < 2:
                    d.point((x, y), fill=WOOD_D if (y % 2) else C(150, 110, 68))
        d.rectangle((x0, y1 - 1, x1, y1), fill=WOOD_D)
    poly(im, [(1, 8), (18, 8), (16, 15), (3, 15)], WOOD, wv)
    rect(im, (0, 7, 19, 9), WOOD_H, lambda d, b: [d.point((x, b[1] + 1), fill=WOOD) for x in range(b[0] + 1, b[2], 3)])
    return trim(im)


def bottle(im, x, yb, w, bh, c, cd, ch, cork=True, tall_neck=3):
    cx = x + w // 2
    ell(im, (x, yb - bh, x + w - 1, yb), c, lambda d, b: (d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=cd)))
    ytop = yb - bh
    rect(im, (cx - 1, ytop - tall_neck, cx, ytop + 1), GLASS_H if False else c)
    plain(im, (cx, ytop - tall_neck, cx, ytop), cd)
    if cork:
        rect(im, (cx - 1, ytop - tall_neck - 2, cx, ytop - tall_neck), WOOD_H)
    px(im, x + 1, yb - bh + 2, WHITE)
    px(im, x + 1, yb - bh + 3, ch)


def goods_potions():
    im = new(24, 20)
    rect(im, (0, 16, 23, 19), WOOD, lambda d, b: (d.line((b[0], b[1], b[2], b[1]), fill=WOOD_H), d.line((b[0], b[3], b[2], b[3]), fill=WOOD_D)))
    bottle(im, 1, 17, 6, 7, RED, RED_D, RED_H)
    bottle(im, 7, 17, 5, 9, BLU, BLU_D, BLU_H, tall_neck=3)
    bottle(im, 12, 17, 5, 7, GRN, GRN_D, GRN_H)
    bottle(im, 17, 17, 6, 8, PUR, PUR_D, PUR_H)
    return trim(im)


def goods_weapons():
    im = new(30, 30)
    # rack frame
    rect(im, (1, 24, 28, 28), WOOD, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=WOOD_H))
    rect(im, (2, 2, 4, 25), WOOD, lambda d, b: d.line((b[0] + 1, b[1], b[0] + 1, b[3]), fill=WOOD_H))
    rect(im, (25, 2, 27, 25), WOOD, lambda d, b: d.line((b[0] + 1, b[1], b[0] + 1, b[3]), fill=WOOD_H))
    rect(im, (1, 5, 28, 7), WOOD_D, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=WOOD))
    # axe (right)
    rect(im, (21, 8, 22, 26), WOOD_H, lambda d, b: d.line((b[2], b[1], b[2], b[3]), fill=WOOD_D))
    poly(im, [(22, 8), (27, 6), (28, 10), (28, 14), (27, 16), (22, 13)], STN, lambda d, b: (d.rectangle((b[2] - 2, b[1], b[2], b[3]), fill=STN_D), d.line((b[0] + 3, b[1] + 1, b[0] + 3, b[3] - 1), fill=STN_H)))
    # sword (centre)
    poly(im, [(14, 1), (16, 3), (16, 19), (13, 19), (13, 3)], STN_H, lambda d, b: d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=STN))
    rect(im, (10, 19, 19, 20), GOLD, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=GOLD_H))
    rect(im, (14, 21, 15, 25), DOOR_D)
    rect(im, (13, 26, 16, 28), GOLD)
    # shield (left)
    ell(im, (3, 10, 15, 22), RED, lambda d, b: (d.rectangle((b[0], b[1] + 5, b[2], b[1] + 7), fill=CRM), d.rectangle((b[2] - 2, b[1], b[2], b[3]), fill=RED_D)))
    ell(im, (7, 14, 11, 18), GOLD, lambda d, b: d.point((b[0] + 1, b[1] + 1), fill=GOLD_H))
    return trim(im)


def goods_armor():
    im = new(22, 34)
    # stand
    rect(im, (10, 20, 12, 30), WOOD)
    rect(im, (3, 30, 18, 33), WOOD, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=WOOD_H))
    # chest plate
    poly(im, [(5, 12), (8, 11), (13, 11), (16, 12), (18, 15), (16, 17), (15, 25), (6, 25), (5, 17), (3, 15)], STN,
         lambda d, b: (d.rectangle((b[2] - 4, b[1], b[2], b[3]), fill=STN_D), d.rectangle((b[0] + 3, b[1] + 1, b[0] + 5, b[3] - 5), fill=STN_H)))
    plain(im, (10, 14, 11, 24), STN_D)
    plain(im, (6, 22, 15, 22), STN_D)
    ell(im, (1, 12, 6, 17), STN_H, lambda d, b: d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=STN))
    ell(im, (15, 12, 20, 17), STN, lambda d, b: d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=STN_D))
    # helm + plume
    poly(im, [(10, 0), (12, 0), (13, 3), (9, 3)], RED, outline=True)
    px(im, 10, 1, RED_H)
    shape(im, lambda d: (d.ellipse((5, 1, 16, 10), fill=255), d.rectangle((5, 6, 16, 11), fill=255)), STN,
          lambda d, b: (d.rectangle((b[2] - 3, b[1], b[2], b[3]), fill=STN_D), d.rectangle((b[0] + 2, b[1] + 1, b[0] + 4, b[1] + 4), fill=STN_H)))
    plain(im, (7, 6, 14, 7), K)
    plain(im, (10, 7, 11, 10), K)
    return trim(im)


def goods_bread():
    im = new(20, 14)
    rect(im, (0, 8, 19, 13), WOOD_H, lambda d, b: (d.line((b[0], b[3], b[2], b[3]), fill=WOOD_D), d.line((b[0], b[1] + 2, b[2], b[1] + 2), fill=WOOD)))
    B, BD, BH = C(214, 148, 72), C(164, 102, 48), C(240, 188, 108)
    def loaf(box):
        ell(im, box, B, lambda d, b: (d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=BD), d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=BD)))
        x0, y0, x1, y1 = box
        mx = (x0 + x1) // 2
        for dx in (-2, 0, 2):
            px(im, mx + dx, y0 + 2, BH)
            px(im, mx + dx + 1, y0 + 3, BH)
    loaf((1, 2, 9, 9))
    loaf((9, 1, 18, 9))
    ell(im, (5, 5, 12, 10), BH if False else B, lambda d, b: d.rectangle((b[0], b[3], b[2], b[3]), fill=BD))
    px(im, 7, 6, BH)
    px(im, 8, 6, BH)
    return trim(im)


def fish(im, x, y, c, cd, ch):
    ell(im, (x, y, x + 11, y + 5), c, lambda d, b: (d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=ch), d.rectangle((b[0], b[1], b[2], b[1]), fill=cd)))
    poly(im, [(x + 11, y + 2), (x + 15, y - 1), (x + 15, y + 6), (x + 11, y + 3)], cd)
    px(im, x + 2, y + 2, K)
    px(im, x + 1, y + 2, WHITE)
    plain(im, (x + 4, y + 1, x + 4, y + 4), cd)


def goods_fish():
    im = new(22, 14)
    rect(im, (0, 9, 21, 13), WOOD_H, lambda d, b: (d.line((b[0], b[3], b[2], b[3]), fill=WOOD_D), d.line((b[0], b[1] + 2, b[2], b[1] + 2), fill=WOOD)))
    fish(im, 1, 2, C(104, 146, 178), C(70, 104, 142), C(190, 214, 226))
    fish(im, 5, 6, C(178, 160, 120), C(130, 108, 78), C(228, 214, 180))
    return trim(im)


def goods_books():
    im = new(22, 16)
    def book(x0, y0, x1, y1, c, cd, ch):
        rect(im, (x0, y0, x1, y1), c, lambda d, b: (d.rectangle((b[2] - 3, b[1], b[2], b[3]), fill=CRM),
                                                    d.line((b[2] - 3, b[1] + 1, b[2], b[1] + 1), fill=CRM_D),
                                                    d.line((b[0], b[1], b[2] - 4, b[1]), fill=ch),
                                                    d.line((b[0], b[3], b[2] - 4, b[3]), fill=cd),
                                                    d.line((b[0] + 3, b[1], b[0] + 3, b[3]), fill=GOLD_D)))
        plain(im, (x1 - 1, y0 + 2, x1 - 1, y1 - 2), CRM_D)
    book(1, 10, 20, 14, RED, RED_D, RED_H)
    book(3, 6, 18, 10, BLU, BLU_D, BLU_H)
    book(2, 2, 16, 6, GRN, GRN_D, GRN_H)
    return trim(im)


def goods_anvil():
    im = new(22, 18)
    rect(im, (6, 11, 16, 17), WOOD, lambda d, b: (d.line((b[0] + 1, b[1], b[0] + 1, b[3]), fill=WOOD_H), d.line((b[2] - 1, b[1], b[2] - 1, b[3]), fill=WOOD_D), d.line((b[0], b[1] + 1, b[2], b[1] + 1), fill=WOOD_H)))
    poly(im, [(1, 2), (6, 1), (20, 1), (20, 5), (16, 6), (15, 8), (16, 10), (16, 11), (6, 11), (6, 10), (7, 8), (7, 6), (5, 5), (3, 4)], SLT,
         lambda d, b: (d.rectangle((b[0], b[1], b[2], b[1] + 1), fill=SLT_H), d.rectangle((b[2] - 5, b[1] + 2, b[2], b[3]), fill=SLT_D)))
    px(im, 9, 3, STN_H)
    px(im, 10, 3, STN_H)
    return trim(im)


def barrel(im, x, y, w, h):
    def tx(d, b):
        x0, y0, x1, y1 = b
        for xx in range(x0 + 2, x1, 3):
            d.line((xx, y0 + 3, xx, y1), fill=WOOD_D)
        d.line((x0 + 1, y0 + 3, x0 + 1, y1), fill=WOOD_H)
        d.rectangle((x1 - 1, y0 + 3, x1, y1), fill=WOOD_D)
        for hy in (y0 + 5, y1 - 3):
            d.rectangle((x0, hy, x1, hy + 1), fill=IRON)
            d.line((x0, hy, x1, hy), fill=IRON_H)
            d.line((x0, hy + 1, x1, hy + 1), fill=IRON_D)
    rrect(im, (x, y + 2, x + w - 1, y + h - 1), 3, WOOD, tx)
    ell(im, (x, y, x + w - 1, y + 5), WOOD_H, lambda d, b: (d.ellipse((b[0] + 2, b[1] + 1, b[2] - 2, b[3] - 1), outline=WOOD, fill=WOOD_H),))


def goods_barrels():
    im = new(30, 28)
    barrel(im, 1, 1, 12, 15)
    barrel(im, 17, 2, 12, 14)
    barrel(im, 8, 12, 14, 16)
    return trim(im)


def goods_lantern():
    im = new(10, 18)
    # ring
    shape(im, lambda d: (d.ellipse((2, 0, 7, 5), fill=255), d.ellipse((4, 2, 5, 3), fill=0)), IRON, outline=True)
    poly(im, [(3, 4), (6, 4), (8, 6), (1, 6)], IRON, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=IRON_H))
    rect(im, (1, 7, 8, 14), LIT, lambda d, b: (d.rectangle((b[0], b[3] - 2, b[2], b[3]), fill=LIT_D),
                                               d.rectangle((b[0] + 3, b[1] + 1, b[0] + 4, b[3] - 3), fill=C(255, 244, 190)),
                                               d.line((b[0] + 2, b[1], b[0] + 2, b[3]), fill=IRON_D),
                                               d.line((b[2] - 2, b[1], b[2] - 2, b[3]), fill=IRON_D)))
    rect(im, (0, 14, 9, 17), IRON, lambda d, b: d.line((b[0], b[1], b[2], b[1]), fill=IRON_H))
    return trim(im)


def goods_chest():
    im = new(26, 20)
    # open lid behind
    poly(im, [(3, 8), (22, 8), (21, 1), (4, 1)], WOOD, lambda d, b: (d.rectangle((b[0], b[1], b[2], b[1] + 1), fill=WOOD_H),
                                                                      d.rectangle((b[0], b[3] - 2, b[2], b[3]), fill=WOOD_D),
                                                                      d.rectangle((b[0] + 3, b[1], b[0] + 4, b[3]), fill=GOLD_D),
                                                                      d.rectangle((b[2] - 4, b[1], b[2] - 3, b[3]), fill=GOLD_D)))
    # body
    rect(im, (1, 8, 24, 19), WOOD, lambda d, b: (d.rectangle((b[0], b[1] + 3, b[2], b[3]), fill=WOOD),
                                                 d.rectangle((b[0], b[1] + 3, b[2], b[1] + 4), fill=WOOD_H),
                                                 d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=WOOD_D),
                                                 d.line((b[0] + 1, b[1] + 6, b[2] - 1, b[1] + 6), fill=WOOD_D),
                                                 d.rectangle((b[0] + 3, b[1], b[0] + 5, b[3]), fill=GOLD),
                                                 d.rectangle((b[2] - 5, b[1], b[2] - 3, b[3]), fill=GOLD),
                                                 d.line((b[0] + 3, b[1] + 3, b[0] + 3, b[3]), fill=GOLD_H),
                                                 d.line((b[2] - 3, b[1] + 3, b[2] - 3, b[3]), fill=GOLD_D)))
    # coins heaped in opening
    plain(im, (2, 8, 23, 11), C(120, 80, 30))
    for cx in range(2, 24, 3):
        yy = 8 + (cx % 2)
        ell(im, (cx - 1, yy - 1, cx + 2, yy + 2), GOLD, lambda d, b: d.point((b[0] + 1, b[1] + 1), fill=GOLD_H), outline=False)
    for cx in range(3, 23, 4):
        px(im, cx, 10, GOLD_D)
        px(im, cx + 1, 9, GOLD_H)
    # lock
    rect(im, (10, 12, 15, 17), GOLD, lambda d, b: d.point((b[0] + 1, b[1] + 1), fill=GOLD_H))
    px(im, 12, 14, K)
    px(im, 13, 14, K)
    px(im, 12, 15, K)
    return trim(im)


def goods_coins():
    im = new(20, 12)
    def coin(x, y):
        ell(im, (x, y, x + 7, y + 5), GOLD, lambda d, b: (d.rectangle((b[0], b[3] - 1, b[2], b[3]), fill=GOLD_D),
                                                         d.point((b[0] + 2, b[1] + 1), fill=GOLD_H), d.point((b[0] + 3, b[1] + 1), fill=GOLD_H),
                                                         d.point((b[0] + 3, b[1] + 2), fill=GOLD_D)))
    coin(1, 6)
    coin(12, 6)
    coin(6, 6)
    coin(3, 3)
    coin(9, 3)
    coin(6, 0)
    coin(11, 2) if False else None
    return trim(im)


def goods_cloth():
    im = new(24, 18)
    def bolt(x0, y0, x1, y1, c, cd, ch, stripe=None):
        def tx(d, b):
            bx0, by0, bx1, by1 = b
            d.rectangle((bx0, by0, bx1, by0 + 1), fill=ch)
            d.rectangle((bx0, by1 - 1, bx1, by1), fill=cd)
            for xx in range(bx0 + 3, bx1 - 3, 4):
                d.line((xx, by0 + 2, xx, by1 - 2), fill=cd)
                d.point((xx + 1, by0 + 2), fill=ch)
            d.rectangle((bx1 - 2, by0, bx1, by1), fill=cd)
            if stripe:
                d.line((bx0, by0 + 3, bx1, by0 + 3), fill=stripe)
        rect(im, (x0, y0, x1, y1), c, tx)
    bolt(0, 11, 23, 17, PUR, PUR_D, PUR_H, GOLD)
    bolt(2, 6, 21, 11, YEL, YEL_D, YEL_H, WHITE)
    bolt(4, 1, 19, 6, TEAL, TEAL_D, TEAL_H, RED_H)
    return trim(im)


def goods_skull():
    im = new(16, 14)
    # horns
    for sgn in (-1, 1):
        cx = 7.5
        pts = [(cx + sgn * 4, 5), (cx + sgn * 6, 4), (cx + sgn * 7, 2), (cx + sgn * 7, 0)]
        shape(im, lambda d: d.line([(int(a), b) for a, b in pts], fill=255, width=2), BONE_D)
    ell(im, (4, 2, 11, 9), BONE, lambda d, b: (d.rectangle((b[2] - 2, b[1], b[2], b[3]), fill=BONE_D), d.point((b[0] + 1, b[1] + 1), fill=WHITE)))
    rect(im, (5, 8, 10, 13), BONE, lambda d, b: (d.rectangle((b[2], b[1], b[2], b[3]), fill=BONE_D), d.line((b[0] + 1, b[3] - 1, b[2] - 1, b[3] - 1), fill=K)))
    plain(im, (5, 5, 6, 7), K)
    plain(im, (9, 5, 10, 7), K)
    px(im, 7, 9, K)
    px(im, 8, 9, K)
    for tx in (6, 8):
        px(im, tx, 12, K)
    return trim(im)


def crystal(im, pts, c, ch, cd):
    xs = [p[0] for p in pts]
    poly(im, pts, c, lambda d, b: (d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=cd), d.rectangle((b[0] + 1, b[1] + 2, b[0] + 1, b[3] - 2), fill=ch)))


def goods_gems():
    im = new(18, 16)
    crystal(im, [(3, 9), (2, 5), (4, 1), (7, 5), (7, 9)], BLU_H, C(190, 224, 255), BLU)
    crystal(im, [(8, 9), (7, 5), (10, 0), (13, 5), (12, 9)], PUR_H, C(226, 196, 244), PUR)
    crystal(im, [(11, 9), (11, 6), (14, 3), (16, 7), (15, 9)], BLU, BLU_H, BLU_D)
    rect(im, (0, 8, 17, 15), WOOD, lambda d, b: (d.rectangle((b[0], b[1], b[2], b[1] + 1), fill=WOOD_H),
                                                 d.line((b[0] + 1, b[1] + 3, b[2] - 1, b[1] + 3), fill=WOOD_D),
                                                 d.rectangle((b[2] - 1, b[1], b[2], b[3]), fill=WOOD_D),
                                                 d.line((b[0] + 1, b[3] - 1, b[2] - 1, b[3] - 1), fill=WOOD_D)))
    px(im, 3, 7, THA_H)
    px(im, 7, 7, THA)
    px(im, 12, 7, THA_H)
    return trim(im)


# ---------------------------------------------------------------- D. fire
def fire():
    mp = {(52, 120, 236): (240, 118, 28), (96, 196, 255): (255, 190, 50), (222, 248, 255): (255, 244, 170)}
    for i in (0, 1):
        src = OUT / f"prop_brazier_blue_{i}.png"
        if not src.exists():
            print("missing", src)
            continue
        im = Image.open(src).convert("RGBA")
        p = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = p[x, y]
                if (r, g, b) in mp:
                    p[x, y] = mp[(r, g, b)] + (a,)
        save(f"prop_brazier_fire_{i}", im)


# ---------------------------------------------------------------- build / output
def build():
    build_tiles()
    tim = {n: OUTS[n] for n in OUTS}
    save("gable_plaster", gable(tim["wall_timber"], 30, 29))
    save("gable_stone", gable(tim["wall_brick"], 0, 0))
    save("gable_wood", gable(tim["wall_plank"], 0, 0))
    save("door_wood", door_wood())
    save("door_double", door_double())
    save("door_barn", door_barn())
    save("win_shutter", window())
    save("win_lit", window(lit=True, g=LIT, gd=LIT_D, gh=C(255, 240, 180)))
    save("win_arch", win_arch())
    save("sign_board", sign_board())
    save("sign_anvil", glyph(ic_anvil, STN_H))
    save("sign_mug", glyph(ic_mug, GOLD))
    save("sign_coin", glyph(ic_coin, GOLD))
    save("sign_book", glyph(ic_book, CRM))
    save("sign_horseshoe", glyph(ic_horseshoe, STN))
    save("sign_bed", glyph(ic_bed, CRM))
    save("cloth_edge", cloth_edge())
    save("post_wood", post_wood())
    save("wall_crenel", wall_crenel())
    save("gate_portcullis", gate_portcullis())
    save("road_edge", road_edge())
    for n, f in (("goods_sacks", goods_sacks), ("goods_crates", goods_crates), ("goods_fruit", goods_fruit),
                 ("goods_potions", goods_potions), ("goods_weapons", goods_weapons), ("goods_armor", goods_armor),
                 ("goods_bread", goods_bread), ("goods_fish", goods_fish), ("goods_books", goods_books),
                 ("goods_anvil", goods_anvil), ("goods_barrels", goods_barrels), ("goods_lantern", goods_lantern),
                 ("goods_chest", goods_chest), ("goods_coins", goods_coins), ("goods_cloth", goods_cloth),
                 ("goods_skull", goods_skull), ("goods_gems", goods_gems)):
        save(n, f())
    fire()


TILE_NAMES = ["wall_plaster", "wall_timber", "wall_brick", "wall_block", "wall_plank", "roof_red", "roof_blue", "roof_teal",
              "roof_grey", "roof_thatch", "cloth_red", "cloth_blue", "cloth_green", "cloth_purple", "cloth_yellow",
              "cloth_plain_brown", "wood_counter", "wood_light"]


def sheets():
    font = ImageFont.load_default()
    BG = (52, 52, 60, 255)
    items = []
    for n, im in OUTS.items():
        if n in TILE_NAMES:
            w, h = im.size
            big = Image.new("RGBA", (w * 2, h * 2))
            for yy in (0, 1):
                for xx in (0, 1):
                    big.paste(im, (xx * w, yy * h))
            items.append((n, big.resize((w * 2, h * 2), Image.NEAREST)))
            continue
        s = max(3, min(8, 170 // max(im.size)))
        items.append((n, im.resize((im.width * s, im.height * s), Image.NEAREST)))
    maxw = 1900
    x = y = 8
    rowh = 0
    pos = []
    for n, im in items:
        if x + max(im.width, 90) + 8 > maxw:
            x = 8
            y += rowh + 24
            rowh = 0
        pos.append((n, im, x, y))
        x += max(im.width, 90) + 12
        rowh = max(rowh, im.height)
    H = y + rowh + 30
    sheet = Image.new("RGBA", (maxw, H), BG)
    d = ImageDraw.Draw(sheet)
    for n, im, xx, yy in pos:
        sheet.paste(im, (xx, yy), im)
        d.text((xx, yy + im.height + 3), n, fill=(230, 230, 230, 255), font=font)
    sheet.save(CACHE / "textures2_sheet.png")
    # 3x3 repeat
    S = 3
    cell = 32 * 3 * 2
    cols = 6
    rows = (len(TILE_NAMES) + cols - 1) // cols
    rep = Image.new("RGBA", (cols * (cell + 10) + 10, rows * (cell + 24) + 10), BG)
    d = ImageDraw.Draw(rep)
    for i, n in enumerate(TILE_NAMES):
        t = OUTS[n]
        big = Image.new("RGBA", (96, 96))
        for yy in range(3):
            for xx in range(3):
                big.paste(t, (xx * 32, yy * 32))
        big = big.resize((cell, cell), Image.NEAREST)
        cx, cy = 10 + (i % cols) * (cell + 10), 10 + (i // cols) * (cell + 24)
        rep.paste(big, (cx, cy))
        d.text((cx, cy + cell + 4), n, fill=(230, 230, 230, 255), font=font)
    rep.save(CACHE / "textures2_repeat.png")


def main():
    build()
    man = {}
    for n, im in OUTS.items():
        im.save(OUT / f"{n}.png")
        man[n] = {"file": f"custom/{n}.png", "size": [im.width, im.height], "ppu": 16}
    (OUT / "manifest_textures2.json").write_text(json.dumps(man, indent=1))
    sheets()
    for n, im in OUTS.items():
        print(n, im.size)


if __name__ == "__main__":
    main()
