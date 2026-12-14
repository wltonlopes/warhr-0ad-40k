/**
 * Seletor de campos de batalha (warhr). Dados: gui/dow_maps/maps.json
 * (tools/dow/gen_maps.py). Passar o mouse mostra o mundo na varredura grande;
 * clique escolhe, duplo clique confirma. Devolve o arquivo do mapa ou "random".
 */
var g_Maps = [];
var g_Selected;
/** Fecha a página devolvendo o valor (promessa de init, API de páginas do 0.29). */
var g_Close = () => {};
var g_Hovered;

function init(data)
{
	g_Maps = Engine.ReadJSONFile("gui/dow_maps/maps.json");
	g_Maps.push({
		"id": "random", "file": "random", "name": "Mundo Aleatório", "world": "Destino desconhecido",
		"biome": "Qualquer", "desc": "O Comando Segmentum escolhe o mundo entre todos os campos de batalha disponíveis."
	});
	g_Selected = g_Maps.some(m => m.file == data?.map) ? data.map : g_Maps[0].file;
	Engine.GetGUIObjectByName("backButton").onPress = () => g_Close();
	Engine.GetGUIObjectByName("chooseButton").onPress = () => g_Close(g_Selected);
	render();
	return new Promise(resolve => { g_Close = resolve; });
}

function art(map, card)
{
	return "stretched:dow/maps/" + (card ? "card_" : "") + map.id + ".png";
}

function render()
{
	const rows = Math.ceil(g_Maps.length / 2);
	for (let i = 0; i < 8; ++i)
	{
		const card = Engine.GetGUIObjectByName("card[" + i + "]");
		const map = g_Maps[i];
		card.hidden = !map;
		if (!map)
			continue;
		const col = i % 2;
		const row = Math.floor(i / 2);
		const height = 100 / rows;
		card.size = (col * 50) + "%+" + (col ? 6 : 0) + " " + (row * height) + "%+4 " +
			(col * 50 + 50) + "%-" + (col ? 0 : 6) + " " + ((row + 1) * height) + "%-4";
		Engine.GetGUIObjectByName("cardArt[" + i + "]").sprite = art(map, true);
		Engine.GetGUIObjectByName("cardName[" + i + "]").caption = map.name.toUpperCase();
		Engine.GetGUIObjectByName("cardWorld[" + i + "]").caption = map.world + "  •  " + map.biome;
		Engine.GetGUIObjectByName("cardFrame[" + i + "]").sprite =
			map.file == g_Selected ? "DowFrameSelected" : map.file == g_Hovered ? "DowFrameHover" : "DowFrame";
		card.onPress = () => { g_Selected = map.file; render(); };
		card.onMouseLeftDoubleClick = () => g_Close(map.file);
		card.onMouseEnter = () => { g_Hovered = map.file; render(); };
		card.onMouseLeave = () => {
			if (g_Hovered == map.file)
				g_Hovered = undefined;
			render();
		};
	}
	const map = g_Maps.find(m => m.file == (g_Hovered || g_Selected));
	Engine.GetGUIObjectByName("mapArt").sprite = art(map, false);
	Engine.GetGUIObjectByName("mapName").caption = map.name.toUpperCase();
	Engine.GetGUIObjectByName("mapWorld").caption = map.world + "  •  " + map.biome;
	Engine.GetGUIObjectByName("mapDesc").caption = map.desc;
}
