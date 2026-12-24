/**
 * 40k Wars: tela de fim de partida no estilo Dawn of War
 * (gui/session/session_objects/dow_endgame.xml).
 *
 * Substitui a caixa "Você venceu!/Você foi derrotado!" do jogo base
 * (QuitConfirmationDefeat.confirmExit): quando o jogador local vence ou perde,
 * a partida mostra o brasão (VITÓRIA/DERROTA e o nome do mapa) e três abas:
 *   Progressão    duração, objetivos da partida, o herói da facção com o nível
 *                 de carreira e as conquistas com barra de progresso;
 *   Estatísticas  unidades, baixas, prédios e recursos de cada jogador;
 *   Gráficos      a curva no tempo de uma estatística, por jogador.
 * A carreira (experiência e os totais das conquistas) fica guardada na
 * configuração do usuário (w40k.career.*) e soma uma vez por partida.
 * No modo FPS (zz_fps_hud.js) a tela não aparece: ele tem a faixa própria.
 */
var g_DowEnd = {
	"won": false,
	"closeSession": undefined,
	"tab": 0,
	"graph": 0,
	"data": null,
	"career": null
};

var DOW_END_TABS = ["PROGRESSÃO", "ESTATÍSTICAS", "GRÁFICOS"];

var DOW_END_OBJECTIVES = {
	"conquest": "Destruir todas as unidades e estruturas inimigas",
	"conquest_structures": "Destruir todas as estruturas inimigas",
	"conquest_units": "Destruir todas as unidades inimigas",
	"wonder": "Erguer e manter uma Maravilha",
	"capture_the_relic": "Capturar e manter as relíquias",
	"regicide": "Proteger o herói e abater os heróis inimigos"
};

/** Estatísticas (sequências da simulação): [rótulo, função(estado, índice)]. */
var DOW_END_STATS = [
	["UNIDADES\nTREINADAS", (s, i) => dowEndSeq(s.sequences.unitsTrained, i)],
	["BAIXAS", (s, i) => dowEndSeq(s.sequences.unitsLost, i)],
	["INIMIGOS\nABATIDOS", (s, i) => dowEndSeq(s.sequences.enemyUnitsKilled, i)],
	["ESTRUTURAS\nERGUIDAS", (s, i) => dowEndSeq(s.sequences.buildingsConstructed, i)],
	["ESTRUTURAS\nDESTRUÍDAS", (s, i) => dowEndSeq(s.sequences.enemyBuildingsDestroyed, i)],
	["RECURSOS\nCOLETADOS", (s, i) => dowEndSeq(s.sequences.resourcesGathered, i)]
];

var DOW_END_GRAPHS = [
	["Inimigos abatidos", 2], ["Baixas", 1], ["Unidades treinadas", 0], ["Recursos coletados", 5], ["Estruturas destruídas", 4]
];

/** Conquistas da carreira: chave, nome, descrição, meta, ícone. */
var DOW_END_ACHIEVEMENTS = [
	["kills", "Sangue para a Guerra", "Abata um total de 10.000 inimigos.", 10000, "session/icons/special/orbital.png"],
	["decisive", "Vitória Decisiva", "Vença 10 partidas em menos de 15 minutos.", 10, "session/icons/special/imperial_artillery.png"],
	["trained", "Reúna o Exército", "Produza um total de 5.000 unidades.", 5000, "session/icons/special/drop_pod.png"],
	["razed", "Arrasar as Fortalezas", "Destrua um total de 500 estruturas inimigas.", 500, "session/icons/special/strategic_bomber.png"],
	["wins", "Só Existe a Guerra", "Vença um total de 150 partidas.", 150, "session/icons/special/imperial_valkyrie.png"]
];

function dowEndSeq(seq, i)
{
	if (!seq)
		return 0;
	if (Array.isArray(seq))
		return seq[i] || 0;
	if (seq.total)
		return seq.total[i] || 0;
	let sum = 0;
	for (const key in seq)
		if (Array.isArray(seq[key]))
			sum += seq[key][i] || 0;
	return sum;
}

function dowEndObj(name)
{
	return Engine.GetGUIObjectByName(name);
}

function dowEndInit()
{
	if (Engine.IsAtlasRunning() || typeof QuitConfirmationDefeat == "undefined")
		return;
	const base = QuitConfirmationDefeat.prototype.confirmExit;
	QuitConfirmationDefeat.prototype.confirmExit = function(won, closeSession)
	{
		if (g_IsNetworked && !g_IsNetworkedActive)
			return;
		if (typeof g_FPS != "undefined" && g_FPS.active)
		{
			base.call(this, won, closeSession);
			return;
		}
		unregisterSimulationUpdateHandler(this.confirmHandler);
		dowEndShow(won, closeSession);
	};

	for (let n = 0; n < 3; ++n)
	{
		dowEndObj("dowEndTab[" + n + "]").size = (n * 200) + " 0 " + (n * 200 + 196) + " 36";
		dowEndObj("dowEndTabText[" + n + "]").caption = DOW_END_TABS[n];
		dowEndObj("dowEndTab[" + n + "]").onPress = dowEndSetTab.bind(null, n);
	}
	for (let n = 0; n < DOW_END_GRAPHS.length; ++n)
	{
		const w = 100 / DOW_END_GRAPHS.length;
		dowEndObj("dowEndGraphBtn[" + n + "]").size = (n * w) + "%+8 8 " + ((n + 1) * w) + "%-8 40";
		dowEndObj("dowEndGraphBtnText[" + n + "]").caption = DOW_END_GRAPHS[n][0];
		dowEndObj("dowEndGraphBtn[" + n + "]").onPress = dowEndSetGraph.bind(null, n);
	}
	dowEndObj("dowEndBattlefield").onPress = () => dowEndOpen(false);
	dowEndObj("dowEndReopen").onPress = () => dowEndOpen(true);
	dowEndObj("dowEndSummary").onPress = () => g_DowEnd.closeSession && g_DowEnd.closeSession(true);
	dowEndObj("dowEndMenu").onPress = () => g_DowEnd.closeSession && g_DowEnd.closeSession(false);
}

function dowEndShow(won, closeSession)
{
	g_DowEnd.won = won;
	g_DowEnd.closeSession = closeSession;
	closeOpenDialogs();

	const player = Engine.GetPlayerID();
	const civ = g_Players[player] ? g_Players[player].civ : "imperial";
	const meta = Engine.GuiInterfaceCall("GetReplayMetadata");
	g_DowEnd.data = meta && meta.playerStates;
	const ms = GetSimState().timeElapsed || 0;

	dowEndObj("dowEndCrest").sprite = "stretched:dow/endgame/crest_" + (won ? "victory" : "defeat") + ".png";
	const mapName = g_InitAttributes.settings.Name || (g_InitAttributes.map || "").split("/").pop().replace(/_/g, " ");
	dowEndObj("dowEndMap").caption = translate(mapName);
	dowEndObj("dowEndReopenText").caption = won ? "VITÓRIA — VOLTAR" : "DERROTA — VOLTAR";

	// Progressão: duração e objetivos
	dowEndObj("dowEndDuration").caption = timeToString(ms);
	// Campanha (batalha 3D da Cruzada de Armageddon): o objetivo é a batalha
	// e o botão volta ao mapa da campanha (getNextPageOpenRequest)
	const campaign = !!g_InitAttributes.campaignData;
	dowEndObj("dowEndMenuText").caption = campaign ? "VOLTAR À CAMPANHA" : "MENU PRINCIPAL";
	const conditions = (g_InitAttributes.settings.VictoryConditions || []).filter(c => DOW_END_OBJECTIVES[c]);
	if (campaign)
		conditions.splice(0, conditions.length, "campaign");
	else if (!conditions.length)
		conditions.push("conquest");
	for (let n = 0; n < 5; ++n)
	{
		const shown = n < conditions.length;
		dowEndObj("dowEndObjective[" + n + "]").hidden = !shown;
		if (!shown)
			continue;
		dowEndObj("dowEndObjective[" + n + "]").size = "8 " + (92 + n * 44) + " 100%-8 " + (132 + n * 44);
		dowEndObj("dowEndObjectiveIcon[" + n + "]").sprite = "stretched:dow/ui/" + (won ? "dot_active.png" : "dot.png");
		dowEndObj("dowEndObjectiveText[" + n + "]").caption = conditions[n] == "campaign" ?
			"Vencer a " + translate(g_InitAttributes.settings.Name || "batalha").replace(/^Batalha/, "batalha") +
			": derrotar os batalhões inimigos e manter o campo" : DOW_END_OBJECTIVES[conditions[n]];
		dowEndObj("dowEndObjectiveText[" + n + "]").textcolor = won ? "150 145 135" : "220 205 185";
	}

	// Herói da facção
	const hero = "art/textures/ui/dow/civs/hero_" + civ + ".png";
	const heroBase = "art/textures/ui/dow/civs/hero_" + (g_CivData[civ] && g_CivData[civ].ArtParent || "imperial") + ".png";
	const tex = Engine.TextureExists(hero) ? hero : Engine.TextureExists(heroBase) ? heroBase : "art/textures/ui/dow/civs/hero_imperial.png";
	dowEndObj("dowEndHero").sprite = "stretched:" + tex.replace("art/textures/ui/", "");
	dowEndObj("dowEndCiv").caption = g_CivData[civ] ? translate(g_CivData[civ].Name) : "";

	dowEndCareer(player, won, ms);
	dowEndStats();
	dowEndSetTab(0);
	dowEndSetGraph(0);
	dowEndOpen(true);
}

/** Abre a tela (tela cheia) ou a fecha, deixando só o botão de voltar a ela. */
function dowEndOpen(open)
{
	const root = dowEndObj("dowEndRoot");
	root.size = open ? "0 0 100% 100%" : "50%-130 40 50%+130 80";
	root.hidden = false;
	dowEndObj("dowEnd").hidden = !open;
	dowEndObj("dowEndReopen").hidden = open;
}

function dowEndLast(state)
{
	return state && state.sequences && state.sequences.time ? state.sequences.time.length - 1 : -1;
}

/** Carreira: soma a partida uma vez e mostra o nível e as conquistas. */
function dowEndCareer(player, won, ms)
{
	const get = key => +(Engine.ConfigDB_GetValue("user", "w40k.career." + key) || 0);
	const set = (key, value) => Engine.ConfigDB_CreateAndSaveValue("user", "w40k.career." + key, String(value));
	const state = g_DowEnd.data && g_DowEnd.data[player];
	const i = dowEndLast(state);
	const match = {
		"kills": i >= 0 ? DOW_END_STATS[2][1](state, i) : 0,
		"trained": i >= 0 ? DOW_END_STATS[0][1](state, i) : 0,
		"razed": i >= 0 ? DOW_END_STATS[4][1](state, i) : 0,
		"wins": won ? 1 : 0,
		"decisive": won && ms < 15 * 60 * 1000 ? 1 : 0
	};
	const gained = Math.round(match.kills * 10 + match.razed * 40 + match.trained * 2 + (won ? 600 : 200));
	if (!g_DowEnd.career && player > 0 && !g_IsReplay)
	{
		for (const key in match)
			set(key, get(key) + match[key]);
		set("xp", get("xp") + gained);
	}
	g_DowEnd.career = true;

	// nível n precisa de 500·n·(n+1)/2 de experiência
	const xp = get("xp");
	let level = 1;
	while (xp >= 250 * level * (level + 1))
		++level;
	const lo = 250 * (level - 1) * level, hi = 250 * level * (level + 1);
	const frac = Math.max(0, Math.min(1, (xp - lo) / (hi - lo)));
	dowEndObj("dowEndLevel").caption = String(level);
	// barra de 164 px até 100%-12: a direita anda frac do caminho
	const bar = dowEndObj("dowEndLevelBar");
	const size = bar.size;
	size.rright = frac * 100;
	size.right = 164 - frac * 176;
	bar.size = size;
	dowEndObj("dowEndXp").caption = "+" + gained + " XP   (" + (xp - lo) + "/" + (hi - lo) + ")";

	// as linhas dividem a altura da coluna (telas baixas: 768 px)
	const box = dowEndObj("dowEndAchBox").getComputedSize();
	const rowH = Math.min(96, Math.floor((box.bottom - box.top - 6) / DOW_END_ACHIEVEMENTS.length));
	DOW_END_ACHIEVEMENTS.forEach(([key, title, desc, goal, icon], n) => {
		const have = Math.min(goal, get(key));
		dowEndObj("dowEndAch[" + n + "]").size = "6 " + (6 + n * rowH) + " 100%-6 " + (rowH - 2 + n * rowH);
		dowEndObj("dowEndAchIcon[" + n + "]").sprite = "stretched:" + icon;
		dowEndObj("dowEndAchTitle[" + n + "]").caption = title;
		dowEndObj("dowEndAchTitle[" + n + "]").textcolor = have >= goal ? "255 215 110" : "235 225 200";
		dowEndObj("dowEndAchDesc[" + n + "]").caption = desc;
		const b = dowEndObj("dowEndAchBar[" + n + "]");
		const s = b.size;
		// de 6 px até 72%-4: a direita anda a fração da meta
		s.rright = 72 * have / goal;
		s.right = 6 - 10 * have / goal;
		b.size = s;
		dowEndObj("dowEndAchCount[" + n + "]").caption = dowEndShort(have) + "/" + dowEndShort(goal);
	});
}

function dowEndShort(v)
{
	return v >= 1000 ? (Math.round(v / 100) / 10) + "k" : String(v);
}

function dowEndPlayers()
{
	const out = [];
	for (let p = 1; p < g_Players.length; ++p)
		if (g_DowEnd.data && g_DowEnd.data[p])
			out.push(p);
	return out;
}

function dowEndColor(p)
{
	const c = g_Players[p] && g_Players[p].color;
	return c ? Math.round(c.r) + " " + Math.round(c.g) + " " + Math.round(c.b) : "255 255 255";
}

function dowEndStats()
{
	const cols = DOW_END_STATS.length + 1;
	const first = 22;
	const w = (100 - first) / (cols - 1);
	const left = c => c == 0 ? 0 : first + (c - 1) * w;
	const right = c => c == 0 ? first : first + c * w;
	for (let c = 0; c < 7; ++c)
	{
		const head = dowEndObj("dowEndHead[" + c + "]");
		head.size = left(c) + "%+8 6 " + right(c) + "%-8 44";
		head.caption = c == 0 ? "JOGADOR" : DOW_END_STATS[c - 1][0];
	}
	const players = dowEndPlayers();
	for (let r = 0; r < 8; ++r)
	{
		const row = dowEndObj("dowEndRow[" + r + "]");
		const p = players[r];
		row.hidden = p === undefined;
		if (p === undefined)
			continue;
		row.size = "8 " + (50 + r * 44) + " 100%-8 " + (90 + r * 44);
		row.sprite = p == Engine.GetPlayerID() ? "color:70 52 24 220" : "color:30 28 26 200";
		const state = g_DowEnd.data[p];
		const i = dowEndLast(state);
		for (let c = 0; c < 7; ++c)
		{
			const cell = dowEndObj("dowEndCell[" + r + "][" + c + "]");
			cell.size = left(c) + "% 0 " + right(c) + "% 100%";
			if (c == 0)
			{
				cell.caption = g_Players[p].name + (state.state == "won" ? " (vitória)" : state.state == "defeated" ? " (derrota)" : "");
				cell.textcolor = dowEndColor(p);
			}
			else
				cell.caption = i >= 0 ? String(Math.round(DOW_END_STATS[c - 1][1](state, i))) : "-";
		}
	}
}

function dowEndSetTab(n)
{
	g_DowEnd.tab = n;
	for (let k = 0; k < 3; ++k)
	{
		dowEndObj("dowEndPage[" + k + "]").hidden = k != n;
		dowEndObj("dowEndTab[" + k + "]").sprite = "stretched:dow/ui/" + (k == n ? "button_gold.png" : "button_dark.png");
		dowEndObj("dowEndTab[" + k + "]").sprite_over = "stretched:dow/ui/" + (k == n ? "button_gold_over.png" : "button_dark_over.png");
		dowEndObj("dowEndTabText[" + k + "]").textcolor = k == n ? "30 18 8" : "225 215 190";
		dowEndObj("dowEndTabText[" + k + "]").font = k == n ? "sans-bold-16" : "sans-bold-stroke-16";
	}
}

function dowEndSetGraph(n)
{
	g_DowEnd.graph = n;
	for (let k = 0; k < DOW_END_GRAPHS.length; ++k)
	{
		dowEndObj("dowEndGraphBtn[" + k + "]").sprite = "stretched:dow/ui/" + (k == n ? "button_gold.png" : "button_dark.png");
		dowEndObj("dowEndGraphBtnText[" + k + "]").textcolor = k == n ? "30 18 8" : "225 215 190";
		dowEndObj("dowEndGraphBtnText[" + k + "]").font = k == n ? "sans-bold-13" : "sans-bold-stroke-13";
	}
	const stat = DOW_END_STATS[DOW_END_GRAPHS[n][1]][1];
	const series = [], colors = [], legend = [];
	for (const p of dowEndPlayers())
	{
		const state = g_DowEnd.data[p];
		const data = [];
		for (const i in state.sequences.time)
			data.push({ "x": state.sequences.time[i], "y": stat(state, +i) });
		series.push(data);
		colors.push(dowEndColor(p));
		legend.push(coloredText(g_Players[p].name, dowEndColor(p)));
	}
	const chart = dowEndObj("dowEndChart");
	chart.series_color = colors;
	chart.series = series;
	dowEndObj("dowEndLegend").caption = legend.join("     ");
}

registerPlayersInitHandler(dowEndInit);
