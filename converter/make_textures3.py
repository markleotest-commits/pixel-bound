# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Albion-style pixel-art tiles, props and fx -> place/assets/custom/manifest_textures3.json"""
import json, math, random
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "place" / "assets" / "custom"
OUT.mkdir(parents=True, exist_ok=True)
K = (22, 16, 28, 255)
man = {}

def C(r, g, b, a=255): return (r, g, b, a)
# palettes (light -> dark)
WOOD = [C(196,142,84), C(160,106,62), C(122,78,48), C(84,52,38)]
STONE = [C(200,198,190), C(160,158,156), C(120,120,128), C(84,84,98)]
GRASS = [C(150,194,80), C(104,156,66), C(68,114,58), C(42,78,52)]
IRON = [C(150,154,168), C(104,108,124), C(68,70,88), C(44,42,60)]
STRAW = [C(244,214,110), C(216,176,74), C(172,126,52), C(124,84,42)]
CANV = [C(240,230,196), C(212,196,156), C(170,150,114), C(124,106,88)]
RED = [C(224,84,70), C(180,52,56), C(128,34,48), C(86,24,40)]
GOLD = [C(255,228,120), C(240,188,64), C(188,132,40), C(130,84,34)]
DIRT = [C(170,126,84), C(134,96,64), C(100,70,50), C(72,50,42)]
WATER = [C(150,196,224), C(96,150,196), C(62,104,156), C(44,70,118)]
TAN = [C(214,190,130), C(184,150,98), C(140,108,76), C(104,76,60)]

def save(n, im):
    im.save(OUT / f"{n}.png"); man[n] = {"file": f"custom/{n}.png", "size": list(im.size), "ppu": 16}

# ---------------- helpers ----------------
def new(w, h): return Image.new("RGBA", (w, h), (0, 0, 0, 0))
def P(im, x, y, c):
    if 0 <= x < im.width and 0 <= y < im.height: im.putpixel((x, y), c)
def A(im, x, y):
    return im.getpixel((x, y))[3] if 0 <= x < im.width and 0 <= y < im.height else 0
def R(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1): P(im, x, y, c)
def L(im, x0, y0, x1, y1, c):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(n + 1):
        P(im, round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)
def box(im, x0, y0, x1, y1, pal):
    """lit-from-upper-left bevel box: pal = [light, mid, dark]"""
    R(im, x0, y0, x1, y1, pal[1])
    for x in range(x0, x1 + 1): P(im, x, y0, pal[0]); P(im, x, y1, pal[2])
    for y in range(y0, y1 + 1): P(im, x0, y, pal[0]); P(im, x1, y, pal[2])
    P(im, x1, y0, pal[1]); P(im, x0, y1, pal[1])
def shade_idx(nx, ny):
    s = -(nx * 0.6 + ny * 0.8)
    return 0 if s > 0.55 else 1 if s > 0.0 else 2 if s > -0.55 else 3
def blob(im, cx, cy, rx, ry, pal, jit=0.0, ph=0.0):
    for y in range(int(cy - ry - 2), int(cy + ry + 3)):
        for x in range(int(cx - rx - 2), int(cx + rx + 3)):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            a = math.atan2(dy, dx)
            lim = 1 + jit * math.sin(a * 3 + ph) + jit * 0.6 * math.sin(a * 5 + ph * 2)
            if math.hypot(dx, dy) <= lim:
                P(im, x, y, pal[shade_idx(dx / lim, dy / lim)])
def outline(im, col=K):
    src = im.copy(); w, h = im.size
    for y in range(h):
        for x in range(w):
            if src.getpixel((x, y))[3] >= 200: continue
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.getpixel((nx, ny))[3] >= 200:
                    im.putpixel((x, y), col); break
def sprite(n, im): outline(im); save(n, im)
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)

# ---------------- tile helpers ----------------
S = 32
def twrap(d): return (d + S / 2) % S - S / 2

def vnoise(rng, cells):
    g = [[rng.random() for _ in range(cells)] for _ in range(cells)]
    out = [[0.0] * S for _ in range(S)]
    for y in range(S):
        for x in range(S):
            fx, fy = x * cells / S, y * cells / S
            x0, y0 = int(fx), int(fy); tx, ty = fx - x0, fy - y0
            tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty)
            x1, y1 = (x0 + 1) % cells, (y0 + 1) % cells
            a = g[y0][x0] * (1 - tx) + g[y0][x1] * tx
            b = g[y1][x0] * (1 - tx) + g[y1][x1] * tx
            out[y][x] = a * (1 - ty) + b * ty
    return out

def vnoise_any(rng, w, h, cells):
    g = [[rng.random() for _ in range(cells + 2)] for _ in range(cells + 2)]
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            fx, fy = x * cells / w, y * cells / h
            x0, y0 = int(fx), int(fy); tx, ty = fx - x0, fy - y0
            a = g[y0][x0] * (1 - tx) + g[y0][x0 + 1] * tx
            b = g[y0 + 1][x0] * (1 - tx) + g[y0 + 1][x0 + 1] * tx
            out[y][x] = a * (1 - ty) + b * ty
    return out

def sites(rng, n, mind, wmin, wmax):
    pts = []; tries = 0
    while len(pts) < n and tries < 8000:
        tries += 1
        x, y, w = rng.uniform(0, S), rng.uniform(0, S), rng.uniform(wmin, wmax)
        if all(math.hypot(twrap(x - px), twrap(y - py)) >= mind * (w + pw) / 2 for px, py, pw in pts):
            pts.append((x, y, w))
    return pts

def voronoi(pts, metric):
    g = [[None] * S for _ in range(S)]
    for y in range(S):
        for x in range(S):
            best = []
            for i, (sx, sy, w) in enumerate(pts):
                dx, dy = twrap(x + 0.5 - sx), twrap(y + 0.5 - sy)
                best.append((metric(dx, dy) / w, i, dx, dy))
            best.sort()
            g[y][x] = (best[0][1], best[1][0] - best[0][0], best[0][2], best[0][3])
    return g

def stone_tile(seed, n, mind, pal, mortar, metric, rim, wmin=0.8, wmax=1.25, tint=10):
    rng = random.Random(seed)
    pts = sites(rng, n, mind, wmin, wmax)
    g = voronoi(pts, metric)
    tints = [rng.uniform(-tint, tint) for _ in pts]
    im = Image.new("RGBA", (S, S))
    for y in range(S):
        for x in range(S):
            i, m, dx, dy = g[y][x]
            if m < 1.0:
                c = mortar[0] if (x + y) % 5 else mortar[1]
            else:
                lit = dx + dy
                if m < rim:
                    c = pal[2] if lit > -1 else pal[1]
                    if lit < -2 and m < rim * 0.7: c = pal[0]
                    if lit > 3: c = pal[3]
                else:
                    c = pal[1] if lit > -2.5 else pal[0]
                    if lit > 3.5: c = pal[2]
                t = tints[i]
                c = tuple(max(0, min(255, int(c[k] + t))) for k in range(3)) + (255,)
            im.putpixel((x, y), c)
    return im, rng

def speckle(im, rng, col, n):
    for _ in range(n): im.putpixel((rng.randrange(S), rng.randrange(S)), col)

def crack(im, rng, col, length):
    x, y = rng.randrange(S), rng.randrange(S)
    for _ in range(length):
        im.putpixel((x % S, y % S), col)
        r = rng.random()
        if r < 0.45: x += 1
        elif r < 0.7: y += 1
        elif r < 0.85: x -= 1
        else: y -= 1

# ---------------- tiles ----------------
def tile_cobble(name, seed, pal, mortar, moss):
    im, rng = stone_tile(seed, 17, 8.2, pal, mortar, lambda dx, dy: math.hypot(dx, dy * 1.05), 2.1, tint=9)
    mset = {mortar[0][:3], mortar[1][:3]}
    for _ in range(40):
        x, y = rng.randrange(S), rng.randrange(S)
        if im.getpixel((x, y))[:3] in mset:
            im.putpixel((x, y), moss[1] if rng.random() < 0.6 else moss[0])
            if rng.random() < 0.4: im.putpixel(((x + 1) % S, y), moss[2])
    for _ in range(3): crack(im, rng, pal[3], 4)
    speckle(im, rng, pal[0], 10)
    save(name, im)

def tile_flag():
    pal = [C(236,220,178), C(214,194,148), C(186,162,118), C(150,126,92)]
    mortar = [C(112,92,74), C(96,78,64)]
    cheb = lambda dx, dy: max(abs(dx), abs(dy) * 1.15) + 0.35 * (abs(dx) + abs(dy))
    im, rng = stone_tile(77, 8, 12.5, pal, mortar, cheb, 2.2, 0.9, 1.2, 6)
    noise = vnoise(rng, 4)
    ps = [p[:3] for p in pal[:3]]
    for y in range(S):
        for x in range(S):
            if noise[y][x] > 0.66 and im.getpixel((x, y))[:3] in ps and (x + y) % 2 == 0:
                im.putpixel((x, y), mix(im.getpixel((x, y)), C(150,120,84), 0.35))
    for _ in range(5): crack(im, rng, pal[3], 7)
    speckle(im, rng, pal[0], 14); speckle(im, rng, pal[2], 10)
    save("tile_flag_warm", im)

def tile_dirt():
    rng = random.Random(5)
    im = Image.new("RGBA", (S, S))
    n1, n2 = vnoise(rng, 4), vnoise(rng, 8)
    for y in range(S):
        for x in range(S):
            v = n1[y][x] * 0.6 + n2[y][x] * 0.4
            im.putpixel((x, y), DIRT[0] if v > 0.6 else DIRT[1] if v > 0.4 else DIRT[2])
    for yc in (8, 24):
        for x in range(S):
            y = yc + round(1.4 * math.sin(x * 2 * math.pi / S + yc))
            im.putpixel((x, y % S), DIRT[3] if x % 3 else DIRT[2])
            im.putpixel((x, (y + 1) % S), DIRT[2])
            im.putpixel((x, (y - 1) % S), DIRT[0] if x % 2 else DIRT[1])
    for _ in range(30):
        im.putpixel((rng.randrange(S), rng.randrange(S)), DIRT[3] if rng.random() < 0.5 else DIRT[0])
    for _ in range(9):
        x, y = rng.randrange(S), rng.randrange(S)
        for dx, dy, c in ((0, 0, C(204,184,150)), (1, 0, C(168,146,120)), (0, 1, C(150,128,104)), (1, 1, C(108,84,70)), (2, 1, DIRT[3]), (0, 2, DIRT[3]), (1, 2, DIRT[3])):
            im.putpixel(((x + dx) % S, (y + dy) % S), c)
    save("tile_dirt_path", im)

def tile_grass():
    rng = random.Random(21)
    im = Image.new("RGBA", (S, S))
    n1, n2 = vnoise(rng, 4), vnoise(rng, 8)
    for y in range(S):
        for x in range(S):
            v = n1[y][x] * 0.55 + n2[y][x] * 0.45
            c = GRASS[1]
            if v < 0.3 and (x + y) % 2: c = GRASS[2]
            im.putpixel((x, y), c)
    for _ in range(14):
        x, y = rng.randrange(S), rng.randrange(S)
        for dx, dy, c in ((0, 0, GRASS[3]), (-1, -1, GRASS[2]), (1, -1, GRASS[2]), (0, 1, GRASS[3]), (0, -1, GRASS[1])):
            im.putpixel(((x + dx) % S, (y + dy) % S), c)
    for _ in range(34):
        x, y = rng.randrange(S), rng.randrange(S)
        im.putpixel((x, y), GRASS[0]); im.putpixel((x, (y + 1) % S), GRASS[1])
        if rng.random() < 0.4: im.putpixel(((x + 1) % S, (y - 1) % S), GRASS[0])
    fl = [(C(255,232,90), C(224,160,40)), (C(250,250,240), C(220,210,150)), (C(224,70,66), C(250,200,90))]
    for i in range(6):
        x, y = rng.randrange(2, S - 2), rng.randrange(2, S - 2)
        c, ctr = fl[i % 3]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): im.putpixel(((x + dx) % S, (y + dy) % S), c)
        im.putpixel((x, y), ctr); im.putpixel((x, (y + 2) % S), GRASS[3])
    save("tile_grass_rich", im)

def tile_moss():
    pal = [C(176,178,176), C(140,142,146), C(106,108,120), C(74,76,92)]
    mortar = [C(48,48,62), C(40,40,54)]
    im, rng = stone_tile(33, 10, 10.5, pal, mortar, lambda dx, dy: max(abs(dx), abs(dy)) + 0.5 * (abs(dx) + abs(dy)), 2.0, 0.9, 1.2, 7)
    n1, n2 = vnoise(rng, 4), vnoise(rng, 8)
    for y in range(S):
        for x in range(S):
            v = n1[y][x] * 0.6 + n2[y][x] * 0.4
            if v > 0.6 and (v > 0.64 or (x + y) % 2 == 0):
                c = GRASS[1] if (v > 0.7 and (x + y) % 2 == 0) else GRASS[2]
                if v > 0.66 and (x * 3 + y) % 5 == 0: c = GRASS[3]
                im.putpixel((x, y), c)
    for _ in range(3): crack(im, rng, pal[3], 5)
    save("tile_moss_stone", im)

def tile_hay():
    rng = random.Random(9)
    im = Image.new("RGBA", (S, S), STRAW[1])
    for _ in range(95):
        x, y = rng.randrange(S), rng.randrange(S)
        ln = rng.randrange(4, 9)
        c = rng.choice([STRAW[0], STRAW[0], STRAW[1], STRAW[2], STRAW[3]])
        sl = rng.choice([-1, 0, 0, 1]) * 0.35
        for i in range(ln): im.putpixel(((x + i) % S, round(y + sl * i) % S), c)
    for _ in range(40):
        x, y = rng.randrange(S), rng.randrange(S)
        im.putpixel((x, y), STRAW[3]); im.putpixel(((x + 1) % S, y), STRAW[2])
    for _ in range(30):
        x, y = rng.randrange(S), rng.randrange(S); im.putpixel((x, y), STRAW[0]); im.putpixel(((x + 2) % S, y), STRAW[0])
    save("tile_hay", im)

# ---------------- sprites ----------------
def planks(im, x0, y0, x1, y1, step=3):
    R(im, x0, y0, x1, y1, WOOD[1])
    for y in range(y0, y1 + 1, step):
        L(im, x0, y, x1, y, WOOD[2])
        if y + 1 <= y1: L(im, x0, y + 1, x1, y + 1, WOOD[0])
    L(im, x0, y1, x1, y1, WOOD[3])
    for x in range(x0, x1 + 1, 7): P(im, x, min(y0 + 2, y1), WOOD[3])

def wheel(im, cx, cy, r):
    blob(im, cx, cy, r, r, [WOOD[0], WOOD[1], WOOD[2], WOOD[3]])
    blob(im, cx, cy, r - 2, r - 2, [WOOD[1], WOOD[2], WOOD[2], WOOD[3]])
    for a in range(0, 360, 45):
        L(im, cx, cy, round(cx + (r - 2) * math.cos(math.radians(a))), round(cy + (r - 2) * math.sin(math.radians(a))), WOOD[0] if a in (180, 225, 270) else WOOD[3])
    R(im, cx - 1, cy - 1, cx, cy, IRON[0]); P(im, cx + 1, cy + 1, IRON[3]); P(im, cx, cy + 1, IRON[2]); P(im, cx + 1, cy, IRON[2])

def sack(im, cx, cy, rx, ry, pal=CANV):
    blob(im, cx, cy, rx, ry, pal, jit=0.08, ph=cx)
    R(im, cx - 1, cy - ry - 1, cx + 1, cy - ry, pal[2])
    P(im, cx, cy - ry - 2, pal[1]); P(im, cx - 1, cy - ry - 2, pal[0])

def prop_cart():
    im = new(48, 34)
    L(im, 38, 18, 46, 25, WOOD[2]); L(im, 38, 17, 46, 24, WOOD[1]); P(im, 46, 24, WOOD[0])
    R(im, 6, 22, 7, 31, WOOD[2]); P(im, 6, 22, WOOD[1])
    sack(im, 12, 9, 6, 5); sack(im, 22, 7, 6, 6); sack(im, 31, 9, 5, 5, TAN)
    planks(im, 4, 12, 40, 22, 3)
    box(im, 3, 12, 41, 13, [WOOD[0], WOOD[1], WOOD[2]])
    for x in (6, 22, 38): R(im, x, 14, x + 1, 22, WOOD[2]); L(im, x, 14, x, 22, WOOD[0])
    for x in range(4, 41, 6): P(im, x, 17, IRON[1]); P(im, x, 18, IRON[3])
    R(im, 4, 22, 40, 23, WOOD[3])
    wheel(im, 21, 25, 8)
    sprite("prop_cart", im)

def prop_bench():
    im = new(24, 14)
    box(im, 1, 1, 22, 3, [WOOD[0], WOOD[1], WOOD[2]])
    box(im, 1, 4, 22, 5, [WOOD[0], WOOD[1], WOOD[3]])
    box(im, 1, 7, 22, 8, [WOOD[0], WOOD[1], WOOD[3]])
    box(im, 3, 6, 5, 12, [WOOD[1], WOOD[2], WOOD[3]]); box(im, 18, 6, 20, 12, [WOOD[1], WOOD[2], WOOD[3]])
    for x in (6, 14): P(im, x, 2, IRON[2]); P(im, x, 7, IRON[2])
    sprite("prop_bench", im)

def prop_lamppost():
    im = new(12, 40)
    box(im, 3, 34, 8, 38, [STONE[0], STONE[1], STONE[2]]); R(im, 2, 37, 9, 38, STONE[2]); L(im, 2, 37, 9, 37, STONE[1])
    R(im, 5, 14, 6, 34, IRON[2]); L(im, 5, 14, 5, 34, IRON[0]); L(im, 6, 14, 6, 34, IRON[3])
    for y in (20, 28): R(im, 4, y, 7, y, IRON[1])
    R(im, 4, 33, 7, 33, IRON[1])
    for y in range(0, 17):
        for x in range(0, 12):
            d = math.hypot(x - 5.5, y - 8)
            if 4.5 < d < 7 and A(im, x, y) == 0: P(im, x, y, C(255, 210, 110, 70 if d < 5.8 else 34))
    R(im, 3, 4, 8, 14, IRON[2]); R(im, 4, 5, 7, 13, GOLD[1])
    R(im, 5, 6, 6, 11, GOLD[0]); P(im, 5, 7, C(255,255,230)); P(im, 4, 12, GOLD[2]); P(im, 7, 12, GOLD[2]); R(im, 4, 13, 7, 13, GOLD[2])
    L(im, 3, 4, 3, 14, IRON[1]); L(im, 8, 4, 8, 14, IRON[3])
    R(im, 2, 14, 9, 15, IRON[2]); L(im, 2, 14, 9, 14, IRON[1])
    R(im, 3, 3, 8, 3, IRON[1]); R(im, 4, 2, 7, 2, IRON[2]); R(im, 5, 1, 6, 1, IRON[1]); P(im, 5, 0, IRON[0])
    sprite("prop_lamppost", im)

def prop_haybale():
    im = new(24, 18); rng = random.Random(3)
    for k in range(5): P(im, 4 + k * 4, 1, STRAW[0]); P(im, 5 + k * 4, 0, STRAW[1])
    box(im, 1, 2, 22, 16, [STRAW[0], STRAW[1], STRAW[2]])
    for y in range(3, 16):
        for x in range(2, 22):
            if rng.random() < 0.28: P(im, x, y, rng.choice([STRAW[0], STRAW[2]]))
    for y in range(3, 15, 4):
        L(im, 2, y, 6, y, STRAW[3]); L(im, 9, y + 1, 14, y + 1, STRAW[3]); L(im, 17, y, 21, y, STRAW[3])
    for x in (7, 15):
        R(im, x, 2, x + 1, 16, WOOD[2]); L(im, x, 2, x, 16, WOOD[1]); L(im, x + 1, 2, x + 1, 16, WOOD[3])
    R(im, 2, 15, 21, 16, STRAW[2]); L(im, 2, 16, 21, 16, STRAW[3])
    sprite("prop_haybale", im)

def logend(im, cx, cy):
    blob(im, cx, cy, 3.4, 3.4, [WOOD[1], WOOD[2], WOOD[3], WOOD[3]])
    blob(im, cx, cy, 2.4, 2.4, [C(236,196,132), C(216,168,104), C(190,140,84), C(190,140,84)])
    P(im, cx, cy, C(160,110,70)); P(im, cx + 1, cy - 1, C(190,140,84)); P(im, cx - 1, cy - 1, C(244,214,160))

def prop_woodpile():
    im = new(28, 20)
    for y, n, x0 in ((14, 4, 4), (9, 3, 7), (4, 2, 10)):
        for i in range(n): logend(im, x0 + i * 6 + 1, y)
    sprite("prop_woodpile", im)

def rocks(name, seed, moss):
    im = new(20, 14)
    for i, (cx, cy, rx, ry) in enumerate(((6, 9, 5.5, 3.8), (14, 8, 4.8, 4.0), (10, 5, 4.2, 3.2))):
        blob(im, cx, cy, rx, ry, STONE, jit=0.14, ph=seed + i * 2)
        P(im, cx - 1, cy - int(ry) + 1, STONE[0]); P(im, cx, cy - int(ry) + 1, STONE[0])
    if seed % 2 == 0: L(im, 5, 9, 7, 11, STONE[3])
    else: L(im, 13, 7, 15, 9, STONE[3])
    if moss:
        for x, y in ((4, 6), (5, 6), (6, 6), (12, 4), (13, 4), (9, 2), (10, 2), (8, 3), (11, 9)):
            if A(im, x, y) > 0: P(im, x, y, GRASS[1] if (x + y) % 2 else GRASS[0])
    sprite(name, im)

def barrel(im, x0, y0, w, h):
    cx = x0 + w / 2
    for y in range(y0, y0 + h):
        t = (y - y0) / (h - 1); hw = w / 2 - 0.4 + math.sin(t * math.pi) * 0.6 - 0.5
        for x in range(x0, x0 + w):
            dx = (x + 0.5 - cx) / (hw + 0.01)
            if abs(dx) <= 1:
                i = 0 if dx < -0.6 else 1 if dx < 0.0 else 2 if dx < 0.65 else 3
                if (x - x0) % 3 == 0 and 0 < abs(dx) < 0.95: i = min(3, i + 1)
                P(im, x, y, WOOD[i])
    for t in (0.2, 0.8):
        y = y0 + round(t * (h - 1))
        for x in range(x0, x0 + w):
            if A(im, x, y): P(im, x, y, IRON[1] if x < cx else IRON[2]); P(im, x, y + 1, IRON[3]) if A(im, x, y + 1) else None
    for x in range(x0 + 1, x0 + w - 1): P(im, x, y0, WOOD[0])
    P(im, x0 + w - 2, y0, WOOD[2])

def prop_barrel_stack():
    im = new(28, 28)
    barrel(im, 1, 13, 13, 14); barrel(im, 14, 13, 13, 14); barrel(im, 7, 1, 13, 14)
    sprite("prop_barrel_stack", im)

def crate(im, x0, y0, w, h):
    box(im, x0, y0, x0 + w - 1, y0 + h - 1, [WOOD[0], WOOD[1], WOOD[3]])
    for y in range(y0 + 3, y0 + h - 2, 3): L(im, x0 + 1, y, x0 + w - 2, y, WOOD[2])
    R(im, x0 + 1, y0 + 1, x0 + 2, y0 + h - 2, WOOD[2]); L(im, x0 + 1, y0 + 1, x0 + 1, y0 + h - 2, WOOD[0])
    R(im, x0 + w - 3, y0 + 1, x0 + w - 2, y0 + h - 2, WOOD[2]); L(im, x0 + w - 2, y0 + 1, x0 + w - 2, y0 + h - 2, WOOD[3])
    L(im, x0 + 3, y0 + 2, x0 + w - 4, y0 + h - 3, WOOD[3])
    for px, py in ((x0 + 1, y0 + 1), (x0 + w - 2, y0 + 1), (x0 + 1, y0 + h - 2), (x0 + w - 2, y0 + h - 2)): P(im, px, py, IRON[1])

def prop_crate_stack():
    im = new(28, 26)
    crate(im, 1, 12, 13, 13); crate(im, 14, 12, 13, 13); crate(im, 6, 1, 13, 11)
    sprite("prop_crate_stack", im)

def prop_flowerbed():
    im = new(32, 14); rng = random.Random(8)
    for x in range(3, 29): P(im, x, 6, DIRT[2] if x % 3 else DIRT[3]); P(im, x, 7, DIRT[3])
    cols = [(C(240,80,80), C(255,200,200)), (C(255,226,90), C(255,250,200)), (C(250,250,250), C(255,226,90)), (C(180,110,220), C(240,210,250)), (C(240,80,80), C(255,200,200))]
    for i, x in enumerate(range(4, 29, 3)):
        h = rng.randrange(3, 6); ty = 6 - h
        L(im, x, 6, x, ty, GRASS[2]); P(im, x - 1, 5, GRASS[1]); P(im, x + 1, 4, GRASS[1])
        c, hi = cols[i % 5]
        for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1)): P(im, x + dx, ty + dy, c)
        P(im, x, ty, GOLD[1]); P(im, x, ty - 1, hi)
    for i, x in enumerate(range(1, 31, 5)): blob(im, x + 2, 10, 3, 2.6, STONE, jit=0.08, ph=i)
    R(im, 2, 12, 29, 12, STONE[3])
    sprite("prop_flowerbed", im)

def prop_hitching_post():
    im = new(30, 24)
    for x0 in (3, 24):
        box(im, x0, 4, x0 + 2, 22, [WOOD[0], WOOD[1], WOOD[3]]); L(im, x0 + 1, 4, x0 + 1, 22, WOOD[1])
        R(im, x0, 2, x0 + 2, 3, WOOD[1]); P(im, x0, 2, WOOD[0]); P(im, x0 + 2, 3, WOOD[3])
    box(im, 6, 7, 23, 9, [WOOD[0], WOOD[1], WOOD[3]])
    ROPE = [C(224,190,126), C(190,152,96), C(140,104,66)]
    for x in range(5, 25):
        y = 11 + round(3.2 * math.sin((x - 5) / 19 * math.pi))
        P(im, x, y, ROPE[0] if x % 2 else ROPE[1]); P(im, x, y + 1, ROPE[2])
    R(im, 5, 10, 5, 11, ROPE[1]); R(im, 24, 10, 24, 11, ROPE[1])
    for yy in range(12, 15): P(im, 14, yy, ROPE[1])
    blob(im, 14, 17, 2.4, 2.4, IRON); P(im, 14, 17, WOOD[3]); P(im, 14, 16, WOOD[3])
    sprite("prop_hitching_post", im)

def prop_banner_pole():
    im = new(14, 44)
    box(im, 3, 38, 10, 42, [STONE[0], STONE[1], STONE[2]]); R(im, 2, 41, 11, 42, STONE[2]); L(im, 2, 41, 11, 41, STONE[1])
    R(im, 6, 4, 7, 40, WOOD[2]); L(im, 6, 4, 6, 40, WOOD[0]); L(im, 7, 4, 7, 40, WOOD[3])
    blob(im, 6, 3, 2, 2, GOLD)
    box(im, 1, 6, 12, 7, [WOOD[0], WOOD[1], WOOD[3]])
    for y in range(8, 33):
        for x in range(2, 12):
            if y >= 29 and abs(x - 6.5) < (y - 28) * 0.9: continue
            P(im, x, y, RED[0 if x < 4 else 1 if x < 8 else 2 if x < 10 else 1])
    for y in range(8, 33):
        if A(im, 2, y): P(im, 2, y, GOLD[1])
        if A(im, 11, y): P(im, 11, y, GOLD[2])
    L(im, 2, 8, 11, 8, GOLD[0]); L(im, 2, 9, 11, 9, GOLD[1])
    for y in range(29, 33):
        for x in range(2, 12):
            if A(im, x, y) and abs(x - 6.5) < (y - 28) * 0.9 + 1.4: P(im, x, y, GOLD[1] if x < 7 else GOLD[2])
    for dy, hw in ((14, 0), (15, 1), (16, 2), (17, 3), (18, 2), (19, 1), (20, 0)):
        R(im, 6 - hw, dy, 7 + hw, dy, GOLD[1])
    P(im, 5, 16, GOLD[0]); P(im, 5, 15, GOLD[0]); P(im, 6, 15, GOLD[0]); P(im, 6, 17, RED[1])
    R(im, 4, 23, 9, 23, GOLD[1]); P(im, 4, 22, GOLD[0]); P(im, 6, 22, GOLD[1]); P(im, 9, 22, GOLD[1])
    for y in range(10, 28):
        if y % 4 < 2: P(im, 9, y, RED[3] if y > 13 else RED[2])
    sprite("prop_banner_pole", im)

def prop_signboard_big():
    im = new(30, 34)
    for x0 in (4, 23): box(im, x0, 20, x0 + 2, 33, [WOOD[1], WOOD[2], WOOD[3]])
    box(im, 1, 3, 28, 24, [WOOD[0], WOOD[1], WOOD[3]])
    for y in range(6, 23, 4): L(im, 2, y, 27, y, WOOD[2])
    box(im, 0, 1, 29, 3, [WOOD[1], WOOD[2], WOOD[3]]); L(im, 1, 1, 28, 1, WOOD[0])
    PAP = [C(250,240,206), C(228,212,170), C(186,164,128)]
    def paper(x, y, w, h, wax=False):
        R(im, x, y, x + w - 1, y + h - 1, PAP[1]); L(im, x, y, x + w - 1, y, PAP[0]); L(im, x, y, x, y + h - 1, PAP[0])
        L(im, x, y + h - 1, x + w - 1, y + h - 1, PAP[2]); L(im, x + w - 1, y, x + w - 1, y + h - 1, PAP[2])
        for ty in range(y + 2, y + h - 2, 2): L(im, x + 1, ty, x + w - 3 - (ty % 3), ty, IRON[3])
        P(im, x + w // 2, y, RED[0] if wax else IRON[1])
    paper(3, 6, 8, 10, True); paper(13, 5, 7, 8); paper(14, 14, 8, 8); paper(22, 6, 5, 7); paper(4, 17, 7, 5)
    sprite("prop_signboard_big", im)

def prop_trough():
    im = new(30, 14)
    box(im, 1, 3, 28, 12, [WOOD[0], WOOD[1], WOOD[3]])
    planks(im, 2, 7, 27, 11, 2)
    R(im, 3, 4, 26, 6, WATER[2]); R(im, 3, 4, 26, 4, WATER[3]); R(im, 3, 5, 26, 5, WATER[1])
    for x in (6, 7, 8, 16, 17, 21): P(im, x, 5, WATER[0])
    P(im, 11, 6, WATER[0]); P(im, 12, 6, WATER[0])
    for x in (6, 22): R(im, x, 4, x + 1, 11, IRON[2]); L(im, x, 4, x, 11, IRON[1]); P(im, x, 8, IRON[0])
    box(im, 3, 11, 6, 12, [WOOD[1], WOOD[2], WOOD[3]]); box(im, 23, 11, 26, 12, [WOOD[1], WOOD[2], WOOD[3]])
    sprite("prop_trough", im)

def prop_tent_small():
    im = new(40, 32)
    for y in range(3, 28):
        hw = (y - 3) / 24 * 17 + 0.6
        for x in range(40):
            dx = x + 0.5 - 20
            if abs(dx) <= hw:
                P(im, x, y, CANV[0] if dx < -hw * 0.55 else CANV[1] if dx < 0 else CANV[2] if dx < hw * 0.55 else CANV[3])
    for sx in (-0.55, 0.55):
        for y in range(5, 28):
            x = round(20 + sx * ((y - 3) / 24 * 17 + 0.6) - (0 if sx < 0 else 1))
            P(im, x, y, CANV[3] if sx > 0 else CANV[2])
    def patch(x, y, w, h, col):
        R(im, x, y, x + w - 1, y + h - 1, col[1]); L(im, x, y, x + w - 1, y, col[0]); L(im, x, y + h - 1, x + w - 1, y + h - 1, col[2])
        for i in range(x, x + w, 2): P(im, i, y, IRON[3]); P(im, i, y + h - 1, IRON[3])
    patch(8, 21, 6, 5, [C(200,120,92), C(168,92,72), C(124,68,56)])
    patch(27, 17, 5, 5, [C(130,156,176), C(96,122,148), C(72,92,120)])
    for y in range(14, 28):
        hw = (y - 14) / 13 * 5 + 0.6
        for x in range(40):
            d = abs(x + 0.5 - 20)
            if d <= hw: P(im, x, y, C(40,28,40) if d < hw - 1 else C(86,60,56))
    L(im, 15, 27, 20, 14, CANV[0])
    R(im, 19, 1, 20, 3, WOOD[1]); P(im, 19, 1, WOOD[0]); P(im, 20, 3, WOOD[3])
    L(im, 6, 28, 1, 29, WOOD[1]); L(im, 34, 28, 38, 29, WOOD[1])
    R(im, 1, 29, 2, 30, WOOD[2]); R(im, 37, 29, 38, 30, WOOD[2])
    R(im, 3, 28, 36, 28, CANV[3])
    sprite("prop_tent_small", im)

def flame(im, cx, by, h, w, lean):
    for t in range(h):
        y = by - t; f = t / h
        half = w * (1 - f ** 1.6) * (0.55 + 0.45 * math.sin(min(1, f * 2.2 + 0.1) * math.pi / 1.9 + 0.3))
        sh = lean * f * f * 3
        for x in range(cx - int(half) - 3, cx + int(half) + 4):
            dx = x - cx - sh
            if abs(dx) <= half + 0.3:
                r = abs(dx) / (half + 0.5)
                if r < 0.25 and f < 0.6: c = C(255,250,200)
                elif r < 0.5 and f < 0.75: c = C(255,226,110)
                elif r < 0.8 and f < 0.9: c = C(252,150,48)
                else: c = C(220,78,44)
                P(im, x, y, c)

def campfire(name, frame):
    im = new(16, 14)
    L(im, 3, 11, 12, 8, WOOD[2]); L(im, 3, 10, 12, 7, WOOD[1]); L(im, 12, 11, 3, 8, WOOD[2]); L(im, 12, 10, 3, 7, WOOD[0])
    P(im, 3, 9, WOOD[3]); P(im, 12, 9, WOOD[3])
    if frame == 0: flame(im, 8, 9, 8, 3, 0)
    else:
        flame(im, 8, 9, 9, 3, 1); P(im, 5, 2, C(255,200,80)); P(im, 11, 4, C(255,170,60))
    for i, x in enumerate((2, 7, 13)): blob(im, x, 11, 2.2, 1.8, STONE, jit=0.05, ph=i)
    sprite(name, im)

def prop_scarecrow():
    im = new(16, 32)
    R(im, 7, 10, 8, 30, WOOD[2]); L(im, 7, 10, 7, 30, WOOD[1])
    box(im, 1, 12, 14, 13, [WOOD[0], WOOD[1], WOOD[3]])
    for x, y in ((1, 14), (0, 13), (2, 15), (14, 14), (15, 13), (13, 15)): P(im, x, y, STRAW[1] if (x + y) % 2 else STRAW[0])
    for y in range(12, 23):
        for x in range(4, 12): P(im, x, y, C(120,150,170) if x < 6 else C(92,120,148) if x < 9 else C(66,88,116))
    R(im, 4, 12, 11, 12, C(150,180,196))
    R(im, 5, 18, 7, 20, C(176,120,84)); L(im, 5, 18, 7, 18, C(204,150,104))
    L(im, 4, 22, 11, 22, C(66,88,116))
    for x in range(4, 12, 2): P(im, x, 23, STRAW[0]); P(im, x + 1, 24, STRAW[1])
    R(im, 5, 23, 7, 27, C(140,100,70)); R(im, 8, 23, 10, 27, C(104,72,56)); L(im, 5, 23, 5, 27, C(176,132,92))
    for x in (5, 7, 8, 10): P(im, x, 28, STRAW[0]); P(im, x, 29, STRAW[2])
    blob(im, 8, 7, 3.6, 3.8, CANV)
    for p in ((6,6),(10,6),(7,7),(9,7)): P(im, *p, IRON[3])
    L(im, 6, 9, 10, 9, RED[2]); P(im, 7, 10, RED[2]); P(im, 9, 10, RED[2])
    R(im, 3, 3, 13, 4, WOOD[2]); L(im, 3, 3, 13, 3, WOOD[1]); R(im, 5, 1, 10, 2, WOOD[1]); L(im, 5, 1, 10, 1, WOOD[0]); R(im, 5, 2, 10, 2, WOOD[2])
    P(im, 11, 1, STRAW[0]); P(im, 12, 0, STRAW[1])
    sprite("prop_scarecrow", im)

def prop_statue():
    im = new(24, 44)
    box(im, 1, 38, 22, 42, [STONE[0], STONE[1], STONE[3]]); R(im, 2, 40, 21, 41, STONE[2]); L(im, 2, 40, 21, 40, STONE[1])
    box(im, 4, 32, 19, 37, [STONE[0], STONE[1], STONE[2]])
    for x, y in ((3, 41), (4, 41), (20, 41), (5, 42), (6, 41), (7, 41)): P(im, x, y, GRASS[1])
    P(im, 3, 40, GRASS[0]); P(im, 5, 37, GRASS[1]); P(im, 6, 37, GRASS[2])
    ARM = [C(214,216,214), C(172,176,184), C(124,128,144), C(88,90,110)]
    box(im, 8, 24, 11, 32, [ARM[0], ARM[1], ARM[2]]); box(im, 12, 24, 15, 32, [ARM[1], ARM[2], ARM[3]])
    R(im, 7, 31, 11, 32, ARM[2]); R(im, 12, 31, 16, 32, ARM[3])
    for y in range(13, 25):
        for x in range(7, 17): P(im, x, y, ARM[0] if x < 9 else ARM[1] if x < 13 else ARM[2])
    L(im, 7, 22, 16, 22, ARM[3]); L(im, 8, 23, 15, 23, ARM[2]); L(im, 11, 14, 11, 21, ARM[2]); P(im, 12, 17, ARM[0])
    blob(im, 6, 14, 3, 2.5, ARM); blob(im, 17, 14, 3, 2.5, ARM)
    box(im, 8, 5, 15, 12, [ARM[0], ARM[1], ARM[2]])
    R(im, 9, 8, 14, 8, ARM[3]); P(im, 11, 9, ARM[3]); P(im, 12, 9, ARM[3])
    for i, (x, y) in enumerate(((11, 4), (12, 3), (13, 2), (14, 2), (15, 3), (15, 4))):
        P(im, x, y, RED[i % 2]);
        if i > 2: P(im, x, y + 1, RED[2])
    P(im, 12, 4, RED[0])
    for y in range(16, 27):
        hw = 3 - max(0, y - 22) * 0.8
        for x in range(1, 9):
            if abs(x + 0.5 - 4.5) <= hw: P(im, x, y, ARM[1] if x < 5 else ARM[2])
    L(im, 2, 16, 6, 16, ARM[0]); L(im, 4, 17, 4, 24, ARM[0])
    R(im, 19, 15, 19, 33, ARM[0]); R(im, 20, 15, 20, 33, ARM[2]); P(im, 19, 14, ARM[0])
    R(im, 17, 12, 22, 13, ARM[3]); L(im, 17, 12, 22, 12, ARM[1]); R(im, 19, 9, 20, 11, WOOD[2])
    sprite("prop_statue", im)

# ---------------- fx ----------------
def ellipse_f(cx, cy, rx, ry, rng, jit):
    ph = rng.uniform(0, 6)
    def f(x, y):
        dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        a = math.atan2(dy, dx)
        return math.hypot(dx, dy) / (1 + jit * math.sin(a * 3 + ph) + jit * 0.7 * math.sin(a * 5 + ph * 1.7))
    return f

def fx_puddle():
    im = new(24, 10); rng = random.Random(2)
    f = ellipse_f(12, 5, 11, 4.4, rng, 0.14)
    for y in range(10):
        for x in range(24):
            d = f(x, y)
            if d <= 1:
                P(im, x, y, C(62,86,122,190) if d > 0.82 else C(92,128,168,170) if d > 0.6 else C(122,158,194,150))
    for x in range(6, 12): P(im, x, 3, C(214,232,248,215))
    for x in (14, 15, 16): P(im, x, 5, C(214,232,248,190))
    P(im, 8, 6, C(214,232,248,170)); P(im, 17, 3, C(214,232,248,170))
    save("fx_puddle", im)

def fx_leafpile():
    im = new(16, 8); rng = random.Random(4)
    cols = [C(232,150,48), C(200,98,40), C(164,64,38), C(214,184,64), C(120,70,36)]
    for y in range(8):
        for x in range(16):
            d = math.hypot((x - 7.5) / 7.2, (y - 5) / 3.6)
            if d < 1 - rng.random() * 0.15:
                P(im, x, y, cols[min(4, int(d * 2.2 + rng.random() * 1.6))] if y > 3 else cols[rng.choice([0, 0, 1, 3])])
    for _ in range(7):
        x, y = rng.randrange(3, 13), rng.randrange(2, 6)
        if A(im, x, y): P(im, x, y, cols[0]); P(im, x + 1, y, cols[3]) if A(im, x + 1, y) else None
    outline(im, C(70, 36, 34))
    save("fx_leafpile", im)

def patch(name, pal, seed, blades):
    im = new(32, 16); rng = random.Random(seed)
    f = ellipse_f(16, 8, 15, 7, rng, 0.2)
    n = vnoise_any(rng, 32, 16, 6)
    for y in range(16):
        for x in range(32):
            d = f(x, y)
            if d < 1.0:
                v = n[y][x]
                c = pal[0] if v > 0.62 else pal[1] if v > 0.38 else pal[2]
                a = 255 if d < 0.62 else 190 if d < 0.8 else 110
                if d >= 0.8 and (x + y) % 2: a = 0 if d > 0.93 else 60
                if a: P(im, x, y, c[:3] + (a,))
    for _ in range(blades):
        x, y = rng.randrange(4, 28), rng.randrange(4, 12)
        if A(im, x, y) > 200:
            if name == "fx_grasspatch": P(im, x, y, GRASS[0]); P(im, x, y - 1, GRASS[0]); P(im, x, y + 1, GRASS[3])
            else:
                P(im, x, y, DIRT[3])
                if rng.random() < 0.5: P(im, x + 1, y, DIRT[0])
    save(name, im)

def fx_crack():
    im = new(24, 10); rng = random.Random(12)
    D, H = C(40,34,48,235), C(190,186,184,150)
    def walk(x, y, n, dirx):
        for _ in range(n):
            P(im, x, y, D)
            if A(im, x, y + 1) == 0 and y < 9: P(im, x, y + 1, H)
            r = rng.random(); x += dirx
            if r < 0.3: y += 1
            elif r < 0.6: y -= 1
            y = max(1, min(8, y))
            if r > 0.93:
                bx, by, dd = x, y, rng.choice([-1, 1])
                for _ in range(rng.randrange(2, 5)):
                    P(im, bx, by, D); bx += dirx; by = max(1, min(8, by + (dd if rng.random() < 0.5 else 0)))
    walk(11, 5, 11, 1); walk(11, 5, 11, -1)
    save("fx_crack", im)

for fn in (lambda: tile_cobble("tile_cobble_a", 11, [C(166,164,166), C(136,134,142), C(104,102,116), C(76,74,92)], [C(38,32,46), C(30,24,38)], [C(120,160,72), C(88,128,60), C(60,98,52)]),
           lambda: tile_cobble("tile_cobble_b", 23, [C(190,156,118), C(160,126,94), C(126,96,76), C(92,68,60)], [C(50,36,38), C(40,28,34)], [C(132,160,72), C(100,128,58), C(70,98,50)]),
           tile_flag, tile_dirt, tile_grass, tile_moss, tile_hay,
           prop_cart, prop_bench, prop_lamppost, prop_haybale, prop_woodpile,
           lambda: rocks("prop_rocks_a", 2, False), lambda: rocks("prop_rocks_b", 7, True),
           prop_barrel_stack, prop_crate_stack, prop_flowerbed, prop_hitching_post, prop_banner_pole,
           prop_signboard_big, prop_trough, prop_tent_small,
           lambda: campfire("prop_campfire", 0), lambda: campfire("prop_campfire_1", 1),
           prop_scarecrow, prop_statue, fx_puddle, fx_leafpile,
           lambda: patch("fx_dirtpatch", [DIRT[0], DIRT[1], DIRT[2]], 3, 18),
           lambda: patch("fx_grasspatch", [GRASS[0], GRASS[1], GRASS[2]], 5, 22),
           fx_crack):
    fn()

(OUT / "manifest_textures3.json").write_text(json.dumps(man, indent=1))
print(len(man), "files")
