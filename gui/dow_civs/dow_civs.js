/**
 * Seletor de facções (warhr). Dados: gui/dow_civs/factions.json (tools/dow/gen_dow.py
 * e tools/dow/gen_ui.py). Passar o mouse num cartão mostra a facção na arte
 * grande; clique escolhe, duplo clique confirma. Abas e busca filtram os
 * cartões. Devolve a civ (ou nada).
 *
 * Capítulos dos Space Marines (tools/dow/chapters.py) e Legiões do Caos
 * (tools/dow/legions.py): na grade só aparece a civ de origem ("marines", os
 * Ultramarines; "chaos", a Legião Negra); com ela em foco, a fileira acima da
 * ficha escolhe a subfacção.
 */
var g_Factions = [];
var g_Selected;
/** Fecha a página devolvendo o valor (promessa de init, API de páginas do 0.29). */
var g_Close = () => {};
var g_Hovered;
var g_Filter = "all";
var g_Query = "";
var g_RosterPage = 0;
const g_RosterPerPage = 7;

const g_Filters = [
	{ "id": "all", "title": "TODAS" },
	{ "id": "Imperium", "title": "IMPERIUM" },
	{ "id": "Caos", "title": "CAOS" },
	{ "id": "Xenos", "title": "XENOS" }
];
/** Emblema da bandeira da facção (tools/dow/gen_ui.py, banner_emblems). */
const icon = civ => "stretched:dow/atlas/banner_" + civ + ".png";
const g_ModeTitle = { "build": "Construção", "summon": "Invocação", "orbital": "Desembarque orbital" };

/** Civ de origem (o capítulo aponta para "marines", a Legião para "chaos"). */
function family(civ)
{
	const faction = g_Factions.find(f => f.civ == civ);
	return faction && faction.parent || civ;
}

/** Capítulos ou Legiões da família da civ (a de origem primeiro), ou nenhum. */
function chapters(civ)
{
	const root = family(civ);
	return g_Factions.filter(f => f.chapter && (f.civ == root || f.parent == root));
}

/** O cartão de uma família escolhe o capítulo já escolhido nela, ou a civ de origem. */
function pick(civ)
{
	return family(g_Selected) == civ ? g_Selected : civ;
}

function tags(text, font, color)
{
	let out = '[font="' + font + '"]' + text + "[/font]";
	if (color)
		out = '[color="' + color + '"]' + out + "[/color]";
	return out;
}

/** Texto para comparar na busca: minúsculo e sem acentos. */
function plain(text)
{
	text = String(text).toLowerCase();
	try
	{
		return text.normalize("NFD").replace(/[̀-ͯ]/g, "");
	}
	catch (e)
	{
		return text;
	}
}

function init(data)
{
	g_Factions = Engine.ReadJSONFile("gui/dow_civs/factions.json");
	g_Selected = g_Factions.some(f => f.civ == data?.civ) ? data.civ : g_Factions[0].civ;
	Engine.GetGUIObjectByName("subtitle").caption = "Comandante: " + (data?.player || "Jogador");

	g_Filters.forEach((filter, i) => {
		const button = Engine.GetGUIObjectByName("filter[" + i + "]");
		button.caption = filter.title;
		button.size = (i * 25) + "%+3 0 " + (i * 25 + 25) + "%-3 34";
		button.onPress = () => { g_Filter = filter.id; renderGrid(); };
	});
	for (let i = 0; i < g_RosterPerPage; ++i)
		Engine.GetGUIObjectByName("roster[" + i + "]").size = (14 + i * 60) + " 280 " + (66 + i * 60) + " 332";
	for (let i = 0; i < 3; ++i)
	{
		const dot = Engine.GetGUIObjectByName("rosterDot[" + i + "]");
		dot.onPress = () => { g_RosterPage = i; renderInfo(); };
	}

	const search = Engine.GetGUIObjectByName("search");
	search.onTextEdit = () => { g_Query = search.caption; renderGrid(); };
	Engine.GetGUIObjectByName("filterReset").onPress = () => {
		search.caption = "";
		g_Query = "";
		g_Filter = "all";
		renderGrid();
	};

	Engine.GetGUIObjectByName("randomButton").onPress = () => g_Close("random");
	Engine.GetGUIObjectByName("backButton").onPress = () => g_Close();
	Engine.GetGUIObjectByName("chooseButton").onPress = () => g_Close(g_Selected);
	renderGrid();
	renderInfo();
	return new Promise(resolve => { g_Close = resolve; });
}

function visibleFactions()
{
	const query = plain(g_Query.trim());
	return g_Factions.filter(f => !f.parent && (g_Filter == "all" || f.group == g_Filter) &&
		(!query || plain(f.name + " " + f.group + " " + (f.builder || "")).indexOf(query) != -1));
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
	Engine.GetGUIObjectByName("noResult").hidden = shown.length > 0;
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
		Engine.GetGUIObjectByName("cardIcon[" + i + "]").sprite = icon(faction.civ);
		Engine.GetGUIObjectByName("cardName[" + i + "]").caption = faction.name.toUpperCase();
		Engine.GetGUIObjectByName("cardGroup[" + i + "]").caption = faction.group + "  •  " + g_ModeTitle[faction.mode];
		card.onPress = () => select(pick(faction.civ));
		card.onMouseLeftDoubleClick = () => g_Close(pick(faction.civ));
		card.onMouseEnter = () => { g_Hovered = pick(faction.civ); g_RosterPage = 0; renderGrid(); renderInfo(); };
		card.onMouseLeave = () => {
			if (family(g_Hovered) == faction.civ)
				g_Hovered = undefined;
			g_RosterPage = 0;
			renderGrid();
			renderInfo();
		};
		Engine.GetGUIObjectByName("cardFrame[" + i + "]").sprite =
			faction.civ == family(g_Selected) ? "DowFrameSelected" : faction.civ == family(g_Hovered) ? "DowFrameHover" : "DowFrame";
	}
}

function select(civ)
{
	g_Selected = civ;
	g_RosterPage = 0;
	renderGrid();
	renderInfo();
}

function renderInfo()
{
	const faction = g_Factions.find(f => f.civ == (g_Hovered || g_Selected));
	if (!faction)
		return;
	Engine.GetGUIObjectByName("heroArt").sprite = "stretched:" + faction.hero;
	Engine.GetGUIObjectByName("infoEmblem").sprite = icon(faction.civ);
	Engine.GetGUIObjectByName("infoName").caption = (faction.parent ? faction.family + ": " + faction.name : faction.name).toUpperCase();
	renderChapters(faction);
	Engine.GetGUIObjectByName("infoTags").caption = [faction.group, g_ModeTitle[faction.mode],
		{ "summon": "Estruturas invocadas", "orbital": "Estruturas em cápsulas" }[faction.mode] || "Estruturas construídas", faction.builder].join("  •  ");
	Engine.GetGUIObjectByName("infoHistory").caption = faction.history;
	for (let i = 0; i < 2; ++i)
	{
		const bonus = faction.bonuses[i];
		Engine.GetGUIObjectByName("infoBonus[" + i + "]").caption = bonus ?
			tags(bonus.name, "sans-bold-14", "255 214 130") + "\n" + bonus.desc : "";
	}
	const roster = faction.roster || [];
	const pages = Math.min(3, Math.ceil(roster.length / g_RosterPerPage));
	g_RosterPage = Math.min(g_RosterPage, Math.max(0, pages - 1));
	for (let i = 0; i < g_RosterPerPage; ++i)
	{
		const item = roster[g_RosterPage * g_RosterPerPage + i];
		const button = Engine.GetGUIObjectByName("roster[" + i + "]");
		button.hidden = !item;
		if (!item)
			continue;
		Engine.GetGUIObjectByName("rosterIcon[" + i + "]").sprite = "stretched:session/portraits/" + item.icon;
		button.tooltip = tags(item.name, "sans-bold-14") + "\n" + item.kind;
	}
	for (let i = 0; i < 3; ++i)
	{
		const dot = Engine.GetGUIObjectByName("rosterDot[" + i + "]");
		dot.hidden = pages < 2 || i >= pages;
		dot.size = (14 + 7 * 60 / 2 - pages * 9 + i * 18) + " 336 " + (28 + 7 * 60 / 2 - pages * 9 + i * 18) + " 350";
		dot.sprite = i == g_RosterPage ? "DowDotActive" : "DowDot";
	}
	Engine.GetGUIObjectByName("chooseButton").caption = "CONFIRMAR";
}

/** Fileira de subfacções (capítulos dos Space Marines, Legiões do Caos). */
function renderChapters(faction)
{
	const list = chapters(faction.civ);
	Engine.GetGUIObjectByName("chapterPanel").hidden = !list.length;
	if (!list.length)
		return;
	Engine.GetGUIObjectByName("chapterTitle").caption = tags(faction.subLabel, "sans-bold-stroke-14", "214 168 82") + "\n" +
		tags(faction.chapter.toUpperCase(), "sans-bold-stroke-16", "255 220 140") + "\n" +
		tags(faction.leaderLabel + ": " + faction.primarch, "sans-13", "200 180 140");
	for (let i = 0; i < 7; ++i)
	{
		const button = Engine.GetGUIObjectByName("chapter[" + i + "]");
		const chapter = list[i];
		button.hidden = !chapter;
		if (!chapter)
			continue;
		button.size = (190 + i * 60) + " 6 " + (246 + i * 60) + " 62";
		Engine.GetGUIObjectByName("chapterIcon[" + i + "]").sprite = icon(chapter.civ);
		Engine.GetGUIObjectByName("chapterFrame[" + i + "]").sprite =
			chapter.civ == g_Selected ? "DowFrameSelected" : chapter.civ == faction.civ ? "DowFrameHover" : "DowFrame";
		button.tooltip = tags(chapter.chapter, "sans-bold-14") + "\n" + chapter.leaderLabel + ": " + chapter.primarch + "\n" +
			chapter.bonuses.map(b => "• " + b.name + ": " + b.desc).join("\n");
		button.onPress = () => { g_Hovered = undefined; select(chapter.civ); };
		button.onMouseLeftDoubleClick = () => g_Close(chapter.civ);
	}
}
