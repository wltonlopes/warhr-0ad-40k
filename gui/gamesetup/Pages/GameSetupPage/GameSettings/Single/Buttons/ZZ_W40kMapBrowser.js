// warhr: o navegador de mapas do jogo base dá lugar ao seletor visual (prévia do mapa).
{
	const proto = GameSettingControls.MapBrowser.prototype;
	const onSettingsLoaded = proto.onSettingsLoaded;
	proto.onSettingsLoaded = function(...args)
	{
		onSettingsLoaded.apply(this, args);
		this.setHidden(true);
	};
}
