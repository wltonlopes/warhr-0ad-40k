/**
 * warhr (Modo FPS): tela de escolha do Warhammer 40.000 FPS.
 * Raça (8 jogáveis) -> classe de guerreiro (4) -> esquadrão (3) -> raça inimiga (8)
 * -> missão (4) -> dificuldade (4). Tudo vem de simulation/data/w40k/game.json e
 * missions.json; a escolha vai em settings.W40k e o jogo usa o mapa aleatório
 * maps/random/w40k_ascension_fps com a condição de vitória "w40k_fps".
 */
var g_WK = {
	"resolve": null,
	"data": null,
	"missions": [],
	"races": [],      // jogáveis
	"enemies": [],    // todas
	"diffs": [],
	"race": 0,
	"cls": 0,
	"squad": 0,
	"enemy": 0,
	"mission": 0,
	"diff": 1
};

const WK_SEL = "color: 120 80 30 235";
const WK_NORM = "color: 30 26 22 220";
const WK_OFF = "color: 18 16 14 160";
const WK_GOLD = "235 190 90";

function wkObj(name)
{
	return Engine.GetGUIObjectByName(name);
}

function wkSprite(path, fallback)
{
	return "stretched:" + (Engine.TextureExists("art/textures/ui/" + path) ? path : fallback);
}

function init()
{
	g_WK.data = Engine.ReadJSONFile("simulation/data/w40k/game.json");
	g_WK.missions = Engine.ReadJSONFile("simulation/data/w40k/missions.json").Missions;
	g_WK.enemies = Object.keys(g_WK.data.Races);
	g_WK.races = g_WK.enemies.filter(r => g_WK.data.Races[r].playable);
	g_WK.diffs = Object.keys(g_WK.data.Difficulties);
	g_WK.enemy = g_WK.enemies.indexOf("orks");

	const saved = Engine.ConfigDB_GetValue("user", "fps.lastchoice40k");
	if (saved)
	{
		const [race, cls, squad, enemy, mission, diff] = saved.split(" ");
		g_WK.race = Math.max(0, g_WK.races.indexOf(race));
		const R = wkRace();
		g_WK.cls = Math.max(0, Object.keys(R.classes).indexOf(cls));
		g_WK.squad = Math.max(0, Object.keys(R.squads).indexOf(squad));
		g_WK.enemy = Math.max(0, g_WK.enemies.indexOf(enemy));
		g_WK.mission = Math.max(0, g_WK.missions.findIndex(m => m.id == mission));
		g_WK.diff = Math.max(0, g_WK.diffs.indexOf(diff));
	}
	wkFixEnemy();

	// Tamanhos (atributos XML não fazem contas com o índice).
	for (let i = 0; i < 8; ++i)
		wkObj("wkRace[" + i + "]").size = (14 + i * 151) + " 26 " + (159 + i * 151) + " 84";
	for (let i = 0; i < 4; ++i)
	{
		wkObj("wkClass[" + i + "]").size = (14 + i * 96) + " 36 " + (104 + i * 96) + " 140";
		wkObj("wkMission[" + i + "]").size = "14 " + (36 + i * 34) + " 100%-14 " + (66 + i * 34);
		wkObj("wkDiff[" + i + "]").size = (14 + i * 94) + " 198 " + (102 + i * 94) + " 226";
	}
	for (let i = 0; i < 3; ++i)
		wkObj("wkSquad[" + i + "]").size = "14 " + (36 + i * 34) + " 100%-14 " + (66 + i * 34);
	for (let i = 0; i < 8; ++i)
		wkObj("wkEnemy[" + i + "]").size = (14 + i * 47) + " 230 " + (58 + i * 47) + " 274";

	// Cliques (o motor não troca o índice dentro de <action> nos <repeat>).
	const bind = (name, n, fn) => {
		for (let i = 0; i < n; ++i)
			wkObj(name + "[" + i + "]").onPress = () => fn(i);
	};
	bind("wkRace", 8, wkSelectRace);
	bind("wkClass", 4, wkSelectClass);
	bind("wkSquad", 3, wkSelectSquad);
	bind("wkEnemy", 8, wkSelectEnemy);
	bind("wkMission", 4, wkSelectMission);
	bind("wkDiff", 4, wkSelectDiff);

	g_WK.races.forEach((id, i) => {
		const R = g_WK.data.Races[id];
		wkObj("wkRaceEmblem[" + i + "]").sprite = "stretched:" + R.emblem;
		wkObj("wkRaceName[" + i + "]").caption = R.name;
		wkObj("wkRace[" + i + "]").tooltip = R.desc;
	});
	for (let i = g_WK.races.length; i < 8; ++i)
		wkObj("wkRace[" + i + "]").hidden = true;
	g_WK.enemies.forEach((id, i) => {
		const R = g_WK.data.Races[id];
		wkObj("wkEnemyEmblem[" + i + "]").sprite = "stretched:" + R.emblem;
		wkObj("wkEnemy[" + i + "]").tooltip = R.name;
	});
	g_WK.missions.forEach((m, i) => {
		wkObj("wkMission[" + i + "]").caption = m.title;
	});
	g_WK.diffs.forEach((id, i) => {
		wkObj("wkDiff[" + i + "]").caption = g_WK.data.Difficulties[id].name;
	});
	wkObj("wkStart").tooltip = [
		"W A S D — andar · Shift — correr",
		"Mouse — girar a visão (mira no centro)",
		"Botão esquerdo — atirar · R — recarregar",
		"1 / 2 / 3 / roda — trocar de arma",
		"F — golpe corpo a corpo · G — granada · Q — habilidade",
		"Esquadrão: Z comigo · X segurar · E atacar",
		"C — 3ª pessoa · V — mira livre (3ª pessoa) · F1 — ajuda"
	].join("\n");
	wkRefresh();

	return new Promise(resolve => {
		g_WK.resolve = resolve;
	});
}

function wkRace()
{
	return g_WK.data.Races[g_WK.races[g_WK.race]];
}

/** O inimigo não pode ser a própria raça. */
function wkFixEnemy()
{
	if (g_WK.enemies[g_WK.enemy] == g_WK.races[g_WK.race])
		g_WK.enemy = g_WK.enemies.indexOf(g_WK.races[g_WK.race] == "orks" ? "marines" : "orks");
}

function wkSelectRace(i)
{
	if (i >= g_WK.races.length)
		return;
	g_WK.race = i;
	g_WK.cls = 0;
	g_WK.squad = 0;
	wkFixEnemy();
	wkRefresh();
}

function wkSelectClass(i)
{
	if (i < Object.keys(wkRace().classes).length)
		g_WK.cls = i;
	wkRefresh();
}

function wkSelectSquad(i)
{
	if (i < Object.keys(wkRace().squads).length)
		g_WK.squad = i;
	wkRefresh();
}

function wkSelectEnemy(i)
{
	if (g_WK.enemies[i] == g_WK.races[g_WK.race])
		return;
	g_WK.enemy = i;
	wkRefresh();
}

function wkSelectMission(i)
{
	g_WK.mission = i;
	wkRefresh();
}

function wkSelectDiff(i)
{
	g_WK.diff = i;
	wkRefresh();
}

/** Troca {us}, {enemy}... como a simulação fará (FpsMission.FillText). */
function wkFill(text)
{
	const us = wkRace(), en = g_WK.data.Races[g_WK.enemies[g_WK.enemy]];
	const vars = { "us": us.short, "usAdj": us.adj, "cry": us.cry, "enemy": en.short, "enemyAdj": en.adj, "leader": en.leader };
	return (text || "").replace(/\{([A-Za-z]+)(?::([a-z_]+))?\}/g, (all, key, arg) =>
		key == "S" ? en.structureNames[arg] || arg :
		key == "R" ? en.roleNames[arg] || arg :
		vars[key] !== undefined ? vars[key] : all);
}

function wkUnitName(race, template)
{
	for (const id in race.units)
		if (race.units[id].template == template)
			return race.units[id].name;
	return template.split("/").pop();
}

function wkWeaponLine(id)
{
	const d = g_WK.data.Weapons[id];
	const dmg = Object.keys(d.damage).reduce((a, k) => a + d.damage[k], 0);
	const kind = d.type == "melee" ? ", corpo a corpo" : d.type == "flame" ? ", alcance " + d.range + " m" : d.type == "beam" ? ", feixe" : "";
	return "• " + d.name + " — dano " + dmg + (d.mag > 0 ? ", pente " + d.mag : "") + kind;
}

function wkRefresh()
{
	const raceId = g_WK.races[g_WK.race];
	const R = wkRace();
	const clsIds = Object.keys(R.classes);
	const squadIds = Object.keys(R.squads);

	// Raças
	g_WK.races.forEach((id, i) => {
		wkObj("wkRace[" + i + "]").sprite = i == g_WK.race ? WK_SEL : WK_NORM;
	});

	// Classes
	wkObj("wkClassHeader").caption = "CLASSE DE GUERREIRO — " + R.short.toUpperCase();
	for (let i = 0; i < 4; ++i)
	{
		const btn = wkObj("wkClass[" + i + "]");
		btn.hidden = i >= clsIds.length;
		if (btn.hidden)
			continue;
		const c = R.classes[clsIds[i]];
		btn.sprite = i == g_WK.cls ? WK_SEL : WK_NORM;
		wkObj("wkClassPortrait[" + i + "]").sprite = wkSprite(c.portrait, R.emblem);
		wkObj("wkClassName[" + i + "]").caption = c.name;
		btn.tooltip = c.desc;
	}
	const c = R.classes[clsIds[g_WK.cls]];
	const ab = g_WK.data.Abilities[c.ability];
	const melee = g_WK.data.Melee[c.melee];
	wkObj("wkClassTitle").caption = c.name;
	wkObj("wkClassInfo").caption = [
		c.desc, "",
		"[color=\"" + WK_GOLD + "\"]Armas[/color]", ...c.weapons.map(wkWeaponLine),
		"• " + melee.name + " (F)" + (c.grenades ? " · " + c.grenades + " granadas (G)" : ""), "",
		"[color=\"" + WK_GOLD + "\"]Habilidade (Q): " + (c.abilityName || ab.name) + "[/color]", ab.desc, "",
		"Vida " + c.hp + " · velocidade " + c.speed + " · corrida ×" + c.sprint
	].join("\n");

	// Esquadrão
	for (let i = 0; i < 3; ++i)
	{
		const btn = wkObj("wkSquad[" + i + "]");
		btn.hidden = i >= squadIds.length;
		if (btn.hidden)
			continue;
		btn.caption = R.squads[squadIds[i]].name;
		btn.sprite = i == g_WK.squad ? WK_SEL : WK_NORM;
	}
	const sq = R.squads[squadIds[g_WK.squad]];
	wkObj("wkSquadInfo").caption = sq.desc + "\n[color=\"190 185 165\"]" +
		sq.units.map(([t, n]) => n + "× " + wkUnitName(R, t)).join(" · ") + "[/color]";

	// Inimigo
	g_WK.enemies.forEach((id, i) => {
		const self = id == raceId;
		const btn = wkObj("wkEnemy[" + i + "]");
		btn.sprite = self ? WK_OFF : i == g_WK.enemy ? WK_SEL : WK_NORM;
		btn.enabled = !self;
		wkObj("wkEnemyEmblem[" + i + "]").sprite = (self ? "stretched:grayscale:" : "stretched:") + g_WK.data.Races[id].emblem;
	});
	const E = g_WK.data.Races[g_WK.enemies[g_WK.enemy]];
	const roleLine = role => E.roleNames[role] ? "• " + E.roleNames[role] : null;
	wkObj("wkEnemyInfo").caption = [
		"[color=\"" + WK_GOLD + "\"]" + E.name + "[/color]", E.desc, "",
		"[color=\"" + WK_GOLD + "\"]Forças[/color]",
		...["line", "melee", "heavy", "elite", "walker", "vehicle"].map(roleLine).filter(x => x),
		"• Líder: " + E.leader + " (" + E.roleNames.boss + ")"
	].join("\n");

	// Missões
	g_WK.missions.forEach((m, i) => {
		wkObj("wkMission[" + i + "]").sprite = i == g_WK.mission ? WK_SEL : WK_NORM;
	});
	const m = g_WK.missions[g_WK.mission];
	wkObj("wkBrief").caption = "[color=\"200 190 160\"]" + m.year + "[/color]\n" + wkFill(m.brief) +
		"\n\n[color=\"" + WK_GOLD + "\"]Objetivos[/color]\n" +
		m.phases.map((p, k) => (k + 1) + ". " + wkFill(p.text)).join("\n");

	// Dificuldade
	g_WK.diffs.forEach((id, i) => {
		wkObj("wkDiff[" + i + "]").sprite = i == g_WK.diff ? WK_SEL : WK_NORM;
	});
	const d = g_WK.data.Difficulties[g_WK.diffs[g_WK.diff]];
	wkObj("wkDiffInfo").caption = "Dano recebido ×" + d.damageTaken + " · inimigos ×" + d.waveScale + " · vidas " + d.lives;

	wkObj("wkSummary").caption = c.name + " (" + R.short + ") com " + sq.name + "\ncontra " + E.name + " — " + m.title;
}

function wkChoice()
{
	const R = wkRace();
	return {
		"race": g_WK.races[g_WK.race],
		"cls": Object.keys(R.classes)[g_WK.cls],
		"squad": Object.keys(R.squads)[g_WK.squad],
		"enemy": g_WK.enemies[g_WK.enemy],
		"mission": g_WK.missions[g_WK.mission].id,
		"difficulty": g_WK.diffs[g_WK.diff]
	};
}

/**
 * Teste automático (fps.autotest.menu=true): percorre todas as raças, classes,
 * esquadrões e inimigos conferindo os dados, depois inicia a escolha de
 * fps.autotest.choice ("raça classe esquadrão inimigo missão dificuldade") ou a atual.
 */
function wkTick()
{
	if (Engine.ConfigDB_GetValue("user", "fps.autotest.menu") != "true")
		return;
	g_WK.ticks = (g_WK.ticks || 0) + 1;
	if (g_WK.ticks == 30)
		wkSelfTest();
	if (g_WK.ticks == 60)
	{
		const forced = Engine.ConfigDB_GetValue("user", "fps.autotest.choice");
		if (forced)
		{
			const [race, cls, squad, enemy, mission, diff, extra] = forced.split(",");
			g_WK.spawnAll = extra == "spawnall";
			g_WK.showcase = extra == "showcase";
			g_WK.supportTest = extra == "support";
			wkSelectRace(Math.max(0, g_WK.races.indexOf(race)));
			wkSelectClass(Math.max(0, Object.keys(wkRace().classes).indexOf(cls)));
			wkSelectSquad(Math.max(0, Object.keys(wkRace().squads).indexOf(squad)));
			wkSelectEnemy(Math.max(0, g_WK.enemies.indexOf(enemy)));
			wkSelectMission(Math.max(0, g_WK.missions.findIndex(x => x.id == mission)));
			wkSelectDiff(Math.max(0, g_WK.diffs.indexOf(diff)));
		}
	}
	if (g_WK.ticks == 300)
		wkStart();
}

function wkSelfTest()
{
	let problems = 0, combos = 0;
	const fail = msg => { ++problems; error("w40k menu: " + msg); };
	const before = [g_WK.race, g_WK.cls, g_WK.squad, g_WK.enemy, g_WK.mission];
	for (let r = 0; r < g_WK.races.length; ++r)
	{
		wkObj("wkRace[" + r + "]").onPress();
		if (g_WK.race != r)
			fail("clique na raça " + r + " não funcionou");
		const R = wkRace();
		if (!Engine.TextureExists("art/textures/ui/" + R.emblem))
			fail("emblema ausente " + R.emblem);
		const clsIds = Object.keys(R.classes);
		if (clsIds.length != 4)
			fail(g_WK.races[r] + ": " + clsIds.length + " classes");
		for (let k = 0; k < clsIds.length; ++k)
		{
			wkObj("wkClass[" + k + "]").onPress();
			if (g_WK.cls != k)
				fail("clique na classe " + k + " não funcionou");
			const c = R.classes[clsIds[k]];
			if (!Engine.TextureExists("art/textures/ui/" + c.portrait))
				fail("retrato ausente " + c.portrait);
			for (const w of c.weapons)
				if (!g_WK.data.Weapons[w])
					fail(clsIds[k] + ": arma desconhecida " + w);
			if (!g_WK.data.Melee[c.melee] || !g_WK.data.Abilities[c.ability])
				fail(clsIds[k] + ": golpe/habilidade desconhecidos");
			if (wkObj("wkClassTitle").caption != c.name)
				fail(clsIds[k] + ": painel não atualizou");
			++combos;
		}
		for (let s = 0; s < Object.keys(R.squads).length; ++s)
		{
			wkObj("wkSquad[" + s + "]").onPress();
			if (!wkObj("wkSquadInfo").caption)
				fail("esquadrão sem texto");
		}
		for (let e = 0; e < g_WK.enemies.length; ++e)
		{
			wkObj("wkEnemy[" + e + "]").onPress();
			if (g_WK.enemies[g_WK.enemy] == g_WK.races[r])
				fail("inimigo igual à própria raça: " + g_WK.races[r]);
			for (let mi = 0; mi < g_WK.missions.length; ++mi)
			{
				wkObj("wkMission[" + mi + "]").onPress();
				if (/\{[A-Za-z:_]+\}/.test(wkObj("wkBrief").caption))
					fail("texto sem substituir: " + g_WK.missions[mi].id + " vs " + g_WK.enemies[e]);
			}
		}
	}
	[g_WK.race, g_WK.cls, g_WK.squad, g_WK.enemy, g_WK.mission] = before;
	wkFixEnemy();
	wkRefresh();
	warn("w40k menu: autoteste " + (problems ? "com " + problems + " problema(s)" : "ok") + " — " +
		g_WK.races.length + " raças, " + combos + " classes, " + g_WK.enemies.length + " inimigos, " + g_WK.missions.length + " missões.");
}

function wkBack()
{
	g_WK.resolve({ [Engine.openRequest]: { "page": "page_pregame.xml" } });
}

function wkStart()
{
	const choice = wkChoice();
	const R = wkRace();
	const E = g_WK.data.Races[choice.enemy];
	const m = g_WK.missions[g_WK.mission];
	Engine.ConfigDB_CreateAndSaveValue("user", "fps.lastchoice40k",
		[choice.race, choice.cls, choice.squad, choice.enemy, choice.mission, choice.difficulty].join(" "));

	// Câmera na altura dos olhos da classe (lida pelo motor quando a partida começa).
	fpsApplyCameraConfig(R.classes[choice.cls].eye);

	const name = Engine.ConfigDB_GetValue("user", "playername.singleplayer") || Engine.GetSystemUsername();
	g_WK.resolve({ [Engine.openRequest]: {
		"page": "page_autostart.xml",
		"argument": {
			"attribs": {
				"mapType": "random",
				"map": "maps/random/w40k_ascension_fps",
				"settings": {
					"Name": wkFill(m.title),
					"Size": 256,
					"Seed": m.seed || 1,
					"AISeed": 1,
					"PlayerData": [
						{ "Civ": "w40k_" + choice.race, "Name": name, "Team": -1 },
						{ "Civ": "w40k_" + choice.enemy, "Name": E.name, "Team": -1 }
					],
					"VictoryConditions": ["w40k_fps"],
					"W40k": Object.assign({ "spawnAll": !!g_WK.spawnAll, "showcase": !!g_WK.showcase, "supportTest": !!g_WK.supportTest }, choice),
					"CheatsEnabled": false
				}
			},
			"playerAssignments": {
				"local": { "player": 1, "name": name }
			},
			"storeReplay": true
		}
	} });
}
