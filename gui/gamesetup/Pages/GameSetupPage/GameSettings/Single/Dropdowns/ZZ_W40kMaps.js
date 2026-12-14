/**
 * warhr: a partida é sempre num mundo do 40k (mapas aleatórios
 * maps/random/w40k_*). O tipo, o filtro e a lista de mapas ficam ocultos: o
 * mapa é escolhido pela prévia (seletor visual gui/page_dow_maps.xml).
 * Configurações antigas (outro tipo ou um mapa do jogo base) caem no mundo padrão.
 */
{
	const DEFAULT_MAP = "maps/random/w40k_ash_plains";
	const MapSetting = GameSettings.prototype.Attributes.Map;

	const setType = MapSetting.prototype.setType;
	MapSetting.prototype.setType = function()
	{
		setType.call(this, "random");
	};

	const selectMap = MapSetting.prototype.selectMap;
	MapSetting.prototype.selectMap = function(map)
	{
		if (map != "random" && !(typeof map == "string" && map.startsWith("maps/random/w40k_")))
			map = DEFAULT_MAP;
		selectMap.call(this, map);
	};

	// Partida nova: começa no mundo padrão, não no sorteio.
	const updateMapList = GameSettingControls.MapSelection.prototype.updateMapList;
	GameSettingControls.MapSelection.prototype.updateMapList = function()
	{
		if (g_GameSettings.map.type && !g_GameSettings.map.map)
			g_GameSettings.map.selectMap(DEFAULT_MAP);
		updateMapList.call(this);
	};

	for (const name of ["MapType", "MapFilter", "MapSelection"])
	{
		const render = GameSettingControls[name].prototype.render;
		GameSettingControls[name].prototype.render = function()
		{
			render.call(this);
			if (!this.hidden)
				this.setHidden(true);
		};
	}
}
