-- places a flat sprite card so it faces the fixed (yawed + pitched) camera exactly
local Config = require(script.Parent.Config)

local elevation = math.atan2(Config.CAM_BASE.Y, Config.CAM_BASE.Z)
local tilt = CFrame.Angles(0, Config.CAM_YAW, 0) * CFrame.Angles(-elevation, 0, 0)

local M = {}
M.tilt = tilt

-- bottom: world position of the sprite's feet, h: sprite height in studs
function M.cframe(bottom, h)
	return CFrame.new(bottom) * tilt * CFrame.new(0, h / 2, 0)
end

-- world position of the sprite's top edge (for labels)
function M.top(bottom, h)
	return bottom + tilt:VectorToWorldSpace(Vector3.new(0, h, 0))
end

return M
