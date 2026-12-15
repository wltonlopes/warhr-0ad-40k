/**
 * warhr: põe a caixa "Eventos de clima" na aba Mapa, logo depois de "Tesouros".
 */
{
	const mapTab = g_GameSettingsLayout[0].settings;
	const after = mapTab.indexOf("Treasures");
	mapTab.splice(after == -1 ? mapTab.length : after + 1, 0, "Weather");
}
