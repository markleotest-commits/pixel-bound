---
name: pixel-bound-sync
description: Push Pixel Bound runtime script edits into the open Roblox Studio place (no Rojo plugin) and verify in Play. Use after editing anything under converter/runtime, or when asked to sync, push, or test the lobby.
---

# Pixel Bound sync

Edit only `converter/runtime/**`. Never edit `place/src` (it is overwritten).

1. `cd converter && uv run --python 3.12 unity2roblox.py init && uv run --python 3.12 unity2roblox.py enemies --level 1/a && python studio_manifest.py` (run all three; `init` alone does not regenerate Sprites.lua). Do not put `cat >> /dev/null` or other stdin readers in the chain.
2. Serve `place/.cache` on 8766 (`python -m http.server 8766`) and `place/assets` on 8767 if not running.
3. Studio MCP id: call list_roblox_studios. `start_stop_play is_start=false` first (Edit datamodel is unavailable in Play).
4. `execute_luau datamodel_type=Edit`: HttpService:GetAsync("http://127.0.0.1:8766/manifest.json"), decode, set each script `.Source`.
5. `start_stop_play is_start=true`, wait 5 s, `get_console_output` (only the ContentId 203785492 warning is known-harmless).
6. Look: server `execute_luau` PivotTo the player, then `screen_capture`.
7. New images: `upload_image` with `http://127.0.0.1:8767/custom/<name>.png`, add the id to `place/assets/asset_ids.json`, and make sure a manifest json lists it.
8. Build: `tools/rojo/rojo.exe build place/default.project.json -o SoulKnightRBX.rbxl`, copy to `dist/SoulKnightRBX_standalone.rbxl`, update HANDOFF.md, commit.

Gotchas: sprite card Parts must use Transparency 0.93, not 1 (1 sorts under ground). Ground heights: grass 0, courtyard .04, ring .06/.07, road .09/.10, plaza .16. Sprite assets from Soul Knight are not committed to the public repo.
