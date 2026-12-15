local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))

local player = Players.LocalPlayer
local mouse = player:GetMouse()
local shoot = ReplicatedStorage:WaitForChild("Shoot")
local cam = workspace.CurrentCamera

-- no Tab player list
task.spawn(function()
	for _ = 1, 20 do
		if pcall(function() game:GetService("StarterGui"):SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false) end) then
			break
		end
		task.wait(0.5)
	end
end)

-- city (x < DUNGEON_X): fixed diamond view like Albion, sprites face the camera.
-- dungeon floors: steeper top-down with mouse aim.
local TOWN_OFFSET = Config.CAM_OFFSET
local DUNGEON_OFFSET = Vector3.new(0, 46, 30)

local function inTown(hrp)
	return hrp.Position.X < Config.DUNGEON_X
end

local smooth = nil
RunService.RenderStepped:Connect(function(dt)
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hrp then
		return
	end
	cam.CameraType = Enum.CameraType.Scriptable
	local town = inTown(hrp)
	local off = town and TOWN_OFFSET or DUNGEON_OFFSET
	local focus = Vector3.new(hrp.Position.X, 3, hrp.Position.Z)
	local target = focus + off
	smooth = smooth and smooth:Lerp(target, math.clamp(dt * 10, 0, 1)) or target
	cam.CFrame = CFrame.lookAt(smooth, smooth - off)
	local hum = char:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.AutoRotate = false
	end
	if not town then
		local m = mouse.Hit.Position
		local p = hrp.Position
		if (Vector3.new(m.X, p.Y, m.Z) - p).Magnitude > 0.5 then
			hrp.CFrame = CFrame.lookAt(p, Vector3.new(m.X, p.Y, m.Z))
		end
	end
end)

local holding = false
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		holding = true
		task.spawn(function()
			while holding do
				local hrp = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
				if hrp and not inTown(hrp) then
					shoot:FireServer(mouse.Hit.Position)
				end
				task.wait(0.25)
			end
		end)
	end
end)
UserInputService.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		holding = false
	end
end)
