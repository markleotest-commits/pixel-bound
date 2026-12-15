local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local World = require(Shared.World)
local RoomBuilder = require(Shared.RoomBuilder)
local Enemies = require(Shared.Enemies)

local T = Config.TILE
local rng = Random.new()

-- room templates converted from rgprefab/room/config/patterntemplate/r1_*.json
local templates = {}
for _, m in ipairs(Shared.Rooms:GetChildren()) do
	if m:IsA("ModuleScript") and m.Name:match("^r1_%d+$") then
		table.insert(templates, require(m))
	end
end
assert(#templates > 0, "no room templates found, run: unity2roblox.py rooms")

-- enemy pool: plain e_* prefabs from level/1/a/enemy (no elites)
local pool = {}
for name, e in pairs(Enemies) do
	if name:match("^e_") and not name:match("elite") and not name:match("empty") then
		table.insert(pool, name)
	end
end
table.sort(pool)

local run -- current run state

local function nearestPlayer(pos)
	local best, bd = nil, math.huge
	for _, p in ipairs(Players:GetPlayers()) do
		local hrp = p.Character and p.Character:FindFirstChild("HumanoidRootPart")
		local hum = p.Character and p.Character:FindFirstChildOfClass("Humanoid")
		if hrp and hum and hum.Health > 0 then
			local d = (hrp.Position - pos).Magnitude
			if d < bd then
				best, bd = hrp, d
			end
		end
	end
	return best, bd
end

local function hashColor(s)
	local h = 0
	for i = 1, #s do
		h = (h * 31 + s:byte(i)) % 997
	end
	return Color3.fromHSV((h % 360) / 360, 0.6, 0.8)
end

local function spawnEnemy(room, name, hpMul, onDied)
	local def = Enemies[name]
	local stats = def.stats or {}
	local hp = (stats.hp or stats.maxHp or stats.HP or stats.life or 12) * hpMul
	local sz = math.clamp((def.size and def.size[1] or 1) * T * 0.8, 2, 8)
	local pos = Vector3.new(rng:NextNumber(room.min.X + T * 2, room.max.X - T * 2), sz / 2 + 1, rng:NextNumber(room.min.Z + T * 2, room.max.Z - T * 2))

	local model = Instance.new("Model")
	model.Name = name
	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(sz, sz, sz)
	root.Color = hashColor(name)
	root.Material = Enum.Material.SmoothPlastic
	root.Position = pos
	root.Parent = model
	model.PrimaryPart = root
	local hum = Instance.new("Humanoid")
	hum.MaxHealth, hum.Health = hp, hp
	hum.WalkSpeed = math.clamp(stats.speed or stats.moveSpeed or 8, 6, 14)
	hum.RequiresNeck = false
	hum.Parent = model
	model.Parent = room.model

	local last = 0
	root.Touched:Connect(function(hit)
		local char = hit.Parent
		local ph = char and char:FindFirstChildOfClass("Humanoid")
		if ph and Players:GetPlayerFromCharacter(char) and os.clock() - last > 1 then
			last = os.clock()
			ph:TakeDamage(8)
		end
	end)
	hum.Died:Connect(function()
		onDied()
		task.delay(0.1, function()
			model:Destroy()
		end)
	end)
	task.spawn(function()
		while hum.Parent and hum.Health > 0 do
			local target, d = nearestPlayer(root.Position)
			if target and d < 70 then
				hum:MoveTo(target.Position)
			end
			task.wait(0.25)
		end
	end)
end

local function setDoors(room, closed)
	for _, d in pairs(room.doors) do
		d.CanCollide = closed
		d.Transparency = closed and 0 or 0.6
	end
end

local function inRoom(room, pos)
	return pos.X > room.min.X and pos.X < room.max.X and pos.Z > room.min.Z and pos.Z < room.max.Z
end

local function buildRun()
	local model = Instance.new("Model")
	model.Name = "Floor1"
	model.Parent = workspace
	local rooms = {}
	local cursorX = Config.FLOOR_X
	local prev
	for i = 1, Config.ROOMS_PER_FLOOR do
		local tpl = templates[rng:NextInteger(1, #templates)]
		local h = tpl.size[2]
		local origin = Vector3.new(cursorX + T, 0, -(math.floor(h / 2) + 0.5) * T)
		local room = RoomBuilder.build(model, tpl, origin, { name = "Room" .. i })
		room.boss = (i == Config.ROOMS_PER_FLOOR)
		room.state = (i == 1) and "clear" or "idle"
		if prev then
			-- corridor between prev east door and this west door
			local x0, x1 = prev.max.X, room.min.X
			local cw = Config.DOOR * T
			RoomBuilder.part(model, "CorridorFloor", Vector3.new(x1 - x0, 1, cw), CFrame.new((x0 + x1) / 2, -0.5, 0), Config.FLOOR_COLOR)
			for _, s in ipairs({ -1, 1 }) do
				RoomBuilder.part(model, "CorridorWall", Vector3.new(x1 - x0, Config.WALL_H, T),
					CFrame.new((x0 + x1) / 2, Config.WALL_H / 2, s * (cw / 2 + T / 2)), Config.WALL_COLOR)
			end
		end
		table.insert(rooms, room)
		prev = room
		cursorX = room.max.X + T + Config.CORRIDOR * T
	end
	for _, r in ipairs(rooms) do
		setDoors(r, false)
	end

	local start = rooms[1].center + Vector3.new(0, 1, 0)
	local spawn = Instance.new("SpawnLocation")
	spawn.Enabled = false -- lobby is the respawn point
	spawn.Anchored = true
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Position = start
	spawn.Parent = model

	return { model = model, rooms = rooms, start = start, done = false }
end

local function startRoom(r, room)
	room.state = "fight"
	setDoors(room, true)
	local n = room.boss and 4 or rng:NextInteger(3, 6)
	local alive = n
	for _ = 1, n do
		local name = pool[rng:NextInteger(1, #pool)]
		spawnEnemy(room, name, room.boss and 4 or 1, function()
			alive -= 1
			if alive <= 0 then
				room.state = "clear"
				setDoors(room, false)
				if room.boss then
					r.done = true
					local prompt = Instance.new("ProximityPrompt")
					prompt.ActionText = "Return to lobby"
					prompt.MaxActivationDistance = 14
					prompt.RequiresLineOfSight = false
					local anchor = RoomBuilder.part(room.model, "Exit", Vector3.new(6, 0.5, 6), CFrame.new(room.center.X, 0.25, room.center.Z),
						Color3.fromRGB(110, 70, 220), 0.2, false)
					prompt.Parent = anchor
					prompt.Triggered:Connect(function(pl)
						World.returnToLobby(pl)
					end)
				end
			end
		end)
	end
end

World.startRun = function(player)
	if not run or run.done then
		if run then
			run.model:Destroy()
		end
		run = buildRun()
	end
	local char = player.Character
	if char then
		char:PivotTo(CFrame.new(run.start + Vector3.new(0, 3, 0)))
	end
end

-- room trigger loop
task.spawn(function()
	while true do
		task.wait(0.2)
		if run and not run.done then
			for _, room in ipairs(run.rooms) do
				if room.state == "idle" then
					for _, p in ipairs(Players:GetPlayers()) do
						local hrp = p.Character and p.Character:FindFirstChild("HumanoidRootPart")
						if hrp and inRoom(room, hrp.Position) then
							startRoom(run, room)
							break
						end
					end
				end
			end
		end
	end
end)

-- floor hazards (Sting spikes / speed pads) via tags
local touched = {}
local function hook(part, fn)
	part.Touched:Connect(function(hit)
		local char = hit.Parent
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if hum and Players:GetPlayerFromCharacter(char) then
			fn(hum)
		end
	end)
end
CollectionService:GetInstanceAddedSignal("Sting"):Connect(function(p)
	hook(p, function(hum)
		local k = hum
		if os.clock() - (touched[k] or 0) > 0.8 then
			touched[k] = os.clock()
			hum:TakeDamage(p:GetAttribute("Damage") or 6)
		end
	end)
end)
CollectionService:GetInstanceAddedSignal("SpeedPad"):Connect(function(p)
	hook(p, function(hum)
		local mult = p:GetAttribute("Mult") or 1
		hum.WalkSpeed = 16 * mult
		task.delay(2, function()
			if hum.Parent then
				hum.WalkSpeed = 16
			end
		end)
	end)
end)
