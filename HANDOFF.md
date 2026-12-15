# HANDOFF

Rewritten at the end of every task. Newest state first. Repo: `ExportedProject_Roblox` (local git, `git log` is the history).

## Vision
"Albion x Pixel Bound RPG": 2D pixel art, survival, mounts, zones, own base. Source art is the user's Soul Knight AssetRipper export (`../ExportedProject`). Starting with the lobby only.

## Current task: Freeport-style city core (inner part where the player spawns)
Status: synced into the open Studio (125 scripts, 0 errors), playtested once: city builds, console clean, 14 buildings / 25 props / 23 NPCs, hero card shows the homeless sprite, camera Scriptable at 45 degree yaw. NOT verified: in-game camera screenshot (screen_capture shows the free editor camera), wall/blocker collision by walking, ProximityPrompts, gate to Floor 1. SoulKnightRBX.rbxl rebuilt with Rojo from place/ (also saves the work). Git: local repo committed.

- Layout: `converter/runtime/shared/Lobby.lua`. Walled square (half=150), plaza in the middle (fountain, blue braziers), two cross roads, ring road, four gates (N Forest = Floor 1 is the only open one), districts: civic (north), market (east), crafting (west), residential and base plots (south).
- Builder: `converter/runtime/server/LobbyService.server.lua`. Ground and walls are real solid Parts with a 2D tiled texture (SurfaceGui + ImageLabel, pixelated), invisible 16-stud blockers under every building and prop, so players cannot clip. Jump disabled.
- Camera: `client/TopDownCamera.client.lua`, fixed 45 degree yaw diamond view (`Config.CAM_YAW`, `CAM_BASE`). All sprites use `shared/Billboard.lua` so they face the camera exactly.
- Hero: `client/HeroSprite.client.lua`, hand-drawn homeless guy (`hero_idle`, `hero_walk1/2`), walk cycle and left/right flip.
- Sprites are sized by `Config.PX` (studs per sprite pixel).

## Latest changes (this task)
- Fixed dying: ground parts were non-collidable. Added a solid invisible ground slab in LobbyService.
- Tab player list disabled (SetCoreGuiEnabled in TopDownCamera.client.lua).
- Buildings are now real 3D: facade sprite (wall part cropped) on the front, plaster/stone tiles on sides and back, pitched roof slabs with shingle tiles, wedge gables, solid collision. Textures: tile_plaster, tile_roof_red/blue/teal/grey/thatch (`converter/make_textures.py`, uploaded).
- NPCs cut to 8 (2 guards, guide, banker, merchant, smith, mount master, 1 wandering villager).
- NOT verified: building look from the real game camera (screen_capture does not show it), gable wedge orientation, roof overlap on large buildings, walking collision.

## Rework 2 (latest): art-style pass
- User feedback: houses looked like pasted PNGs, hero/NPCs vanished behind buildings, glitchy wall edges, flat sprite gatehouse next to 3D walls, blue torches in daylight, dead-end roads, wanted camp-style merchant stalls.
- Buildings now built from textures (agent script `converter/make_textures2.py`, 58 PNGs, all uploaded): tiled walls (wall_*), pitched roof slabs (roof_*), textured gables (gable_*), door/window/sign decal parts, per-building spec in Lobby.lua (`wall/roof/door/gable/win/windows/icon`).
- Stalls: Lobby.lua `stalls` = counter + 4 posts + sloped cloth canopy + cloth_edge hem + goods_* cards, merchant NPC behind. 6 stalls.
- City wall: wall_block stone with wall_crenel battlement strips, 4 corner towers, 8 gate towers + lintel + portcullis decal (all 3D, local +z faces the city). Gate pads, labels kept.
- `client/BuildingFade.client.lua`: anything tagged "Building" that sits between camera and hero fades (Parts via LocalTransparencyModifier, ImageLabels via ImageTransparency).
- Invisible collision `Buffer` parts around buildings, stalls, walls, towers so wide sprite cards never poke into geometry.
- Lighting: warm daylight, ColorCorrection "CityGrade", fog, 2400-stud far ground; torches are now orange (`prop_brazier_fire_*`). Forest ring of 72 tree cards outside the walls. Road curbs (road_edge), roads 24 wide.
- Verified in Play (editor capture): stalls, canopies, goods, fire braziers, gate towers with windows, building fade, console clean. NOT verified: gate lintel/portcullis from inside, every building from all angles, roof/gable alignment on every building, hero walking into buffers, walk-flip.
- Bug found while doing this: `sz()` was defined after use -> script died (always check console after a push).

## Audit (earlier)
- Found + fixed: Studio was running stale code (init step skipped). ALWAYS run `unity2roblox.py init` + `enemies` + `studio_manifest.py` before pushing. Two houses blocked the E/W gate roads and the Base plot sat on the south road; moved. Spawn shield (10s ForceField) removed. Courtyard now grass.
- Verified in Play: 28 roof slabs, 56 gables, 14 bodies; console clean (only the known 203785492 avatar ContentId warning); PathfindingService finds a route from spawn to all 4 gate pads, 2 doors, 8 NPCs.
- Unverified: real game-camera visuals (screen_capture renders the editor/server view, not the client camera), NPC speech bubbles by clicking, gable wedge orientation, hero walk-flip. Test by hand: open dist/SoulKnightRBX_standalone.rbxl, Play.

## Running without Rojo
`dist/SoulKnightRBX_standalone.rbxl` is a normal place file. Open it in Studio on any device (File > Open), no Rojo or plugin needed. All scripts are inside it. Prefabs/* (unused, over 200k chars) are excluded via globIgnorePaths. Sprites are Roblox image assets uploaded to the user's account: on another device sign into the SAME Roblox account, otherwise images will not load (assets are private). To share with other accounts, the images must be made public or uploaded to a group.

## Assets
- Upload ledger: `place/assets/asset_ids.json` (name -> rbxassetid). Uploaded under the user's Roblox account via Studio MCP `upload_image` from a local `python -m http.server`.
- Done: 80 lobby sprites, 45 custom sprites (hero + 21 NPCs x 2 frames) from `converter/make_custom.py`.
- Done: 30 building/prop/tile sprites from `converter/make_buildings.py` (houses, townhall, bank, gatehouse, stalls, fountain, trees, tiles). All uploaded, ids in asset_ids.json, Sprites.lua regenerated (unity2roblox merges every `custom/manifest*.json`).
- Total uploaded this project: 155 ids. Every sprite used by Lobby.lua has an id (checked).
- Sprites in Lobby.lua that may have no pixels/ids: `npc01_0` (banker) is from the first 80; unused old diorama names were removed.

## How to run
```
cd converter
uv run --python 3.12 make_custom.py        # hero + NPC frames
uv run --python 3.12 make_buildings.py     # buildings, props, tiles
uv run --python 3.12 unity2roblox.py init  # copy runtime -> place/src (also rooms/enemies/prefabs subcommands)
python studio_manifest.py                  # place/.cache/manifest.json for pushing into open Studio
tools/rojo/rojo.exe build place/default.project.json -o SoulKnightRBX.rbxl
```
Studio push without the Rojo plugin: serve `place/.cache` with `python -m http.server 8766`, then in Studio `execute_luau` fetch `manifest.json` with `HttpService:GetAsync` and write each `Source`.

## Known gaps / next
1. Walk the city in Play: check collision against walls and buildings, door prompts, Floor 1 gate, and sprite scale versus the hero (hero 34x38 px, doors 44px). Art weak spots: tiles have no road/grass edge transitions, trees are plain blobs, gatehouse is 138px tall.
2. Floor 1 is still the 3D-cube Soul Knight room port. It needs the same 2D treatment later (tiles from objects1/objects2 sheets, enemy sprites).
3. Service NPCs only talk. Real systems (bank, market, stables, base plots) are not built.
4. Camera is a Scriptable custom camera. Roblox best practice would be the Character Controller Library, and the orthographic camera is beta only.
5. IP: assets are ripped Soul Knight art, NPC sprites kept from it. Fine for private prototyping, replace before publishing.

## Processes started by me (stop by PID when done)
rojo serve (PID 11056, port 34872), http.server 8765 (sprites), 8766 (.cache), 8767 (assets, started this session). Not killed yet.

## Safety notes
Only SoulKnightRBX.rbxl is touched in Studio. `~/.claude.json` has the `Roblox_Studio` MCP entry.


## Task: lighting / layout / life pass
- Grade and brightness reduced; hard-edged pixel ground shadows on buildings, stalls and fountain; hero now has a ground shadow (HeroSprite).
- Fountain is real 3D (octagon stone basin, `tile_water` texture, pillar, bowl). Well moved to (-112,60).
- Door decals scaled to wall height; building collision buffers tightened.
- Filler pass in LobbyService packs houses around the streets (about 21 more), facing the nearest road. Skips plaza and main roads.
- 6 extra villagers walk along the streets (19 NPCs total).
- Trees are tagged `Occluder` and fade to 40 percent when they hide the hero (BuildingFade).
- Camera lowered (CAM_BASE 0,34,40) for a more side-on Albion read.
- New asset: tile_water (rbxassetid://108372720228346).
- Not verified: pathfinding on the new layout, each filler house from every side, hero collision against buffers.


## Repo note (GitHub upload)
- Public repo contains code, converter, runtime scripts, built .rbxl and asset_ids.json only.
- Excluded on purpose: place/assets/sprites and custom/npcx_* (sprites ripped from Soul Knight, Chillyroom). Regenerate them with the converter from the local Unity export (ExportedProject): `uv run --python 3.12 unity2roblox.py init` then `enemies --level 1/a`, `make_custom.py`.
- The uploaded Roblox image ids in place/assets/asset_ids.json belong to the owner's Roblox account.
- Latest local changes: sprite cards now T=0.93 (T=1 cards were drawn under ground), flat curbs, weather (Weather.client.lua), light influence 0.75 on sprites (built, not yet pushed to Studio).
- In flight when this was written: art agent writing converter/make_textures3.py (Albion-style ground/clutter), bug-tester agent report pending.


## Latest pass (richer city)
- make_textures3.py (agent): 7 ground tiles, 19 props, 5 fx; ids uploaded. Used: tile_grass_rich, tile_cobble_a/b, props/patches via the "street dressing" block in LobbyService (lamp posts, ~60 clutter, 90 ground patches, campfires, statue). tile_flag_warm looked wrong on the plaza (scale pattern), plaza still uses tile_plaza.
- Walls, corner towers and gate structures are grouped Models tagged Building, so they fade when the camera is outside (fixes E/S gate camera occlusion).
- Gem Trader now uses the merchant sprite (mystery sprite was 3x oversized).
- Sprite lighting: SurfaceGui LightInfluence 0.75 on sprite cards.
- Bug tester (partial) open items: buffers make some corner houses reachable only from 9 studs out; market stalls have no door part (fine); west stalls stand on grass beside the road; reddish strip on W road edge near (-99,13) unconfirmed.


## Ground rendering fix (important)
- Sprite cards (T=0.93 SurfaceGui parts) were drawn UNDER ground/road SurfaceGuis depending on distance sort. Fix: ground (`flat()` in LobbyService) is now an opaque `Texture` on the part using 4x nearest-upscaled tiles (`*_x4`, made by converter/make_ground4.py, ids in asset_ids.json). AlwaysOnTop and ZOffset did NOT help; opaque ground did.
- Roads tinted (150,150,168) so lit cobble stays grey.
- Still open: mounts near stables, full playtest of every building/corner house, buffers blocking some corner houses.
