/**
 * warhr: minimapa redondo, no anel de ferro do layout grimdark
 * (art/textures/ui/session/minimap/round/border.png), sobre uma placa de metal
 * com caveira (sprite dowMapPanelRound em gui/session/sprites.xml). A posição e
 * o tamanho continuam nas opções do jogo; o formato é sempre redondo.
 */
{
	const loadConfig = MiniMapPanel.prototype.loadConfig;
	MiniMapPanel.prototype.loadConfig = function()
	{
		loadConfig.call(this);
		this.shape = "round";
	};

	const applyLayout = MiniMapPanel.prototype.applyLayout;
	MiniMapPanel.prototype.applyLayout = function()
	{
		applyLayout.call(this);
		if (!this.expanded)
			this.panel.sprite = "dowMapPanelRound";
	};
}
