"""Build place/.cache/manifest.json: every src file as {path, class, source}, for pushing into an open Studio via HTTP."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "place" / "src"
roots = {"shared": "ReplicatedStorage.Shared", "server": "ServerScriptService.Server", "client": "StarterPlayer.StarterPlayerScripts.Client"}
out = []
for sub, dest in roots.items():
    for f in sorted((root / sub).rglob("*.lua")):
        rel = f.relative_to(root / sub)
        if rel.parts[0] == "Prefabs" or f.stat().st_size > 190000:  # unused by the city, over Studio's 200k Source limit
            print("skip", rel)
            continue
        name = f.name
        if name.endswith(".server.lua"):
            cls, name = "Script", name[:-11]
        elif name.endswith(".client.lua"):
            cls, name = "LocalScript", name[:-11]
        else:
            cls, name = "ModuleScript", name[:-4]
        parts = list(rel.parent.parts) + [name]
        out.append({"path": dest + "." + ".".join(parts), "class": cls, "source": f.read_text(encoding="utf-8")})
Path(root.parent / ".cache" / "manifest.json").write_text(json.dumps(out), encoding="utf-8")
print(len(out), "files,", sum(len(o["source"]) for o in out), "bytes")
