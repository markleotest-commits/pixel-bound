-- Freeport-style city core (Albion-like). Studs; axis-aligned, the camera is yawed 45 degrees so it reads as a diamond.
-- x east, z south, ground top is y = 0. Everything inside `half` is the walled inner city.
--   plaza (stone) in the middle, main roads cross it, a ring road inside the wall, four gatehouses.
--   buildings / props / npcs are placed by their feet position; size comes from the sprite pixels * Config.PX.
return {
	half = 150, -- wall at |x| = |z| = half
	plaza = 48, -- plaza half-size
	roadW = 24, -- main cross roads
	ring = 122, -- ring road centre line
	ringW = 16,
	gateHalf = 12, -- half width of every gate opening
	spawn = { 0, 34 },
	hero = { idle = "hero_idle", walk = { "hero_walk1", "hero_walk2" } },

	gates = {
		{ side = "N", name = "North Gate: Forest (Floor 1)", open = true },
		{ side = "E", name = "East Gate: Highlands" },
		{ side = "S", name = "South Gate: Swamp" },
		{ side = "W", name = "West Gate: Iron Mines" },
	},

	-- real 3D buildings. x,z = centre of the FRONT wall, face = which way the front looks (S=+z, N=-z, E=+x, W=-x),
	-- the body extends backwards. w,d,h in studs (h = wall height).
	-- wall: plaster|timber|brick|block|plank   roof: red|blue|teal|grey|thatch   door: wood|double|barn
	buildings = {
		-- north arm: civic, facing the main road
		{ name = "Town Hall", face = "E", x = -14, z = -82, w = 46, d = 28, h = 22, wall = "block", roof = "red", door = "double", gable = "stone", win = "arch", windows = 3 },
		{ name = "Bank", face = "W", x = 14, z = -76, w = 29, d = 20, h = 18, wall = "block", roof = "teal", door = "double", gable = "stone", win = "arch", windows = 2, icon = "coin" },
		{ name = "Enchanting Library", face = "S", x = -84, z = -62, w = 27, d = 20, h = 20, wall = "brick", roof = "blue", door = "wood", gable = "stone", win = "arch", windows = 2, icon = "book" },
		{ name = "Guild Hall", face = "S", x = 70, z = -62, w = 32, d = 20, h = 18, wall = "timber", roof = "red", door = "wood", gable = "plaster", win = "lit", windows = 3, soon = "Guilds are coming soon." },
		-- west arm: crafts and lodging
		{ name = "Blacksmith & Repair", face = "S", x = -92, z = -14, w = 27, d = 18, h = 15, wall = "brick", roof = "grey", door = "wood", gable = "stone", win = "lit", windows = 1, icon = "anvil" },
		{ name = "Inn & Tavern", face = "N", x = -92, z = 14, w = 29, d = 20, h = 17, wall = "timber", roof = "red", door = "wood", gable = "plaster", win = "lit", windows = 3, icon = "mug" },
		-- east arm end
		{ name = "Black Market", face = "N", x = 112, z = 14, w = 18, d = 16, h = 14, wall = "plank", roof = "grey", door = "wood", gable = "wood", win = "shutter", windows = 1 },
		-- south arm: stables and your plot
		{ name = "Stables", face = "E", x = -14, z = 96, w = 31, d = 20, h = 14, wall = "plank", roof = "thatch", door = "barn", gable = "wood", win = "shutter", windows = 0, icon = "horseshoe" },
		{ name = "Your Base", face = "N", x = -70, z = 66, w = 24, d = 18, h = 15, wall = "plaster", roof = "blue", door = "wood", gable = "plaster", win = "shutter", windows = 2, soon = "Bases are coming soon. This plot will be yours." },
		{ name = "Town Houses", face = "W", x = 14, z = 96, w = 24, d = 18, h = 15, wall = "plaster", roof = "teal", door = "wood", gable = "plaster", win = "lit", windows = 2 },
		-- residential corners
		{ face = "S", x = -104, z = -96, w = 18, d = 16, h = 14, wall = "plaster", roof = "red", door = "wood", gable = "plaster", win = "shutter", windows = 1 },
		{ face = "S", x = 104, z = -96, w = 18, d = 16, h = 14, wall = "timber", roof = "blue", door = "wood", gable = "plaster", win = "lit", windows = 1 },
		{ face = "N", x = -104, z = 96, w = 24, d = 18, h = 15, wall = "timber", roof = "red", door = "wood", gable = "plaster", win = "shutter", windows = 2 },
		{ face = "N", x = 104, z = 96, w = 24, d = 18, h = 15, wall = "plaster", roof = "teal", door = "wood", gable = "plaster", win = "lit", windows = 2 },
	},

	-- market street along the east road + two crafts stalls on the west road. face as for buildings.
	stalls = {
		{ x = 66, z = -15, face = "S", cloth = "red", goods = { "goods_fruit", "goods_bread" }, key = "merchant", name = "Grocer", say = "Fresh fruit and bread. The market opens soon." },
		{ x = 90, z = -15, face = "S", cloth = "purple", goods = { "goods_potions", "goods_books" }, key = "mage", name = "Alchemist", say = "Potions for every ailment. Soon." },
		{ x = 66, z = 15, face = "N", cloth = "green", goods = { "goods_weapons", "goods_armor" }, key = "trainer", name = "Armorer", say = "Steel for the road ahead. Soon." },
		{ x = 90, z = 15, face = "N", cloth = "blue", goods = { "goods_gems", "goods_chest" }, key = "merchant", name = "Gem Trader", say = "Shiny things, honest prices. Mostly." },
		{ x = -62, z = -15, face = "S", cloth = "yellow", goods = { "goods_fish", "goods_sacks" }, key = "cooker", name = "Fishmonger", say = "Caught this morning. Probably." },
		{ x = -62, z = 15, face = "N", cloth = "plain_brown", goods = { "goods_anvil", "goods_lantern" }, key = "v12", name = "Tinker", say = "Odds and ends for the road." },
	},

	props = {
		{ s = "prop_fountain", x = 0, z = 6, block = 12 },
		{ s = "prop_brazier_fire_0", s2 = "prop_brazier_fire_1", x = -40, z = -40, block = 5 },
		{ s = "prop_brazier_fire_0", s2 = "prop_brazier_fire_1", x = 40, z = -40, block = 5 },
		{ s = "prop_brazier_fire_0", s2 = "prop_brazier_fire_1", x = -40, z = 40, block = 5 },
		{ s = "prop_brazier_fire_0", s2 = "prop_brazier_fire_1", x = 40, z = 40, block = 5 },
		{ s = "prop_banner", x = -30, z = -48 },
		{ s = "prop_banner", x = 30, z = -48 },
		{ s = "prop_crate", x = -108, z = -12, block = 6 },
		{ s = "prop_barrel", x = -102, z = -10, block = 5 },
		{ s = "prop_crate", x = 104, z = -10, block = 6 },
		{ s = "prop_well", x = -112, z = 60, block = 8 },
		{ s = "prop_sign", x = -52, z = 14 },
		{ s = "prop_sign", x = 52, z = -14 },
		{ s = "prop_tree_a", x = -136, z = -136, block = 6 },
		{ s = "prop_tree_b", x = 136, z = -136, block = 6 },
		{ s = "prop_tree_a", x = -136, z = 136, block = 6 },
		{ s = "prop_tree_b", x = 136, z = 136, block = 6 },
		{ s = "prop_tree_a", x = -136, z = 70, block = 6 },
		{ s = "prop_tree_b", x = 136, z = 70, block = 6 },
	},

	-- basic: a few guards and the key service folk, nothing crowded
	npcs = {
		{ name = "Gate Guard", key = "guard", x = -16, z = -134, say = "North road leads to the Forest. Floor 1 is through the gate." },
		{ name = "Gate Guard", key = "guard", x = 16, z = -134, say = "Keep your hands off the walls." },
		{ name = "Guide", key = "tutor", x = 10, z = 40, say = "Welcome to Freeport. WASD to walk, E on glowing pads to travel. Click to shoot out there." },
		{ name = "Banker", key = "v07", x = 6, z = -66, say = "Your silver is safe here. The bank opens soon." },
		{ name = "Blacksmith", key = "smith", x = -92, z = -7, say = "I forge and repair. The anvil heats up soon." },
		{ name = "Mount Master", key = "mount", x = -6, z = 90, say = "Mounts carry more and run faster. Stables open soon." },
		{ name = "Villager", key = "v03", x = 28, z = 30, say = "Lovely day for a walk.", wander = 16 },
		{ name = "Villager", key = "v07", x = 0, z = -30, say = "The Forest gate is north.", wander = 28, axis = "z" },
		{ name = "Villager", key = "v09", x = 0, z = 70, say = "Quiet today.", wander = 28, axis = "z" },
		{ name = "Villager", key = "v13", x = 70, z = 0, say = "Mind the market crowd.", wander = 26, axis = "x" },
		{ name = "Villager", key = "v04", x = -70, z = 0, say = "Is that the blacksmith's hammer?", wander = 26, axis = "x" },
		{ name = "Villager", key = "v06", x = 20, z = 20, say = "...", wander = 22 },
		{ name = "Villager", key = "v12", x = -22, z = -22, say = "I forgot what I came for.", wander = 22 },
	},
}
