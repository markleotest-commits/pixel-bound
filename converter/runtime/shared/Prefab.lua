-- spawns a converted unity prefab tree (Prefabs/*.lua) as sprite cards + blockers
local RoomBuilder = require(script.Parent.RoomBuilder)
local Config = require(script.Parent.Config)
local T = Config.TILE

local M = {}

local function hashColor(s)
	local h = 0
	for i = 1, #s do
		h = (h * 31 + s:byte(i)) % 997
	end
	return Color3.fromHSV((h % 360) / 360, 0.35, 0.85)
end

-- node: tree table, base: Vector3 (ground position), returns list of created instances
function M.spawn(parent, node, base, offset, solid)
	offset = offset or Vector2.new(0, 0)
	local made = {}
	local function walk(n, ox, oy, sx, sy)
		local px, py = ox + n.pos[1] * sx, oy + n.pos[2] * sy
		local nsx, nsy = sx * n.scale[1], sy * n.scale[2]
		if n.active ~= false then
			if n.sprite then
				-- unity +y is up/away in the top-down room; we stand sprites upright, so y adds height-order only
				local cf = CFrame.new(base + Vector3.new(px * T, 0, 0))
				table.insert(made, RoomBuilder.card(parent, n.sprite, cf, hashColor(n.name), math.abs(nsx)))
			end
			if solid then
				for _, c in ipairs(n.colliders) do
					if not c.trigger then
						local sz = Vector3.new(math.max(c.size[1] * math.abs(nsx) * T, 0.5), 4, math.max(c.size[2] * math.abs(nsy) * T, 0.5))
						local p = RoomBuilder.part(parent, n.name .. "_col", sz, CFrame.new(base + Vector3.new((px + c.offset[1]) * T, 2, 0)),
							Color3.new(1, 1, 1), 1, true)
						table.insert(made, p)
					end
				end
			end
		end
		for _, k in ipairs(n.children) do
			walk(k, px, py, nsx, nsy)
		end
	end
	walk(node, offset.X, offset.Y, 1, 1)
	return made
end

return M
