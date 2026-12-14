// warhr: a prévia do mapa abre o seletor de campos de batalha (gui/page_dow_maps.xml).
MapPreview.prototype.onPress = function()
{
	if (!g_IsController || this.gameSettingsController.guiData.lockSettings?.map)
		return;
	Engine.OpenChildPage("page_dow_maps.xml", { "map": g_GameSettings.map.map }).then(file => {
		if (!file)
			return;
		g_GameSettings.map.selectMap(file);
		this.gameSettingsController.setNetworkInitAttributes();
	});
};

MapPreview.prototype.Tooltip = "Clique para escolher o campo de batalha.";
