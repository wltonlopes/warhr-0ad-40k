/**
 * warhr: caixa "Eventos de clima" (gamesettings/attributes/Weather.js), na
 * aba Mapa (ver ZZ_WeatherLayout.js).
 */
GameSettingControls.Weather = class Weather extends GameSettingControlCheckbox
{
	constructor(...args)
	{
		super(...args);
		g_GameSettings.weather.watch(() => this.render(), ["enabled"]);
		this.render();
	}

	render()
	{
		this.setChecked(g_GameSettings.weather.enabled);
	}

	onPress(checked)
	{
		g_GameSettings.weather.setEnabled(checked);
		this.gameSettingsController.setNetworkInitAttributes();
	}
};

GameSettingControls.Weather.prototype.TitleCaption = "Eventos de clima";

GameSettingControls.Weather.prototype.Tooltip =
	"De tempos em tempos o clima muda o campo de batalha: redemoinhos de poeira e tempestades de poeira, de cinzas ou da Disformidade atravessam o mapa, com raios que atingem todos. Dentro de uma tempestade a visão, a velocidade e a pontaria caem.";
