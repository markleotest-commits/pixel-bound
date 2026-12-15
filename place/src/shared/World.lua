-- shared server-side state between LobbyService and FloorService
return {
	lobbySpawn = nil, -- Vector3
	startRun = nil, -- function(player) set by FloorService
	returnToLobby = nil, -- function(player) set by LobbyService
}
