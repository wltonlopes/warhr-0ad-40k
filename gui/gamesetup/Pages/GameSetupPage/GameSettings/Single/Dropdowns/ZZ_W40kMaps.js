/**
 * warhr: a partida é sempre num mundo do 40k: os mapas aleatórios do mod
 * (maps/random/w40k_*) ou um mapa de escaramuça feito à mão
 * (maps/skirmishes/*, palavra-chave "w40k"). O tipo, o filtro e a lista de
 * mapas ficam ocultos: o mapa é escolhido pela prévia (seletor visual
 * gui/page_dow_maps.xml), e o tipo segue o caminho do mapa escolhido.
 * Configurações antigas (outro tipo ou um mapa do jogo base) caem no mundo padrão.
 */
{
	const DEFAULT_MAP = "maps/random/w40k_ash_plains";
	const MapSetting = GameSettings.prototype.Attributes.Map;

	function typeOf(map)
	{
		return typeof map == "string" && map.startsWith("maps/skirmishes/") ? "skirmish" : "random";
	}

	// Só há escaramuça se existir ao menos um mapa feito à mão do 40k; sem
	// nenhum, o tipo "skirmish" (padrão do jogo base) deixaria o filtro de
	// mapas sem opções e o MapFilter do jogo base quebraria (values.Name).
	let hasSkirmishMaps;
	function skirmishAvailable()
	{
		if (hasSkirmishMaps === undefined)
			hasSkirmishMaps = listFiles("maps/skirmishes/", ".xml", false).some(name => {
				const data = Engine.LoadMapSettings("maps/skirmishes/" + name);
				return (data?.settings?.Keywords || []).includes("w40k");
			});
		return hasSkirmishMaps;
	}

	const setType = MapSetting.prototype.setType;
	MapSetting.prototype.setType = function(mapType)
	{
		setType.call(this, mapType == "skirmish" && skirmishAvailable() ? "skirmish" : "random");
	};

	const selectMap = MapSetting.prototype.selectMap;
	MapSetting.prototype.selectMap = function(map)
	{
		const allowed = map == "random" ||
			typeof map == "string" && (map.startsWith("maps/random/w40k_") || map.startsWith("maps/skirmishes/"));
		if (!allowed)
			map = DEFAULT_MAP;
		// O tipo segue o mapa; "Mundo Aleatório" sorteia entre os mundos aleatórios do mod.
		setType.call(this, typeOf(map));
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
