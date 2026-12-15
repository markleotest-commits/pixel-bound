local CollectionService = game:GetService("CollectionService")

local Config = require(script.Parent.Config)
local Elements = require(script.Parent.Elements)
local Sprites = require(script.Parent.Sprites)

local T = Config.TILE
local M = {}

local PALETTE = {
	wall = Color3.fromRGB(34, 110, 54),
	box = Color3.fromRGB(150, 105, 60),
	box_color = Color3.fromRGB(190, 140, 70),
	cask1 = Color3.fromRGB(190, 60, 60),
	cask2 = Color3.fromRGB(70, 170, 80),
	cask3 = Color3.fromRGB(70, 110, 200),
	sting = Color3.fromRGB(210, 70, 70),
	speed1 = Color3.fromRGB(240, 220, 80),
	speed2 = Color3.fromRGB(130, 130, 255),
	brazier = Color3.fromRGB(240, 140, 40),
	obstacle1 = Color3.fromRGB(120, 120, 120),
	obstacle2 = Color3.fromRGB(110, 110, 130),
	sign = Color3.fromRGB(190, 160, 110),
}
local HEIGHT = { wall = 6, box = 3, box_color = 3, cask1 = 3, cask2 = 3, cask3 = 3, brazier = 4, obstacle1 = 4, obstacle2 = 4, sign = 3 }
local BREAKABLE = { box = true, box_color = true, cask1 = true, cask2 = true, cask3 = true }

local function part(parent, name, size, cf, color, transparency, collide)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Transparency = transparency or 0
	p.CanCollide = collide ~= false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end
M.part = part

function M.imageOf(spriteName)
	local s = spriteName and Sprites[spriteName]
	if s and s.id then
		return (type(s.id) == "number") and ("rbxassetid://" .. s.id) or s.id, s
	end
	return nil, s
end

local function gui(p, face, image)
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.LightInfluence = 0
	sg.AlwaysOnTop = false
	sg.Parent = p
	local il = Instance.new("ImageLabel")
	il.Size = UDim2.fromScale(1, 1)
	il.BackgroundTransparency = 1
	il.Image = image
	il.ResampleMode = Enum.ResamplerMode.Pixelated
	il.Parent = sg
end

-- upright sprite card facing the camera (+Z). `cf` is the bottom-center of the card.
function M.card(parent, spriteName, cf, fallback, scale)
	local image, s = M.imageOf(spriteName)
	local w, h = T, T
	if s and s.size and s.ppu then
		w = s.size[1] / s.ppu * T * (scale or 1)
		h = s.size[2] / s.ppu * T * (scale or 1)
	end
	local p = part(parent, spriteName or "card", Vector3.new(w, h, 0.2), cf * CFrame.new(0, h / 2, 0),
		fallback or Color3.fromRGB(180, 180, 180), image and 1 or 0, false)
	if image then
		gui(p, Enum.NormalId.Back, image)
	end
	return p
end

function M.damage(p, amount)
	local hp = p:GetAttribute("Health")
	if not hp then
		return
	end
	hp -= amount
	if hp <= 0 then
		p:Destroy()
		for _, c in ipairs(p.Parent and p.Parent:GetChildren() or {}) do
			if c:GetAttribute("OwnerBlock") == p:GetAttribute("Uid") then
				c:Destroy()
			end
		end
	else
		p:SetAttribute("Health", hp)
	end
end

local uid = 0

-- room = { size = {w,h}, items = { {id, x, y}, ... } }; origin = Vector3 of the room's min corner
function M.build(parent, room, origin, opts)
	opts = opts or {}
	local w, h = room.size[1], room.size[2]
	local W, H = w * T, h * T
	local WH = Config.WALL_H
	local model = Instance.new("Model")
	model.Name = opts.name or "Room"
	model.Parent = parent
	local function at(x, y, z)
		return origin + Vector3.new(x, y, z)
	end

	part(model, "Floor", Vector3.new(W, 1, H), CFrame.new(at(W / 2, -0.5, H / 2)), Config.FLOOR_COLOR)

	local d0 = (math.floor(h / 2) - 1) * T
	local d1 = d0 + Config.DOOR * T
	local function wall(x0, z0, x1, z1)
		if x1 - x0 < 0.01 or z1 - z0 < 0.01 then
			return
		end
		part(model, "Wall", Vector3.new(x1 - x0, WH, z1 - z0), CFrame.new(at((x0 + x1) / 2, WH / 2, (z0 + z1) / 2)), Config.WALL_COLOR)
	end
	wall(-T, -T, W + T, 0)
	wall(-T, H, W + T, H + T)
	wall(-T, 0, 0, d0)
	wall(-T, d1, 0, H)
	wall(W, 0, W + T, d0)
	wall(W, d1, W + T, H)

	local doors = {}
	for _, side in ipairs({ "west", "east" }) do
		local x0 = (side == "west") and -T or W
		doors[side] = part(model, "Door_" .. side, Vector3.new(T, WH, d1 - d0), CFrame.new(at(x0 + T / 2, WH / 2, (d0 + d1) / 2)),
			Color3.fromRGB(150, 50, 50), 0.6, false)
	end

	for _, it in ipairs(room.items) do
		local id, x, y = it[1], it[2], it[3]
		local el = Elements[id] or Elements.box
		local ew, eh = el.size[1], el.size[2]
		local cx, cz = (x + 0.5) * T, (y + 0.5) * T
		local color = PALETTE[id] or PALETTE.box
		local image = M.imageOf(el.sprite)
		if el.solid then
			local ht = HEIGHT[id] or 3
			local blk = part(model, id, Vector3.new(ew * T, ht, eh * T), CFrame.new(at(cx, ht / 2, cz)), color, image and 1 or 0, true)
			uid += 1
			if image then
				local c = M.card(model, el.sprite, CFrame.new(at(cx, 0, cz + eh * T / 2)), color)
				c:SetAttribute("OwnerBlock", uid)
			end
			if BREAKABLE[id] then
				blk:SetAttribute("Health", 2)
				blk:SetAttribute("Uid", uid)
			end
		else
			local flat = part(model, id, Vector3.new(ew * T, 0.3, eh * T), CFrame.new(at(cx, 0.15, cz)), color, 0, false)
			if image then
				gui(flat, Enum.NormalId.Top, image)
			end
			if id == "sting" then
				CollectionService:AddTag(flat, "Sting")
				flat:SetAttribute("Damage", 6)
			elseif id == "speed1" or id == "speed2" then
				CollectionService:AddTag(flat, "SpeedPad")
				flat:SetAttribute("Mult", id == "speed1" and 1.6 or 0.5)
			end
		end
	end

	return {
		model = model,
		doors = doors,
		origin = origin,
		min = at(0, 0, 0),
		max = at(W, 0, H),
		center = at(W / 2, 3, H / 2),
		doorZ = at(0, 0, (d0 + d1) / 2).Z,
	}
end

return M
