local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Debris = game:GetService("Debris")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local RoomBuilder = require(Shared.RoomBuilder)

local shoot = Instance.new("RemoteEvent")
shoot.Name = "Shoot"
shoot.Parent = ReplicatedStorage

local RANGE, DAMAGE, COOLDOWN = 70, 10, 0.25
local last = {}

shoot.OnServerEvent:Connect(function(player, aim)
	if typeof(aim) ~= "Vector3" then
		return
	end
	local now = os.clock()
	if now - (last[player] or 0) < COOLDOWN then
		return
	end
	last[player] = now
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not hrp then
		return
	end
	local origin = Vector3.new(hrp.Position.X, 1.6, hrp.Position.Z) -- enemy cubes sit low
	local dir = Vector3.new(aim.X - origin.X, 0, aim.Z - origin.Z)
	if dir.Magnitude < 0.1 then
		return
	end
	dir = dir.Unit * RANGE

	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { char }
	params.FilterType = Enum.RaycastFilterType.Exclude
	local hit = workspace:Raycast(origin, dir, params)
	local finish = hit and hit.Position or (origin + dir)
	if hit then
		local hum = hit.Instance.Parent and hit.Instance.Parent:FindFirstChildOfClass("Humanoid")
		if hum and not Players:GetPlayerFromCharacter(hit.Instance.Parent) then
			hum:TakeDamage(DAMAGE)
		else
			RoomBuilder.damage(hit.Instance, 1)
		end
	end

	local len = (finish - origin).Magnitude
	local tracer = RoomBuilder.part(workspace, "Tracer", Vector3.new(0.2, 0.2, len), CFrame.lookAt(origin, finish) * CFrame.new(0, 0, -len / 2),
		Color3.fromRGB(255, 230, 120), 0.2, false)
	tracer.Material = Enum.Material.Neon
	Debris:AddItem(tracer, 0.08)
end)

Players.PlayerRemoving:Connect(function(p)
	last[p] = nil
end)
