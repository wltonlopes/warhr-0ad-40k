/**
 * Seletor de campos de batalha (warhr). Dados: gui/dow_maps/maps.json
 * (tools/dow/gen_maps.py, mapas aleatórios do mod) e os mapas de escaramuça
 * feitos à mão em maps/skirmishes/ com a palavra-chave "w40k" (lidos aqui,
 * na hora). Passar o mouse mostra o mundo na varredura grande; clique
 * escolhe, duplo clique confirma. Devolve o arquivo do mapa ou "random".
 */
var g_Maps = [];
var g_Selected;
/** Fecha a página devolvendo o valor (promessa de init, API de páginas do 0.29). */
var g_Close = () => {};
var g_Hovered;
var g_Page = 0;
var g_Show = "all";
const g_PerPage = 8;

const g_Shows = [
	{ "id": "all", "title": "TODOS OS MUNDOS" },
	{ "id": "random", "title": "ALEATÓRIOS" },
	{ "id": "skirmish", "title": "FEITOS À MÃO" }
];
/** Nomes dos tamanhos de mapa do jogo (lado em tiles). */
const g_SizeNames = { "128": "Minúsculo", "192": "Pequeno", "256": "Normal", "320": "Médio", "384": "Grande", "448": "Muito grande", "512": "Gigante" };
const g_PreviewCrop = "cropped:" + (400 / 512) + "," + (300 / 512) + ":session/icons/mappreview/";

function init(data)
{
	g_Maps = Engine.ReadJSONFile("gui/dow_maps/maps.json");
	for (const map of g_Maps)
	{
		map.art = "stretched:dow/maps/" + map.id + ".png";
		map.card = "stretched:dow/maps/card_" + map.id + ".png";
		map.mini = g_PreviewCrop + "w40k/" + map.id + ".png";
	}
	g_Maps = g_Maps.concat(skirmishMaps());
	g_Maps.push({
		"id": "random", "file": "random", "type": "random", "name": "Mundo Aleatório", "world": "Destino desconhecido",
		"biome": "Qualquer", "players": "2 – 8", "size": "À escolha", "relief": "Qualquer",
		"desc": "O Comando Segmentum escolhe o mundo entre todos os campos de batalha disponíveis.",
		"art": "stretched:dow/maps/random.png", "card": "stretched:dow/maps/card_random.png", "mini": "stretched:dow/maps/card_random.png"
	});
	g_Selected = g_Maps.some(m => m.file == data?.map) ? data.map : g_Maps[0].file;
	const index = shownMaps().findIndex(m => m.file == g_Selected);
	g_Page = index > 0 ? Math.floor(index / g_PerPage) : 0;

	Engine.GetGUIObjectByName("backButton").onPress = () => g_Close();
	Engine.GetGUIObjectByName("chooseButton").onPress = () => g_Close(g_Selected);
	Engine.GetGUIObjectByName("optionsButton").onPress = () => {
		g_Show = g_Shows[(g_Shows.findIndex(s => s.id == g_Show) + 1) % g_Shows.length].id;
		g_Page = 0;
		render();
	};
	Engine.GetGUIObjectByName("pagePrev").onPress = () => { g_Page = Math.max(0, g_Page - 1); render(); };
	Engine.GetGUIObjectByName("pageNext").onPress = () => { g_Page = Math.min(pageCount() - 1, g_Page + 1); render(); };
	for (let i = 0; i < 6; ++i)
		Engine.GetGUIObjectByName("pageDot[" + i + "]").onPress = () => { g_Page = i; render(); };
	render();
	return new Promise(resolve => { g_Close = resolve; });
}

/**
 * Mapas de escaramuça feitos à mão (editor Atlas): maps/skirmishes/*.xml cujo
 * <ScriptSettings> tenha "Keywords": ["w40k"]. Os do jogo base ficam de fora.
 */
function skirmishMaps()
{
	const maps = [];
	let files = [];
	try
	{
		files = Engine.ListDirectoryFiles("maps/skirmishes/", "*.xml", false);
	}
	catch (e)
	{
		return maps;
	}
	for (const file of files)
	{
		const path = file.replace(/\.xml$/, "");
		let data;
		try
		{
			data = Engine.LoadMapSettings(path);
		}
		catch (e)
		{
			continue;
		}
		const settings = data && (data.settings || data);
		if (!settings || !(settings.Keywords || []).includes("w40k"))
			continue;
		const players = (settings.PlayerData || []).length;
		const preview = settings.Preview ? g_PreviewCrop + settings.Preview : "stretched:dow/maps/card_random.png";
		maps.push({
			"id": path.split("/").pop(), "file": path, "type": "skirmish",
			"name": settings.Name || path.split("/").pop(), "world": settings.World || "Mapa feito à mão",
			"biome": "Escaramuça", "desc": settings.Description || "",
			"players": players ? String(players) : "?",
			"size": g_SizeNames[settings.Size] || (settings.Size ? settings.Size + " tiles" : "?"),
			"relief": settings.Relief || "Feito à mão",
			"art": preview, "card": preview, "mini": preview
		});
	}
	return maps.sort((a, b) => a.name.localeCompare(b.name));
}

function shownMaps()
{
	return g_Maps.filter(m => g_Show == "all" || m.id == "random" || m.type == g_Show);
}

function pageCount()
{
	return Math.max(1, Math.ceil(shownMaps().length / g_PerPage));
}

function render()
{
	const shown = shownMaps();
	const pages = pageCount();
	g_Page = Math.min(g_Page, pages - 1);
	const onPage = shown.slice(g_Page * g_PerPage, (g_Page + 1) * g_PerPage);
	const rows = Math.max(2, Math.ceil(onPage.length / 2));
	for (let i = 0; i < g_PerPage; ++i)
	{
		const card = Engine.GetGUIObjectByName("card[" + i + "]");
		const map = onPage[i];
		card.hidden = !map;
		if (!map)
			continue;
		const col = i % 2;
		const row = Math.floor(i / 2);
		const height = 100 / rows;
		card.size = (col * 50) + "%+" + (col ? 6 : 0) + " " + (row * height) + "%+4 " +
			(col * 50 + 50) + "%-" + (col ? 0 : 6) + " " + ((row + 1) * height) + "%-4";
		Engine.GetGUIObjectByName("cardArt[" + i + "]").sprite = map.card;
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

	// Páginas: setas e pontos centrados entre elas.
	Engine.GetGUIObjectByName("pagePrev").hidden = pages < 2;
	Engine.GetGUIObjectByName("pageNext").hidden = pages < 2;
	for (let i = 0; i < 6; ++i)
	{
		const dot = Engine.GetGUIObjectByName("pageDot[" + i + "]");
		dot.hidden = pages < 2 || i >= pages;
		const left = -pages * 11 + i * 22;
		dot.size = "50%" + (left < 0 ? left : "+" + left) + " 100%-112 50%+" + (left + 18) + " 100%-94";
		dot.sprite = i == g_Page ? "DowDotActive" : "DowDot";
	}
	Engine.GetGUIObjectByName("optionsText").caption = g_Shows.find(s => s.id == g_Show).title;

	const map = g_Maps.find(m => m.file == (g_Hovered || g_Selected)) || g_Maps[0];
	Engine.GetGUIObjectByName("mapArt").sprite = map.art;
	Engine.GetGUIObjectByName("mapMini").sprite = map.mini;
	Engine.GetGUIObjectByName("mapName").caption = map.name.toUpperCase();
	Engine.GetGUIObjectByName("mapWorld").caption = map.world + "  •  " + map.biome;
	Engine.GetGUIObjectByName("mapDesc").caption = map.desc;
	const stats = [
		["stat_players", "Jogadores", map.players || "2 – 8"],
		["stat_size", "Tamanho", map.size || "À escolha"],
		["stat_resources", "Tipo", map.type == "skirmish" ? "Escaramuça" : "Aleatório"],
		["stat_relief", "Relevo", map.relief || "—"]
	];
	stats.forEach(([icon, label, value], i) => {
		Engine.GetGUIObjectByName("stat[" + i + "]").size = (i * 25) + "% 100%-60 " + (i * 25 + 25) + "% 100%-8";
		Engine.GetGUIObjectByName("statIcon[" + i + "]").sprite = "stretched:dow/atlas/" + icon + ".png";
		Engine.GetGUIObjectByName("statLabel[" + i + "]").caption = label;
		Engine.GetGUIObjectByName("statValue[" + i + "]").caption = value;
	});
}
