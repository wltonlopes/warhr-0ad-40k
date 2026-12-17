/**
 * warhr: câmera do RTS com zoom 50% mais próximo que o do jogo base
 * (distância mínima 25 em vez de 50), para ver de perto as unidades e os
 * efeitos. A altura mínima da câmera acima do chão também cai (16 -> 8):
 * sem isso, ela pararia no chão antes de chegar ao zoom novo.
 *
 * Os valores vão para a camada "mod" da configuração, só na memória (nada é
 * gravado no arquivo do jogador): ficam acima dos padrões do jogo e abaixo do
 * que o jogador definir nas opções ("user"). O controlador de câmera lê
 * "view.*" quando a partida começa; este arquivo roda em toda página da
 * interface, antes disso. O Modo FPS (zz_fps_config.js) troca a câmera na
 * camada "user" e não é afetado.
 */
{
	const values = {
		"view.zoom.min": "25",
		"view.height.min": "8"
	};
	for (const key in values)
		if (Engine.ConfigDB_GetValue("mod", key) !== values[key])
			Engine.ConfigDB_CreateValue("mod", key, values[key]);
}
