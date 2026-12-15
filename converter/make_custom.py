#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""
Builds the sprites that are not 1:1 from Unity:
  - hero_*       : hand-drawn homeless starter character, drawn to match the game's chibi style
  - npcx_<name>_0/1 : two idle frames sliced from the game's NPC animation sheets
Writes PNGs + manifest.json into ../place/assets/custom
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TEX = HERE.parent.parent / "ExportedProject" / "Assets" / "Texture2D"
OUT = HERE.parent / "place" / "assets" / "custom"
OUT.mkdir(parents=True, exist_ok=True)

K = (22, 16, 28, 255)  # outline
SKIN, SKIN_D = (236, 178, 142, 255), (200, 132, 108, 255)
NOSE = (214, 112, 104, 255)
HAIR, HAIR_D = (168, 166, 170, 255), (112, 110, 118, 255)
BEANIE, BEANIE_D = (74, 96, 84, 255), (52, 68, 62, 255)
COAT, COAT_D = (128, 94, 62, 255), (92, 66, 44, 255)
PATCH = (178, 62, 58, 255)
PANTS, PANTS_D = (84, 90, 118, 255), (58, 62, 86, 255)
BOOT = (64, 46, 38, 255)
CARD, CARD_D = (196, 166, 112, 255), (150, 120, 82, 255)
WHITE = (250, 250, 250, 255)


def outlined(d, shape, box, fill, outline=K):
    x0, y0, x1, y1 = box
    ob = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    getattr(d, shape)(ob, fill=outline)
    getattr(d, shape)(box, fill=fill)


def hero(frame: str) -> Image.Image:
    """frame: idle | walk1 | walk2"""
    im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lift = {"idle": (0, 0), "walk1": (2, 0), "walk2": (0, 2)}[frame]  # left/right leg lift
    bob = 1 if frame != "idle" else 0

    # legs + boots
    for i, (x0, x1) in enumerate(((11, 15), (20, 24))):
        up = lift[i]
        outlined(d, "rectangle", (x0, 28 - bob, x1, 33 - up), PANTS)
        d.rectangle((x0, 31 - up - bob, x1, 33 - up), fill=PANTS_D)
        outlined(d, "rectangle", (x0 - 1, 34 - up - bob, x1 + 1, 36 - up), BOOT)
    d.rectangle((11, 29 - bob, 13, 31 - bob), fill=PATCH)  # knee patch

    # back arm + sign (held on the right)
    outlined(d, "rectangle", (28, 20 - bob, 36, 29 - bob), CARD)
    d.rectangle((28, 27 - bob, 36, 29 - bob), fill=CARD_D)
    d.rectangle((30, 22 - bob, 34, 22 - bob), fill=CARD_D)  # scribble lines
    d.rectangle((30, 24 - bob, 33, 24 - bob), fill=CARD_D)

    # torso (coat) with ragged hem
    outlined(d, "rectangle", (9, 19 - bob, 26, 29 - bob), COAT)
    d.rectangle((9, 27 - bob, 26, 29 - bob), fill=COAT_D)
    for x in (11, 15, 19, 23):  # torn hem notches
        d.rectangle((x, 29 - bob, x + 1, 29 - bob), fill=(0, 0, 0, 0))
    d.rectangle((17, 20 - bob, 18, 28 - bob), fill=COAT_D)  # coat seam
    d.rectangle((11, 22 - bob, 14, 25 - bob), fill=PATCH)  # patch
    d.rectangle((12, 23 - bob, 13, 23 - bob), fill=COAT_D)
    # arms
    outlined(d, "rectangle", (5, 20 - bob, 9, 28 - bob), COAT)
    outlined(d, "rectangle", (26, 20 - bob, 30, 27 - bob), COAT)
    d.rectangle((5, 28 - bob, 9, 29 - bob), fill=SKIN)  # bare hand
    d.rectangle((26, 26 - bob, 30, 28 - bob), fill=SKIN)

    # head
    outlined(d, "ellipse", (6, 4 - bob, 29, 21 - bob), SKIN)
    # grey beard / stubble on lower half
    d.pieslice((7, 6 - bob, 28, 24 - bob), 15, 165, fill=HAIR)
    d.rectangle((13, 17 - bob, 22, 19 - bob), fill=HAIR_D)
    d.rectangle((16, 15 - bob, 19, 16 - bob), fill=SKIN)  # mouth gap
    # messy side hair
    d.rectangle((5, 9 - bob, 8, 15 - bob), fill=HAIR_D)
    d.rectangle((27, 9 - bob, 30, 15 - bob), fill=HAIR_D)
    # eyes (tired)
    for x in (11, 22):
        d.rectangle((x, 11 - bob, x + 2, 13 - bob), fill=WHITE)
        d.rectangle((x + 1, 12 - bob, x + 2, 13 - bob), fill=K)
        d.rectangle((x, 10 - bob, x + 2, 10 - bob), fill=SKIN_D)  # heavy lid
    d.rectangle((16, 13 - bob, 19, 15 - bob), fill=NOSE)

    # beanie with a hole + fold
    outlined(d, "ellipse", (6, 0 - bob, 29, 11 - bob), BEANIE)
    d.rectangle((6, 8 - bob, 29, 11 - bob), fill=BEANIE_D)
    d.rectangle((9, 3 - bob, 11, 4 - bob), fill=SKIN)  # hole showing scalp
    d.rectangle((9, 3 - bob, 9, 3 - bob), fill=K)
    d.rectangle((15, 1 - bob, 21, 1 - bob), fill=(100, 124, 108, 255))  # highlight
    return im


def trim(frames):
    boxes = [f.getbbox() for f in frames]
    x0 = min(b[0] for b in boxes)
    y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes)
    y1 = max(b[3] for b in boxes)
    return [f.crop((x0, y0, x1, y1)) for f in frames]


manifest = {}


def save(name, im):
    im.save(OUT / f"{name}.png")
    manifest[name] = {"file": f"custom/{name}.png", "size": [im.width, im.height], "ppu": 16}


# hero: 3 frames, shared crop so the feet line up
for n, im in zip(("hero_idle", "hero_walk1", "hero_walk2"), trim([hero("idle"), hero("walk1"), hero("walk2")])):
    save(n, im)

# NPC sheets: name -> (texture, cell w, cell h, frame0 rect origin, frame1 rect origin)
NPCS = {
    "smith": ("npc_smith_0", 40, 40),
    "mount": ("npc_mount_seller_0", 40, 40),
    "postman": ("npc_postman_0", 40, 40),
    "cooker": ("npc_cooker_0", 48, 48),
    "hostess": ("npc_hostess_0", 40, 40),
    "guard": ("npc_knight_0", 40, 40),
    "explorer": ("npc_explorer_0", 40, 40),
    "trainer": ("npc_trainer_0", 40, 40),
    "merchant": ("npc_limit_seller_0", 40, 40),
    "mage": ("npc_magic_0", 40, 40),
    "mystery": ("npc_mystery_0", 50, 100),
    "tutor": ("npc_tutor_0", 40, 40),
    "doctor": ("npc_dr_knight_0", 40, 40),
    "waiter": ("npc_waiter_necromancer_0", 40, 40),
    "v03": ("npc03_0", 40, 40),
    "v04": ("npc04_0", 40, 40),
    "v06": ("npc06_0", 40, 40),
    "v07": ("npc07_0", 40, 40),
    "v09": ("npc09_0", 40, 40),
    "v12": ("npc12_0", 40, 40),
    "v13": ("npc13_0", 40, 40),
}
for name, (tex, cw, ch) in NPCS.items():
    sheet = Image.open(TEX / f"{tex}.png").convert("RGBA")
    f0 = sheet.crop((0, 0, cw, ch))
    f1 = sheet.crop((cw, 0, cw * 2, ch)) if sheet.width >= cw * 2 else f0
    for i, im in enumerate(trim([f0, f1])):
        save(f"npcx_{name}_{i}", im)

(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
print(len(manifest), "custom sprites ->", OUT)
