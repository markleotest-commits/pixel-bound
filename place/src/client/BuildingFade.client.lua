-- Albion-style see-through: any building (tagged "Building") that stands between the camera and the player fades out,
-- so the hero and NPCs never vanish behind walls and roofs.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local cam = workspace.CurrentCamera
local player = Players.LocalPlayer
local FADE = 0.72

local entries = {} -- model -> {parts, images, alpha, cf, size}

local function register(model)
	if entries[model] then
		return
	end
	local parts, images = {}, {}
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		elseif d:IsA("ImageLabel") then
			table.insert(images, d)
		end
	end
	local cf, size = model:GetBoundingBox()
	entries[model] = { parts = parts, images = images, alpha = 0, cf = cf, size = size + Vector3.new(2, 0, 2) }
end

local function unregister(model)
	entries[model] = nil
end

CollectionService:GetInstanceAddedSignal("Building"):Connect(function(m)
	task.delay(1, register, m) -- let the server finish parenting parts
end)
CollectionService:GetInstanceRemovedSignal("Building"):Connect(unregister)
for _, m in ipairs(CollectionService:GetTagged("Building")) do
	task.delay(1, register, m)
end

-- does the segment a->b cross the oriented box?
local function crosses(cf, size, a, b)
	local la, lb = cf:PointToObjectSpace(a), cf:PointToObjectSpace(b)
	local d = lb - la
	local half = size / 2
	local t0, t1 = 0, 1
	for _, axis in ipairs({ "X", "Y", "Z" }) do
		local o, dd, h = la[axis], d[axis], half[axis]
		if math.abs(dd) < 1e-6 then
			if o < -h or o > h then
				return false
			end
		else
			local ta, tb = (-h - o) / dd, (h - o) / dd
			if ta > tb then
				ta, tb = tb, ta
			end
			t0, t1 = math.max(t0, ta), math.min(t1, tb)
			if t0 > t1 then
				return false
			end
		end
	end
	return true
end

-- single cards (trees) turn half transparent when they hide the hero
local occ = {} -- part -> {images, alpha}
local function regOcc(p)
	if occ[p] then
		return
	end
	local imgs = {}
	for _, d in ipairs(p:GetDescendants()) do
		if d:IsA("ImageLabel") then
			table.insert(imgs, d)
		end
	end
	occ[p] = { images = imgs, alpha = 0 }
end
CollectionService:GetInstanceAddedSignal("Occluder"):Connect(function(p)
	task.delay(1, regOcc, p)
end)
for _, p in ipairs(CollectionService:GetTagged("Occluder")) do
	task.delay(1, regOcc, p)
end

RunService.RenderStepped:Connect(function(dt)
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hrp then
		return
	end
	local camPos = cam.CFrame.Position
	local target = hrp.Position + Vector3.new(0, 4, 0)
	local seg = target - camPos
	local segLen2 = seg:Dot(seg)
	for part, o in pairs(occ) do
		if not part.Parent then
			occ[part] = nil
		else
			local t = math.clamp((part.Position - camPos):Dot(seg) / segLen2, 0, 1)
			local near = camPos + seg * t
			local want = (t < 0.98 and (near - part.Position).Magnitude < part.Size.X * 0.55) and 0.6 or 0
			if math.abs(want - o.alpha) > 0.001 then
				o.alpha += (want - o.alpha) * math.clamp(dt * 8, 0, 1)
				for _, i in ipairs(o.images) do
					i.ImageTransparency = o.alpha
				end
			end
		end
	end
	for model, e in pairs(entries) do
		if not model.Parent then
			entries[model] = nil
		else
			local inside = math.abs(hrp.Position.X - e.cf.Position.X) < e.size.X / 2 and math.abs(hrp.Position.Z - e.cf.Position.Z) < e.size.Z / 2
			local want = (not inside and crosses(e.cf, e.size, camPos, target)) and FADE or 0
			if inside then
				want = FADE
			end
			if math.abs(want - e.alpha) > 0.001 then
				e.alpha += (want - e.alpha) * math.clamp(dt * 8, 0, 1)
				for _, p in ipairs(e.parts) do
					p.LocalTransparencyModifier = e.alpha
				end
				for _, i in ipairs(e.images) do
					i.ImageTransparency = e.alpha
				end
			end
		end
	end
end)
