/**
 * warhr: fundos do menu principal, sorteados a cada abertura, com um zoom/pan
 * lento (Ken Burns) e uma vinheta por cima que escurece a coluna do menu.
 *   warhr            a batalha gótica sob o céu infernal
 *   warhr_armageddon a batalha de Armageddon (veio do mod 40k_wars)
 *   warhr_eldar      a vidente eldar sobre as ruínas (veio do mod 40k_wars)
 * As imagens originais são 1672x941; as texturas, 2048x1024 esticadas.
 * Os modos "cover" e "fill" são tratados no BackgroundHandler.js do mod.
 */
const VIGNETTE = { "sprite": "background-warhr-vignette", "fill": true };

export const backgrounds = {
	"warhr": [
		{
			"sprite": "background-warhr-battle",
			"cover": true,
			"aspect": 1672 / 941,
			"zoom": time => 1.08 + 0.04 * Math.sin(0.035 * time),
			"pan": time => ({
				"x": 0.8 * Math.cos(0.023 * time),
				"y": 0.5 * Math.sin(0.031 * time)
			})
		},
		VIGNETTE
	],
	"warhr_armageddon": [
		{
			"sprite": "background-warhr-armageddon",
			"cover": true,
			"aspect": 1672 / 941,
			"zoom": time => 1.07 + 0.04 * Math.sin(0.035 * time),
			"pan": time => ({
				"x": 0.6 + 0.4 * Math.cos(0.023 * time),
				"y": 0.4 * Math.sin(0.031 * time)
			})
		},
		VIGNETTE
	],
	"warhr_eldar": [
		{
			"sprite": "background-warhr-eldar",
			"cover": true,
			"aspect": 1672 / 941,
			"zoom": time => 1.06 + 0.04 * Math.sin(0.032 * time),
			// A vidente fica à esquerda: o pan não a tira da tela.
			"pan": time => ({
				"x": -0.6 + 0.35 * Math.cos(0.021 * time),
				"y": 0.3 * Math.sin(0.029 * time)
			})
		},
		VIGNETTE
	]
};
