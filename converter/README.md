# unity2roblox

AssetRipper Unity export -> Rojo project for Roblox Studio. Needs `uv` and Python 3.12 (`uv run` handles deps).

```
uv run --python 3.12 unity2roblox.py init                                   # copy Luau runtime into ../place
uv run --python 3.12 unity2roblox.py rooms                                  # patterntemplate/r1_*.json -> Rooms/*.lua + Elements.lua
uv run --python 3.12 unity2roblox.py enemies --level 1/a                    # enemy prefabs -> Enemies.lua
uv run --python 3.12 unity2roblox.py prefabs --dir level/1/a/levelobject/roombase --name Floor1Tiles
uv run --python 3.12 unity2roblox.py prefabs --dir rgprefab/levelobject/hall --name Hall   # living room props + NPCs
```

Defaults: `--project ../../ExportedProject`, `--out ../place`. Sprite PNGs accumulate in `place/assets/sprites`
across commands; `Sprites.lua` is regenerated each run.

## Run it
1. `rojo serve` in `place/` (or `rojo build -o game.rbxl`), connect from Studio.
2. Sprites render as colored placeholders until uploaded. Upload `assets/sprites/*.png` as **Images** in Creator Hub,
   put `{"objects2_31": "rbxassetid://123", ...}` in `assets/asset_ids.json`, re-run any command.
3. Play: spawn in the living room, use the purple pad prompt to enter floor 1. Click to shoot.

## Known gaps
- Unity scripts were not decompiled, so all gameplay (enemy AI, weapons, boss) is new Luau, not ported.
- The hub scene is not in the export; `shared/Lobby.lua` is a hand-placed layout.
- `box_color` is not in the forest element library, so it falls back to `box`.
- Animations, shaders, nested prefab instances are not converted.
- Untested in Studio.
