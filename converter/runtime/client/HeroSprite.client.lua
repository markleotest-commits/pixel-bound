-- replaces every player's 3D avatar with the pixel hero (client side only).
-- The card always matches the camera rotation, so it stays a perfect flat 2D sprite.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Layout = require(Shared.Lobby)
local Sprites = require(Shared.Sprites)

local hero = Layout.hero
local function frame(name)
	local s = Sprites[name]
	return s and s.id, s and s.size
end

local idleImg, size = frame(hero.idle)
local walkImgs = {}
for _, n in ipairs(hero.walk) do
	walkImgs[#walkImgs + 1] = (frame(n))
end
local W = (size and size[1] or 32) * Config.PX
local H = (size and size[2] or 37) * Config.PX

local cam = workspace.CurrentCamera
local cards = {} -- player -> {part, label, t}

local folder = Instance.new("Folder")
folder.Name = "HeroSprites"
folder.Parent = workspace

local function makeCard()
	local p = Instance.new("Part")
	p.Name = "HeroCard"
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Size = Vector3.new(W, H, 0.1)
	p.Transparency = idleImg and 0.93 or 0
	p.Color = Color3.fromRGB(128, 128, 128)
	p.Parent = folder
	local il
	if idleImg then
		local sg = Instance.new("SurfaceGui")
		sg.Face = Enum.NormalId.Back
		sg.LightInfluence = 0.75
		sg.Parent = p
		il = Instance.new("ImageLabel")
		il.Size = UDim2.fromScale(1, 1)
		il.BackgroundTransparency = 1
		il.Image = idleImg
		il.ResampleMode = Enum.ResamplerMode.Pixelated
		il.Parent = sg
	end
	local sh = Instance.new("Part")
	sh.Name = "HeroShadow"
	sh.Anchored = true
	sh.CanCollide = false
	sh.CanQuery = false
	sh.CanTouch = false
	sh.Size = Vector3.new(W * 0.9, 0.05, W * 0.38)
	sh.Color = Color3.fromRGB(20, 16, 36)
	sh.Transparency = 0.45
	sh.Parent = folder
	local shImg = Sprites.shadow3 and Sprites.shadow3.id
	if shImg then
		sh.Transparency = 1
		local sg2 = Instance.new("SurfaceGui")
		sg2.Face = Enum.NormalId.Top
		sg2.LightInfluence = 0
		sg2.Parent = sh
		local sl = Instance.new("ImageLabel")
		sl.Size = UDim2.fromScale(1, 1)
		sl.BackgroundTransparency = 1
		sl.Image = shImg
		sl.ResampleMode = Enum.ResamplerMode.Pixelated
		sl.Parent = sg2
	end
	return { part = p, label = il, t = 0, flip = false, shadow = sh }
end

RunService.RenderStepped:Connect(function(dt)
	local rot = cam.CFrame.Rotation
	for _, pl in ipairs(Players:GetPlayers()) do
		local char = pl.Character
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		if hrp then
			for _, d in ipairs(char:GetDescendants()) do
				if d:IsA("BasePart") then
					d.LocalTransparencyModifier = 1
				end
			end
			local c = cards[pl]
			if not c or not c.part.Parent then
				c = makeCard()
				cards[pl] = c
			end
			local vel = hrp.AssemblyLinearVelocity
			local flat = Vector3.new(vel.X, 0, vel.Z)
			local moving = flat.Magnitude > 2
			if c.label then
				if moving then
					c.t += dt
					local i = (math.floor(c.t * 7) % #walkImgs) + 1
					c.label.Image = walkImgs[i] or idleImg
					local side = flat:Dot(cam.CFrame.RightVector)
					if math.abs(side) > 1 then
						c.flip = side < 0
					end
				else
					c.t = 0
					c.label.Image = idleImg
				end
				c.label.Size = UDim2.new(c.flip and -1 or 1, 0, 1, 0)
				c.label.Position = UDim2.fromScale(c.flip and 1 or 0, 0)
			end
			local feet = Vector3.new(hrp.Position.X, 0.2 + (moving and math.abs(math.sin(c.t * 14)) * 0.5 or 0), hrp.Position.Z)
			c.part.CFrame = CFrame.new(feet) * rot * CFrame.new(0, H / 2, 0)
			c.shadow.CFrame = CFrame.new(hrp.Position.X, 0.3, hrp.Position.Z + 0.4) * CFrame.Angles(0, Config.CAM_YAW, 0)
		elseif cards[pl] then
			cards[pl].part:Destroy()
			cards[pl].shadow:Destroy()
			cards[pl] = nil
		end
	end
end)

Players.PlayerRemoving:Connect(function(pl)
	if cards[pl] then
		cards[pl].part:Destroy()
		cards[pl].shadow:Destroy()
		cards[pl] = nil
	end
end)
