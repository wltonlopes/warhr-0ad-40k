/**
 * warhr: eventos de clima (redemoinhos e tempestades de poeira, cinzas e
 * Disformidade, simulation/components/WeatherManager.js). Ligados por padrão.
 * Vai para InitAttributes.settings.Weather (false desliga).
 */
GameSettings.prototype.Attributes.Weather = class Weather extends GameSetting
{
	init()
	{
		this.enabled = true;
	}

	toInitAttributes(attribs)
	{
		attribs.settings.Weather = this.enabled;
	}

	fromInitAttributes(attribs)
	{
		const value = this.getLegacySetting(attribs, "Weather");
		this.setEnabled(value === undefined ? true : !!value);
	}

	setEnabled(enabled)
	{
		this.enabled = enabled;
	}
};
