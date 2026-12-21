/**
 * Escudo "em cobertura" sobre o soldado (CoverTracker.js): verde dentro de
 * trincheira ou cratera, âmbar com cobertura parcial. Aparece mesmo sem
 * selecionar, logo acima das barras.
 */
{
	const sprites = StatusBars.prototype.Sprites;
	sprites.splice(sprites.indexOf("RankIcon"), 0, "CoverIcon");

	StatusBars.prototype.AddCoverIcon = function(cmpOverlayRenderer, yoffset)
	{
		if (!this.coverState)
			return 0;
		const iconSize = +this.template.BarWidth / 1.4;
		cmpOverlayRenderer.AddSprite(
			"art/textures/ui/session/icons/cover_" + this.coverState + ".png",
			{ "x": -iconSize / 2, "y": yoffset },
			{ "x": iconSize / 2, "y": iconSize + yoffset },
			{ "x": 0, "y": +this.template.HeightOffset + yoffset, "z": 0 },
			"255 255 255 255");
		return iconSize + this.template.BarHeight / 2;
	};
}
