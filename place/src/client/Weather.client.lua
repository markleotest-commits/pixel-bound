-- pixel weather: drifting fog, falling leaves, dust motes. Client side only, follows the player, lobby only.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Sprites = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Sprites"))

local function id(n)
	return Sprites[n] and Sprites[n].id or ""
end

local function emitterPart(name, size, y)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Transparency = 1
	p.Size = size
	p.Parent = workspace
	return p, y
end

local function emitter(parent, tex, rate, life, size, speed, color, transp, accel)
	local e = Instance.new("ParticleEmitter")
	e.Texture = tex
	e.Rate = rate
	e.Lifetime = NumberRange.new(life[1], life[2])
	e.Size = NumberSequence.new(size)
	e.Speed = NumberRange.new(speed[1], speed[2])
	e.SpreadAngle = Vector2.new(180, 180)
	e.Color = ColorSequence.new(color)
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, transp), NumberSequenceKeypoint.new(0.8, transp), NumberSequenceKeypoint.new(1, 1) })
	e.LightEmission = 0
	e.LightInfluence = 0
	e.Acceleration = accel or Vector3.zero
	e.Rotation = NumberRange.new(0, 0)
	e.RotSpeed = NumberRange.new(0, 0)
	e.Parent = parent
	return e
end

local fogPart = emitterPart("WxFog", Vector3.new(160, 1, 160))
emitter(fogPart, id("fx_fog"), 0.9, { 14, 20 }, 22, { 1.5, 3 }, Color3.fromRGB(235, 238, 248), 0.78, Vector3.new(1.2, 0, 0.6))
local leafPart = emitterPart("WxLeaf", Vector3.new(120, 1, 120))
emitter(leafPart, id("fx_leaf"), 2, { 8, 11 }, 0.5, { 0.5, 1 }, Color3.new(1, 1, 1), 0, Vector3.new(2.2, -2.4, 1.2))
local motePart = emitterPart("WxMote", Vector3.new(100, 8, 100))
emitter(motePart, id("fx_mote"), 4, { 5, 8 }, 0.25, { 0.2, 0.6 }, Color3.new(1, 1, 1), 0.3, Vector3.new(0, 0.4, 0))

RunService.Heartbeat:Connect(function()
	local ch = Players.LocalPlayer.Character
	local hrp = ch and ch:FindFirstChild("HumanoidRootPart")
	if not hrp then
		return
	end
	local on = math.abs(hrp.Position.X) < 400 and math.abs(hrp.Position.Z) < 400
	local p = hrp.Position
	fogPart.CFrame = CFrame.new(p.X - 20, 9, p.Z - 20)
	leafPart.CFrame = CFrame.new(p.X - 25, 22, p.Z - 25)
	motePart.CFrame = CFrame.new(p.X, 6, p.Z)
	for _, part in ipairs({ fogPart, leafPart, motePart }) do
		for _, e in ipairs(part:GetChildren()) do
			if e:IsA("ParticleEmitter") then
				e.Enabled = on
			end
		end
	end
end)
