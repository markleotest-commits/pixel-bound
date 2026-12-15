#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""
Procedural pixel-art hub-city kit (Freeport-like): buildings, props, seamless tiles.
Writes PNGs + manifest_buildings.json into ../place/assets/custom and review sheets into ../place/.cache
"""
import json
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


# palette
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


# ---------------------------------------------------------------- primitives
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


# ---------------------------------------------------------------- textures
def T_shingle(dark, hi, th=5, tw=7):
    def f(d, b):
        x0, y0, x1, y1 = b
        r = 0
        for y in range(y0, y1 + 1, th):
            d.line((x0, y + th - 1, x1, y + th - 1), fill=dark)
            off = (tw // 2) if r % 2 else 0
            for x in range(x0 + off - tw, x1 + 1, tw):
                d.line((x, y, x, y + th - 2), fill=dark)
                d.point((x + 1, y), fill=hi)
                d.point((x + 2, y), fill=hi)
            r += 1
    return f


def T_brick(mortar, shade, hi, bh=6, bw=10):
    def f(d, b):
        x0, y0, x1, y1 = b
        r = 0
        for y in range(y0, y1 + 1, bh):
            d.line((x0, y, x1, y), fill=mortar)
            off = (bw // 2) if r % 2 else 0
            for x in range(x0 + off - bw, x1 + 1, bw):
                d.line((x, y, x, y + bh - 1), fill=mortar)
                d.line((x + 1, y + 1, x + bw - 2, y + 1), fill=hi)
                d.line((x + 1, y + bh - 1, x + bw - 1, y + bh - 1), fill=shade)
            r += 1
    return f


def T_plank(dark, hi, pw=4):
    def f(d, b):
        x0, y0, x1, y1 = b
        for x in range(x0, x1 + 1, pw):
            d.line((x, y0, x, y1), fill=dark)
            d.line((x + 1, y0, x + 1, y1), fill=hi)
    return f


def T_plaster(shade, hi, seed=1):
    def f(d, b):
        x0, y0, x1, y1 = b
        rnd = random.Random(seed)
        for _ in range((x1 - x0) * (y1 - y0) // 40):
            x, y = rnd.randint(x0, x1), rnd.randint(y0, y1)
            d.point((x, y), fill=shade)
            d.point((x + 1, y), fill=shade)
        for _ in range((x1 - x0) * (y1 - y0) // 90):
            d.point((rnd.randint(x0, x1), rnd.randint(y0, y1)), fill=hi)
        d.rectangle((x0, y1 - 2, x1, y1), fill=shade)
    return f


# ---------------------------------------------------------------- parts
def window(im, cx, y, w=9, h=12, shut=RED, shut_d=RED_D, lit=False, arch=False):
    x0, x1 = cx - w // 2, cx - w // 2 + w - 1
    if shut:
        for sx0, sx1 in ((x0 - 4, x0 - 1), (x1 + 1, x1 + 4)):
            rect(im, (sx0, y, sx1, y + h - 1), shut)
            plain(im, (sx1 if sx0 < x0 else sx0, y + 1, sx1 if sx0 < x0 else sx0, y + h - 2), shut_d)
    if arch:
        shape(im, lambda d: (d.rectangle((x0, y + w // 2, x1, y + h - 1), fill=255), d.ellipse((x0, y, x1, y + w - 1), fill=255)), WOOD)
    else:
        rect(im, (x0, y, x1, y + h - 1), WOOD)
    g, gd = (LIT, LIT_D) if lit else (GLASS, GLASS_D)
    plain(im, (x0 + 1, y + 1, x1 - 1, y + h - 2), g)
    plain(im, (x0 + 1, y + h - 3, x1 - 1, y + h - 2), gd)
    mx = (x0 + x1) // 2
    plain(im, (mx, y + 1, mx, y + h - 2), WOOD)
    plain(im, (x0 + 1, y + h // 2 - 1, x1 - 1, y + h // 2 - 1), WOOD)
    if not lit:
        px(im, x0 + 1, y + 1, GLASS_H)
        px(im, x0 + 2, y + 1, GLASS_H)
    rect(im, (x0 - 1, y + h, x1 + 1, y + h + 1), STN)  # sill


def door(im, x0, y0, w, h, arch=True, fill=DOOR, dark=DOOR_D, frame=STN, knob=GOLD):
    x1 = x0 + w - 1
    if frame:
        if arch:
            shape(im, lambda d: (d.rectangle((x0 - 2, y0 + w // 2 + 1, x1 + 2, y0 + h - 1), fill=255),
                                 d.ellipse((x0 - 2, y0 - 2, x1 + 2, y0 + w + 2), fill=255)), frame)
        else:
            rect(im, (x0 - 2, y0 - 2, x1 + 2, y0 + h - 1), frame)
    if arch:
        shape(im, lambda d: (d.rectangle((x0, y0 + w // 2, x1, y0 + h - 1), fill=255),
                             d.ellipse((x0, y0, x1, y0 + w - 1), fill=255)), fill, T_plank(dark, WOOD_H, 4))
    else:
        rect(im, (x0, y0, x1, y0 + h - 1), fill, T_plank(dark, WOOD_H, 4))
    plain(im, (x1 - 1, y0 + w // 2, x1, y0 + h - 1), dark)
    # iron bands
    plain(im, (x0, y0 + h // 2 - 4, x1, y0 + h // 2 - 3), K)
    plain(im, (x0, y0 + h - 9, x1, y0 + h - 8), K)
    px(im, x1 - 3, y0 + h // 2 + 2, knob)
    px(im, x1 - 3, y0 + h // 2 + 3, knob)
    # step
    rect(im, (x0 - 3, y0 + h, x1 + 3, y0 + h + 1), STN_H) if False else None


def roof(im, x0, x1, yt, yb, inset, base, dark, hi, th=5, tw=7, ridge=True):
    poly(im, [(x0, yb), (x1, yb), (x1 - inset, yt), (x0 + inset, yt)], base, T_shingle(dark, hi, th, tw))
    plain(im, (x0 + 1, yb - 1, x1 - 1, yb), dark)
    if ridge:
        plain(im, (x0 + inset, yt + 1, x1 - inset, yt + 2), hi)


def foundation(im, x0, x1, y1, h=5):
    rect(im, (x0, y1 - h + 1, x1, y1), STN, T_brick(STN_D, STN_D, STN_H, 5, 8), outline=False)


def timber_wall(im, x0, y0, x1, y1, floors=1, plaster=PLA, shade=PLA_D, seed=1, beam=WOOD_D):
    rect(im, (x0, y0, x1, y1), plaster, T_plaster(shade, PLA_H, seed))
    # posts
    plain(im, (x0, y0, x0 + 2, y1), beam)
    plain(im, (x1 - 2, y0, x1, y1), beam)
    n = max(1, (x1 - x0) // 28)
    for i in range(1, n + 1):
        px_ = x0 + (x1 - x0) * i // (n + 1)
        plain(im, (px_ - 1, y0, px_, y1), beam)
    if floors == 2:
        my = y0 + (y1 - y0) // 2
        plain(im, (x0, my - 1, x1, my + 1), beam)
        plain(im, (x0, my + 2, x1, my + 2), WOOD_D)
    plain(im, (x0, y0 + 3, x1, y0 + 4), beam)
    foundation(im, x0, x1, y1)
    plain(im, (x0 + 1, y0 + 5, x1 - 1, y0 + 6), shade)  # eave shadow


def chimney(im, x0, y0, x1, y1):
    rect(im, (x0, y0, x1, y1), STN, T_brick(STN_D, STN_D, STN_H, 4, 6))
    rect(im, (x0 - 1, y0 - 2, x1 + 1, y0 + 1), STN_D)
    plain(im, (x0 + 2, y0 - 1, x1 - 2, y0 - 1), K)


def awning(im, x0, x1, y0, y1, c1=RED, c2=WHITE, sw=5, scallop=True):
    # trapezoid slanted: top y0 narrower, bottom y1 wider
    ins = 4
    pts = [(x0 + ins, y0), (x1 - ins, y0), (x1, y1), (x0, y1)]

    def tex(d, b):
        i = 0
        for x in range(x0 - 4, x1 + 6, sw):
            d.rectangle((x, y0, x + sw - 1, y1 + 4), fill=c1 if i % 2 == 0 else c2)
            i += 1
        d.rectangle((x0, y1 - 1, x1, y1 + 4), fill=K) if False else None
    poly(im, pts, c1, tex)
    if scallop:
        i = 0
        for x in range(x0 + 1, x1 - 1, sw):
            col = c1 if i % 2 == 0 else c2
            ell(im, (x, y1 - 2, x + sw - 1, y1 + 2), col)
            i += 1
        # re-cover top of ellipses
        # shadow line below top
    plain(im, (x0 + ins, y0 + 1, x1 - ins, y0 + 1), WHITE) if False else None


def banner(im, cx, y0, w, h, cloth=RED, cloth_d=RED_D, emblem=GOLD):
    x0, x1 = cx - w // 2, cx + w // 2
    pts = [(x0, y0), (x1, y0), (x1, y0 + h), (cx, y0 + h - 4), (x0, y0 + h)]
    poly(im, pts, cloth, lambda d, b: d.rectangle((x1 - 2, y0, x1, y0 + h), fill=cloth_d))
    # emblem diamond
    ey = y0 + h // 2 - 2
    poly(im, [(cx, ey - 4), (cx + 3, ey), (cx, ey + 4), (cx - 3, ey)], emblem, outline=False)
    px(im, cx, ey, GOLD_D)
    plain(im, (x0 - 1, y0 - 2, x1 + 1, y0 - 1), K)
    plain(im, (x0, y0 - 1, x1, y0 - 1), GOLD)


def steps(im, x0, x1, y, n=3, h=3):
    for i in range(n):
        inset = (n - 1 - i) * 3
        rect(im, (x0 + inset, y + i * h, x1 - inset, y + i * h + h - 1), STN if i % 2 == 0 else STN_H)
        plain(im, (x0 + inset + 1, y + i * h + h - 1, x1 - inset - 1, y + i * h + h - 1), STN_D)


def column(im, cx, y0, y1, w=6, cap=STN_H):
    rect(im, (cx - w // 2, y0, cx + w // 2 - 1, y1), STN)
    plain(im, (cx + w // 2 - 2, y0, cx + w // 2 - 1, y1), STN_D)
    plain(im, (cx - w // 2 + 1, y0, cx - w // 2 + 1, y1), STN_H)
    rect(im, (cx - w // 2 - 1, y0, cx + w // 2, y0 + 2), cap)
    rect(im, (cx - w // 2 - 1, y1 - 2, cx + w // 2, y1), cap)


def battlements(im, x0, x1, y, n, mh=5, fill=STN, dark=STN_D):
    w = x1 - x0 + 1
    mw = w // (2 * n - 1)
    for i in range(n):
        mx = x0 + i * 2 * mw
        rect(im, (mx, y, mx + mw - 1, y + mh), fill)
        plain(im, (mx + mw - 2, y + 1, mx + mw - 1, y + mh), dark)


# ---------------------------------------------------------------- buildings
def b_house_small():
    im = Image.new("RGBA", (72, 76))
    chimney(im, 50, 2, 58, 18)
    timber_wall(im, 6, 24, 65, 74, 1, seed=3)
    roof(im, 1, 70, 6, 27, 12, RED, RED_D, RED_H)
    window(im, 17, 38, 9, 11)
    window(im, 54, 38, 9, 11)
    door(im, 28, 30, 16, 44)
    plain(im, (30, 29, 41, 29), WOOD)
    rect(im, (24, 73, 47, 74), STN_H, outline=False)
    return im


def b_house_med():
    im = Image.new("RGBA", (96, 92))
    chimney(im, 66, 2, 76, 24)
    timber_wall(im, 7, 34, 88, 90, 1, plaster=C(218, 200, 166), seed=5)
    roof(im, 1, 94, 8, 38, 16, BLU, BLU_D, BLU_H)
    # dormer
    window(im, 48, 44, 9, 12, shut=None) if False else None
    window(im, 20, 50, 10, 13, BLU, BLU_D)
    window(im, 76, 50, 10, 13, BLU, BLU_D)
    door(im, 40, 44, 16, 44)
    rect(im, (36, 89, 59, 90), STN_H, outline=False)
    # flower box
    rect(im, (15, 65, 26, 67), WOOD)
    for x in (16, 19, 22, 25):
        px(im, x, 64, RED_H)
        px(im, x + 1, 64, GRN)
    return im


def b_house_large():
    im = Image.new("RGBA", (128, 112))
    chimney(im, 20, 2, 31, 30)
    chimney(im, 94, 4, 104, 30)
    timber_wall(im, 7, 36, 120, 110, 2, plaster=C(222, 204, 170), seed=7)
    roof(im, 1, 126, 8, 40, 20, RED, RED_D, RED_H, 5, 8)
    # upper floor jetty
    plain(im, (8, 71, 119, 72), WOOD_D)
    # upper windows
    for cx in (24, 50, 78, 104):
        window(im, cx, 48, 9, 13, RED, RED_D, lit=(cx == 78))
    # lower windows + door
    window(im, 24, 80, 10, 14, RED, RED_D)
    window(im, 104, 80, 10, 14, RED, RED_D)
    door(im, 56, 64 + 2, 16, 44) if False else None
    door(im, 56, 64, 16, 44)
    window(im, 84, 80, 10, 14, None) if False else None
    # balcony
    rect(im, (50, 62, 78, 63), WOOD, outline=False) if False else None
    # lantern
    rect(im, (45, 70, 48, 75), LIT)
    rect(im, (79, 70, 82, 75), LIT)
    rect(im, (52, 108, 75, 109), STN_H, outline=False)
    return im


def b_shop():
    im = Image.new("RGBA", (96, 84))
    timber_wall(im, 6, 20, 89, 82, 1, plaster=C(214, 196, 160), seed=11)
    roof(im, 1, 94, 2, 24, 14, TEAL, TEAL_D, TEAL_H)
    # signboard (blank) hanging on wall
    rect(im, (27, 27, 68, 38), WOOD, T_plank(WOOD_D, WOOD_H, 6))
    plain(im, (28, 28, 67, 28), WOOD_H)
    px(im, 30, 26, K)
    px(im, 65, 26, K)
    # awning over door/window
    awning(im, 6, 89, 44, 56, RED, WHITE, 6)
    # shop window with goods
    rect(im, (12, 60, 40, 78), WOOD)
    plain(im, (13, 61, 39, 77), GLASS)
    plain(im, (13, 72, 39, 77), GLASS_D)
    plain(im, (13, 61, 19, 62), GLASS_H)
    for x, c in ((16, RED), (22, GOLD), (28, BLU_H), (34, RED_H)):
        rect(im, (x, 66, x + 3, 71), c)
    plain(im, (13, 72, 39, 73), WOOD)
    door(im, 54, 58, 16, 24, True, frame=None) if False else None
    door(im, 56, 58, 16, 24, False, frame=STN)
    # side barrel/crate
    rect(im, (76, 66, 86, 80), WOOD, T_plank(WOOD_D, WOOD_H, 5))
    plain(im, (76, 70, 86, 71), K)
    plain(im, (76, 76, 86, 77), K)
    return im


def b_smithy():
    im = Image.new("RGBA", (104, 92))
    chimney(im, 70, 2, 82, 30)
    # smoke puffs
    for x, y in ((74, 0),):
        pass
    timber_wall(im, 6, 28, 97, 90, 1, plaster=C(182, 176, 170), shade=C(146, 140, 140), seed=13)
    roof(im, 1, 102, 8, 32, 14, SLT, SLT_D, SLT_H)
    # open forge on left
    rect(im, (14, 50, 42, 88), K)
    plain(im, (15, 51, 41, 87), C(46, 30, 34))
    ell(im, (20, 74, 36, 86), C(236, 108, 50))
    ell(im, (24, 76, 33, 84), C(255, 200, 90), outline=False)
    plain(im, (15, 51, 41, 52), K)
    rect(im, (12, 46, 44, 50), STN)
    # anvil sign on wall
    rect(im, (52, 36, 82, 52), WOOD, T_plank(WOOD_D, WOOD_H, 6))
    poly(im, [(58, 40), (76, 40), (76, 43), (70, 44), (70, 46), (73, 48), (73, 49), (60, 49), (60, 48), (63, 46), (63, 44), (58, 43)], STN_D)
    plain(im, (59, 41, 75, 41), STN_H)
    # door
    door(im, 60, 56, 16, 34)
    window(im, 88, 58, 7, 11, None) if False else None
    window(im, 90, 56, 8, 11, None, None, lit=True)
    # anvil + barrel outside
    rect(im, (46, 80, 56, 82), STN_D)
    rect(im, (48, 83, 54, 88), STN)
    return im


def b_inn():
    im = Image.new("RGBA", (112, 100))
    chimney(im, 84, 2, 96, 26)
    timber_wall(im, 7, 30, 104, 98, 2, plaster=C(226, 206, 166), seed=17)
    roof(im, 1, 110, 6, 34, 18, RED, RED_D, RED_H)
    plain(im, (8, 62, 103, 63), WOOD_D)
    for cx in (24, 56, 88):
        window(im, cx, 42, 9, 13, BLU, BLU_D, lit=(cx == 56))
    window(im, 22, 74, 10, 14, BLU, BLU_D, lit=True)
    window(im, 90, 74, 10, 14, BLU, BLU_D, lit=True)
    door(im, 47, 58, 18, 40) if False else None
    door(im, 47, 54, 18, 44)
    # hanging sign on bracket (right)
    rect(im, (98, 66, 108, 68), WOOD_D) if False else None
    rect(im, (70, 66, 94, 68), WOOD_D)
    rect(im, (73, 69, 91, 86), WOOD, T_plank(WOOD_D, WOOD_H, 6))
    # mug
    rect(im, (78, 74, 85, 82), GOLD)
    plain(im, (79, 75, 79, 81), GOLD_H)
    plain(im, (82, 74, 84, 75), WHITE)
    rect(im, (86, 76, 88, 79), GOLD_D) if False else plain(im, (86, 76, 88, 79), GOLD_D)
    rect(im, (44, 97, 67, 98), STN_H, outline=False)
    return im


def b_stable():
    im = Image.new("RGBA", (120, 88))
    roof(im, 1, 118, 2, 34, 18, THA, THA_D, THA_H, 5, 6)
    # wall with big opening
    rect(im, (8, 32, 111, 78), WOOD, T_plank(WOOD_D, WOOD_H, 5))
    plain(im, (9, 32, 110, 34), WOOD_D)
    rect(im, (22, 40, 97, 78), C(52, 36, 36))
    plain(im, (23, 41, 96, 46), C(34, 24, 30))
    # hay loft arch
    rect(im, (50, 36, 69, 40), WOOD) if False else None
    # posts
    rect(im, (18, 34, 23, 78), WOOD_D)
    rect(im, (96, 34, 101, 78), WOOD_D)
    # hay inside
    ell(im, (28, 62, 58, 80), THA)
    plain(im, (32, 68, 54, 68), THA_D)
    plain(im, (34, 72, 50, 72), THA_D)
    rect(im, (66, 60, 90, 77), THA, T_plank(THA_D, THA_H, 6))
    plain(im, (66, 68, 90, 68), THA_D)
    # horse-stall rail
    rect(im, (60, 52, 62, 78), WOOD)
    # fence in front
    for x in range(6, 114, 12):
        rect(im, (x, 76, x + 2, 86), WOOD)
        px(im, x + 1, 77, WOOD_H)
    rect(im, (4, 79, 115, 80), WOOD)
    rect(im, (4, 83, 115, 84), WOOD)
    # gap in fence for entry
    plain(im, (44, 79, 74, 88), (0, 0, 0, 0))
    plain(im, (44, 78, 74, 78), K)
    # hay bale outside
    rect(im, (8, 66, 19, 75), THA, T_plank(THA_D, THA_H, 5)) if False else None
    # loft hay tufts
    for x in (12, 100):
        px(im, x, 31, THA_H)
    return im


def b_townhall():
    im = Image.new("RGBA", (176, 140))
    # side wings
    for wx0, wx1 in ((2, 56), (119, 173)):
        rect(im, (wx0, 76, wx1, 138), STN, T_brick(STN_D, STN_D, STN_H, 6, 12))
        foundation(im, wx0, wx1, 138, 6)
        roof(im, wx0 - 1, wx1 + 1, 52, 80, 10, SLT, SLT_D, SLT_H)
        plain(im, (wx0 + 1, 81, wx1 - 1, 83), STN_D)
        window(im, (wx0 + wx1) // 2 - 12, 92, 9, 16, RED, RED_D, arch=True)
        window(im, (wx0 + wx1) // 2 + 12, 92, 9, 16, RED, RED_D, arch=True)
        window(im, (wx0 + wx1) // 2, 114, 8, 12, None, None, lit=False) if False else None
    # centre block
    rect(im, (40, 50, 135, 138), STN, T_brick(STN_D, STN_D, STN_H, 6, 12))
    foundation(im, 40, 135, 138, 6)
    # clock tower (behind roof)
    rect(im, (74, 2, 101, 34), STN, T_brick(STN_D, STN_D, STN_H, 6, 9))
    roof(im, 70, 105, 0, 8, 10, RED, RED_D, RED_H, 4, 6) if False else None
    poly(im, [(72, 10), (103, 10), (88, 0)], RED, T_shingle(RED_D, RED_H, 4, 5))
    # main roof
    roof(im, 33, 142, 28, 56, 26, RED, RED_D, RED_H, 6, 9)
    plain(im, (41, 57, 134, 59), STN_D)
    # clock on tower face (over roof)
    ell(im, (79, 14, 96, 30), WHITE)
    ell(im, (80, 15, 95, 29), GOLD, outline=False) if False else None
    plain(im, (87, 17, 87, 23), K)
    plain(im, (87, 23, 91, 23), K)
    px(im, 87, 22, K)
    for (x, y) in ((87, 16), (87, 28), (80, 22), (95, 22)):
        px(im, x, y, GOLD_D)
    # columns row
    for cx in (50, 70, 106, 126):
        column(im, cx, 62, 124, 7)
    # facade windows
    window(im, 60, 74, 8, 14, None, None, arch=True)
    window(im, 116, 74, 8, 14, None, None, arch=True)
    window(im, 60, 102, 8, 12, None, None) if False else None
    # grand door
    door(im, 78, 76, 20, 48)
    rect(im, (82, 66, 93, 70), GOLD, outline=True) if False else None
    # emblem above door
    ell(im, (82, 62, 93, 73), GOLD)
    plain(im, (87, 64, 88, 71), GOLD_D)
    plain(im, (84, 67, 91, 68), GOLD_D)
    # banners
    banner(im, 72, 76, 9, 40) if False else None
    for bx in (34, 142):
        banner(im, bx, 66, 12, 44)
        line(im, (bx, 64, bx, 64), K)
    steps(im, 66, 110, 126, 4, 3)
    return im


def b_bank():
    im = Image.new("RGBA", (112, 104))
    # pediment roof (low triangle) + flat roof
    roof(im, 1, 110, 4, 38, 18, TEAL, TEAL_D, TEAL_H, 5, 8)
    poly(im, [(14, 38), (97, 38), (55, 8)], STN, T_brick(STN_D, STN_D, STN_H, 5, 10)) if False else None
    # pediment triangle on front
    poly(im, [(8, 52), (103, 52), (55, 22)], STN_H) if False else None
    rect(im, (6, 38, 105, 98), STN, T_brick(STN_D, STN_D, STN_H, 6, 12))
    foundation(im, 6, 105, 98, 6)
    plain(im, (7, 39, 104, 41), STN_D)
    # frieze + gold emblem
    rect(im, (6, 40, 105, 48), STN_H)
    plain(im, (7, 48, 104, 48), STN_D)
    ell(im, (47, 40, 64, 57), GOLD)
    ell(im, (50, 43, 61, 54), GOLD_D, outline=False)
    plain(im, (55, 45, 56, 52), GOLD_H)
    plain(im, (53, 47, 58, 48), GOLD_H)
    plain(im, (53, 50, 58, 50), GOLD_H)
    # columns
    for cx in (14, 36, 75, 97):
        column(im, cx, 52, 94, 8)
    # vault door
    ell(im, (41, 56, 70, 85), STN_D) if False else None
    rect(im, (40, 58, 71, 96), STN_D)
    ell(im, (44, 62, 67, 85), C(120, 124, 140))
    ell(im, (47, 65, 64, 82), C(150, 154, 170))
    ell(im, (53, 70, 58, 77), GOLD)
    for a in ((55, 66), (55, 80), (48, 73), (62, 73)):
        px(im, a[0], a[1], K)
    rect(im, (44, 88, 67, 95), C(120, 124, 140))
    plain(im, (44, 92, 67, 92), K)
    # window slits
    steps(im, 32, 79, 96, 3, 3)
    return im


def b_library():
    im = Image.new("RGBA", (104, 100))
    # left wing
    timber_wall(im, 4, 38, 62, 98, 1, plaster=C(212, 198, 170), shade=C(176, 160, 134), seed=19, beam=WOOD_D)
    roof(im, 0, 66, 18, 42, 14, BLU, BLU_D, BLU_H)
    window(im, 20, 52, 9, 16, BLU, BLU_D, arch=True)
    window(im, 46, 52, 9, 16, BLU, BLU_D, arch=True)
    door(im, 22, 62, 16, 36) if False else None
    door(im, 26, 56, 16, 42)
    # round tower
    rect(im, (62, 30, 99, 98), STN, T_brick(STN_D, STN_D, STN_H, 6, 10))
    ell(im, (62, 90, 99, 100), STN) if False else None
    plain(im, (92, 31, 98, 97), STN_D)
    plain(im, (64, 31, 66, 97), STN_H)
    foundation(im, 62, 99, 98, 6)
    # conical roof
    poly(im, [(56, 34), (105, 34), (80, 0)], BLU, T_shingle(BLU_D, BLU_H, 5, 6)) if False else None
    poly(im, [(58, 36), (103, 36), (80, 2)], BLU, T_shingle(BLU_D, BLU_H, 5, 6))
    plain(im, (59, 35, 102, 36), BLU_D)
    plain(im, (92, 28, 98, 28), BLU_D) if False else None
    plain(im, (80, 0, 80, 2), GOLD)
    px(im, 80, 0, GOLD_H)
    # tower windows
    window(im, 80, 44, 8, 14, None, None, arch=True, lit=True)
    window(im, 80, 68, 8, 14, None, None, arch=True)
    # book emblem
    rect(im, (74, 84, 86, 90), RED)
    plain(im, (80, 84, 80, 90), GOLD)
    return im


def b_gatehouse():
    base = Image.new("RGBA", (96, 124))
    im = base
    # main tower body
    rect(im, (6, 34, 89, 122), STN, T_brick(STN_D, STN_D, STN_H, 6, 12))
    foundation(im, 6, 89, 122, 7)
    # top platform + battlements
    rect(im, (3, 24, 92, 36), STN_H, T_brick(STN_D, STN_D, STN, 6, 12))
    plain(im, (4, 34, 91, 36), STN_D)
    battlements(im, 3, 92, 14, 6, 10)
    plain(im, (4, 24, 91, 25), STN_H)
    # slim windows
    for cx in (22, 73):
        rect(im, (cx - 2, 48, cx + 2, 66), K)
        plain(im, (cx - 1, 49, cx + 1, 65), C(60, 60, 90))
    # side corner shadow
    plain(im, (84, 37, 88, 120), STN_D)
    # arch passage
    shape(im, lambda d: (d.rectangle((26, 74, 69, 121), fill=255), d.ellipse((26, 52, 69, 96), fill=255)), STN_D)
    shape(im, lambda d: (d.rectangle((30, 76, 65, 121), fill=255), d.ellipse((30, 56, 65, 96), fill=255)), C(34, 28, 40))
    # portcullis
    for x in range(34, 64, 5):
        plain(im, (x, 62, x + 1, 90), WOOD_D)
    for y in (66, 74, 82):
        plain(im, (32, y, 63, y), WOOD_D)
    plain(im, (31, 94, 64, 120), C(34, 28, 40))
    # red banner
    banner(im, 12, 40, 12, 46) if False else None
    banner(im, 48, 22, 14, 28) if False else None
    banner(im, 14, 70, 12, 46) if False else None
    banner(im, 81, 70, 12, 46)
    big = Image.new("RGBA", (96, 138))
    big.alpha_composite(im, (0, 14))
    im = big
    rect(im, (28, 8, 67, 26), STN, T_brick(STN_D, STN_D, STN_H, 6, 10))
    plain(im, (62, 9, 66, 25), STN_D)
    rect(im, (45, 12, 50, 22), K)
    plain(im, (46, 13, 49, 21), C(60, 60, 90))
    poly(im, [(24, 10), (71, 10), (59, 0), (36, 0)], RED, T_shingle(RED_D, RED_H, 4, 6))
    plain(im, (25, 9, 70, 9), RED_D)
    return im


# ---------------------------------------------------------------- props
def p_brazier(frame):
    im = Image.new("RGBA", (22, 40))
    # stone pedestal
    poly(im, [(7, 38), (15, 38), (14, 24), (8, 24)], STN)
    plain(im, (12, 25, 13, 37), STN_D)
    plain(im, (8, 25, 8, 36), STN_H)
    rect(im, (4, 36, 17, 38), STN_H)
    plain(im, (5, 38, 17, 38), STN_D)
    # bowl
    poly(im, [(2, 18), (19, 18), (16, 26), (5, 26)], STN)
    plain(im, (15, 19, 18, 18), STN_D)
    rect(im, (1, 16, 20, 19), STN_H)
    plain(im, (3, 19, 18, 19), STN_D)
    plain(im, (14, 21, 16, 25), STN_D)
    # embers rim glow
    plain(im, (3, 17, 18, 17), C(120, 190, 250))
    # flame
    BF, BM, BC = C(52, 120, 236), C(96, 196, 255), C(222, 248, 255)
    if frame == 0:
        outer = [(4, 17), (17, 17), (16, 10), (14, 5), (12, 8), (11, 0), (8, 7), (6, 5), (5, 11)]
        mid = [(7, 17), (14, 17), (13, 11), (11, 6), (10, 10), (8, 8)]
        core = [(9, 17), (12, 17), (11, 12), (10, 12)]
    else:
        outer = [(4, 17), (17, 17), (17, 9), (15, 6), (13, 9), (11, 3), (9, 8), (7, 2), (5, 8), (4, 11)]
        mid = [(7, 17), (14, 17), (14, 10), (12, 8), (10, 12), (8, 7), (7, 11)]
        core = [(9, 17), (12, 17), (12, 13), (10, 11)]
    poly(im, outer, BF)
    poly(im, mid, BM, outline=False)
    poly(im, core, BC, outline=False)
    return im


def p_banner():
    im = Image.new("RGBA", (18, 52))
    rect(im, (8, 4, 9, 51), WOOD)
    plain(im, (8, 5, 8, 50), WOOD_H)
    ell(im, (6, 0, 11, 5), GOLD)
    rect(im, (3, 49, 14, 51), STN) if False else None
    rect(im, (4, 50, 13, 51), STN)
    banner(im, 9, 7, 14, 36)
    return im


def stall(variant):
    im = Image.new("RGBA", (68, 60))
    c1, c2 = (RED, WHITE) if variant == "a" else (BLU, C(236, 224, 190))
    # back posts
    rect(im, (6, 22, 9, 56), WOOD)
    rect(im, (58, 22, 61, 56), WOOD)
    # back cloth/shelf
    rect(im, (10, 24, 57, 46), WOOD_D if variant == "a" else C(70, 54, 62))
    plain(im, (11, 36, 56, 37), WOOD)
    # awning
    awning(im, 1, 66, 2, 22, c1, c2, 6)
    # counter
    rect(im, (6, 42, 61, 58), WOOD, T_plank(WOOD_D, WOOD_H, 6))
    plain(im, (7, 42, 60, 44), WOOD_H)
    plain(im, (7, 56, 60, 57), WOOD_D)
    # goods on the counter
    if variant == "a":
        for x, c in ((12, RED), (17, RED_H), (22, GOLD), (27, RED), (32, GRN_H)):
            ell(im, (x, 36, x + 4, 41), c)
        rect(im, (40, 35, 54, 41), THA, outline=True)
        plain(im, (42, 36, 52, 36), THA_H)
    else:
        for x, c in ((12, TEAL_H), (18, BLU_H), (24, RED_H)):
            rect(im, (x, 32, x + 3, 41), c)
            plain(im, (x, 31, x + 3, 31), K)
            px(im, x + 1, 33, WHITE)
        rect(im, (36, 34, 54, 41), C(190, 80, 120))
        plain(im, (36, 37, 54, 37), C(150, 56, 96))
        plain(im, (36, 40, 54, 40), C(150, 56, 96))
    # crate at the side
    rect(im, (1, 46, 9, 58), WOOD, T_plank(WOOD_D, WOOD_H, 4)) if False else None
    return im


def p_crate():
    im = Image.new("RGBA", (22, 22))
    rect(im, (1, 1, 20, 20), WOOD)
    plain(im, (2, 2, 19, 4), WOOD_H)
    rect(im, (1, 1, 20, 4), WOOD_H) if False else None
    plain(im, (2, 17, 19, 19), WOOD_D)
    # cross braces
    line(im, (3, 5, 18, 16), WOOD_D, 2)
    line(im, (3, 16, 18, 5), WOOD_D, 2)
    plain(im, (2, 5, 4, 16), WOOD_D)
    plain(im, (17, 5, 19, 16), WOOD_D)
    plain(im, (2, 4, 19, 4), K)
    plain(im, (2, 17, 19, 17), K)
    return im


def p_barrel():
    im = Image.new("RGBA", (20, 26))
    shape(im, lambda d: d.rounded_rectangle((1, 4, 18, 24), 4, fill=255), WOOD, T_plank(WOOD_D, WOOD_H, 4))
    ell(im, (2, 1, 17, 8), WOOD_H)
    ell(im, (4, 2, 15, 7), WOOD, outline=False)
    plain(im, (2, 8, 17, 9), K)
    plain(im, (2, 18, 17, 19), K)
    plain(im, (2, 9, 17, 9), STN_D) if False else None
    plain(im, (15, 10, 17, 22), WOOD_D)
    return im


def p_well():
    im = Image.new("RGBA", (44, 48))
    # roof posts
    rect(im, (7, 12, 10, 36), WOOD)
    rect(im, (33, 12, 36, 36), WOOD)
    # roof
    poly(im, [(2, 14), (41, 14), (34, 2), (9, 2)], RED, T_shingle(RED_D, RED_H, 4, 6))
    plain(im, (3, 13, 40, 13), RED_D)
    # rope + bucket
    plain(im, (21, 15, 21, 28), WOOD_D)
    rect(im, (18, 28, 24, 33), WOOD)
    # stone base
    shape(im, lambda d: (d.rectangle((3, 28, 40, 42), fill=255), d.ellipse((3, 22, 40, 36), fill=255), d.ellipse((3, 36, 40, 47), fill=255)), STN, T_brick(STN_D, STN_D, STN_H, 5, 8))
    ell(im, (7, 24, 36, 34), STN_H)
    ell(im, (10, 26, 33, 33), C(40, 70, 120))
    plain(im, (14, 28, 20, 28), BLU_H)
    # re-draw posts front
    rect(im, (7, 14, 10, 30), WOOD)
    rect(im, (33, 14, 36, 30), WOOD)
    return im


def p_fountain():
    im = Image.new("RGBA", (80, 60))
    shape(im, lambda d: (d.ellipse((1, 20, 78, 58), fill=255), d.rectangle((1, 38, 78, 47), fill=255)), STN, T_brick(STN_D, STN_D, STN_H, 5, 9))
    ell(im, (1, 20, 78, 54), STN_H)
    ell(im, (6, 24, 73, 50), C(52, 112, 200))
    ell(im, (10, 27, 69, 47), C(86, 160, 228), outline=False)
    # ripples
    for (x0, y0, x1, y1) in ((16, 38, 30, 42), (50, 32, 64, 37), (40, 42, 56, 46)):
        d = ImageDraw.Draw(im)
        d.arc((x0, y0, x1, y1), 0, 180, fill=C(190, 230, 250))
    # pillar
    rect(im, (35, 22, 44, 40), STN)
    plain(im, (42, 23, 43, 39), STN_D)
    rect(im, (30, 30, 49, 33), STN_H) if False else None
    # upper bowl
    ell(im, (26, 14, 53, 26), STN_H)
    ell(im, (29, 16, 50, 24), C(86, 160, 228), outline=False)
    # jet
    plain(im, (39, 2, 40, 17), C(190, 232, 252))
    rect(im, (38, 0, 41, 3), C(190, 232, 252)) if False else None
    px(im, 36, 5, C(190, 232, 252))
    px(im, 43, 5, C(190, 232, 252))
    px(im, 34, 9, C(190, 232, 252))
    px(im, 45, 9, C(190, 232, 252))
    px(im, 32, 14, C(190, 232, 252))
    px(im, 47, 14, C(190, 232, 252))
    return im


def tree(w, h, seed, c=(GRN, GRN_D, GRN_H)):
    base, dark, hi = c
    im = Image.new("RGBA", (w, h))
    rnd = random.Random(seed)
    # trunk
    tx = w // 2
    rect(im, (tx - 4, h - 22, tx + 3, h - 2), WOOD, T_plank(WOOD_D, WOOD_H, 4) if False else None)
    plain(im, (tx + 1, h - 21, tx + 3, h - 3), WOOD_D)
    plain(im, (tx - 3, h - 21, tx - 3, h - 8), WOOD_H)
    poly(im, [(tx - 6, h - 2), (tx + 5, h - 2), (tx + 3, h - 7), (tx - 4, h - 7)], WOOD)
    # crown: union of blobs
    cx, cy = w // 2, (h - 20) // 2 + 1
    rx, ry = w // 2 - 2, (h - 20) // 2 + 1
    blobs = [(cx, cy, rx - 4, ry - 2)]
    for _ in range(7):
        a = rnd.random() * 6.283
        import math
        bx = cx + int(math.cos(a) * (rx - 9))
        by = cy + int(math.sin(a) * (ry - 8))
        blobs.append((bx, by, 8 + rnd.randint(0, 3), 7 + rnd.randint(0, 3)))

    def dr(d):
        for bx, by, r1, r2 in blobs:
            d.ellipse((bx - r1, by - r2, bx + r1, by + r2), fill=255)
    shape(im, dr, base)
    # shade: lower half dark, then re-mask
    m = Image.new("L", im.size, 0)
    dr(ImageDraw.Draw(m))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dd = ImageDraw.Draw(lay)
    for bx, by, r1, r2 in blobs:
        dd.ellipse((bx - r1, by - r2, bx + r1, by + r2), fill=base)
        # shadow lower right crescent
    sh = Image.new("RGBA", im.size, dark)
    shadow_mask = Image.new("L", im.size, 0)
    sd = ImageDraw.Draw(shadow_mask)
    for bx, by, r1, r2 in blobs:
        sd.ellipse((bx - r1, by - r2, bx + r1, by + r2), fill=255)
    # shifted-up-left copy removed from shadow -> crescent at bottom/right
    hl = Image.new("L", im.size, 0)
    hd = ImageDraw.Draw(hl)
    for bx, by, r1, r2 in blobs:
        hd.ellipse((bx - r1 - 2, by - r2 - 3, bx + r1 - 3, by + r2 - 4), fill=255)
    cres = Image.composite(Image.new("L", im.size, 0), shadow_mask, hl)
    cres = Image.composite(cres, Image.new("L", im.size, 0), m)
    im.paste(sh, (0, 0), cres)
    # highlights: small leaf clumps up-left
    for _ in range(14):
        x = rnd.randint(cx - rx + 5, cx + rx - 8)
        y = rnd.randint(cy - ry + 3, cy + 2)
        if m.getpixel((x, y)) and m.getpixel((x + 3, y)) and cres.getpixel((x, y)) == 0:
            plain(im, (x, y, x + 3, y), hi)
            plain(im, (x + 1, y + 1, x + 2, y + 1), hi)
    # dark leaf notches
    for _ in range(10):
        x = rnd.randint(cx - rx + 4, cx + rx - 5)
        y = rnd.randint(cy - ry + 6, cy + ry - 3)
        if m.getpixel((x, y)) and cres.getpixel((x, y)) == 0:
            plain(im, (x, y, x + 2, y), dark)
    return im


def p_bush():
    im = Image.new("RGBA", (28, 20))

    def dr(d):
        for bx, by, r in ((8, 12, 7), (14, 9, 8), (20, 12, 7)):
            d.ellipse((bx - r, by - r + 1, bx + r, by + r), fill=255)
    shape(im, dr, GRN)
    plain(im, (4, 15, 24, 17), GRN_D)
    for x, y in ((6, 8), (12, 4), (17, 6), (21, 9)):
        plain(im, (x, y, x + 2, y), GRN_H)
    for x, y in ((9, 11), (18, 12)):
        plain(im, (x, y, x + 1, y), GRN_D)
    px(im, 15, 10, RED_H)
    px(im, 7, 12, RED_H)
    return im


def p_sign():
    im = Image.new("RGBA", (22, 34))
    rect(im, (9, 2, 12, 33), WOOD)
    plain(im, (9, 3, 9, 32), WOOD_H)
    plain(im, (12, 3, 12, 32), WOOD_D)
    # arrows
    poly(im, [(1, 5), (15, 5), (20, 9), (15, 13), (1, 13)], WOOD_H, T_plank(WOOD, WOOD_H, 3) if False else None)
    plain(im, (3, 8, 12, 8), WOOD_D)
    plain(im, (3, 10, 10, 10), WOOD_D)
    poly(im, [(21, 16), (7, 16), (2, 20), (7, 24), (21, 24)], WOOD_H)
    plain(im, (9, 19, 18, 19), WOOD_D)
    plain(im, (9, 21, 16, 21), WOOD_D)
    rect(im, (6, 31, 15, 33), STN_D)
    return im


# ---------------------------------------------------------------- tiles
def wrapd(fn):
    """call fn(ox, oy) for 9 wrap offsets"""
    for ox in (-32, 0, 32):
        for oy in (-32, 0, 32):
            fn(ox, oy)


def t_cobble():
    rnd = random.Random(21)
    im = Image.new("RGBA", (32, 32), C(66, 66, 78))
    d = ImageDraw.Draw(im)
    cols = [C(138, 140, 150), C(122, 124, 136), C(152, 154, 162), C(110, 112, 126)]
    y = 0
    for r, rh in enumerate((8, 8, 8, 8)):
        widths = [8, 8, 8, 8]
        widths = [w + rnd.choice((-1, 0, 1)) for w in widths]
        widths[-1] += 32 - sum(widths)
        x = rnd.randint(0, 7)
        for w in widths:
            col = rnd.choice(cols)

            def dr(ox, oy, x=x, w=w, y=y, rh=rh, col=col):
                x0, y0, x1, y1 = x + ox + 1, y + oy + 1, x + ox + w - 1, y + oy + rh - 1
                d.rectangle((x0, y0, x1, y1), fill=col)
                d.point((x0, y0), fill=C(66, 66, 78))
                d.point((x1, y0), fill=C(66, 66, 78))
                d.point((x0, y1), fill=C(66, 66, 78))
                d.point((x1, y1), fill=C(66, 66, 78))
                d.line((x0 + 1, y0, x1 - 1, y0), fill=C(176, 178, 186))
                d.line((x0, y0 + 1, x0, y1 - 1), fill=C(168, 170, 180))
                d.line((x0 + 1, y1, x1 - 1, y1), fill=C(90, 92, 106))
                d.line((x1, y0 + 1, x1, y1 - 1), fill=C(96, 98, 112))
            wrapd(dr)
            x += w
        y += rh
    for _ in range(26):
        d.point((rnd.randint(0, 31), rnd.randint(0, 31)), fill=C(160, 162, 170))
    return im


def t_plaza():
    rnd = random.Random(33)
    j = C(150, 144, 150)
    im = Image.new("RGBA", (32, 32), j)
    d = ImageDraw.Draw(im)
    cols = [C(212, 204, 190), C(200, 192, 180), C(222, 216, 202), C(194, 186, 178)]
    rows = [(0, 10, 0), (10, 11, 8), (21, 11, 3)]
    for y, rh, off in rows:
        for k in range(2):
            x = off + k * 16
            col = rnd.choice(cols)

            def dr(ox, oy, x=x, y=y, rh=rh, col=col):
                x0, y0, x1, y1 = x + ox + 1, y + oy + 1, x + ox + 15, y + oy + rh - 1
                d.rectangle((x0, y0, x1, y1), fill=col)
                d.line((x0, y0, x1, y0), fill=C(238, 232, 220))
                d.line((x0, y0, x0, y1), fill=C(232, 226, 214))
                d.line((x0, y1, x1, y1), fill=C(168, 160, 154))
                d.line((x1, y0, x1, y1), fill=C(172, 164, 158))
            wrapd(dr)
    for _ in range(30):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        if im.getpixel((x, y)) != j:
            d.point((x, y), fill=C(178, 170, 160))
    return im


def t_dirt():
    rnd = random.Random(45)
    base = C(140, 104, 68)
    im = Image.new("RGBA", (32, 32), base)
    d = ImageDraw.Draw(im)
    pal = [C(124, 90, 58), C(156, 118, 78), C(108, 76, 50), C(170, 132, 90)]
    for _ in range(150):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        c = rnd.choice(pal)
        d.point((x, y), fill=c)
        if rnd.random() < .4:
            d.point(((x + 1) % 32, y), fill=c)
    for _ in range(7):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        d.point((x, y), fill=C(92, 64, 44))
        d.point(((x + 1) % 32, y), fill=C(92, 64, 44))
        d.point((x, (y - 1) % 32), fill=C(190, 156, 112))
        d.point(((x + 1) % 32, (y - 1) % 32), fill=C(176, 140, 98))
    return im


def t_grass():
    rnd = random.Random(57)
    base = C(80, 154, 66)
    im = Image.new("RGBA", (32, 32), base)
    d = ImageDraw.Draw(im)
    for _ in range(80):
        d.point((rnd.randint(0, 31), rnd.randint(0, 31)), fill=rnd.choice([C(70, 140, 60), C(92, 166, 74)]))
    for _ in range(22):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        d.point((x, y), fill=C(52, 112, 56))
        d.point((x, (y - 1) % 32), fill=C(110, 184, 84))
        d.point(((x + 1) % 32, (y - 2) % 32), fill=C(110, 184, 84))
        d.point(((x - 1) % 32, (y - 2) % 32), fill=C(110, 184, 84))
    for _ in range(4):
        x, y = rnd.randint(2, 29), rnd.randint(2, 29)
        d.point((x, y), fill=C(250, 244, 200))
        d.point((x + 1, y), fill=C(248, 214, 90))
    return im


def t_wall():
    rnd = random.Random(63)
    mortar = C(70, 72, 90)
    im = Image.new("RGBA", (32, 32), mortar)
    d = ImageDraw.Draw(im)
    cols = [C(132, 136, 156), C(120, 124, 146), C(144, 148, 166), C(112, 116, 138)]
    for r in range(4):
        y = r * 8
        off = 8 if r % 2 else 0
        for k in range(2):
            x = off + k * 16
            col = rnd.choice(cols)

            def dr(ox, oy, x=x, y=y, col=col):
                x0, y0, x1, y1 = x + ox + 1, y + oy + 1, x + ox + 15, y + oy + 7
                d.rectangle((x0, y0, x1, y1), fill=col)
                d.line((x0, y0, x1, y0), fill=C(172, 176, 194))
                d.line((x0, y1, x1, y1), fill=C(92, 96, 118))
                d.line((x1, y0 + 1, x1, y1 - 1), fill=C(104, 108, 130))
            wrapd(dr)
    for _ in range(22):
        d.point((rnd.randint(0, 31), rnd.randint(0, 31)), fill=C(156, 160, 178))
    return im


def t_walltop():
    rnd = random.Random(71)
    j = C(96, 98, 118)
    im = Image.new("RGBA", (32, 32), j)
    d = ImageDraw.Draw(im)
    cols = [C(176, 178, 192), C(166, 168, 184), C(186, 188, 200), C(158, 160, 178)]
    for r in range(2):
        for k in range(2):
            x, y = k * 16 + (8 if r else 0), r * 16
            col = rnd.choice(cols)

            def dr(ox, oy, x=x, y=y, col=col):
                x0, y0, x1, y1 = x + ox + 1, y + oy + 1, x + ox + 15, y + oy + 15
                d.rectangle((x0, y0, x1, y1), fill=col)
                d.line((x0, y0, x1, y0), fill=C(214, 216, 226))
                d.line((x0, y0, x0, y1), fill=C(206, 208, 220))
                d.line((x0, y1, x1, y1), fill=C(130, 132, 152))
                d.line((x1, y0, x1, y1), fill=C(134, 136, 156))
            wrapd(dr)
    for _ in range(36):
        x, y = rnd.randint(0, 31), rnd.randint(0, 31)
        if im.getpixel((x, y)) != j:
            d.point((x, y), fill=rnd.choice([C(150, 152, 170), C(196, 198, 210)]))
    return im


# ---------------------------------------------------------------- main
SPRITES = {
    "bld_house_small": b_house_small,
    "bld_house_med": b_house_med,
    "bld_house_large": b_house_large,
    "bld_shop": b_shop,
    "bld_smithy": b_smithy,
    "bld_inn": b_inn,
    "bld_stable": b_stable,
    "bld_townhall": b_townhall,
    "bld_bank": b_bank,
    "bld_library": b_library,
    "bld_gatehouse": b_gatehouse,
    "prop_brazier_blue_0": lambda: p_brazier(0),
    "prop_brazier_blue_1": lambda: p_brazier(1),
    "prop_banner": p_banner,
    "prop_stall_a": lambda: stall("a"),
    "prop_stall_b": lambda: stall("b"),
    "prop_crate": p_crate,
    "prop_barrel": p_barrel,
    "prop_well": p_well,
    "prop_fountain": p_fountain,
    "prop_tree_a": lambda: tree(52, 68, 3),
    "prop_tree_b": lambda: tree(48, 64, 9, (C(92, 160, 60), C(58, 116, 54), C(150, 200, 84))),
    "prop_bush": p_bush,
    "prop_sign": p_sign,
}
TILES = {
    "tile_cobble": t_cobble,
    "tile_plaza": t_plaza,
    "tile_dirt": t_dirt,
    "tile_grass": t_grass,
    "tile_wall": t_wall,
    "tile_walltop": t_walltop,
}


def clean(im):
    """force alpha to 0/255"""
    a = im.getchannel("A").point(lambda v: 255 if v > 127 else 0)
    im = im.copy()
    im.putalpha(a)
    return im


def contact(images, path, maxw=2000):
    font = ImageFont.load_default()
    bg = (58, 58, 66, 255)
    items = []
    for name, im in images:
        z = 4 if max(im.size) <= 80 else 2
        items.append((name, im.resize((im.width * z, im.height * z), Image.NEAREST)))
    x = y = 8
    rowh = 0
    pos = []
    for name, im in items:
        if x + im.width + 8 > maxw:
            x, y, rowh = 8, y + rowh + 22, 0
        pos.append((x, y))
        x += max(im.width, 90) + 14
        rowh = max(rowh, im.height)
    sheet = Image.new("RGBA", (maxw, y + rowh + 24), bg)
    d = ImageDraw.Draw(sheet)
    for (name, im), (px_, py) in zip(items, pos):
        sheet.alpha_composite(im, (px_, py))
        d.text((px_, py + im.height + 3), name, fill=(235, 235, 235, 255), font=font)
    sheet.save(path)


def main():
    manifest, shown = {}, []
    for name, fn in SPRITES.items():
        im = clean(trim(fn()))
        im.save(OUT / f"{name}.png")
        manifest[name] = {"file": f"custom/{name}.png", "size": [im.width, im.height], "ppu": 16}
        shown.append((name, im))
    tiles = []
    for name, fn in TILES.items():
        im = fn()
        im.save(OUT / f"{name}.png")
        manifest[name] = {"file": f"custom/{name}.png", "size": [32, 32], "ppu": 16}
        shown.append((name, im))
        tiles.append(im)
    (OUT / "manifest_buildings.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    contact(shown, CACHE / "buildings_sheet.png")
    rep = Image.new("RGBA", (32 * 3 * len(tiles) // 1 if False else 96 * 3, 96 * 2), (0, 0, 0, 255))
    rep = Image.new("RGBA", (96 * 3 + 16, 96 * 2 + 8), (0, 0, 0, 255))
    for i, t in enumerate(tiles):
        ox, oy = (i % 3) * (96 + 8), (i // 3) * (96 + 8)
        for a in range(3):
            for b in range(3):
                rep.paste(t, (ox + a * 32, oy + b * 32))
    rep = rep.resize((rep.width * 3, rep.height * 3), Image.NEAREST)
    rep.save(CACHE / "tiles_repeat.png")
    for n, m in manifest.items():
        print(n, m["size"])


if __name__ == "__main__":
    main()
