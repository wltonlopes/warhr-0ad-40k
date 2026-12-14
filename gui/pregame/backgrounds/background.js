/**
 * warhr: um único fundo, a batalha gótica, com um zoom/pan lento (Ken Burns)
 * e uma vinheta por cima que escurece a coluna do menu.
 * Os modos "cover" e "fill" são tratados no BackgroundHandler.js do mod.
 */
export const backgrounds = {
	"warhr": [
		{
			"sprite": "background-warhr-battle",
			"cover": true,
			// proporção da imagem original (1672x941); a textura é 2048x1024 esticada
			"aspect": 1672 / 941,
			"zoom": time => 1.08 + 0.04 * Math.sin(0.035 * time),
			"pan": time => ({
				"x": 0.8 * Math.cos(0.023 * time),
				"y": 0.5 * Math.sin(0.031 * time)
			})
		},
		{
			"sprite": "background-warhr-vignette",
			"fill": true
		}
	]
};
