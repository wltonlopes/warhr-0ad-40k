/**
 * Tela de carregamento do warhr (gui/dow_loading/loading.xml).
 *
 * Arte: capturas do próprio mod em art/textures/ui/dow/loading/<civ>_<n>.png,
 * listadas em gui/dow_loading/art.json (tools/dow/gen_ui.py); a facção mostrada é a do jogador, quando se sabe,
 * ou uma ao acaso. Dica e frase: gui/dow_loading/tips.json, trocadas a cada
 * ROTATE_MS enquanto carrega.
 *
 * reallyStartGame e cancelOnLoadGameError são nomes chamados pelo motor, como
 * na tela do jogo base (gui/loading/loading.js).
 */
const ART_LIST = "gui/dow_loading/art.json";
const ROTATE_MS = 12000;

var g_Loading = {};

/** {civ: [sprites]}: a interface não pode listar art/, a lista vem de art.json. */
function loadingFactions()
{
	return Engine.FileExists(ART_LIST) && Engine.ReadJSONFile(ART_LIST) || {};
}

/** A facção do jogador desta máquina, se a partida diz qual é. */
function playerCiv(data)
{
	try
	{
		const assignments = data.playerAssignments || {};
		const me = assignments[Engine.GetPlayerGUID()];
		const players = data.attribs.settings.PlayerData;
		if (me && me.player > 0 && players[me.player - 1])
			return players[me.player - 1].Civ;
	}
	catch (e)
	{
		// sem dados de jogadores (missão, partida salva): fica ao acaso
	}
	return undefined;
}

/** Capítulo dos Space Marines, Legião do Caos (tools/dow/chapters.py, legions.py) ou Badab (badab.py): nome e emblema dele, arte e frases da facção-mãe. */
function chapterOf(civ)
{
	const factions = Engine.ReadJSONFile("gui/dow_civs/factions.json") || [];
	return factions.find(f => f.civ == civ && (f.parent || f.artParent));
}

function showArt(civ)
{
	const chapter = chapterOf(civ);
	if (chapter)
	{
		// Facção própria sobre a arte de outra (Badab, tools/dow/badab.py): artParent.
		showArt(chapter.parent || chapter.artParent);
		if (g_Loading.hasArt)
		{
			Engine.GetGUIObjectByName("artEmblem").sprite = "stretched:dow/atlas/banner_" + civ + ".png";
			Engine.GetGUIObjectByName("artFaction").caption = chapter.parent ? chapter.family + ": " + chapter.chapter : chapter.name;
			// Lema próprio (tips.json), senão o da facção-mãe.
			const own = g_Loading.data.factions[civ];
			if (own && own.motto)
				Engine.GetGUIObjectByName("artCaption").caption = own.motto;
		}
		return;
	}
	const files = g_Loading.art[civ];
	if (!files)
		return;
	Engine.GetGUIObjectByName("art").sprite = "stretched:" + pickRandom(files);
	const info = g_Loading.data.factions[civ] || {};
	Engine.GetGUIObjectByName("artEmblem").sprite = "stretched:dow/atlas/banner_" + civ + ".png";
	Engine.GetGUIObjectByName("artFaction").caption = info.name || civ;
	Engine.GetGUIObjectByName("artCaption").caption = info.motto || "";
	g_Loading.hasArt = true;
	fitLayout();
}

/**
 * Ajusta o layout à altura da tela (em pixels da interface, já com a escala
 * da interface): com pouca altura some a etiqueta da facção e, mais
 * apertado ainda, a frase e o subtítulo, e a dica ocupa a largura toda.
 */
function fitLayout()
{
	const height = Engine.GetGUIObjectByName("loadingRoot").getComputedSize().bottom;
	const compact = height < 430;
	Engine.GetGUIObjectByName("artTag").hidden = !g_Loading.hasArt || height < 420;
	Engine.GetGUIObjectByName("subtitle").hidden = compact;
	Engine.GetGUIObjectByName("quotePanel").hidden = compact;
	const tip = Engine.GetGUIObjectByName("tipPanel");
	tip.size = compact ?
		"32 " + Math.max(48, height - 262) + " 100%-32 100%-96" :
		"32 100%-262 58% 100%-96";
}

function showTip()
{
	const tip = pickRandom(g_Loading.data.tips);
	Engine.GetGUIObjectByName("tipTitle").caption = tip.title;
	Engine.GetGUIObjectByName("tipText").caption = tip.text;
	Engine.GetGUIObjectByName("tipIcon").sprite = "stretched:dow/atlas/" + (tip.icon || "info") + ".png";
	const quote = pickRandom(g_Loading.data.quotes);
	Engine.GetGUIObjectByName("quoteText").caption = "“" + quote.text + "”";
	Engine.GetGUIObjectByName("quoteAuthor").caption = "— " + quote.author;
}

function initTitle(data)
{
	let map = "";
	try
	{
		map = translate(data.attribs.settings.mapName);
	}
	catch (e)
	{
		map = "";
	}
	const random = data.attribs && data.attribs.mapType == "random";
	Engine.GetGUIObjectByName("title").caption = map ? sprintf(random ? "Gerando “%(map)s”" : "Carregando “%(map)s”", { "map": map }) : "Carregando";
	Engine.GetGUIObjectByName("subtitle").caption = pickRandom(g_Loading.data.subtitles);
}

function initProgress()
{
	const bar = Engine.GetGUIObjectByName("progressbar");
	const glow = Engine.GetGUIObjectByName("progressGlow");
	const text = Engine.GetGUIObjectByName("progressText");
	const stage = Engine.GetGUIObjectByName("progressStage");
	const showStage = Engine.ConfigDB_GetValue("user", "gui.loadingscreen.progressdescription") == "true";
	const stages = g_Loading.data.stages;
	stage.caption = stages[0];
	bar.onGameLoadProgress = (progression, description) => {
		// Como no jogo base: termina um pouco antes, para se ver a barra cheia.
		if (progression >= 100)
			return;
		const progress = progression + 1;
		bar.progress = progress;
		text.caption = progress + "%";
		stage.caption = showStage && description ? description : stages[Math.min(stages.length - 1, Math.floor(progress * stages.length / 100))];
		const size = bar.size;
		const glowSize = glow.size;
		glowSize.rleft = 0;
		glowSize.rright = 0;
		const width = bar.getComputedSize().right - bar.getComputedSize().left;
		glowSize.left = size.left + Math.round(width * progress / 100) - 2;
		glowSize.right = glowSize.left + 4;
		glow.size = glowSize;
	};
}

async function init(data)
{
	g_Loading = {
		"data": Engine.ReadJSONFile("gui/dow_loading/tips.json"),
		"art": loadingFactions(),
		"lastRotate": Date.now(),
		"hasArt": false
	};
	Engine.GetGUIObjectByName("loadingRoot").onWindowResized = fitLayout;
	const civs = Object.keys(g_Loading.art);
	let civ = playerCiv(data);
	if (!g_Loading.art[civ] && !(civ && chapterOf(civ)))
		civ = civs.length ? pickRandom(civs) : undefined;
	if (civ)
		showArt(civ);
	fitLayout();
	initTitle(data);
	showTip();
	initProgress();

	// Troca a dica e a frase de tempos em tempos enquanto carrega.
	Engine.GetGUIObjectByName("tipTitle").onTick = () => {
		if (Date.now() - g_Loading.lastRotate < ROTATE_MS)
			return;
		g_Loading.lastRotate = Date.now();
		showTip();
	};

	Engine.SetCursor("cursor-wait");

	return new Promise(closePageCallback =>
	{
		globalThis.reallyStartGame = () =>
		{
			Engine.ResetCursor();
			closePageCallback({ [Engine.openRequest]: {
				"page": "page_session.xml",
				"argument": data
			} });
		};
		globalThis.cancelOnLoadGameError = async(errorMessage) =>
		{
			Engine.ResetCursor();
			Engine.EndGame();

			if (Engine.HasXmppClient())
				Engine.StopXmppClient();

			await Engine.OpenChildPage("page_msgbox.xml", {
				"width": 500,
				"height": 200,
				"message": errorMessage,
				"title": translate("Loading Aborted"),
				"mode": 2
			});

			closePageCallback({ [Engine.openRequest]: { "page": "page_pregame.xml" } });
		};
	});
}
