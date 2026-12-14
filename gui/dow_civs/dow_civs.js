/**
 * Seletor de facções (warhr). Dados: gui/dow_civs/factions.json (tools/dow/gen_dow.py
 * e tools/dow/gen_ui.py). Passar o mouse num cartão mostra a facção na arte
 * grande; clique escolhe, duplo clique confirma. Devolve a civ (ou nada).
 */
var g_Factions = [];
var g_Selected;
/** Fecha a página devolvendo o valor (promessa de init, API de páginas do 0.29). */
var g_Close = () => {};
var g_Hovered;
var g_Filter = "all";

const g_Filters = [
	{ "id": "all", "title": "TODAS" },
	{ "id": "Imperium", "title": "IMPERIUM" },
	{ "id": "Caos", "title": "CAOS" },
	{ "id": "Xenos", "title": "XENOS" }
];
const g_ModeTitle = { "build": "Constrói as suas estruturas", "summon": "Invoca as suas estruturas" };

function tags(text, font, color)
{
	let out = '[font="' + font + '"]' + text + "[/font]";
	if (color)
		out = '[color="' + color + '"]' + out + "[/color]";
	return out;
}

function init(data)
{
	g_Factions = Engine.ReadJSONFile("gui/dow_civs/factions.json");
	g_Selected = g_Factions.some(f => f.civ == data?.civ) ? data.civ : g_Factions[0].civ;
	if (data?.player)
		Engine.GetGUIObjectByName("subtitle").caption = "Comandante: " + data.player;

	g_Filters.forEach((filter, i) => {
		const button = Engine.GetGUIObjectByName("filter[" + i + "]");
		button.caption = filter.title;
		button.size = (i * 25) + "%+3 98 " + (i * 25 + 25) + "%-3 130";
		button.onPress = () => { g_Filter = filter.id; renderGrid(); };
	});
	for (let i = 0; i < 8; ++i)
	{
		const roster = Engine.GetGUIObjectByName("roster[" + i + "]");
		roster.size = (16 + i * 58) + " 228 " + (66 + i * 58) + " 278";
	}

	Engine.GetGUIObjectByName("randomButton").onPress = () => g_Close("random");
	Engine.GetGUIObjectByName("backButton").onPress = () => g_Close();
	Engine.GetGUIObjectByName("chooseButton").onPress = () => g_Close(g_Selected);
	renderGrid();
	renderInfo();
	return new Promise(resolve => { g_Close = resolve; });
}

function visibleFactions()
{
	return g_Factions.filter(f => g_Filter == "all" || f.group == g_Filter);
}

function renderGrid()
{
	g_Filters.forEach((filter, i) => {
		const button = Engine.GetGUIObjectByName("filter[" + i + "]");
		const active = filter.id == g_Filter;
		button.sprite = active ? "DowButtonGold" : "DowButtonDark";
		button.sprite_over = active ? "DowButtonGoldOver" : "DowButtonDarkOver";
	});

	const shown = visibleFactions();
	const columns = 2;
	const rows = Math.max(1, Math.ceil(shown.length / columns));
	for (let i = 0; i < 8; ++i)
	{
		const card = Engine.GetGUIObjectByName("card[" + i + "]");
		const faction = shown[i];
		card.hidden = !faction;
		if (!faction)
			continue;
		const col = i % columns;
		const row = Math.floor(i / columns);
		const height = 100 / Math.max(rows, 2);
		card.size = (col * 50) + "%+" + (col ? 6 : 0) + " " + (row * height) + "%+4 " +
			(col * 50 + 50) + "%-" + (col ? 0 : 6) + " " + ((row + 1) * height) + "%-4";
		Engine.GetGUIObjectByName("cardArt[" + i + "]").sprite = "stretched:" + faction.card;
		Engine.GetGUIObjectByName("cardName[" + i + "]").caption = faction.name.toUpperCase();
		Engine.GetGUIObjectByName("cardGroup[" + i + "]").caption = faction.group + "  •  " + (faction.mode == "summon" ? "Invocação" : "Construção");
		card.onPress = () => { g_Selected = faction.civ; renderGrid(); renderInfo(); };
		card.onMouseLeftDoubleClick = () => g_Close(faction.civ);
		card.onMouseEnter = () => { g_Hovered = faction.civ; renderGrid(); renderInfo(); };
		card.onMouseLeave = () => {
			if (g_Hovered == faction.civ)
				g_Hovered = undefined;
			renderGrid();
			renderInfo();
		};
		Engine.GetGUIObjectByName("cardFrame[" + i + "]").sprite =
			faction.civ == g_Selected ? "DowFrameSelected" : faction.civ == g_Hovered ? "DowFrameHover" : "DowFrame";
	}
}

function renderInfo()
{
	const faction = g_Factions.find(f => f.civ == (g_Hovered || g_Selected));
	if (!faction)
		return;
	Engine.GetGUIObjectByName("heroArt").sprite = "stretched:" + faction.hero;
	Engine.GetGUIObjectByName("infoEmblem").sprite = "stretched:" + faction.emblem;
	Engine.GetGUIObjectByName("infoName").caption = faction.name.toUpperCase();
	Engine.GetGUIObjectByName("infoTags").caption = faction.group + "  •  " + g_ModeTitle[faction.mode] +
		"  •  Construtor: " + faction.builder;
	Engine.GetGUIObjectByName("infoHistory").caption = faction.history;
	for (let i = 0; i < 2; ++i)
	{
		const bonus = faction.bonuses[i];
		Engine.GetGUIObjectByName("infoBonus[" + i + "]").caption = bonus ?
			tags(bonus.name, "sans-bold-14", "255 214 130") + "\n" + bonus.desc : "";
	}
	for (let i = 0; i < 8; ++i)
	{
		const item = faction.roster && faction.roster[i];
		const button = Engine.GetGUIObjectByName("roster[" + i + "]");
		button.hidden = !item;
		if (!item)
			continue;
		Engine.GetGUIObjectByName("rosterIcon[" + i + "]").sprite = "stretched:session/portraits/" + item.icon;
		button.tooltip = tags(item.name, "sans-bold-14") + "\n" + item.kind;
	}
	Engine.GetGUIObjectByName("chooseButton").caption = "CONFIRMAR";
}
