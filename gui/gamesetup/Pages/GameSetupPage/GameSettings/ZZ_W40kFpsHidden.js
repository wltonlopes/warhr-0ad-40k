/**
 * warhr: a condição de vitória "w40k_fps" liga o Modo FPS (aberto pelo menu
 * principal, gui/w40k/). Na configuração comum da partida ela não aparece.
 */
{
	const render = VictoryConditionCheckbox.prototype.render;
	VictoryConditionCheckbox.prototype.render = function()
	{
		render.call(this);
		if (this.victoryCondition == "w40k_fps" && !this.hidden)
			this.setHidden(true);
	};
}
