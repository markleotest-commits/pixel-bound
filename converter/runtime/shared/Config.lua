local CAM_BASE = Vector3.new(0, 34, 40) -- height, distance behind the target
local CAM_YAW = math.rad(45) -- Albion-style diamond view

return {
	TILE = 4, -- studs per unity unit / room grid cell
	WALL_H = 6,
	DOOR = 3, -- door width in cells
	CORRIDOR = 3, -- corridor length in cells
	ROOMS_PER_FLOOR = 6, -- last one is the boss-room placeholder
	FLOOR_COLOR = Color3.fromRGB(70, 90, 70),
	WALL_COLOR = Color3.fromRGB(40, 70, 50),
	FLOOR_X = 1000, -- floor 1 world offset, the city sits at the origin
	DUNGEON_X = 600, -- x beyond this means "in a dungeon"

	CAM_BASE = CAM_BASE,
	CAM_YAW = CAM_YAW,
	CAM_OFFSET = CFrame.Angles(0, CAM_YAW, 0):VectorToWorldSpace(CAM_BASE),
	PX = 0.26, -- studs per sprite pixel (every pixel is the same size on screen)
}
