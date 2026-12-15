-- Freeport-style walled city core. Everything is flat pixel art: sprite cards that face the camera,
-- textured solid walls (3D collision, 2D texture) and invisible blockers so nobody can clip through.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")
local Lighting = game:GetService("Lighting")
local StarterPlayer = game:GetService("StarterPlayer")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local World = require(Shared.World)
local RoomBuilder = require(Shared.RoomBuilder)
local Billboard = require(Shared.Billboard)
local Sprites = require(Shared.Sprites)
local L = require(Shared.Lobby)

local PX, R = Config.PX, L.half

-- 2D game: no jumping; warm daylight, soft haze so the map edge fades into grass instead of sky
StarterPlayer.CharacterUseJumpPower = true
StarterPlayer.CharacterJumpPower = 0
Lighting.ClockTime = 13
Lighting.Brightness = 1.4
Lighting.GlobalShadows = false
Lighting.Ambient = Color3.fromRGB(150, 142, 130)
Lighting.OutdoorAmbient = Color3.fromRGB(165, 158, 145)
Lighting.ColorShift_Top = Color3.fromRGB(255, 240, 210)
Lighting.FogColor = Color3.fromRGB(150, 182, 130)
Lighting.FogStart = 260
Lighting.FogEnd = 620
local cc = Lighting:FindFirstChild("CityGrade") or Instance.new("ColorCorrectionEffect")
cc.Name = "CityGrade"
cc.Brightness = -0.07
cc.Saturation = -0.04
cc.Contrast = 0.14
cc.TintColor = Color3.fromRGB(255, 240, 220)
cc.Parent = Lighting

local city = Instance.new("Model")
city.Name = "Lobby"
city.Parent = workspace

local function part(name, size, cf, color, transparency, collide)
	return RoomBuilder.part(city, name, size, cf, color or Color3.new(1, 1, 1), transparency or 0, collide)
end

-- 2D texture on one face of a solid part; each sprite pixel maps to one canvas pixel
local function tileFace(p, face, tile, tint)
	local image = RoomBuilder.imageOf(tile)
	if not image then
		return false
	end
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.LightInfluence = 0
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 1 / PX
	sg.Parent = p
	local il = Instance.new("ImageLabel")
	il.Size = UDim2.fromScale(1, 1)
	il.BackgroundTransparency = 1
	il.Image = image
	il.ScaleType = Enum.ScaleType.Tile
	local s = Sprites[tile]
	il.TileSize = UDim2.fromOffset(s and s.size and s.size[1] or 32, s and s.size and s.size[2] or 32)
	il.ResampleMode = Enum.ResamplerMode.Pixelated
	if tint then
		il.ImageColor3 = tint
	end
	il.Parent = sg
	return true
end

local function flat(name, cx, cz, w, d, top, color, tile, tint)
	local p = part(name, Vector3.new(w, 0.2, d), CFrame.new(cx, top - 0.1, cz), color, 0, false)
	-- ground is an opaque Texture (not a SurfaceGui) so sprite cards always draw on top of it
	local image = RoomBuilder.imageOf(tile .. "_x4")
	local s = Sprites[tile]
	if image and s and s.size then
		p.Color = Color3.new(1, 1, 1)
		local tx = Instance.new("Texture")
		tx.Texture = image
		tx.Face = Enum.NormalId.Top
		tx.StudsPerTileU = s.size[1] * PX
		tx.StudsPerTileV = s.size[2] * PX
		tx.Color3 = tint or Color3.new(1, 1, 1)
		tx.Parent = p
	else
		tileFace(p, Enum.NormalId.Top, tile, tint)
	end
	return p
end

local function cardGui(p, face, image, onTop)
	local sg = Instance.new("SurfaceGui")
	sg.AlwaysOnTop = onTop or false
	sg.Face = face
	sg.LightInfluence = (face == Enum.NormalId.Back) and 0.75 or 0
	sg.Parent = p
	local il = Instance.new("ImageLabel")
	il.Size = UDim2.fromScale(1, 1)
	il.BackgroundTransparency = 1
	il.Image = image
	il.ResampleMode = Enum.ResamplerMode.Pixelated
	il.Parent = sg
	return il
end

local animated = {} -- {label, images, period}

-- sprite card standing at (x, z); returns card, width, height
local function sprite(name, x, z, frames2, y, onTop)
	local image, s = RoomBuilder.imageOf(name)
	local w, h = 8, 8
	if s and s.size then
		w, h = s.size[1] * PX, s.size[2] * PX
	end
	local p = part(name, Vector3.new(w, h, 0.2), Billboard.cframe(Vector3.new(x, y or 0.2, z), h), Color3.fromRGB(128, 128, 128), image and 0.93 or 0, false)
	p.CanQuery = false
	if image then
		local il = cardGui(p, Enum.NormalId.Back, image, onTop)
		if frames2 then
			local img2 = RoomBuilder.imageOf(frames2)
			if img2 then
				table.insert(animated, { label = il, images = { image, img2 }, period = 0.45, i = 1, t = 0 })
			end
		end
	else
		warn("Lobby: no image for sprite " .. name)
	end
	return p, w, h
end

local function shadow(x, z, w)
	local image = RoomBuilder.imageOf("shadow3")
	local p = part("Shadow", Vector3.new(w * 0.9, 0.05, math.max(w * 0.32, 1.4)), CFrame.new(x, 0.3, z) * CFrame.Angles(0, Config.CAM_YAW, 0),
		Color3.new(0, 0, 0), image and 1 or 0.65, false)
	p.CanQuery = false
	if image then
		cardGui(p, Enum.NormalId.Top, image)
	end
	return p
end

local function blocker(x, z, w, d)
	local p = part("Blocker", Vector3.new(w, 16, d), CFrame.new(x, 8, z - d / 2), nil, 1, true)
	p.CanQuery = false
	return p
end

local function label(text, x, z, h)
	local anchor = part("Label", Vector3.new(0.2, 0.2, 0.2), CFrame.new(Billboard.top(Vector3.new(x, 0.2, z), h) + Vector3.new(0, 1, 0)), nil, 1, false)
	anchor.CanQuery = false
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(240, 26)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 170
	bb.Parent = anchor
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.Font = Enum.Font.Arcade
	t.TextSize = 15
	t.TextColor3 = Color3.fromRGB(255, 232, 150)
	t.TextStrokeTransparency = 0
	t.Text = text
	t.Parent = bb
end

local function bubble(adornee, offset, text)
	local old = adornee:FindFirstChild("Bubble")
	if old then
		old:Destroy()
	end
	local bb = Instance.new("BillboardGui")
	bb.Name = "Bubble"
	bb.Size = UDim2.fromOffset(260, 70)
	bb.StudsOffsetWorldSpace = offset
	bb.AlwaysOnTop = true
	bb.Parent = adornee
	local f = Instance.new("Frame")
	f.Size = UDim2.fromScale(1, 1)
	f.BackgroundColor3 = Color3.fromRGB(24, 26, 40)
	f.BorderSizePixel = 0
	f.Parent = bb
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(240, 220, 140)
	stroke.Thickness = 2
	stroke.Parent = f
	local t = Instance.new("TextLabel")
	t.Size = UDim2.new(1, -12, 1, -8)
	t.Position = UDim2.fromOffset(6, 4)
	t.BackgroundTransparency = 1
	t.TextColor3 = Color3.new(1, 1, 1)
	t.TextWrapped = true
	t.Font = Enum.Font.Arcade
	t.TextSize = 15
	t.Text = text
	t.Parent = f
	Debris:AddItem(bb, 4.5)
end

local function prompt(parent, action, object, hold, fn)
	local pp = Instance.new("ProximityPrompt")
	pp.ActionText = action
	pp.ObjectText = object
	pp.HoldDuration = hold or 0
	pp.MaxActivationDistance = 14
	pp.RequiresLineOfSight = false
	pp.Parent = parent
	pp.Triggered:Connect(fn)
	return pp
end

---------------------------------------------------------------- ground
local E = R + 90
local far = part("FarGround", Vector3.new(2400, 6, 2400), CFrame.new(0, -3.3, 0), Color3.fromRGB(86, 120, 70), 0, true)
far.Material = Enum.Material.SmoothPlastic
local floor = part("SolidGround", Vector3.new(E * 2, 6, E * 2), CFrame.new(0, -3.1, 0), Color3.fromRGB(86, 120, 70), 1, true)
floor.CanQuery = true
flat("Grass", 0, 0, E * 2, E * 2, 0, Color3.fromRGB(86, 120, 70), "tile_grass_rich", Color3.fromRGB(205, 215, 190))
flat("Courtyard", 0, 0, R * 2, R * 2, 0.04, Color3.fromRGB(120, 140, 90), "tile_grass_rich", Color3.fromRGB(205, 215, 190))
local rw, rr = L.roadW, L.ring
flat("RoadNS", 0, 0, rw, R * 2, 0.09, Color3.fromRGB(128, 126, 120), "tile_cobble_a", Color3.fromRGB(150, 150, 168))
flat("RoadEW", 0, 0, R * 2, rw, 0.10, Color3.fromRGB(128, 126, 120), "tile_cobble_a", Color3.fromRGB(150, 150, 168))
local rs = (rr + L.ringW / 2) * 2
for _, s in ipairs({ -1, 1 }) do
	flat("RingZ", 0, s * rr, rs, L.ringW, 0.07, Color3.fromRGB(128, 126, 120), "tile_cobble_b", Color3.fromRGB(150, 150, 168))
	flat("RingX", s * rr, 0, L.ringW, rs, 0.06, Color3.fromRGB(128, 126, 120), "tile_cobble_b", Color3.fromRGB(150, 150, 168))
end
flat("Plaza", 0, 0, L.plaza * 2, L.plaza * 2, 0.16, Color3.fromRGB(176, 170, 156), "tile_plaza")
-- curbs along the main roads
for _, sgn in ipairs({ -1, 1 }) do
	for _, arm in ipairs({ -1, 1 }) do
		local mid, len = arm * (L.plaza + R) / 2, R - L.plaza
		local c1 = part("Curb", Vector3.new(len, 0.03, 2.1), CFrame.new(sgn * (rw / 2 + 1), 0.115, mid) * CFrame.Angles(0, math.pi / 2, 0), Color3.new(1, 1, 1), 0, false)
		tileFace(c1, Enum.NormalId.Top, "road_edge")
		local c2 = part("Curb", Vector3.new(len, 0.03, 2.1), CFrame.new(mid, 0.115, sgn * (rw / 2 + 1)), Color3.new(1, 1, 1), 0, false)
		tileFace(c2, Enum.NormalId.Top, "road_edge")
	end
end

local function sz(name)
	local _, sp = RoomBuilder.imageOf(name)
	return (sp and sp.size and sp.size[1] or 16) * PX, (sp and sp.size and sp.size[2] or 16) * PX
end

---------------------------------------------------------------- walls, towers, gates (all solid parts, 2D pixel textures)
local WALL_H, WALL_T = 18, 6
local CREN_H = 14 * PX -- wall_crenel strip height

local function buffer(cf, size)
	local p = part("Buffer", size, cf, nil, 1, true)
	p.CanQuery = false
	return p
end

-- battlement strip along the top of a box face; frame = CFrame at the box centre, faces: list of {localOffset, size, face}
local function crenel(parent, cf, w, y, zoff, faces)
	for _, f in ipairs(faces) do
		local d = RoomBuilder.part(parent, "Crenel", Vector3.new(w, CREN_H, 0.2), cf * CFrame.new(0, y + CREN_H / 2, f * zoff), Color3.new(1, 1, 1), 1, false)
		d.CanQuery = false
		tileFace(d, f > 0 and Enum.NormalId.Back or Enum.NormalId.Front, "wall_crenel")
	end
end

local function stoneBox(name, size, cf, withTop)
	local p = part(name, size, cf, Color3.fromRGB(150, 146, 138), 0, true)
	tileFace(p, Enum.NormalId.Front, "wall_block", Color3.fromRGB(170, 166, 178))
	tileFace(p, Enum.NormalId.Back, "wall_block", Color3.fromRGB(196, 192, 200))
	tileFace(p, Enum.NormalId.Left, "wall_block", Color3.fromRGB(184, 180, 194))
	tileFace(p, Enum.NormalId.Right, "wall_block", Color3.fromRGB(136, 132, 152))
	tileFace(p, Enum.NormalId.Top, "tile_walltop")
	return p
end

-- groups everything created by fn into one fading Model (so walls and towers can go see-through like buildings)
local function grouped(name, fn)
	local before = {}
	for _, c in ipairs(city:GetChildren()) do
		before[c] = true
	end
	fn()
	local m = Instance.new("Model")
	m.Name = name
	for _, c in ipairs(city:GetChildren()) do
		if not before[c] then
			c.Parent = m
		end
	end
	m.Parent = city
	game:GetService("CollectionService"):AddTag(m, "Building")
end

local g, t = L.gateHalf, WALL_T / 2
-- straight wall runs (along x or z), with battlements on both faces
local function wallRun(name, x0, z0, x1, z1)
	local w, d = x1 - x0, z1 - z0
	if w < 0.5 or d < 0.5 then
		return
	end
	local cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
	grouped(name, function()
		stoneBox(name, Vector3.new(w, WALL_H, d), CFrame.new(cx, WALL_H / 2, cz))
		local alongX = w > d
		local cf = CFrame.new(cx, WALL_H, cz) * (alongX and CFrame.new() or CFrame.Angles(0, math.pi / 2, 0))
		crenel(city, cf, alongX and w or d, 0, alongX and d / 2 + 0.1 or w / 2 + 0.1, { 1, -1 })
	end)
end
wallRun("WallN1", -R - t, -R - t, -g - 14, -R + t)
wallRun("WallN2", g + 14, -R - t, R + t, -R + t)
wallRun("WallS1", -R - t, R - t, -g - 14, R + t)
wallRun("WallS2", g + 14, R - t, R + t, R + t)
wallRun("WallW1", -R - t, -R + t, -R + t, -g - 14)
wallRun("WallW2", -R - t, g + 14, -R + t, R - t)
wallRun("WallE1", R - t, -R + t, R + t, -g - 14)
wallRun("WallE2", R - t, g + 14, R + t, R - t)

-- inner collision buffers so the wide sprite cards never poke into the wall
local B = 6
local gb = g + 14
buffer(CFrame.new((-R + gb + 0) / 2 * 0 - (R + gb) / 2, 8, -R + t + B / 2), Vector3.new(R - gb, 16, B))
buffer(CFrame.new((R + gb) / 2, 8, -R + t + B / 2), Vector3.new(R - gb, 16, B))
buffer(CFrame.new(-(R + gb) / 2, 8, R - t - B / 2), Vector3.new(R - gb, 16, B))
buffer(CFrame.new((R + gb) / 2, 8, R - t - B / 2), Vector3.new(R - gb, 16, B))
buffer(CFrame.new(-R + t + B / 2, 8, -(R + gb) / 2), Vector3.new(B, 16, R - gb))
buffer(CFrame.new(-R + t + B / 2, 8, (R + gb) / 2), Vector3.new(B, 16, R - gb))
buffer(CFrame.new(R - t - B / 2, 8, -(R + gb) / 2), Vector3.new(B, 16, R - gb))
buffer(CFrame.new(R - t - B / 2, 8, (R + gb) / 2), Vector3.new(B, 16, R - gb))

-- corner towers
for _, sx in ipairs({ -1, 1 }) do
	for _, sz2 in ipairs({ -1, 1 }) do
		local c = CFrame.new(sx * R, 0, sz2 * R)
		grouped("CornerTowerGroup", function()
			stoneBox("CornerTower", Vector3.new(16, 26, 16), c * CFrame.new(0, 13, 0))
			crenel(city, c * CFrame.new(0, 26, 0), 16, 0, 8.1, { 1, -1 })
			crenel(city, c * CFrame.new(0, 26, 0) * CFrame.Angles(0, math.pi / 2, 0), 16, 0, 8.1, { 1, -1 })
		end)
		buffer(c * CFrame.new(-sx * 5, 8, -sz2 * 5), Vector3.new(26, 16, 26))
	end
end

-- gates: two stone towers, a lintel with a raised portcullis, local +z points into the city
local GATE_FRAME = {
	N = CFrame.new(0, 0, -R), S = CFrame.new(0, 0, R) * CFrame.Angles(0, math.pi, 0),
	W = CFrame.new(-R, 0, 0) * CFrame.Angles(0, math.pi / 2, 0), E = CFrame.new(R, 0, 0) * CFrame.Angles(0, -math.pi / 2, 0),
}
local pw, ph = sz("gate_portcullis")
for _, gate in ipairs(L.gates) do
	local f = GATE_FRAME[gate.side]
	local TH = 34
	grouped("GateStruct_" .. gate.side, function()
	for _, sx in ipairs({ -1, 1 }) do
		local tc = f * CFrame.new(sx * (g + 7), 0, 0)
		stoneBox("GateTower", Vector3.new(14, TH, 14), tc * CFrame.new(0, TH / 2, 0))
		for _, rot in ipairs({ 0, math.pi / 2 }) do
			crenel(city, tc * CFrame.new(0, TH, 0) * CFrame.Angles(0, rot, 0), 14, 0, 7.1, { 1, -1 })
		end
		local aw, ah = sz("win_arch")
		local wimg = RoomBuilder.imageOf("win_arch")
		for _, wy in ipairs({ 14, 24 }) do
			local d = part("TowerWindow", Vector3.new(aw, ah, 0.3), tc * CFrame.new(0, wy, 7.15), Color3.new(1, 1, 1), 1, false)
			d.CanQuery = false
			if wimg then
				cardGui(d, Enum.NormalId.Back, wimg)
			end
		end
		buffer(tc * CFrame.new(0, 8, 4), Vector3.new(16, 16, 20))
	end
	local lint = stoneBox("GateLintel", Vector3.new(g * 2, 10, 10), f * CFrame.new(0, 18 + 5, 0))
	crenel(city, f * CFrame.new(0, 28, 0), g * 2, 0, 5.1, { 1, -1 })
	local pimg = RoomBuilder.imageOf("gate_portcullis")
	for _, sgn in ipairs({ 1, -1 }) do
		local d = part("Portcullis", Vector3.new(g * 2, ph, 0.2), f * CFrame.new(0, 18 - ph / 2, sgn * 0.3), Color3.new(1, 1, 1), 1, false)
		d.CanQuery = false
		if pimg then
			cardGui(d, sgn > 0 and Enum.NormalId.Back or Enum.NormalId.Front, pimg)
		end
	end
	local anchor = part("GateLabelAnchor", Vector3.new(0.2, 0.2, 0.2), f * CFrame.new(0, TH + 5, 0), nil, 1, false)
	anchor.CanQuery = false
	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.fromOffset(280, 26)
	bb.AlwaysOnTop = true
	bb.MaxDistance = 220
	bb.Parent = anchor
	local tl = Instance.new("TextLabel")
	tl.Size = UDim2.fromScale(1, 1)
	tl.BackgroundTransparency = 1
	tl.Font = Enum.Font.Arcade
	tl.TextSize = 15
	tl.TextColor3 = Color3.fromRGB(255, 232, 150)
	tl.TextStrokeTransparency = 0
	tl.Text = gate.name
	tl.Parent = bb

	end)
	-- trigger pad just inside the gate
	local padCF = f * CFrame.new(0, 0.3, 16)
	local pad = part("Gate_" .. gate.side, Vector3.new(14, 0.3, 8), padCF, gate.open and Color3.fromRGB(110, 70, 220) or Color3.fromRGB(90, 90, 100), 0.4, false)
	pad.CanQuery = false
	if gate.open then
		prompt(pad, "Enter Forest", "Floor 1", 0.4, function(player)
			if World.startRun then
				World.startRun(player)
			end
		end)
	else
		prompt(pad, "Look", gate.name, 0, function()
			bubble(pad, Vector3.new(0, 6, 0), "This road is not open yet.")
		end)
	end
end

---------------------------------------------------------------- buildings and props
local CollectionService = game:GetService("CollectionService")

-- part inside a building model
local function bpart(m, name, size, cf, color, transparency, collide)
	return RoomBuilder.part(m, name, size, cf, color or Color3.new(1, 1, 1), transparency or 0, collide)
end

-- decal part: thin box carrying one pixel image (door, window, sign, gable)
local function decal(m, name, image, size, cf, face, tint)
	local d = bpart(m, name, size, cf, Color3.new(1, 1, 1), 1, false)
	d.CanQuery = false
	if image then
		local il = cardGui(d, face, image)
		if tint then
			il.ImageColor3 = tint
		end
	end
	return d
end

local placed = {} -- footprints {x0,x1,z0,z1} of everything solid, used by the filler

-- front-facing frame: local +z looks out of the front, the body extends toward -z
local YAW = { S = 0, N = math.pi, E = math.pi / 2, W = -math.pi / 2 }
local function frameOf(x, z, face)
	return CFrame.new(x, 0, z) * CFrame.Angles(0, YAW[face or "S"], 0)
end

-- shade per face (sun comes from the upper left of the screen): east faces dark, front bright
local SHADE = {
	Back = Color3.fromRGB(255, 255, 255), Left = Color3.fromRGB(222, 216, 226),
	Front = Color3.fromRGB(190, 184, 198), Right = Color3.fromRGB(150, 144, 164),
}

-- hard-edged pixel shadow on the ground, thrown toward +x (screen right) by the height
local function groundShadow(m, x0, x1, z0, z1, height)
	local len = height * 0.55
	local p = part("Shadow", Vector3.new((x1 - x0) + len, 0.05, (z1 - z0) - 0.5), CFrame.new((x0 + x1) / 2 + len / 2, 0.22, (z0 + z1) / 2), Color3.fromRGB(30, 24, 48), 0.55, false)
	p.CanQuery = false
	if m then
		p.Parent = m
	end
	return p
end

-- world AABB of a model's solid body (ignoring buffer + decals) as x0,x1,z0,z1
local function footprint(f, w, d)
	local a, b = f:PointToWorldSpace(Vector3.new(-w / 2, 0, 0)), f:PointToWorldSpace(Vector3.new(w / 2, 0, -d))
	return math.min(a.X, b.X), math.max(a.X, b.X), math.min(a.Z, b.Z), math.max(a.Z, b.Z)
end

-- real 3D building. Every face carries a 2D pixel texture; faces are shaded by direction.
local function house(b)
	local m = Instance.new("Model")
	m.Name = b.name or "House"
	m.Parent = city
	CollectionService:AddTag(m, "Building")
	local w, d, wallH = b.w, b.d, b.h
	local rh = math.clamp(d * 0.34, 5, 9)
	local f = frameOf(b.x, b.z, b.face)
	local cz = -d / 2
	local wallTile = "wall_" .. (b.wall or "plaster")

	-- shading is relative to the WORLD, so pick each local face's world direction
	local function faceTint(localFace)
		local v = ({ Back = Vector3.new(0, 0, 1), Front = Vector3.new(0, 0, -1), Right = Vector3.new(1, 0, 0), Left = Vector3.new(-1, 0, 0) })[localFace]
		local wv = f:VectorToWorldSpace(v)
		if wv.X > 0.5 then return SHADE.Right end
		if wv.X < -0.5 then return SHADE.Left end
		if wv.Z > 0.5 then return SHADE.Back end
		return SHADE.Front
	end

	local body = bpart(m, "Body", Vector3.new(w, wallH, d), f * CFrame.new(0, wallH / 2, cz), Color3.fromRGB(226, 206, 160), 0, true)
	for _, face in ipairs({ "Left", "Right", "Front", "Back" }) do
		tileFace(body, Enum.NormalId[face], wallTile, faceTint(face))
	end
	tileFace(body, Enum.NormalId.Top, wallTile)

	-- collision buffer: wide sprite cards lean back, keep them off the walls
	local buf = bpart(m, "Buffer", Vector3.new(w + 5, 16, d + 6), f * CFrame.new(0, 8, 3 - (d + 6) / 2), nil, 1, true)
	buf.CanQuery = false

	-- door
	local dn = "door_" .. (b.door or "wood")
	local dimg = RoomBuilder.imageOf(dn)
	local dw, dh = sz(dn)
	local dsc = math.min(1.3, (wallH - 2) / dh)
	dw, dh = dw * dsc, dh * dsc
	decal(m, "Door", dimg, Vector3.new(dw, dh, 0.7), f * CFrame.new(0, dh / 2, 0.35), Enum.NormalId.Back)

	-- windows: front (either side of the door) and both sides
	local wn = "win_" .. (b.win or "shutter")
	local wimg = RoomBuilder.imageOf(wn)
	local ww, wh = sz(wn)
	local wy = math.min(wallH * 0.62, wallH - wh / 2 - 1.5)
	local fronts = {}
	if (b.windows or 0) >= 1 then
		local off = math.max(dw / 2 + ww / 2 + 2.5, w * 0.27)
		table.insert(fronts, -off)
		table.insert(fronts, off)
		if (b.windows or 0) >= 3 then
			table.insert(fronts, -off * 1.9)
			table.insert(fronts, off * 1.9)
		end
	end
	for _, fx in ipairs(fronts) do
		if math.abs(fx) < w / 2 - ww / 2 - 1 then
			decal(m, "Window", wimg, Vector3.new(ww, wh, 0.5), f * CFrame.new(fx, wy, 0.25), Enum.NormalId.Back)
		end
	end
	if (b.windows or 0) >= 2 then
		for _, sx in ipairs({ -1, 1 }) do
			for _, fz in ipairs({ 0.3, 0.7 }) do
				local face = sx > 0 and "Right" or "Left"
				decal(m, "SideWindow", wimg, Vector3.new(0.5, wh, ww), f * CFrame.new(sx * (w / 2 + 0.25), wy, -d * fz), Enum.NormalId[face], faceTint(face))
			end
		end
	end

	-- hanging sign next to the door
	if b.icon then
		local sbw, sbh = sz("sign_board")
		local sx = dw / 2 + sbw / 2 + 1.5
		local sy = math.min(dh + 1, wallH - 2)
		decal(m, "SignBoard", RoomBuilder.imageOf("sign_board"), Vector3.new(sbw, sbh, 0.5), f * CFrame.new(sx, sy, 1.6), Enum.NormalId.Back)
		local iw, ih = sz("sign_" .. b.icon)
		decal(m, "SignIcon", RoomBuilder.imageOf("sign_" .. b.icon), Vector3.new(iw, ih, 0.3), f * CFrame.new(sx, sy - 0.2, 1.9), Enum.NormalId.Back)
	end

	-- pitched roof: two slabs meeting at the ridge, overhanging the walls; the far-from-sun slope is darker
	local ov = 1.8
	local half = d / 2
	local ang = math.atan2(rh, half)
	local L = math.sqrt((half + ov) ^ 2 + rh ^ 2) + 0.4
	local roofTile = "roof_" .. (b.roof or "red")
	for _, sgn in ipairs({ 1, -1 }) do
		local slab = bpart(m, "Roof", Vector3.new(w + 3, 0.8, L), f * CFrame.new(0, wallH + rh / 2 + 0.4, cz + sgn * (half / 2 + ov / 2 - 0.2)) * CFrame.Angles(sgn * ang, 0, 0), Color3.fromRGB(190, 64, 54), 0, false)
		local wn2 = f:VectorToWorldSpace(Vector3.new(0, 0, sgn))
		local tint = (wn2.X > 0.5 and Color3.fromRGB(170, 164, 182)) or (wn2.X < -0.5 and Color3.fromRGB(236, 232, 240)) or (wn2.Z > 0.5 and Color3.fromRGB(255, 255, 255)) or Color3.fromRGB(190, 184, 198)
		tileFace(slab, Enum.NormalId.Top, roofTile, tint)
		tileFace(slab, Enum.NormalId.Bottom, roofTile)
	end
	-- gable ends
	local gimg = RoomBuilder.imageOf("gable_" .. (b.gable or "plaster"))
	for _, sx in ipairs({ -1, 1 }) do
		local face = sx > 0 and "Right" or "Left"
		decal(m, "Gable", gimg, Vector3.new(0.4, rh + 0.4, d + 0.4), f * CFrame.new(sx * (w / 2 + 0.05), wallH + rh / 2 + 0.2, cz), Enum.NormalId[face], faceTint(face))
	end

	local x0, x1, z0, z1 = footprint(f, w, d)
	groundShadow(m, x0, x1, z0, z1, wallH + rh)
	table.insert(placed, { x0, x1, z0, z1 })
	return w, wallH + rh, f
end

-- market stall / camp tent: wooden counter, four poles, sloped cloth canopy with a hem, goods on the counter
local function stall(st)
	local m = Instance.new("Model")
	m.Name = st.name or "Stall"
	m.Parent = city
	CollectionService:AddTag(m, "Building")
	local f = frameOf(st.x, st.z, st.face)
	local w, D = st.w or 14, 9
	local counter = bpart(m, "Counter", Vector3.new(w, 4.4, 3), f * CFrame.new(0, 2.2, -1.5), Color3.fromRGB(120, 84, 56), 0, true)
	for _, fc in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right }) do
		tileFace(counter, fc, "wood_counter")
	end
	tileFace(counter, Enum.NormalId.Top, "wood_light")
	for _, px in ipairs({ -w / 2, w / 2 }) do
		for _, pz in ipairs({ -0.3, -D }) do
			local post = bpart(m, "Post", Vector3.new(0.8, 12.5, 0.8), f * CFrame.new(px, 6.25, pz), Color3.fromRGB(110, 78, 52), 0, false)
			post.CanQuery = false
		end
	end
	local cloth = "cloth_" .. (st.cloth or "red")
	local canopy = bpart(m, "Canopy", Vector3.new(w + 3, 0.5, D + 3), f * CFrame.new(0, 12.9, -D / 2 + 0.4) * CFrame.Angles(-0.2, 0, 0), Color3.fromRGB(190, 64, 54), 0, false)
	tileFace(canopy, Enum.NormalId.Top, cloth)
	tileFace(canopy, Enum.NormalId.Bottom, cloth)
	local hem = bpart(m, "Hem", Vector3.new(w + 3, 2.6, 0.2), f * CFrame.new(0, 12.3, (D + 3) / 2 - D / 2 + 0.2), Color3.new(1, 1, 1), 1, false)
	hem.CanQuery = false
	tileFace(hem, Enum.NormalId.Back, "cloth_edge")
	local buf = bpart(m, "Buffer", Vector3.new(w + 4, 16, D + 4), f * CFrame.new(0, 8, -D / 2 + 1.5), nil, 1, true)
	buf.CanQuery = false
	local n = #st.goods
	for i, g in ipairs(st.goods) do
		local gp = f:PointToWorldSpace(Vector3.new((i - (n + 1) / 2) * (w / n) * 0.9, 0, -1.5))
		local card = sprite(g, gp.X, gp.Z, nil, 4.5)
		card.Parent = m
	end
	local mp = f:PointToWorldSpace(Vector3.new(0, 0, -5.5))
	st.mx, st.mz = mp.X, mp.Z
	local x0, x1, z0, z1 = footprint(f, w, D)
	groundShadow(m, x0, x1, z0, z1, 11)
	table.insert(placed, { x0, x1, z0, z1 })
	return m
end

for _, b in ipairs(L.buildings) do
	local w, h, f = house(b)
	if b.name then
		local lp = f:PointToWorldSpace(Vector3.new(0, 0, 0))
		label(b.name, lp.X, lp.Z, h)
	end
	if b.soon then
		local pp = f:PointToWorldSpace(Vector3.new(0, 0, 7))
		local pad = part("Door", Vector3.new(6, 0.3, 4), CFrame.new(pp.X, 0.3, pp.Z), Color3.fromRGB(240, 220, 140), 0.55, false)
		pad.CanQuery = false
		prompt(pad, "Look", b.name or "Building", 0, function()
			bubble(pad, Vector3.new(0, 8, 0), b.soon)
		end)
	end
end
-- 3D fountain: octagon stone basin, raised water with a pixel water texture, pillar and bowl
local function fountain(cx, cz)
	local m = Instance.new("Model")
	m.Name = "Fountain"
	m.Parent = city
	for _, rot in ipairs({ 0, math.pi / 4 }) do
		local rim = bpart(m, "Rim", Vector3.new(26, 2.4, 26), CFrame.new(cx, 1.2, cz) * CFrame.Angles(0, rot, 0), Color3.fromRGB(150, 146, 138), 0, true)
		tileFace(rim, Enum.NormalId.Front, "wall_block", Color3.fromRGB(190, 186, 198))
		tileFace(rim, Enum.NormalId.Back, "wall_block", Color3.fromRGB(196, 192, 200))
		tileFace(rim, Enum.NormalId.Left, "wall_block", Color3.fromRGB(184, 180, 194))
		tileFace(rim, Enum.NormalId.Right, "wall_block", Color3.fromRGB(150, 146, 164))
		tileFace(rim, Enum.NormalId.Top, "tile_walltop")
		local water = bpart(m, "Water", Vector3.new(21, 2.7, 21), CFrame.new(cx, 1.35, cz) * CFrame.Angles(0, rot, 0), Color3.fromRGB(70, 140, 220), 0, false)
		water.CanQuery = false
		tileFace(water, Enum.NormalId.Top, "tile_water")
	end
	local pillar = bpart(m, "Pillar", Vector3.new(3.4, 7, 3.4), CFrame.new(cx, 3.5, cz), Color3.fromRGB(150, 146, 138), 0, true)
	for _, f in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right }) do
		tileFace(pillar, f, "wall_block", Color3.fromRGB(176, 172, 186))
	end
	local bowl = bpart(m, "Bowl", Vector3.new(9, 1, 9), CFrame.new(cx, 7.4, cz), Color3.fromRGB(150, 146, 138), 0, false)
	tileFace(bowl, Enum.NormalId.Top, "tile_water")
	local jet = bpart(m, "Jet", Vector3.new(0.8, 4, 0.8), CFrame.new(cx, 10, cz), Color3.fromRGB(190, 225, 255), 0.3, false)
	jet.Material = Enum.Material.Neon
	jet.CanQuery = false
	local buf = bpart(m, "Buffer", Vector3.new(34, 16, 34), CFrame.new(cx, 8, cz), nil, 1, true)
	buf.CanQuery = false
	groundShadow(m, cx - 13, cx + 13, cz - 13, cz + 13, 9)
	table.insert(placed, { cx - 17, cx + 17, cz - 17, cz + 17 })
end

for _, pr in ipairs(L.props) do
	if pr.s == "prop_fountain" then
		fountain(pr.x, pr.z)
	else
		local card, w, h = sprite(pr.s, pr.x, pr.z, pr.s2)
		shadow(pr.x, pr.z + 0.5, w)
		if pr.s:match("^prop_tree") then
			CollectionService:AddTag(card, "Occluder")
		end
		if pr.block then
			local bs = math.max(pr.block, w * 0.5 + 7)
			local bl = part("Blocker", Vector3.new(bs, 16, bs), CFrame.new(pr.x, 8, pr.z), nil, 1, true)
			bl.CanQuery = false
			table.insert(placed, { pr.x - bs / 2, pr.x + bs / 2, pr.z - bs / 2, pr.z + bs / 2 })
		end
	end
end
for _, st in ipairs(L.stalls or {}) do
	stall(st)
end

-- fill the quarters with houses that face the nearest street, so the city reads dense and lived in
do
	table.insert(placed, { -52, 52, -52, 52, 1 }) -- plaza
	table.insert(placed, { -14, 14, -150, 150, 2 }) -- north/south road
	table.insert(placed, { -150, 150, -14, 14, 2 }) -- east/west road
	local rf = Random.new(11)
	local TYPES = { { 18, 16, 14 }, { 24, 18, 15 }, { 32, 20, 17 }, { 24, 18, 15 } }
	local WALLS = { "plaster", "timber", "timber", "plank", "brick" }
	local ROOFS = { "red", "blue", "teal", "grey", "thatch", "red" }
	local pts = {}
	for gx = -108, 108, 4 do
		for gz = -108, 108, 4 do
			local dist = math.min(math.abs(gx), math.abs(gz))
			table.insert(pts, { gx, gz, dist + rf:NextNumber(0, 10) })
		end
	end
	table.sort(pts, function(a, b2) return a[3] < b2[3] end)
	local made = 0
	for _, pt in ipairs(pts) do
		local x, z = pt[1], pt[2]
		local face
		if math.abs(x) <= math.abs(z) then
			face = x > 0 and "W" or "E"
		else
			face = z > 0 and "N" or "S"
		end
		local ty = TYPES[rf:NextInteger(1, #TYPES)]
		local f = frameOf(x, z, face)
		local x0, x1, z0, z1 = footprint(f, ty[1], ty[2])
		local ok = x0 > -112 and x1 < 112 and z0 > -112 and z1 < 112
		if ok then
			for _, q in ipairs(placed) do
				local mg = q[5] or 3
				if x0 - mg < q[2] and x1 + mg > q[1] and z0 - mg < q[4] and z1 + mg > q[3] then
					ok = false
					break
				end
			end
		end
		if ok then
			local wall = WALLS[rf:NextInteger(1, #WALLS)]
			house({
				face = face, x = x, z = z, w = ty[1], d = ty[2], h = ty[3], wall = wall, roof = ROOFS[rf:NextInteger(1, #ROOFS)],
				door = "wood", gable = (wall == "plank" and "wood") or (wall == "brick" and "stone") or "plaster",
				win = (rf:NextNumber() < 0.5) and "lit" or "shutter", windows = rf:NextInteger(1, 3),
			})
			made += 1
		end
	end
	print("filler houses:", made)
end

-- street dressing: lamp posts, clutter, ground patches, so no corner of the city is empty
do
	local rf = Random.new(77)
	local function free(x, z, r)
		for _, q in ipairs(placed) do
			if x + r > q[1] and x - r < q[2] and z + r > q[3] and z - r < q[4] and not (q[5] and q[5] >= 1) then
				return false
			end
		end
		return true
	end
	local function freeAnywhere(x, z, r)
		for _, q in ipairs(placed) do
			if x + r > q[1] and x - r < q[2] and z + r > q[3] and z - r < q[4] then
				return false
			end
		end
		return true
	end
	-- lamp posts along both main roads
	for t = -132, 132, 24 do
		if math.abs(t) > 56 then
			for _, sd in ipairs({ -15.5, 15.5 }) do
				for _, pos in ipairs({ Vector3.new(sd, 0, t), Vector3.new(t, 0, sd) }) do
					local card, w = sprite("prop_lamppost", pos.X, pos.Z)
					shadow(pos.X, pos.Z + 0.5, w * 0.8)
				end
			end
		end
	end
	-- ground patches (flat decals) first, they sit under everything
	local patches = { "fx_dirtpatch", "fx_grasspatch", "fx_puddle", "fx_crack", "fx_leafpile" }
	for i = 1, 90 do
		local x, z = rf:NextNumber(-112, 112), rf:NextNumber(-112, 112)
		if freeAnywhere(x, z, 6) then
			local name = patches[rf:NextInteger(1, #patches)]
			local image, sp = RoomBuilder.imageOf(name)
			if image then
				local w = (sp and sp.size and sp.size[1] or 24) * PX * 1.6
				local h = (sp and sp.size and sp.size[2] or 10) * PX * 1.6
				local pt = part("Patch", Vector3.new(w, 0.02, h), CFrame.new(x, 0.12, z) * CFrame.Angles(0, Config.CAM_YAW, 0), Color3.new(1, 1, 1), 1, false)
				pt.CanQuery = false
				cardGui(pt, Enum.NormalId.Top, image)
			end
		end
	end
	-- clutter between the buildings
	local clutter = {
		{ "prop_cart", 9 }, { "prop_bench", 6 }, { "prop_haybale", 6 }, { "prop_rocks_a", 5 }, { "prop_rocks_b", 5 }, { "prop_flowerbed", 7 },
		{ "prop_woodpile", 6 }, { "prop_crate_stack", 6 }, { "prop_barrel_stack", 6 }, { "prop_trough", 6 }, { "prop_scarecrow", 5 }, { "prop_tent_small", 9 },
		{ "prop_signboard_big", 6 }, { "prop_hitching_post", 7 }, { "prop_banner_pole", 4 },
	}
	local made = 0
	for i = 1, 400 do
		if made >= 60 then
			break
		end
		local c = clutter[rf:NextInteger(1, #clutter)]
		local x, z = rf:NextNumber(-112, 112), rf:NextNumber(-112, 112)
		if freeAnywhere(x, z, c[2] / 2 + 2) then
			local card, w = sprite(c[1], x, z)
			shadow(x, z + 0.5, w)
			local bs = c[2]
			local bl = part("Blocker", Vector3.new(bs * 0.8, 10, bs * 0.8), CFrame.new(x, 5, z), nil, 1, true)
			bl.CanQuery = false
			table.insert(placed, { x - bs / 2, x + bs / 2, z - bs / 2, z + bs / 2, 0 })
			made += 1
		end
	end
	-- campfires with animated flame, statue and a banner pair on the plaza
	for _, cf in ipairs({ { -40, 62 }, { 96, 60 }, { 100, -70 } }) do
		if freeAnywhere(cf[1], cf[2], 5) then
			local card, w = sprite("prop_campfire", cf[1], cf[2], "prop_campfire_1")
			shadow(cf[1], cf[2] + 0.5, w)
			table.insert(placed, { cf[1] - 4, cf[1] + 4, cf[2] - 4, cf[2] + 4, 0 })
		end
	end
	local st = sprite("prop_statue", 0, -34)
	shadow(0, -33.5, 8)
	print("street dressing:", made)
end

-- forest ring outside the walls
do
	local r = Random.new(7)
	for i = 1, 72 do
		local side = i % 4
		local t = r:NextNumber(-R - 70, R + 70)
		local off = r:NextNumber(R + 18, R + 75)
		local x, z
		if side == 0 then x, z = t, -off elseif side == 1 then x, z = t, off elseif side == 2 then x, z = -off, t else x, z = off, t end
		local gap = math.abs(t) < 22 -- keep the gate roads open
		if not gap then
			local nm = (i % 2 == 0) and "prop_tree_a" or "prop_tree_b"
			local tcard, tw = sprite(nm, x, z)
			CollectionService:AddTag(tcard, "Occluder")
			shadow(x, z + 0.5, tw)
		end
	end
end

---------------------------------------------------------------- npcs
for _, st in ipairs(L.stalls or {}) do
	table.insert(L.npcs, { name = st.name, key = st.key, x = st.mx, z = st.mz, say = st.say })
end
local rng = Random.new()
for _, n in ipairs(L.npcs) do
	local card, w, h = sprite(n.raw or ("npcx_" .. n.key .. "_0"), n.x, n.z, n.key and ("npcx_" .. n.key .. "_1") or nil)
	card.Name = n.name
	local sh = shadow(n.x, n.z + 0.5, w)
	prompt(card, "Talk", n.name, 0, function()
		bubble(card, Billboard.tilt:VectorToWorldSpace(Vector3.new(0, h / 2, 0)) + Vector3.new(0, 3, 0), n.say)
	end)
	if n.wander then
		task.spawn(function()
			local home = Vector3.new(n.x, 0, n.z)
			while card.Parent do
				task.wait(rng:NextNumber(2, 6))
				local goal = home + Vector3.new(n.axis == "z" and 0 or rng:NextNumber(-n.wander, n.wander), 0, n.axis == "x" and 0 or rng:NextNumber(-n.wander, n.wander) * 0.6)
				local cur = Billboard.tilt:VectorToWorldSpace(Vector3.new(0, h / 2, 0))
				local dist = (goal - (card.Position - cur)).Magnitude
				local info = TweenInfo.new(math.max(dist / 5, 0.5), Enum.EasingStyle.Linear)
				TweenService:Create(card, info, { CFrame = Billboard.cframe(Vector3.new(goal.X, 0.2, goal.Z), h) }):Play()
				TweenService:Create(sh, info, { CFrame = CFrame.new(goal.X, 0.3, goal.Z + 0.5) * CFrame.Angles(0, Config.CAM_YAW, 0) }):Play()
			end
		end)
	end
end

task.spawn(function()
	while true do
		task.wait(0.1)
		for _, a in ipairs(animated) do
			a.t += 0.1
			if a.t >= a.period then
				a.t = 0
				a.i = a.i % #a.images + 1
				a.label.Image = a.images[a.i]
			end
		end
	end
end)

---------------------------------------------------------------- spawn
local spawnPos = Vector3.new(L.spawn[1], 0.5, L.spawn[2])
World.lobbySpawn = spawnPos
local sp = Instance.new("SpawnLocation")
sp.Anchored = true
sp.Neutral = true
sp.Duration = 0
sp.Size = Vector3.new(6, 1, 6)
sp.Transparency = 1
sp.CanCollide = false
sp.Position = spawnPos - Vector3.new(0, 0.5, 0)
sp.Parent = city

World.returnToLobby = function(player)
	local char = player.Character
	if char then
		char:PivotTo(CFrame.new(spawnPos + Vector3.new(0, 3, 0)))
	end
end

print(("Freeport core built: %d buildings, %d props, %d npcs"):format(#L.buildings, #L.props, #L.npcs))
