/**
 * Batalha 3D da campanha 40k Wars (trigger de maps/random/wh40k_battle.js).
 *
 * Configuração: InitAttributes.settings.WH40K, montada pela campanha
 * (gui/campaigns/wh40k/core/Battle.js, battle3DSettings) depois do desdobramento:
 *   armies[p]   batalhões { id, template, lead, count, x, y (0..1; y=0 no norte),
 *               order, strength (0..1), name, portrait, quotes, unitName, category }
 *   generals[p] { template, name, title, portrait, quotes, x, y, order }
 *   support[p]  poderes { id, type, name, icon, kills, desc } (estilo killstreak)
 *   supportReady[p]  quantos poderes já começam prontos
 *   pod[p]      template do reforço da cápsula/teleporte
 * O jogador 1 (humano) fica ao sul, o 2 (diretor) ao norte.
 *
 * As unidades são as 3D do mod (tools/art/build_3d.py). Um batalhão é um
 * grupo de soldados (count, cortado pela força); o primeiro é o líder.
 * - Cada batalhão nasce onde foi posto no desdobramento e cumpre a ordem
 *   (avançar, manter, flanquear, reserva, recuar). Um batalhão do jogador que
 *   recebe uma ordem direta passa a ser "manual" até receber uma ordem do
 *   painel (gui/session/z_wh40k_battle.js).
 * - Cada baixa inimiga enche as barras de apoio do lado que a causou; cheia,
 *   o poder é lançado no ponto escolhido (cápsula com reforços, bombardeio
 *   em linha, lança orbital, bombardeio orbital). O diretor usa os do
 *   inimigo onde o jogador estiver mais junto.
 * - Um lado reduzido a 25% dos soldados, diante do dobro, debanda e recua
 *   para a sua borda. Quem sai pela borda escapa (volta à campanha); quem
 *   continua no campo 45 s depois é capturado. Sem ninguém no campo, perde.
 * - Impasse: sem baixas por 90 s (ou 12 min de batalha), vence o lado que
 *   conservou a maior parte do exército.
 * - No fim, OnCampaignGameEnd devolve a força de cada batalhão, os
 *   generais vivos, as baixas e os poderes usados.
 */

const WH40K_DIRECTOR_INTERVAL = 2500;
const WH40K_CHECK_INTERVAL = 2000;
const WH40K_ROUT_FRACTION = 0.25;
const WH40K_RETREAT_TIMEOUT = 45000;
const WH40K_EDGE = 16;
const WH40K_HOLD_ENGAGE = 75;
const WH40K_HOLD_LEASH = 55;
const WH40K_RESERVE_TRIGGER = 90;
const WH40K_RESERVE_TIMEOUT = 150000;
const WH40K_BIG_HP = 1000;
// Impasse (perseguições sem fim, blindados que mal se arranham): sem baixas
// por 90 s, ou 12 min de batalha, vence quem conservou mais do exército.
const WH40K_STALEMATE = 90000;
const WH40K_TIME_LIMIT = 720000;

Trigger.prototype.WH40KTime = function()
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
};

Trigger.prototype.WH40KNotify = function(message, players = [1, 2])
{
	Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).PushNotification({
		"type": "text",
		"players": players,
		"message": message,
		"translateMessage": false
	});
};

Trigger.prototype.WH40KAlive = function(ent)
{
	const cmpHealth = Engine.QueryInterface(ent, IID_Health);
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	return !!cmpHealth && cmpHealth.GetHitpoints() > 0 && !!cmpPosition && cmpPosition.IsInWorld();
};

Trigger.prototype.WH40KPos = function(ent)
{
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	return cmpPosition && cmpPosition.IsInWorld() ? cmpPosition.GetPosition2D() : undefined;
};

Trigger.prototype.WH40KWorld = function(x, y)
{
	const size = this.wh40k.mapSize;
	return { "x": Math.max(10, Math.min(size - 10, x * size)), "z": Math.max(10, Math.min(size - 10, (1 - y) * size)) };
};

Trigger.prototype.WH40KGround = function(x, z)
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetGroundLevel(x, z);
};

// ------------------------------------------------------------ preparação

/** Partida avulsa (sem campanha): um exército de demonstração da raça de cada jogador. */
Trigger.prototype.WH40KDemoSettings = function()
{
	// warhr: os modelos do mod (units/<civ>/<chave>).
	const lists = {
		"orks": ["orks/boy", "orks/shoota", "orks/grot", "orks/nob", "orks/meganob", "orks/burna", "orks/looted_wagon", "orks/squigoth"],
		"eldar": ["eldar/guardian", "eldar/avenger", "eldar/banshee", "eldar/scorpion", "eldar/reaper", "eldar/wraithlord", "eldar/falcon"],
		"tau": ["tau/fire_warrior", "tau/vespid", "tau/kroot", "tau/pathfinder", "tau/crisis", "tau/krootox", "tau/hammerhead"],
		"marines": ["marines/tactical", "marines/assault", "marines/tactical_flamer", "marines/terminator", "marines/dreadnought", "marines/predator"],
		"imperial": ["imperial/cadian", "imperial/krieg", "imperial/ogryn", "imperial/kasrkin", "imperial/sentinel", "imperial/vehicle_leman_russ"],
		"chaos": ["chaos/cultist", "chaos/chaos_marine", "chaos/berserker", "chaos/chaos_terminator", "chaos/helbrute", "chaos/defiler"],
		"necron": ["necron/warrior", "necron/immortal", "necron/flayed", "necron/tomb_spyder", "necron/monolith"],
		"dark_eldar": ["dark_eldar/kabalite", "dark_eldar/wych", "dark_eldar/incubus", "dark_eldar/warp_beast"]
	};
	// Esquadrão do mod de cada soldado da demonstração (a campanha manda o seu em entry.squad).
	const squads = { "orks/boy": "orks/squad_boyz", "orks/shoota": "orks/squad_shoota", "orks/nob": "orks/squad_nobz",
		"orks/meganob": "orks/squad_meganobz", "eldar/guardian": "eldar/squad_guardians", "eldar/avenger": "eldar/squad_avengers",
		"eldar/banshee": "eldar/squad_banshees", "eldar/scorpion": "eldar/squad_scorpions", "eldar/reaper": "eldar/squad_reapers",
		"tau/fire_warrior": "tau/squad_fire", "tau/vespid": "tau/squad_vespid", "tau/kroot": "tau/squad_kroot",
		"tau/krootox": "tau/squad_krootox", "marines/tactical": "marines/squad_tactical", "marines/assault": "marines/squad_assault",
		"marines/terminator": "marines/squad_terminator", "imperial/cadian": "imperial/squad_guardsmen",
		"imperial/krieg": "imperial/squad_krieg", "imperial/ogryn": "imperial/squad_ogryn", "imperial/kasrkin": "imperial/squad_kasrkin",
		"chaos/cultist": "chaos/squad_cultists", "chaos/chaos_marine": "chaos/squad_marines", "chaos/berserker": "chaos/squad_berserkers",
		"chaos/chaos_terminator": "chaos/squad_terminators", "necron/warrior": "necron/squad_warriors",
		"necron/immortal": "necron/squad_immortals", "necron/flayed": "necron/squad_flayed",
		"dark_eldar/kabalite": "dark_eldar/squad_kabalites", "dark_eldar/wych": "dark_eldar/squad_wyches",
		"dark_eldar/incubus": "dark_eldar/squad_incubi" };
	const generals = { "orks": "hero_warboss", "eldar": "hero_farseer", "tau": "hero_commander", "marines": "hero_captain",
		"imperial": "hero_commissar", "chaos": "hero_lord", "necron": "hero_lord", "dark_eldar": "hero_archon" };
	const support = [
		{ "type": "drop_pod", "name": "C\u00e1psula de Desembarque", "kills": 6 },
		{ "type": "strategic_bomber", "name": "Bombardeio A\u00e9reo", "kills": 10 },
		{ "type": "orbital_laser", "name": "Lan\u00e7a Orbital", "kills": 16 }
	];
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const settings = { "armies": {}, "generals": {}, "support": {}, "supportReady": {}, "pod": {} };
	for (const p of [1, 2])
	{
		const civ = (QueryPlayerIDInterface(p, IID_Identity)?.GetCiv() || "").replace(/^w40k_/, "").replace(/^(chaos|marines)_.*/, "$1");
		const race = lists[civ] ? civ : p == 1 ? "eldar" : "orks";
		settings.armies[p] = lists[race].map((t, i) => {
			const template = "units/" + t;
			const data = cmpTemplateManager.GetTemplate(template);
			const big = (+data?.Health?.Max || 0) >= WH40K_BIG_HP;
			return {
				"id": "demo" + i, "template": template, "count": big ? 1 : 6, "strength": 1,
				"squad": !big && squads[t] ? "units/" + squads[t] : undefined,
				"x": 0.15 + 0.7 * i / Math.max(1, lists[race].length - 1),
				"y": p == 1 ? (big ? 0.88 : 0.82) : (big ? 0.12 : 0.18),
				"order": "advance", "unitName": data?.Identity?.GenericName || t
			};
		});
		settings.generals[p] = { "template": "units/" + race + "/" + generals[race], "name": "General", "x": 0.5, "y": p == 1 ? 0.93 : 0.07, "order": "hold" };
		settings.support[p] = support;
		settings.pod[p] = "units/" + lists[race][0];
	}
	return settings;
};

Trigger.prototype.WH40KSetup = function()
{
	const settings = InitAttributes.settings.WH40K || this.WH40KDemoSettings();
	if (this.wh40k)
		return;

	const mapSize = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetMapSize();
	this.wh40k = {
		"settings": settings,
		"mapSize": mapSize,
		"bats": {},
		"entToBat": {},
		"kills": { "1": 0, "2": 0 },
		"support": { "1": {}, "2": {} },
		"retreating": { "1": 0, "2": 0 },
		"initialMen": { "1": 0, "2": 0 },
		"finished": false,
		"silent": false,
		"start": this.WH40KTime(),
		"nextSupportId": 1,
		"aiSupportAt": 0,
		"lastKill": this.WH40KTime()
	};

	// Visão de comandante: o desdobramento já mostrou o campo e o inimigo.
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	if (cmpRangeManager && typeof cmpRangeManager.SetLosRevealWholeMapForAll == "function")
		cmpRangeManager.SetLosRevealWholeMapForAll(true);

	this.wh40k.silent = true;
	for (const p of [1, 2])
	{
		const cmpPlayer = QueryPlayerIDInterface(p);
		if (cmpPlayer)
		{
			cmpPlayer.SetMaxPopulation(2000);
			cmpPlayer.AddPopulationBonuses(1000);
		}
		const angle = p == 1 ? 0 : Math.PI;
		for (const entry of settings.armies?.[p] || [])
			this.WH40KSpawnBattalion(p, entry, angle);
		const general = settings.generals?.[p];
		if (general)
			this.WH40KSpawnBattalion(p, Object.assign({ "id": "general", "general": true, "count": 1, "strength": 1, "order": general.order || "hold", "category": "general" }, general), angle);

		const ready = +(settings.supportReady?.[p] || 0);
		(settings.support?.[p] || []).forEach((power, i) => {
			const key = power.id || power.type;
			this.wh40k.support[p][key] = {
				"key": key,
				"type": power.type,
				"name": power.name,
				"icon": power.icon,
				"desc": power.desc || "",
				"need": Math.max(1, +power.kills || 10),
				"progress": i < ready ? Math.max(1, +power.kills || 10) : 0,
				"uses": 0
			};
		});
	}
	this.wh40k.silent = false;
	for (const id in this.wh40k.bats)
	{
		const bat = this.wh40k.bats[id];
		this.wh40k.initialMen[bat.player] += this.WH40KMenWeight(bat, bat.ents.length);
	}
	this.wh40k.spawned = true;

	this.DoRepeatedly(WH40K_DIRECTOR_INTERVAL, "WH40KDirector", {});
	this.DoRepeatedly(WH40K_CHECK_INTERVAL, "WH40KCheck", {});
	this.WH40KNotify("A batalha come\u00e7ou! Os batalh\u00f5es cumprem as ordens do desdobramento. Selecione um batalh\u00e3o para mudar a ordem; baixas inimigas enchem as barras de apoio.");
};

Trigger.prototype.WH40KSpawnUnit = function(p, template, x, z, angle)
{
	const ent = Engine.AddEntity(template);
	if (ent == INVALID_ENTITY)
	{
		warn("40k Wars: n\u00e3o foi poss\u00edvel criar '" + template + "'.");
		return ent;
	}
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	cmpPosition.JumpTo(x, z);
	cmpPosition.SetYRotation(angle);
	Engine.QueryInterface(ent, IID_Ownership).SetOwner(p);
	return ent;
};

/** Soldados de um batalhão em fileiras em volta do ponto (o líder no centro da frente). */
Trigger.prototype.WH40KSpawnGroup = function(p, templates, pos, angle)
{
	const big = templates.length <= 3;
	const spacing = big ? 9 : 2.6;
	const perRow = big ? 3 : Math.min(5, templates.length);
	const forward = p == 1 ? 1 : -1;
	const ents = [];
	templates.forEach((template, i) => {
		const row = Math.floor(i / perRow);
		const inRow = Math.min(perRow, templates.length - row * perRow);
		const col = i % perRow - (inRow - 1) / 2;
		const x = Math.max(4, Math.min(this.wh40k.mapSize - 4, pos.x + col * spacing));
		const z = Math.max(4, Math.min(this.wh40k.mapSize - 4, pos.z - forward * row * spacing));
		const ent = this.WH40KSpawnUnit(p, template, x, z, angle);
		if (ent != INVALID_ENTITY)
			ents.push(ent);
	});
	return ents;
};

Trigger.prototype.WH40KSpawnBattalion = function(p, entry, angle)
{
	const pos = this.WH40KWorld(+entry.x || 0.5, +entry.y || (p == 1 ? 0.85 : 0.15));
	const strength = Math.max(0.05, Math.min(1, entry.strength === undefined ? 1 : +entry.strength));
	const full = Math.max(1, +entry.count || 1);
	const count = full > 1 ? Math.max(1, Math.round(full * strength)) : 1;
	// warhr: o batalhão vira um esquadrão do mod (líder + membros, moral,
	// táticas, melhorias e reforços), do tamanho da força que tem na campanha.
	let ents = entry.squad && full > 1 ? this.WH40KSpawnSquad(p, entry, pos, angle, strength) : [];
	const squad = ents.length > 0;
	if (!squad)
	{
		const templates = [];
		for (let i = 0; i < count; ++i)
			templates.push(i == 0 && entry.lead ? entry.lead : entry.template);
		ents = this.WH40KSpawnGroup(p, templates, pos, angle);
	}
	if (!ents.length)
		return undefined;
	// Unidade única ferida: a força vira a vida.
	if (full == 1 && strength < 0.999)
	{
		const cmpHealth = Engine.QueryInterface(ents[0], IID_Health);
		if (cmpHealth)
			cmpHealth.SetHitpoints(Math.max(1, cmpHealth.GetMaxHitpoints() * strength));
	}
	const id = p + ":" + entry.id;
	this.wh40k.bats[id] = {
		"id": id,
		"campaignId": entry.id,
		"player": p,
		"leader": ents[0],
		"ents": ents,
		"strength": strength,
		"order": entry.order || "advance",
		"anchor": pos,
		"manual": false,
		"flankDone": false,
		"startAlive": ents.length,
		"single": full == 1,
		"squad": squad,
		"escaped": 0,
		"general": !!entry.general,
		"support": !!entry.support,
		"info": {
			"name": entry.name || "",
			"title": entry.title || "",
			"unitName": entry.unitName || "",
			"portrait": entry.portrait || "",
			"quotes": entry.quotes || []
		}
	};
	for (const ent of ents)
		this.wh40k.entToBat[ent] = id;
	return id;
};

/**
 * Cria o esquadrão (o líder forma os membros ao ganhar dono) e acerta o
 * tamanho: cheio (líder + todas as vagas) vezes a força do batalhão. Devolve
 * [líder, membros..., personagem]; vazio se o template não for esquadrão.
 */
Trigger.prototype.WH40KSpawnSquad = function(p, entry, pos, angle, strength)
{
	const leader = this.WH40KSpawnUnit(p, entry.squad, pos.x, pos.z, angle);
	if (leader == INVALID_ENTITY)
		return [];
	const cmpLeader = Engine.QueryInterface(leader, IID_BattalionLeader);
	if (!cmpLeader)
		return [leader];
	if (typeof cmpLeader.SpawnDeferredMembers == "function")
		cmpLeader.SpawnDeferredMembers();
	const want = Math.max(1, Math.round((cmpLeader.GetMemberCapacity() + 1) * strength));
	const members = cmpLeader.GetAliveMembers();
	while (members.length + 1 > want)
		Engine.DestroyEntity(members.pop());
	for (let guard = 0; members.length + 1 < want && guard < 40; ++guard)
	{
		const template = cmpLeader.GetMissingMemberTemplate();
		if (!template)
			break;
		const a = Math.random() * 2 * Math.PI;
		const ent = this.WH40KSpawnUnit(p, template, pos.x + Math.cos(a) * 3, pos.z + Math.sin(a) * 3, angle);
		if (ent == INVALID_ENTITY)
			break;
		if (!cmpLeader.AdoptMember(ent, template))
		{
			Engine.DestroyEntity(ent);
			break;
		}
		members.push(ent);
	}
	const ents = [leader].concat(members);
	if (entry.lead)
	{
		const forward = p == 1 ? 1 : -1;
		const lead = this.WH40KSpawnUnit(p, entry.lead, pos.x, pos.z + forward * 4, angle);
		if (lead != INVALID_ENTITY)
			ents.push(lead);
	}
	return ents;
};

/**
 * Esquadrão durante a batalha: entram os reforços comprados e, se o líder
 * cai, o sucessor (o componente promove um membro, às vezes com outro id).
 */
Trigger.prototype.WH40KSquadRefresh = function(bat)
{
	const leaders = new Set();
	for (const ent of bat.ents.concat([bat.leader]))
	{
		if (!this.WH40KAlive(ent))
			continue;
		if (Engine.QueryInterface(ent, IID_BattalionLeader))
			leaders.add(ent);
		const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
		const leader = cmpMember && cmpMember.GetLeader();
		if (leader && leader != INVALID_ENTITY && this.WH40KAlive(leader))
			leaders.add(leader);
	}
	const ents = new Set(bat.ents.filter(ent => this.WH40KAlive(ent)));
	for (const leader of leaders)
	{
		ents.add(leader);
		for (const ent of Engine.QueryInterface(leader, IID_BattalionLeader).GetAliveMembers())
			ents.add(ent);
	}
	bat.ents = Array.from(ents);
	for (const ent of bat.ents)
		this.wh40k.entToBat[ent] = bat.id;
	if (!leaders.has(bat.leader) && leaders.size)
		bat.leader = leaders.values().next().value;
};

/** Peso de um batalhão na conta de debandada (um veículo ou monstro vale um pelotão). */
Trigger.prototype.WH40KMenWeight = function(bat, alive)
{
	if (!alive)
		return 0;
	if (bat.general)
		return 2;
	return bat.single ? 6 : alive;
};

/** Tira os mortos e promove um líder novo. */
Trigger.prototype.WH40KRefresh = function()
{
	for (const id in this.wh40k.bats)
	{
		const bat = this.wh40k.bats[id];
		if (bat.squad)
			this.WH40KSquadRefresh(bat);
		bat.ents = bat.ents.filter(ent => this.WH40KAlive(ent));
		if (!this.WH40KAlive(bat.leader) && bat.ents.length)
			bat.leader = bat.ents[0];
	}
};

// ------------------------------------------------------------ baixas e apoio

Trigger.prototype.WH40KOwnershipChanged = function(msg)
{
	const w = this.wh40k;
	if (!w || w.finished || w.silent || msg.to != INVALID_PLAYER || (msg.from != 1 && msg.from != 2))
		return;
	if (!w.entToBat[msg.entity])
		return;
	if (w.escaping && w.escaping[msg.entity])
		return;
	// Saiu do jogo vivo: o soldado promovido a líder do esquadrão (o
	// componente cria o líder novo e apaga o antigo), não uma baixa.
	const cmpHealth = Engine.QueryInterface(msg.entity, IID_Health);
	if (cmpHealth && cmpHealth.GetHitpoints() > 0)
		return;
	const killer = 3 - msg.from;
	++w.kills[killer];
	w.lastKill = this.WH40KTime();
	for (const key in w.support[killer])
	{
		const power = w.support[killer][key];
		const wasReady = power.progress >= power.need;
		power.progress = Math.min(power.need, power.progress + 1);
		if (!wasReady && power.progress >= power.need)
			this.WH40KNotify("Apoio pronto: " + power.name + "!", [killer]);
	}
};

/** Lança um poder pronto no ponto (x, z). Comando "wh40k-support" e o diretor. */
Trigger.prototype.WH40KUseSupport = function(p, key, x, z)
{
	const w = this.wh40k;
	const power = w && w.support[p] && w.support[p][key];
	if (!power || w.finished || power.progress < power.need || !Number.isFinite(x) || !Number.isFinite(z))
		return false;
	x = Math.max(8, Math.min(w.mapSize - 8, x));
	z = Math.max(8, Math.min(w.mapSize - 8, z));
	power.progress = 0;
	++power.uses;
	this.WH40KNotify(power.name + " a caminho!", [p]);
	this.WH40KNotify("Aten\u00e7\u00e3o: apoio inimigo detectado \u2014 " + power.name + "!", [3 - p]);
	switch (power.type)
	{
	case "drop_pod":
		this.WH40KFx("special/w40k/fx_grenade", x, z, 2500);
		this.DoAfterDelay(1200, "WH40KDropPod", { "p": p, "x": x, "z": z, "name": power.name });
		break;
	case "strategic_bomber":
	{
		// Passagem em linha, da borda do lançador para o alvo e além.
		const dir = p == 1 ? 1 : -1;
		this.WH40KAircraft(p, x, z);
		for (let i = 0; i < 8; ++i)
			this.DoAfterDelay(1400 + i * 180, "WH40KBlast", {
				"p": p, "x": x + (Math.random() - 0.5) * 6, "z": z + dir * (i - 3.5) * 6, "radius": 6,
				"damage": { "Crush": 160, "Fire": 60 }, "friendly": false
			});
		break;
	}
	case "orbital_laser":
		this.WH40KFx("special/w40k/fx_grenade", x, z, 1500);
		for (let i = 0; i < 4; ++i)
			this.DoAfterDelay(1800 + i * 350, "WH40KBlast", { "p": p, "x": x, "z": z, "radius": 9, "damage": { "Fire": 260, "Crush": 160 }, "friendly": true });
		break;
	case "orbital_saturation":
	default:
		for (let i = 0; i < 12; ++i)
		{
			const a = Math.random() * 2 * Math.PI;
			const r = Math.sqrt(Math.random()) * 22;
			this.DoAfterDelay(2000 + i * 260, "WH40KBlast", { "p": p, "x": x + Math.cos(a) * r, "z": z + Math.sin(a) * r, "radius": 7, "damage": { "Crush": 240, "Fire": 40 }, "friendly": true });
		}
	}
	return true;
};

Trigger.prototype.WH40KFx = function(template, x, z, lifetime)
{
	const ent = Engine.AddEntity(template);
	if (ent == INVALID_ENTITY)
		return ent;
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	cmpPosition.JumpTo(x, z);
	cmpPosition.SetYRotation(Math.random() * 2 * Math.PI);
	Engine.QueryInterface(ent, IID_Ownership)?.SetOwner(0);
	this.DoAfterDelay(lifetime, "WH40KRemove", { "ent": ent });
	return ent;
};

Trigger.prototype.WH40KRemove = function(data)
{
	Engine.DestroyEntity(data.ent);
};

/** Aeronave do bombardeio: cruza o campo em linha reta por cima do alvo. */
Trigger.prototype.WH40KAircraft = function(p, x, z)
{
	const dir = p == 1 ? 1 : -1;
	const ent = this.WH40KFx("special/w40k/fx_aircraft", x, z - dir * 120, 4200);
	const cmpPosition = ent != INVALID_ENTITY && Engine.QueryInterface(ent, IID_Position);
	if (!cmpPosition)
		return;
	cmpPosition.SetHeightOffset(28);
	cmpPosition.SetYRotation(p == 1 ? 0 : Math.PI);
	for (let i = 1; i <= 40; ++i)
		this.DoAfterDelay(i * 100, "WH40KMove", { "ent": ent, "x": x, "z": z - dir * 120 + dir * 6 * i });
};

Trigger.prototype.WH40KMove = function(data)
{
	const cmpPosition = Engine.QueryInterface(data.ent, IID_Position);
	if (cmpPosition && cmpPosition.IsInWorld())
		cmpPosition.JumpTo(data.x, data.z);
};

Trigger.prototype.WH40KBlast = function(data)
{
	AttackHelper.CauseDamageOverArea({
		"type": "Ranged",
		"attackData": { "Damage": data.damage },
		"attacker": INVALID_ENTITY,
		"attackerOwner": data.p,
		"origin": new Vector2D(data.x, data.z),
		"radius": data.radius,
		"shape": "Circular",
		"friendlyFire": !!data.friendly
	});
	this.WH40KFx("special/w40k/fx_grenade", data.x, data.z, 2500);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager)?.PlaySoundGroupAtPosition("attack/weapon/cannon_heavy.xml",
		new Vector3D(data.x, this.WH40KGround(data.x, data.z), data.z));
};

/** Cápsula/teleporte: um batalhão de reforço cai no ponto e avança. */
Trigger.prototype.WH40KDropPod = function(data)
{
	const w = this.wh40k;
	const template = w.settings.pod?.[data.p];
	if (!template || w.finished)
		return;
	this.WH40KFx("special/w40k/fx_droppod", data.x + 3, data.z + 3, 20000);
	this.WH40KFx("special/w40k/fx_grenade", data.x + 3, data.z + 3, 2500);
	const ents = this.WH40KSpawnGroup(data.p, new Array(5).fill(template), { "x": data.x, "z": data.z }, data.p == 1 ? 0 : Math.PI);
	if (!ents.length)
		return;
	const id = data.p + ":support_" + w.nextSupportId++;
	w.bats[id] = {
		"id": id, "player": data.p, "leader": ents[0], "ents": ents, "strength": 1, "order": "advance",
		"anchor": { "x": data.x, "z": data.z }, "manual": false, "flankDone": true, "startAlive": ents.length,
		"escaped": 0, "support": true,
		"info": { "name": "Refor\u00e7o", "unitName": data.name, "portrait": "", "quotes": [] }
	};
	for (const ent of ents)
		w.entToBat[ent] = id;
};

/** O diretor lança os apoios prontos do inimigo onde o jogador estiver mais junto. */
Trigger.prototype.WH40KAISupport = function()
{
	const w = this.wh40k;
	const now = this.WH40KTime();
	if (now < w.aiSupportAt)
		return;
	for (const key in w.support[2])
	{
		const power = w.support[2][key];
		if (power.progress < power.need)
			continue;
		let best = null;
		let bestScore = 0;
		for (const id in w.bats)
		{
			const bat = w.bats[id];
			const pos = bat.ents.length && this.WH40KPos(bat.leader);
			if (!pos)
				continue;
			if (power.type == "drop_pod" ? bat.player != 2 : bat.player != 1)
				continue;
			const score = this.WH40KMenWeight(bat, bat.ents.length) + Math.random();
			if (score > bestScore)
			{
				bestScore = score;
				best = pos;
			}
		}
		if (best && this.WH40KUseSupport(2, key, best.x, best.y + (power.type == "drop_pod" ? -12 : 0)))
		{
			w.aiSupportAt = now + 20000;
			return;
		}
	}
};

// ------------------------------------------------------------ ordens

Trigger.prototype.WH40KSetOrder = function(p, entities, order, all)
{
	const w = this.wh40k;
	if (!w || w.finished)
		return;
	const valid = ["advance", "hold", "flank_left", "flank_right", "reserve", "retreat"];
	if (valid.indexOf(order) == -1)
		return;
	const ids = new Set();
	if (all)
	{
		for (const id in w.bats)
			if (w.bats[id].player == p)
				ids.add(id);
	}
	else
		for (const ent of entities || [])
			if (w.entToBat[ent] && w.bats[w.entToBat[ent]]?.player == p)
				ids.add(w.entToBat[ent]);
	for (const id of ids)
	{
		const bat = w.bats[id];
		bat.order = order;
		bat.manual = false;
		bat.flankDone = false;
		const pos = this.WH40KPos(bat.leader);
		if (pos && order == "hold")
			bat.anchor = { "x": pos.x, "z": pos.y };
	}
	if (order == "retreat" && all)
		w.retreating[p] = w.retreating[p] || this.WH40KTime();
	this.WH40KDirector();
};

/** Ordem direta do jogador (andar, atacar...): o batalhão sai do plano. */
Trigger.prototype.WH40KManual = function(p, entities)
{
	const w = this.wh40k;
	if (!w || this.wh40kDirecting)
		return;
	for (const ent of entities || [])
	{
		const bat = w.bats[w.entToBat[ent]];
		if (bat && bat.player == p && bat.order != "retreat")
			bat.manual = true;
	}
};

Trigger.prototype.WH40KIssue = function(p, ents, cmd)
{
	if (ents.length)
		ProcessCommand(p, Object.assign({ "entities": ents, "queued": false }, cmd));
};

Trigger.prototype.WH40KAttackWalk = function(bat, pos)
{
	this.WH40KIssue(bat.player, bat.ents.filter(ent => !this.WH40KBusy(ent)), {
		"type": "attack-walk",
		"x": pos.x,
		"z": pos.z,
		"targetClasses": { "attack": ["Unit", "Structure"] },
		"allowCapture": false
	});
};

Trigger.prototype.WH40KWalk = function(bat, pos, spread)
{
	for (const ent of bat.ents)
		this.WH40KIssue(bat.player, [ent], { "type": "walk", "x": pos.x + (Math.random() - 0.5) * (spread || 8), "z": pos.z + (Math.random() - 0.5) * (spread || 8), "force": true });
};

Trigger.prototype.WH40KBusy = function(ent)
{
	const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
	const order = cmpUnitAI && cmpUnitAI.order;
	if (!order || order.type != "Attack" || !order.data)
		return false;
	return this.WH40KAlive(order.data.target);
};

Trigger.prototype.WH40KDist = function(a, b)
{
	return Math.sqrt((a.x - b.x) * (a.x - b.x) + (a.z - b.z) * (a.z - b.z));
};

Trigger.prototype.WH40KDirector = function()
{
	const w = this.wh40k;
	if (!w || !w.spawned || w.finished)
		return;
	this.WH40KRefresh();
	const centers = { "1": [], "2": [] };
	for (const id in w.bats)
	{
		const bat = w.bats[id];
		const pos = bat.ents.length && this.WH40KPos(bat.leader);
		if (pos)
			centers[bat.player].push({ "x": pos.x, "z": pos.y });
	}
	const now = this.WH40KTime();
	this.wh40kDirecting = true;
	try
	{
		for (const id in w.bats)
		{
			const bat = w.bats[id];
			if (!bat.ents.length || (bat.manual && bat.order != "retreat"))
				continue;
			const p2 = this.WH40KPos(bat.leader);
			if (!p2)
				continue;
			const pos = { "x": p2.x, "z": p2.y };
			let nearest;
			let nearestDist = Infinity;
			for (const e of centers[3 - bat.player])
			{
				const d = this.WH40KDist(pos, e);
				if (d < nearestDist)
				{
					nearestDist = d;
					nearest = e;
				}
			}
			this.WH40KRunOrder(bat, pos, nearest, nearestDist, now);
		}
	}
	finally
	{
		this.wh40kDirecting = false;
	}
	this.WH40KAISupport();
};

Trigger.prototype.WH40KRunOrder = function(bat, pos, nearest, nearestDist, now)
{
	const w = this.wh40k;
	const p = bat.player;
	switch (bat.order)
	{
	case "retreat":
	{
		const edge = { "x": pos.x, "z": p == 1 ? 2 : w.mapSize - 2 };
		if (Math.abs(pos.z - edge.z) < WH40K_EDGE)
			this.WH40KEscape(bat);
		else
			this.WH40KWalk(bat, edge, 20);
		return;
	}
	case "hold":
	{
		const fromAnchor = this.WH40KDist(pos, bat.anchor);
		if (nearest && this.WH40KDist(nearest, bat.anchor) < WH40K_HOLD_ENGAGE && fromAnchor < WH40K_HOLD_LEASH)
			this.WH40KAttackWalk(bat, nearest);
		else if (fromAnchor > 12)
			this.WH40KWalk(bat, bat.anchor);
		return;
	}
	case "reserve":
	{
		const weakened = this.WH40KMen(p) < w.initialMen[p] * 0.7;
		const threatened = nearest && this.WH40KDist(nearest, bat.anchor) < WH40K_RESERVE_TRIGGER;
		if (weakened || threatened || now - w.start > WH40K_RESERVE_TIMEOUT)
		{
			bat.order = "advance";
			if (bat.player == 1)
				this.WH40KNotify("A reserva (" + (bat.info.name || bat.info.unitName) + ") entrou na batalha!", [1]);
			this.WH40KRunOrder(bat, pos, nearest, nearestDist, now);
		}
		else if (this.WH40KDist(pos, bat.anchor) > 12)
			this.WH40KWalk(bat, bat.anchor);
		return;
	}
	case "flank_left":
	case "flank_right":
	{
		if (!bat.flankDone)
		{
			// Esquerda de quem olha para o inimigo: oeste para o sul (1), leste para o norte (2).
			const side = (bat.order == "flank_left" ? -1 : 1) * (p == 1 ? 1 : -1);
			const target = {
				"x": Math.max(20, Math.min(w.mapSize - 20, w.mapSize / 2 + side * w.mapSize * 0.36)),
				"z": w.mapSize / 2 + (p == 1 ? -1 : 1) * w.mapSize * 0.04
			};
			if (this.WH40KDist(pos, target) < 30 || nearestDist < 45)
				bat.flankDone = true;
			else
			{
				if (!this.WH40KBusy(bat.leader))
					this.WH40KWalk(bat, target);
				return;
			}
		}
	}
	// falls through
	case "advance":
	default:
		if (nearest)
			this.WH40KAttackWalk(bat, nearest);
	}
};

/** O batalhão saiu pela borda: escapou (volta à campanha). */
Trigger.prototype.WH40KEscape = function(bat)
{
	const w = this.wh40k;
	w.escaping = w.escaping || {};
	bat.escaped += bat.ents.length;
	for (const ent of bat.ents)
	{
		w.escaping[ent] = true;
		Engine.DestroyEntity(ent);
	}
	bat.ents = [];
};

/** Soldados (com peso) de um lado ainda no campo. */
Trigger.prototype.WH40KMen = function(p)
{
	let men = 0;
	for (const id in this.wh40k.bats)
	{
		const bat = this.wh40k.bats[id];
		if (bat.player == p && !bat.support)
			men += this.WH40KMenWeight(bat, bat.ents.length);
	}
	return men;
};

// ------------------------------------------------------------ fim

Trigger.prototype.WH40KRetreatAll = function(p, reason)
{
	const w = this.wh40k;
	if (w.retreating[p])
		return;
	w.retreating[p] = this.WH40KTime();
	for (const id in w.bats)
		if (w.bats[id].player == p)
		{
			w.bats[id].order = "retreat";
			w.bats[id].manual = false;
		}
	if (reason == "rout")
		this.WH40KNotify(p == 1 ? "Seu ex\u00e9rcito est\u00e1 debandando! Os sobreviventes fogem para a borda sul." : "O inimigo debanda! Persiga-os antes que fujam pela borda norte.");
};

Trigger.prototype.WH40KCheck = function()
{
	const w = this.wh40k;
	if (!w || !w.spawned || w.finished)
		return;
	this.WH40KRefresh();
	const now = this.WH40KTime();
	const onField = {};
	for (const p of [1, 2])
	{
		onField[p] = 0;
		for (const id in w.bats)
			if (w.bats[id].player == p)
				onField[p] += w.bats[id].ents.length;
	}
	for (const p of [1, 2])
		// Quem ainda está no campo muito depois de mandar recuar é capturado.
		if (w.retreating[p] && now - w.retreating[p] > WH40K_RETREAT_TIMEOUT && onField[p])
		{
			w.silent = true;
			for (const id in w.bats)
				if (w.bats[id].player == p)
				{
					for (const ent of w.bats[id].ents)
						Engine.DestroyEntity(ent);
					w.bats[id].ents = [];
				}
			w.silent = false;
			onField[p] = 0;
		}
	if (!onField[1] || !onField[2])
	{
		// Os dois sem ninguém: perde quem debandou (ou o jogador).
		const loser = !onField[1] && !onField[2] ? (w.retreating[2] && !w.retreating[1] ? 2 : 1) : !onField[1] ? 1 : 2;
		this.WH40KFinish(3 - loser);
		return;
	}
	for (const p of [1, 2])
	{
		const men = this.WH40KMen(p);
		const other = this.WH40KMen(3 - p);
		if (!w.retreating[p] && men <= w.initialMen[p] * WH40K_ROUT_FRACTION && other >= 2 * men)
			this.WH40KRetreatAll(p, "rout");
	}
	if (now - w.lastKill > WH40K_STALEMATE || now - w.start > WH40K_TIME_LIMIT)
	{
		const kept = p => this.WH40KMen(p) / Math.max(1, w.initialMen[p]);
		const winner = kept(1) > kept(2) ? 1 : 2;
		this.WH40KNotify("Impasse: as linhas param. " + (winner == 1 ? "Seu ex\u00e9rcito ficou com o campo." : "O inimigo ficou com o campo."));
		this.WH40KFinish(winner);
	}
};

Trigger.prototype.WH40KResult = function(winner)
{
	const w = this.wh40k;
	const result = {
		"winner": winner, "battalions": { "1": {}, "2": {} }, "generals": { "1": null, "2": null }, "kills": w.kills,
		"powers": { "1": 0, "2": 0 }, "time": Math.round((this.WH40KTime() - w.start) / 1000)
	};
	for (const id in w.bats)
	{
		const bat = w.bats[id];
		if (bat.support)
			continue;
		const alive = bat.ents.filter(ent => this.WH40KAlive(ent));
		let strength;
		if (bat.single && alive.length)
		{
			const cmpHealth = Engine.QueryInterface(alive[0], IID_Health);
			strength = cmpHealth ? cmpHealth.GetHitpoints() / cmpHealth.GetMaxHitpoints() : bat.strength;
		}
		else if (bat.single && bat.escaped)
			strength = bat.strength;
		else
			strength = bat.strength * (alive.length + bat.escaped) / bat.startAlive;
		strength = Math.max(0, Math.min(1, strength));
		if (bat.general)
			result.generals[bat.player] = strength > 0;
		else
			result.battalions[bat.player][bat.campaignId] = Math.round(strength * 1000) / 1000;
	}
	for (const p of [1, 2])
		for (const key in w.support[p])
			result.powers[p] += w.support[p][key].uses;
	return result;
};

Trigger.prototype.WH40KFinish = function(winner)
{
	const w = this.wh40k;
	if (w.finished)
		return;
	w.result = this.WH40KResult(winner);
	w.finished = true;
	const loser = 3 - winner;
	this.WH40KNotify(winner == 1 ? "VIT\u00d3RIA! O campo \u00e9 seu." : "DERROTA. O inimigo domina o campo.");
	QueryPlayerIDInterface(loser)?.Defeat(markForTranslation("%(player)s perdeu a batalha."));
	const cmpWinner = QueryPlayerIDInterface(winner);
	if (cmpWinner && cmpWinner.GetState() == "active")
		cmpWinner.Win(markForTranslation("%(player)s venceu a batalha."));
};

/** Plano de batalha e apoio, para a interface (GuiInterface.GetWH40KBattleState). */
Trigger.prototype.WH40KGuiState = function(player)
{
	const w = this.wh40k;
	if (!w)
		return null;
	const ents = {};
	const bats = {};
	for (const id in w.bats)
	{
		const bat = w.bats[id];
		if (bat.player != player)
			continue;
		for (const ent of bat.ents)
			ents[ent] = id;
		bats[id] = {
			"order": bat.order,
			"manual": bat.manual,
			"general": bat.general,
			"alive": bat.ents.length,
			"start": bat.startAlive,
			"info": bat.info
		};
	}
	const support = [];
	for (const key in w.support[player] || {})
	{
		const s = w.support[player][key];
		support.push({ "type": key, "name": s.name, "icon": s.icon, "desc": s.desc, "need": s.need, "progress": s.progress, "ready": s.progress >= s.need });
	}
	return {
		"player": player,
		"ents": ents,
		"bats": bats,
		"support": support,
		"kills": w.kills,
		"men": { "1": this.WH40KMen(1), "2": this.WH40KMen(2) },
		"initialMen": w.initialMen,
		"retreating": w.retreating,
		"finished": w.finished
	};
};

/** Resultado para a campanha (GuiInterface.GetCampaignGameEndData). */
Trigger.prototype.OnCampaignGameEnd = function()
{
	const cmpTrigger = Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger);
	const w = cmpTrigger.wh40k;
	if (!w)
		return {};
	return { "wh40k": w.result || cmpTrigger.WH40KResult(2) };
};

{
	const cmpTrigger = Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger);
	cmpTrigger.DoAfterDelay(0, "WH40KSetup", {});
	cmpTrigger.RegisterTrigger("OnOwnershipChanged", "WH40KOwnershipChanged", { "enabled": true });
}
