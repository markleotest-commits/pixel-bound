#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pyyaml", "pillow"]
# ///
"""
unity2roblox - turn an AssetRipper Unity export into a Rojo project for Roblox Studio.

    uv run unity2roblox.py init
    uv run unity2roblox.py rooms   --pattern "r1*" --library map_1A_Forest
    uv run unity2roblox.py enemies --level 1/a
    uv run unity2roblox.py prefabs --dir rgprefab/levelobject/hall --name Lobby

Everything is written under --out (default ../place) as a Rojo tree:
    src/shared/{Config,Elements,Sprites,RoomBuilder}.lua  src/shared/Rooms/*.lua
    src/server/*.server.lua   src/client/*.client.lua
    assets/sprites/*.png      (upload these, then fill assets/asset_ids.json)
"""
import argparse
import collections
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
DOC_RE = re.compile(r"^--- !u!(\d+) &(-?\d+)[^\n]*\n", re.M)
GUID_FIX = re.compile(r"guid: ([0-9a-fA-F]{32})")
GUID_META = re.compile(rb"^guid: ([0-9a-f]{32})", re.M)
WARNINGS: list[str] = []
LUA_KW = {"and", "break", "do", "else", "elseif", "end", "false", "for", "function", "if", "in", "local", "nil", "not", "or",
          "repeat", "return", "then", "true", "until", "while", "continue"}


def warn(msg):
    WARNINGS.append(msg)


# --------------------------------------------------------------------------- unity yaml
def load_unity(path):
    """-> {fileID: (classID, data)} for a Unity YAML file (prefab / asset / meta)."""
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    text = GUID_FIX.sub(r"guid: '\1'", text)
    if not DOC_RE.search(text):  # plain yaml (.meta)
        doc = yaml.load(text, Loader=LOADER)
        return {0: (0, doc or {})}
    parts = DOC_RE.split(text)
    out = {}
    for i in range(1, len(parts), 3):
        cls, fid, body = int(parts[i]), int(parts[i + 1]), parts[i + 2]
        try:
            doc = yaml.load(body, Loader=LOADER)
        except yaml.YAMLError as e:
            warn(f"yaml error in {path} &{fid}: {str(e)[:80]}")
            continue
        if isinstance(doc, dict) and doc:
            out[fid] = (cls, next(iter(doc.values())) or {})
    return out


def build_guid_index(assets: Path, cache: Path):
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    print("indexing .meta guids (first run only)...", file=sys.stderr)
    idx = {}
    for dp, _, fs in os.walk(assets):
        for f in fs:
            if f.endswith(".meta"):
                p = os.path.join(dp, f)
                with open(p, "rb") as fh:
                    m = GUID_META.search(fh.read(300))
                if m:
                    idx[m.group(1).decode()] = p[:-5]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(idx), encoding="utf-8")
    return idx


def vec(d, default=0.0):
    d = d or {}
    return [float(d.get("x", default)), float(d.get("y", default))]


# --------------------------------------------------------------------------- sprites
class Sprites:
    def __init__(self, gi, assets: Path):
        self.gi, self.assets = gi, assets
        self.registry: dict[str, dict] = {}
        self._tex_by_name = None

    def tex_by_name(self):
        if self._tex_by_name is None:
            idx = {}
            for sub in ("Texture2D", "rgtexture"):
                for dp, _, fs in os.walk(self.assets / sub):
                    for f in fs:
                        if f.lower().endswith(".png"):
                            idx.setdefault(Path(f).stem, os.path.join(dp, f))
            self._tex_by_name = idx
        return self._tex_by_name

    def resolve(self, ref):
        """Sprite reference {fileID, guid} -> sprite name (registered), or None."""
        if not ref or not ref.get("guid"):
            return None
        guid, fid = ref["guid"], ref.get("fileID", 21300000)
        p = self.gi.get(guid)
        if not p:
            return None
        info = None
        if p.endswith(".asset"):
            docs = load_unity(p)
            d = docs.get(fid, (0, None))[1] or next((x for c, x in docs.values() if c == 213), None)
            if not d:
                return None
            r = d.get("m_Rect", {})
            tex = (d.get("m_RD") or {}).get("texture") or {}
            info = dict(name=str(d.get("m_Name")), rect=[r.get("x", 0), r.get("y", 0), r.get("width", 0), r.get("height", 0)],
                        ppu=float(d.get("m_PixelsToUnits", 100)), pivot=vec(d.get("m_Pivot"), 0.5),
                        texture=self.gi.get(tex.get("guid")) if tex.get("guid") else None)
        elif p.lower().endswith(".png"):
            meta = load_unity(p + ".meta")[0][1]
            imp = meta.get("TextureImporter", {})
            ppu = float(imp.get("spritePixelsToUnits", 100))
            info = dict(name=Path(p).stem, rect=None, ppu=ppu, pivot=[0.5, 0.5], texture=p)
            for s in (imp.get("spriteSheet") or {}).get("sprites") or []:
                if s.get("internalID") == fid:
                    r = s["rect"]
                    info.update(name=f"{Path(p).stem}_{s['name']}", rect=[r["x"], r["y"], r["width"], r["height"]])
        if not info:
            return None
        name = re.sub(r"[^A-Za-z0-9_]", "_", info["name"])
        if name in self.registry and self.registry[name]["guid"] != guid:
            name = f"{name}_{guid[:6]}"
        info["guid"] = guid
        self.registry.setdefault(name, info)
        return name

    def export(self, out_dir: Path):
        from PIL import Image
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest, missing = {}, []
        for name, s in sorted(self.registry.items()):
            tex, approx = s.get("texture"), False
            if not tex or not os.path.exists(tex):
                tex = self.tex_by_name().get(s["name"])
                approx = tex is not None
            if not tex:
                missing.append(name)
                manifest[name] = dict(file=None, ppu=s["ppu"], rect=s["rect"])
                continue
            im = Image.open(tex).convert("RGBA")
            r = s["rect"]
            if r and not approx and r[2] and r[3]:
                x, y, w, h = (int(v) for v in r)
                im = im.crop((x, im.height - y - h, x + w, im.height - y))
            elif r and approx and tuple(int(v) for v in r[2:]) != im.size:
                warn(f"sprite {name}: matched texture by name only, size differs ({im.size} vs {r[2:]})")
            im.save(out_dir / f"{name}.png")
            manifest[name] = dict(file=f"sprites/{name}.png", ppu=s["ppu"], rect=s["rect"], approx=approx, size=list(im.size))
        return manifest, missing


# --------------------------------------------------------------------------- prefabs
def prefab_tree(path, gi, sprites: Sprites, stats=False):
    docs = load_unity(path)
    comps = collections.defaultdict(list)
    for fid, (cls, d) in docs.items():
        g = (d.get("m_GameObject") or {}).get("fileID") if isinstance(d, dict) else None
        if g:
            comps[g].append((cls, fid, d))
        if cls == 1001:
            warn(f"{Path(path).name}: nested PrefabInstance not expanded")
    tf_go = {fid: g for g, cl in comps.items() for cls, fid, _ in cl if cls == 4}

    def node(g):
        d = docs[g][1]
        n = {"name": str(d.get("m_Name", "")), "active": d.get("m_IsActive", 1) == 1,
             "pos": [0, 0], "scale": [1, 1], "rot": 0.0, "colliders": [], "scripts": []}
        kids = []
        for cls, fid, c in comps[g]:
            if cls == 4:
                n["pos"], n["scale"] = vec(c.get("m_LocalPosition")), vec(c.get("m_LocalScale"), 1.0)
                q = c.get("m_LocalRotation") or {}
                n["rot"] = round(math.degrees(2 * math.atan2(float(q.get("z", 0)), float(q.get("w", 1)))), 2)
                kids = [tf_go[k["fileID"]] for k in c.get("m_Children", []) if k.get("fileID") in tf_go]
            elif cls == 212:
                sp = sprites.resolve(c.get("m_Sprite"))
                if sp:
                    col = c.get("m_Color") or {}
                    n["sprite"] = sp
                    n["order"] = c.get("m_SortingOrder", 0)
                    n["flip"] = [bool(c.get("m_FlipX")), bool(c.get("m_FlipY"))]
                    n["tint"] = [round(float(col.get(k, 1)), 3) for k in "rgb"]
            elif cls in (61, 58, 70):
                col = {"shape": {61: "box", 58: "circle", 70: "capsule"}[cls], "trigger": bool(c.get("m_IsTrigger")),
                       "offset": vec(c.get("m_Offset"))}
                col["size"] = vec(c.get("m_Size"), 1.0) if cls != 58 else [float(c.get("m_Radius", .5)) * 2] * 2
                n["colliders"].append(col)
            elif cls == 114:
                sg = (c.get("m_Script") or {}).get("guid")
                if sg and sg in gi:
                    n["scripts"].append(Path(gi[sg]).stem)
                if stats:
                    for k, v in c.items():
                        if not k.startswith("m_") and isinstance(v, (int, float)) and not isinstance(v, bool):
                            n.setdefault("stats", {})[k] = v
        n["children"] = [node(k) for k in kids]
        return n

    roots = []
    for g, cl in comps.items():
        for cls, fid, c in cl:
            if cls == 4 and (c.get("m_Father") or {}).get("fileID") == 0:
                roots.append(g)
    return node(roots[0]) if roots else None


def footprint(n):
    """Estimated size in tiles (1 unity unit = 1 tile): root collider, else sprite, else 1x1."""
    for c in n["colliders"]:
        if not c["trigger"]:
            return [round(abs(c["size"][0] * n["scale"][0]), 2), round(abs(c["size"][1] * n["scale"][1]), 2)]
    return [1, 1]


# --------------------------------------------------------------------------- lua writer
def lua(v, ind=0):
    pad = "\t" * ind
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(round(v, 4)) if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, (list, tuple)):
        if all(isinstance(x, (int, float, str, bool)) for x in v) and len(v) < 12:
            return "{" + ", ".join(lua(x) for x in v) + "}"
        return "{\n" + "".join(f"{pad}\t{lua(x, ind + 1)},\n" for x in v) + pad + "}"
    items = []
    for k, x in v.items():
        key = k if re.fullmatch(r"[A-Za-z_]\w*", str(k)) and str(k) not in LUA_KW else f"[{json.dumps(str(k))}]"
        items.append(f"{pad}\t{key} = {lua(x, ind + 1)},\n")
    return "{\n" + "".join(items) + pad + "}"


def write_lua(path: Path, value, header=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{header}return {lua(value)}\n", encoding="utf-8")


# --------------------------------------------------------------------------- commands
class Ctx:
    def __init__(self, a):
        self.project = Path(a.project).resolve()
        self.assets = self.project / "Assets"
        self.out = Path(a.out).resolve()
        self.src = self.out / "src"
        self.gi = build_guid_index(self.assets, self.out / ".cache" / "guid_index.json")
        self.sprites = Sprites(self.gi, self.assets)
        self.reg_file = self.out / ".cache" / "sprites_registry.json"
        if self.reg_file.exists():  # sprites accumulate across commands
            self.sprites.registry = json.loads(self.reg_file.read_text(encoding="utf-8"))
        self._paths = None

    def find_prefab(self, rel):
        """Case-insensitive lookup of a Resources-style path ('RGPrefab/LevelObject/Box/box02.prefab')."""
        if self._paths is None:
            self._paths = {}
            for sub in ("rgprefab", "GameObject", "resources"):
                for dp, _, fs in os.walk(self.assets / sub):
                    for f in fs:
                        if f.endswith(".prefab"):
                            full = os.path.join(dp, f)
                            self._paths[os.path.relpath(full, self.assets).replace("\\", "/").lower()] = full
        rel = rel.replace("\\", "/").lower()
        return self._paths.get(rel) or self._paths.get("rgprefab/" + rel.split("rgprefab/", 1)[-1])

    def finish(self):
        self.reg_file.write_text(json.dumps(self.sprites.registry), encoding="utf-8")
        manifest, missing = self.sprites.export(self.out / "assets" / "sprites")
        ids_file = self.out / "assets" / "asset_ids.json"
        ids = json.loads(ids_file.read_text()) if ids_file.exists() else {}
        sp = {n: {k: v for k, v in {"ppu": m["ppu"], "size": m.get("size"), "id": ids.get(n)}.items() if v is not None} for n, m in manifest.items()}
        for custom in sorted((self.out / "assets" / "custom").glob("manifest*.json")):  # hand-made sprites (make_custom / make_buildings)
            for n, m in json.loads(custom.read_text(encoding="utf-8")).items():
                sp[n] = {k: v for k, v in {"ppu": m["ppu"], "size": m["size"], "id": ids.get(n)}.items() if v is not None}
        write_lua(self.src / "shared" / "Sprites.lua", sp, "-- generated by unity2roblox; fill assets/asset_ids.json then re-run any command\n")
        if not ids_file.exists():
            ids_file.parent.mkdir(parents=True, exist_ok=True)
            ids_file.write_text("{}\n")
        have = sum(1 for m in manifest.values() if m["file"])
        print(f"sprites: {have} exported, {len(missing)} without pixels (placeholder colors will be used)")
        if missing:
            (self.out / "assets" / "missing_sprites.txt").write_text("\n".join(missing), encoding="utf-8")
        for w in WARNINGS[:15]:
            print("warn:", w)
        if len(WARNINGS) > 15:
            print(f"warn: ...and {len(WARNINGS) - 15} more")


def cmd_init(c: Ctx, a):
    rt = HERE / "runtime"
    for d in ("shared", "server", "client"):
        (c.src / d).mkdir(parents=True, exist_ok=True)
        for f in (rt / d).glob("*"):
            shutil.copy2(f, c.src / d / f.name)
    shutil.copy2(rt / "default.project.json", c.out / "default.project.json")
    print(f"runtime copied to {c.out}")


def cmd_rooms(c: Ctx, a):
    pat = c.assets / "rgprefab/room/config/patterntemplate"
    files = sorted(pat.glob(a.pattern + ".json"))
    names = []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        items = [[i["Id"], int(i["Position"]["x"]), int(i["Position"]["y"])] for i in d["itemInfos"]]
        sz = [int(d["patternSize"]["x"]), int(d["patternSize"]["y"])]
        write_lua(c.src / "shared/Rooms" / f"{f.stem}.lua", {"size": sz, "items": items})
        names.append(f.stem)
    print(f"rooms: {len(names)} converted")
    lib = yaml_asset(c.assets / f"rgprefab/room/config/elementlibrary/{a.library}.asset")
    elements = {}
    for e in lib.get("elementItems", []):
        p = c.find_prefab(e["prefabPath"])
        if not p:
            warn(f"element {e['id']}: prefab {e['prefabPath']} not found")
            continue
        t = prefab_tree(p, c.gi, c.sprites)
        if not t:
            continue
        spr = t.get("sprite") or next((k["sprite"] for k in t["children"] if k.get("sprite")), None)
        elements[e["id"]] = {"prefab": t["name"], "size": footprint(t), "solid": any(not x["trigger"] for x in t["colliders"]),
                             "scripts": t["scripts"] + [s for k in t["children"] for s in k["scripts"]], "sprite": spr}
    write_lua(c.src / "shared/Elements.lua", elements, f"-- element library {a.library}\n")
    print(f"elements: {len(elements)} ({', '.join(elements)})")
    c.finish()


def cmd_enemies(c: Ctx, a):
    base = c.assets / "level" / a.level / "enemy"
    out = {}
    for p in sorted(base.rglob("*.prefab")):
        t = prefab_tree(str(p), c.gi, c.sprites, stats=True)
        if not t:
            continue
        stats = dict(t.get("stats", {}))
        for k in t["children"]:
            stats.update(k.get("stats", {}))
        out[p.stem] = {"size": footprint(t), "sprite": t.get("sprite") or next((k["sprite"] for k in t["children"] if k.get("sprite")), None),
                       "scripts": t["scripts"], "stats": stats}
    write_lua(c.src / "shared/Enemies.lua", out, f"-- enemies from level/{a.level}\n")
    print(f"enemies: {len(out)}")
    c.finish()


def cmd_prefabs(c: Ctx, a):
    base = c.assets / a.dir
    out = {}
    for p in sorted(base.rglob("*.prefab")):
        t = prefab_tree(str(p), c.gi, c.sprites, stats=True)
        if t:
            out[p.stem] = t
    write_lua(c.src / "shared/Prefabs" / f"{a.name}.lua", out, f"-- prefabs from {a.dir}\n")
    print(f"prefabs: {len(out)} -> Prefabs/{a.name}.lua")
    c.finish()


def yaml_asset(path):
    docs = load_unity(path)
    return next(iter(docs.values()))[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=str(HERE.parent.parent / "ExportedProject"))
    ap.add_argument("--out", default=str(HERE.parent / "place"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    r = sub.add_parser("rooms")
    r.add_argument("--pattern", default="r1_*")
    r.add_argument("--library", default="map_1A_Forest")
    e = sub.add_parser("enemies")
    e.add_argument("--level", default="1/a")
    p = sub.add_parser("prefabs")
    p.add_argument("--dir", required=True, help="relative to Assets/")
    p.add_argument("--name", required=True)
    a = ap.parse_args()
    c = Ctx(a)
    {"init": cmd_init, "rooms": cmd_rooms, "enemies": cmd_enemies, "prefabs": cmd_prefabs}[a.cmd](c, a)


if __name__ == "__main__":
    main()
