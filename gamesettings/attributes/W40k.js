/**
 * warhr (Modo FPS): raça, classe, esquadrão, inimigo, missão e dificuldade escolhidos no menu do mod.
 * Vai para InitAttributes.settings.W40k (lido pelo mapa e pela simulação).
 */
GameSettings.prototype.Attributes.W40k = class W40k extends GameSetting
{
	init()
	{
		this.value = undefined;
	}

	toInitAttributes(attribs)
	{
		if (this.value)
			attribs.settings.W40k = this.value;
	}

	fromInitAttributes(attribs)
	{
		const value = this.getLegacySetting(attribs, "W40k");
		if (value)
			this.value = value;
	}
};
