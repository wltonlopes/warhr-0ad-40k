/**
 * Autoteste das mecânicas trazidas do mars_wars (rodado por
 * tools/mars_port/selftest.sh; não faz parte do jogo).
 *
 * Roda dentro de uma partida do modo batalha, rfs contra rfs, e escreve o que
 * viu no log com warn("[selftest] ..."):
 *   - exércitos criados em batalhões (líder + soldados);
 *   - compra de reforços (chegada pela entrega da civ);
 *   - os seis poderes especiais da rfs, pedidos nas estruturas;
 *   - o drone de reconhecimento: visão do ponto enquanto orbita, e ida embora;
 *   - camuflagem: a infantaria de selva é vista de perto e não de longe;
 *   - sacos de areia: a aura de cobertura aumenta a resistência da infantaria;
 *   - granada de mão do fuzileiro: arremesso, dano e recarga;
 *   - drone de ataque (apoio aéreo): dispara os quatro mísseis e vai embora;
 *   - patrulha de Gripen: abate apoio aéreo e aeronaves e ataca o que está no chão;
 *   - ASTROS: salva de 16 foguetes e recarga de 1 minuto;
 *   - LMV: metralhadora em torre, animação de movimento da torre;
 *   - economia: Energia do Armazém de Suprimentos, Requisição, recursos antigos parados.
 */
InitAttributes.settings.BattleMode = {
	"armies": {
		"1": [
			{ "template": "units/rfs/battalion_infantry_rifleman", "category": "infantry", "count": 2 },
			{ "template": "units/rfs/battalion_infantry_jungle", "category": "infantry", "count": 1 },
			{ "template": "units/rfs/vehicle_cascavel", "category": "armor", "count": 1 },
			{ "template": "units/rfs/vehicle_gepard", "category": "armor", "count": 1 },
			{ "template": "units/rfs/helicopter_pantera", "category": "air", "count": 1 }
		],
		"2": [
			{ "template": "units/rfs/battalion_infantry_rifleman", "category": "infantry", "count": 2 },
			{ "template": "units/rfs/vehicle_guarani_ut30", "category": "armor", "count": 1 },
			{ "template": "units/rfs/vehicle_astros", "category": "armor", "count": 1 }
		]
	}
};

Trigger.prototype.SelfTestSay = function(text)
{
	warn("[selftest] " + text);
};

Trigger.prototype.SelfTestEntities = function(player)
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager).GetEntitiesByPlayer(player);
};

Trigger.prototype.SelfTestCensus = function(data)
{
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	for (const player of [1, 2])
	{
		const counts = {};
		let leaders = 0;
		let members = 0;
		for (const ent of this.SelfTestEntities(player))
		{
			if (cmpTemplateManager.GetCurrentTemplateName(ent).startsWith("mirage|"))
				continue;
			const name = cmpTemplateManager.GetCurrentTemplateName(ent).replace(/^.*\//, "");
			counts[name] = (counts[name] || 0) + 1;
			if (Engine.QueryInterface(ent, IID_BattalionLeader))
				++leaders;
			if (Engine.QueryInterface(ent, IID_BattalionMember))
				++members;
		}
		const status = this.BattleModeGetStatus(player);
		this.SelfTestSay(data.label + " jogador " + player + ": " + leaders + " lideres, " + members + " soldados de batalhao, pontos " +
			(status ? status.points : "?") + ", pop " + QueryPlayerIDInterface(player).GetPopulationCount() + " | " +
			Object.keys(counts).sort().map(name => name + " x" + counts[name]).join(", "));
	}
};

Trigger.prototype.SelfTestReinforce = function()
{
	this.battleModePoints[1] = 1000;
	const result = this.BattleModeReinforce(1, [
		{ "template": "units/rfs/battalion_infantry_special_forces", "count": 1 },
		{ "template": "units/rfs/vehicle_lmv", "count": 1 }
	]);
	this.SelfTestSay("compra de reforcos (comandos + LMV): " + (result === true ? "aceita" : "RECUSADA: " + result));
};

Trigger.prototype.SelfTestPowers = function()
{
	const deploy = this.battleModeDeployPoints[1];
	const enemyDeploy = this.battleModeDeployPoints[2];
	const pos = Engine.QueryInterface(deploy, IID_Position).GetPosition2D();
	const enemy = Engine.QueryInterface(enemyDeploy, IID_Position).GetPosition2D();
	// Alvo: a meio caminho, longe das estruturas inimigas e da defesa aérea.
	const target = { "x": pos.x + (enemy.x - pos.x) * 0.45, "z": pos.y + (enemy.y - pos.y) * 0.45 };

	const structures = {
		"structures/rfs/range": ["strategic_bomber", "parachute_bomb"],
		"structures/rfs/comms_centre": ["recon_drone", "recon_aircraft"],
		"structures/rfs/arsenal": ["vehicle_airdrop", "orbital_saturation", "icbm"]
	};
	let offset = 0;
	const cmpPlayer = QueryPlayerIDInterface(1);
	cmpPlayer.SetPopulationBonuses(cmpPlayer.GetPopulationLimit() + 50);
	const cmpTechnologyManager = QueryPlayerIDInterface(1, IID_TechnologyManager);
	for (const tech of ["phase_town", "phase_city"])
		if (!cmpTechnologyManager.IsTechnologyResearched(tech))
			cmpTechnologyManager.ResearchTechnology(tech);

	for (const template in structures)
	{
		const ent = Engine.AddEntity(template);
		offset += 45;
		Engine.QueryInterface(ent, IID_Position).JumpTo(pos.x - (enemy.x - pos.x) * 0.02 * offset / 45, pos.y + offset - 90);
		Engine.QueryInterface(ent, IID_Ownership).SetOwner(1);
		const cmpProvider = Engine.QueryInterface(ent, IID_AirSupportProvider);
		if (!cmpProvider)
		{
			this.SelfTestSay("FALHA: " + template + " sem AirSupportProvider");
			continue;
		}
		for (const type of structures[template])
		{
			const status = cmpProvider.GetStatus().find(power => power.type == type);
			// A bomba de paraquedas tem alvo próprio, com um blindado inimigo
			// parado nele, para conferir depois se a explosão o destruiu.
			let aim = target;
			if (type == "parachute_bomb")
			{
				aim = { "x": target.x, "z": target.z + 110 };
				const victim = Engine.AddEntity("units/rfs/vehicle_guarani");
				Engine.QueryInterface(victim, IID_Position).JumpTo(aim.x + 12, aim.z);
				Engine.QueryInterface(victim, IID_Ownership).SetOwner(2);
				this.selfTestBombVictim = victim;
			}
			if (type == "recon_aircraft")
			{
				aim = { "x": target.x + 160, "z": target.z - 150 };
				this.selfTestReconAircraft = aim;
			}
			if (type == "recon_drone")
			{
				// Ponto longe de tudo, que ninguém do jogador 1 enxerga.
				aim = { "x": target.x, "z": target.z - 150 };
				this.selfTestRecon = aim;
				this.SelfTestReconCheck({ "label": "antes do drone", "expect": false });
			}
			const ok = cmpProvider.RequestSupport(type, aim, undefined);
			this.SelfTestSay("poder " + type + " (" + (status && status.name) + ") em " + template.replace(/^.*\//, "") + ": " +
				(ok ? "missao lancada" : "RECUSADO (disponivel=" + (status && status.available) + ", bloqueado=" + (status && status.locked) + ")"));
		}
	}
	this.selfTestTarget = target;
};

Trigger.prototype.SelfTestCamouflage = function()
{
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const jungle = this.SelfTestEntities(1).filter(ent => Engine.QueryInterface(ent, IID_Camouflage) &&
		cmpTemplateManager.GetCurrentTemplateName(ent).indexOf("jungle") != -1);
	const watchers = this.SelfTestEntities(2).filter(ent => Engine.QueryInterface(ent, IID_BattalionLeader));
	if (!jungle.length || !watchers.length)
	{
		this.SelfTestSay("camuflagem: FALHA, sem tropa de selva (" + jungle.length + ") ou sem observador (" + watchers.length + ")");
		return;
	}
	const scout = jungle[0];
	const watcher = watchers[0];
	const watcherPos = Engine.QueryInterface(watcher, IID_Position).GetPosition2D();
	const vision = Engine.QueryInterface(watcher, IID_Vision).GetRange();
	// Longe (70% da visão do inimigo): tem de ficar oculta. Perto (15%): visível.
	this.selfTestCamo = { "scout": scout, "vision": vision, "watcher": watcherPos };
	for (const ent of jungle)
	{
		const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
		if (cmpUnitAI)
			cmpUnitAI.SetStance("passive");
	}
	// O batedor não morre durante a medida (de perto ele é visto e vira alvo).
	Engine.QueryInterface(scout, IID_Resistance).SetInvulnerability(true);
	Engine.QueryInterface(scout, IID_Position).JumpTo(watcherPos.x + vision * 0.7, watcherPos.y);
	this.DoAfterDelay(4000, "SelfTestCamouflageCheck", { "label": "a 70% da visao inimiga, parada", "expect": false, "next": 0.15 });
};

Trigger.prototype.SelfTestCamouflageCheck = function(data)
{
	const state = this.selfTestCamo;
	const cmpCamouflage = Engine.QueryInterface(state.scout, IID_Camouflage);
	if (!cmpCamouflage)
	{
		this.SelfTestSay("camuflagem " + data.label + ": batedor morreu antes da medida");
		return;
	}
	const visible = cmpCamouflage.IsVisibleTo(2);
	this.SelfTestSay("camuflagem " + data.label + ": " + (visible ? "visivel" : "oculta") + " para o inimigo -> " +
		(visible == data.expect ? "ok" : "FALHA (esperado " + (data.expect ? "visivel" : "oculta") + ")"));
	if (!data.next)
		return;
	Engine.QueryInterface(state.scout, IID_Position).JumpTo(state.watcher.x + state.vision * data.next, state.watcher.y);
	// Vista, ela vira alvo: mede logo (o Camouflage confere a cada 500 ms).
	this.DoAfterDelay(1200, "SelfTestCamouflageCheck", { "label": "a 15% da visao inimiga", "expect": true });
};

Trigger.prototype.SelfTestReconCheck = function(data)
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const p = data.aircraft ? this.selfTestReconAircraft : this.selfTestRecon;
	const visible = cmpRangeManager.GetLosVisibilityPosition(p.x, p.z, 1) == "visible";
	// (a patrulha de caças usa o mesmo componente: não é um drone de reconhecimento)
	const drones = this.SelfTestEntities(1).filter(ent => { const c = Engine.QueryInterface(ent, IID_ReconDrone); return c && !c.template.Patrol; });
	const onStation = drones.some(ent => Engine.QueryInterface(ent, IID_ReconDrone).IsOnStation());
	this.SelfTestSay("reconhecimento " + data.label + ": ponto " + (visible ? "visivel" : "nao visivel") + ", drones " + drones.length +
		(onStation ? " (em orbita)" : "") + " -> " + (visible == data.expect && (data.drones === undefined || drones.length == data.drones) ? "ok" : "FALHA"));
};

/** Sacos de areia: a infantaria ao lado ganha resistência (aura de cobertura). */
Trigger.prototype.SelfTestCover = function(data)
{
	const soldier = this.SelfTestEntities(1).find(ent => Engine.QueryInterface(ent, IID_BattalionMember));
	if (!soldier)
		return;
	const bonus = () => ApplyValueModificationsToEntity("Resistance/Entity/Damage/Pierce", 0, soldier);
	if (!data.placed)
	{
		const before = bonus();
		const pos = Engine.QueryInterface(soldier, IID_Position).GetPosition2D();
		const bags = Engine.AddEntity("structures/rfs/sandbags");
		Engine.QueryInterface(bags, IID_Position).JumpTo(pos.x + 3, pos.y);
		Engine.QueryInterface(bags, IID_Ownership).SetOwner(1);
		this.DoAfterDelay(2000, "SelfTestCover", { "placed": true, "before": before });
		return;
	}
	const after = bonus();
	this.SelfTestSay("sacos de areia: resistencia a perfuracao do soldado ao lado " + data.before + " -> " + after + " -> " + (after > data.before ? "ok" : "FALHA"));
};

/**
 * Granada de mão: o fuzileiro arremessa a dele numa estrutura inimiga a 20 m
 * (dano bem acima do de um tiro de fuzil), fica sem granada com 2 minutos de
 * recarga, e a recarga cai para segundos ao lado de um Quartel próprio.
 */
Trigger.prototype.SelfTestGrenade = function(data)
{
	if (!data.thrown)
	{
		const soldier = this.SelfTestEntities(1).find(ent => Engine.QueryInterface(ent, IID_BattalionMember) && Engine.QueryInterface(ent, IID_HandGrenade));
		if (!soldier)
		{
			this.SelfTestSay("granada: nenhum soldado com HandGrenade -> FALHA");
			return;
		}
		const pos = Engine.QueryInterface(soldier, IID_Position).GetPosition2D();
		const target = Engine.AddEntity("structures/rfs/vehicle_barrier");
		Engine.QueryInterface(target, IID_Position).JumpTo(pos.x - 20, pos.y);
		Engine.QueryInterface(target, IID_Ownership).SetOwner(2);
		const before = Engine.QueryInterface(target, IID_Health).GetHitpoints();
		const cmpGrenade = Engine.QueryInterface(soldier, IID_HandGrenade);
		const had = cmpGrenade.GetCount();
		Engine.QueryInterface(soldier, IID_Attack).PerformAttack("Ranged", target);
		const wait = cmpGrenade.GetTimeToNext();
		const barracks = Engine.AddEntity("structures/rfs/barracks");
		Engine.QueryInterface(barracks, IID_Position).JumpTo(pos.x + 25, pos.y);
		Engine.QueryInterface(barracks, IID_Ownership).SetOwner(1);
		this.SelfTestSay("granada: soldado tinha " + had + ", ficou com " + cmpGrenade.GetCount() + ", recarga em " + wait / 1000 +
			" s; ao lado de um quartel " + cmpGrenade.GetTimeToNext() / 1000 + " s -> " +
			(had == 1 && cmpGrenade.GetCount() == 0 && wait == 120000 && cmpGrenade.GetTimeToNext() == 5000 ? "ok" : "FALHA"));
		this.DoAfterDelay(4000, "SelfTestGrenade", { "thrown": true, "target": target, "before": before, "barracks": barracks });
		return;
	}
	const cmpHealth = Engine.QueryInterface(data.target, IID_Health);
	const lost = data.before - (cmpHealth ? cmpHealth.GetHitpoints() : 0);
	this.SelfTestSay("granada: barreira inimiga a 20 m perdeu " + Math.round(lost) + " de " + data.before + " pontos de vida -> " + (lost > 20 ? "ok" : "FALHA"));
	Engine.DestroyEntity(data.barracks);
	if (cmpHealth)
		Engine.DestroyEntity(data.target);
};

/** Economia: só Requisição e Energia; um Armazém de Suprimentos gera 1 de Energia por segundo e um ponto de controle, 1 de Requisição. */
Trigger.prototype.SelfTestEconomy = function(data)
{
	// Cópia: GetResourceCounts devolve o próprio objeto do jogador.
	const counts = clone(QueryPlayerIDInterface(1).GetResourceCounts());
	if (!data.before)
	{
		const deploy = this.battleModeDeployPoints[1];
		const depot = Engine.AddEntity("structures/rfs/field");
		const pos = Engine.QueryInterface(deploy, IID_Position).GetPosition2D();
		Engine.QueryInterface(depot, IID_Position).JumpTo(pos.x, pos.y);
		Engine.QueryInterface(depot, IID_Ownership).SetOwner(1);
		const point = Engine.AddEntity("structures/control_point");
		Engine.QueryInterface(point, IID_Position).JumpTo(pos.x + 40, pos.y);
		Engine.QueryInterface(point, IID_Ownership).SetOwner(1);
		this.DoAfterDelay(30000, "SelfTestEconomy", { "before": counts });
		return;
	}
	const energy = counts.energy - data.before.energy;
	const requisition = counts.requisition - data.before.requisition;
	const old = ["food", "wood", "stone", "metal"].every(res => counts[res] == data.before[res]);
	this.SelfTestSay("economia em 30 s com 1 armazem e 1 ponto de controle: energia +" + energy + ", requisicao +" + requisition +
		" (ponto de controle e espolio), recursos antigos " + (old ? "parados" : "MUDARAM") + " -> " +
		(energy >= 28 && energy <= 32 && requisition >= 28 && old ? "ok" : "FALHA"));
};

/**
 * Drone de ataque (apoio aéreo drone_strike do hangar): pedido sobre um
 * blindado inimigo parado longe da batalha. Em 40 s ele tem de ter disparado
 * os 4 mísseis, ferido o blindado e ido embora antes do fim dos 90 s.
 */
Trigger.prototype.SelfTestArmedDrone = function(data)
{
	if (!data.tank)
	{
		const deploy = Engine.QueryInterface(this.battleModeDeployPoints[1], IID_Position).GetPosition2D();
		const enemy = Engine.QueryInterface(this.battleModeDeployPoints[2], IID_Position).GetPosition2D();
		// Ao lado do campo de batalha (do outro lado da patrulha de caças), dentro do mapa.
		const side = { "x": -(enemy.y - deploy.y), "z": enemy.x - deploy.x };
		const length = Math.hypot(side.x, side.z);
		const back = { "x": (deploy.x * 0.7 + enemy.x * 0.3) - side.x / length * 110, "z": (deploy.y * 0.7 + enemy.y * 0.3) - side.z / length * 110 };
		const tank = Engine.AddEntity("units/rfs/vehicle_osorio");
		Engine.QueryInterface(tank, IID_Position).JumpTo(back.x, back.z);
		Engine.QueryInterface(tank, IID_Ownership).SetOwner(2);
		const hangar = Engine.AddEntity("structures/rfs/range");
		Engine.QueryInterface(hangar, IID_Position).JumpTo(deploy.x + 60, deploy.y + 60);
		Engine.QueryInterface(hangar, IID_Ownership).SetOwner(1);
		const cmpProvider = Engine.QueryInterface(hangar, IID_AirSupportProvider);
		const failure = cmpProvider.CheckTarget("drone_strike", 1, back, "");
		const status = cmpProvider.GetStatus().find(power => power.type == "drone_strike");
		const asked = !failure && cmpProvider.RequestSupport("drone_strike", back);
		this.SelfTestSay("drone de ataque: pedido " + (asked ? "aceito" : "RECUSADO (" + (failure || uneval(status)) + ") -> FALHA"));
		const mission = asked && Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).missions[cmpProvider.powers.drone_strike.missionId];
		this.DoAfterDelay(40000, "SelfTestArmedDrone", { "tank": tank, "hangar": hangar, "drone": mission ? mission.vehicle : INVALID_ENTITY,
			"before": Engine.QueryInterface(tank, IID_Health).GetHitpoints() });
		return;
	}
	// Já disparou os 4 mísseis e saiu da órbita (pode ainda estar voando até a borda).
	const cmpDrone = Engine.QueryInterface(data.drone, IID_ReconDrone);
	const shots = cmpDrone ? cmpDrone.shotsFired || 0 : 4;
	const leaving = !cmpDrone || !cmpDrone.IsOnStation();
	const cmpHealth = Engine.QueryInterface(data.tank, IID_Health);
	const lost = data.before - (cmpHealth ? cmpHealth.GetHitpoints() : 0);
	this.SelfTestSay("drone de ataque aos 40 s: " + shots + " misseis disparados, " + (cmpDrone ? (leaving ? "saindo da orbita" : "AINDA ORBITANDO") : "ja foi embora") +
		", blindado perdeu " + Math.round(lost) + " de " + data.before + " -> " + (shots == 4 && leaving && lost > 0 ? "ok" : "FALHA"));
	if (cmpHealth)
		Engine.DestroyEntity(data.tank);
	Engine.DestroyEntity(data.hangar);
};

/**
 * Patrulha de Gripen: pedida sobre um drone de reconhecimento inimigo em
 * órbita, um helicóptero inimigo e um blindado inimigo parados longe da
 * batalha. Em 40 s o drone tem de ser abatido, o helicóptero destruído e o
 * blindado ferido, e a patrulha (com o ala) tem de estar no ar.
 */
Trigger.prototype.SelfTestPatrol = function(data)
{
	const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	if (!data.started)
	{
		const deploy = Engine.QueryInterface(this.battleModeDeployPoints[1], IID_Position).GetPosition2D();
		const enemy = Engine.QueryInterface(this.battleModeDeployPoints[2], IID_Position).GetPosition2D();
		// Ao lado do campo de batalha, longe das defesas aéreas dos dois.
		const side = { "x": -(enemy.y - deploy.y), "z": enemy.x - deploy.x };
		const length = Math.hypot(side.x, side.z);
		const target = { "x": (deploy.x + enemy.x) / 2 + side.x / length * 150, "z": (deploy.y + enemy.y) / 2 + side.z / length * 150 };
		const spawn = (template, dx) =>
		{
			const ent = Engine.AddEntity(template);
			Engine.QueryInterface(ent, IID_Position).JumpTo(target.x + dx, target.z);
			Engine.QueryInterface(ent, IID_Ownership).SetOwner(2);
			return ent;
		};
		const heli = spawn("units/rfs/helicopter_pantera", 20);
		const tank = spawn("units/rfs/vehicle_osorio", -20);
		const hangar = Engine.AddEntity("structures/rfs/range");
		Engine.QueryInterface(hangar, IID_Position).JumpTo(deploy.x - 60, deploy.y - 60);
		Engine.QueryInterface(hangar, IID_Ownership).SetOwner(1);
		const origin = { "x": enemy.x, "z": enemy.y };
		const drone = cmpManager.RequestMission(hangar, 2, "recon_aircraft", target, { "template": "special/rfs/recon_aircraft", "origin": origin });
		const cmpProvider = Engine.QueryInterface(hangar, IID_AirSupportProvider);
		const failure = cmpProvider.CheckTarget("air_patrol", 1, target, "");
		const asked = !failure && cmpProvider.RequestSupport("air_patrol", target);
		this.SelfTestSay("patrulha de Gripen: pedido " + (asked ? "aceito" : "RECUSADO (" + failure + ") -> FALHA"));
		this.DoAfterDelay(45000, "SelfTestPatrol", { "started": true, "drone": drone, "heli": heli, "tank": tank,
			"tankHealth": Engine.QueryInterface(tank, IID_Health).GetHitpoints(), "hangar": hangar });
		return;
	}
	const patrols = this.SelfTestEntities(1).filter(ent => { const c = Engine.QueryInterface(ent, IID_ReconDrone); return c && c.template.Patrol && !c.template.Patrol.GroundOnly; });
	const wingmen = this.SelfTestEntities(1).filter(ent => Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager).GetCurrentTemplateName(ent) == "special/rfs/air_patrol_wingman");
	const droneDown = !cmpManager.GetMissionType(data.drone);
	const heliDown = !Engine.QueryInterface(data.heli, IID_Health);
	const cmpTankHealth = Engine.QueryInterface(data.tank, IID_Health);
	const tankLost = data.tankHealth - (cmpTankHealth ? cmpTankHealth.GetHitpoints() : 0);
	this.SelfTestSay("patrulha de Gripen aos 45 s: " + patrols.length + " lider e " + wingmen.length + " ala no ar, aviao de reconhecimento inimigo " +
		(droneDown ? "abatido" : "NO AR") + ", helicoptero inimigo " + (heliDown ? "destruido" : "VIVO") + ", blindado perdeu " + Math.round(tankLost) +
		" -> " + (patrols.length == 1 && wingmen.length == 1 && droneDown && heliDown && tankLost > 0 ? "ok" : "FALHA"));
	if (cmpTankHealth)
		Engine.DestroyEntity(data.tank);
	Engine.DestroyEntity(data.hangar);
};

/**
 * ASTROS: a caixa lançadora dispara a salva de 16 foguetes num alvo, fica sem
 * foguetes e, 1 minuto depois do primeiro, está recarregada.
 */
Trigger.prototype.SelfTestAstros = function(data)
{
	if (!data.launcher)
	{
		const deploy = Engine.QueryInterface(this.battleModeDeployPoints[1], IID_Position).GetPosition2D();
		const enemy = Engine.QueryInterface(this.battleModeDeployPoints[2], IID_Position).GetPosition2D();
		// Do lado oposto ao da patrulha de caças, longe da batalha.
		const side = { "x": enemy.y - deploy.y, "z": -(enemy.x - deploy.x) };
		const length = Math.hypot(side.x, side.z);
		const at = { "x": (deploy.x + enemy.x) / 2 + side.x / length * 150, "z": (deploy.y + enemy.y) / 2 + side.z / length * 150 };
		const astros = Engine.AddEntity("units/rfs/vehicle_astros");
		Engine.QueryInterface(astros, IID_Position).JumpTo(at.x, at.z);
		Engine.QueryInterface(astros, IID_Ownership).SetOwner(1);
		const target = Engine.AddEntity("structures/rfs/vehicle_barrier");
		Engine.QueryInterface(target, IID_Position).JumpTo(at.x + 90, at.z);
		Engine.QueryInterface(target, IID_Ownership).SetOwner(2);
		// Já sai andando (afastando-se do alvo): parada, a caixa abriria fogo sozinha.
		Engine.QueryInterface(astros, IID_UnitAI).Walk(at.x - 70, at.z, false);
		this.DoAfterDelay(1000, "SelfTestAstros", { "astros": astros, "target": target, "launcher": true, "step": "order" });
		return;
	}
	const launcher = data.launcher === true ? Engine.QueryInterface(data.astros, IID_TurretHolder).GetEntities()[0] : data.launcher;
	const cmpAmmo = Engine.QueryInterface(launcher, IID_Ammo);
	if (data.step == "order")
	{
		// O veículo está andando e recebe a ordem de ataque: nenhum foguete
		// pode sair até ele parar.
		Engine.QueryInterface(launcher, IID_UnitAI).Attack(data.target, false);
		this.DoAfterDelay(4000, "SelfTestAstros", { "astros": data.astros, "target": data.target, "launcher": launcher, "step": "moving" });
		return;
	}
	if (data.step == "moving")
	{
		const moving = Engine.QueryInterface(data.astros, IID_UnitMotion).IsMoveRequested();
		this.SelfTestSay("ASTROS andando (4 s depois da ordem de ataque): " + (moving ? "em movimento" : "JA PAROU") + ", foguetes " + cmpAmmo.GetAmmo() +
			" de " + cmpAmmo.GetMaxAmmo() + " -> " + (cmpAmmo.GetAmmo() == cmpAmmo.GetMaxAmmo() ? "ok" : "FALHA"));
		Engine.QueryInterface(data.astros, IID_UnitAI).Stop(false);
		this.DoAfterDelay(14000, "SelfTestAstros", { "astros": data.astros, "target": data.target, "launcher": launcher, "step": "fired",
			"before": Engine.QueryInterface(data.target, IID_Health).GetHitpoints() });
		return;
	}
	if (data.step == "fired")
	{
		const cmpHealth = Engine.QueryInterface(data.target, IID_Health);
		const lost = data.before - (cmpHealth ? cmpHealth.GetHitpoints() : 0);
		const wait = cmpAmmo.GetReloadTime();
		this.SelfTestSay("ASTROS 14 s depois de parar: foguetes " + cmpAmmo.GetAmmo() + " de " + cmpAmmo.GetMaxAmmo() + ", recarga em " + Math.round(wait / 1000) +
			" s, alvo a 90 m perdeu " + Math.round(lost) + " de " + Math.round(data.before) + " -> " +
			(cmpAmmo.GetAmmo() == 0 && wait > 40000 && wait < 60000 && lost > 0 ? "ok" : "FALHA"));
		// Sem alvo, para a salva recarregada não ser gasta antes da conferência.
		if (cmpHealth)
			Engine.DestroyEntity(data.target);
		this.DoAfterDelay(wait + 1000, "SelfTestAstros", { "astros": data.astros, "launcher": launcher, "step": "reloaded" });
		return;
	}
	this.SelfTestSay("ASTROS depois da recarga: foguetes " + cmpAmmo.GetAmmo() + " de " + cmpAmmo.GetMaxAmmo() + " -> " +
		(cmpAmmo.GetAmmo() == cmpAmmo.GetMaxAmmo() ? "ok" : "FALHA"));
	Engine.DestroyEntity(data.astros);
};

/**
 * LMV: a metralhadora do teto é uma torre que atira num soldado inimigo, e a
 * torre troca para a animação de movimento (atirador se segurando) quando o
 * veículo anda sem alvo por perto.
 */
Trigger.prototype.SelfTestLmv = function(data)
{
	if (!data.lmv)
	{
		const deploy = Engine.QueryInterface(this.battleModeDeployPoints[1], IID_Position).GetPosition2D();
		const lmv = Engine.AddEntity("units/rfs/vehicle_lmv");
		Engine.QueryInterface(lmv, IID_Position).JumpTo(deploy.x - 90, deploy.y + 60);
		Engine.QueryInterface(lmv, IID_Ownership).SetOwner(1);
		this.DoAfterDelay(500, "SelfTestLmv", { "lmv": lmv, "step": "walk" });
		return;
	}
	const gun = Engine.QueryInterface(data.lmv, IID_TurretHolder).GetEntities()[0];
	const cmpRest = Engine.QueryInterface(gun, IID_TurretRest);
	if (data.step == "walk")
	{
		const pos = Engine.QueryInterface(data.lmv, IID_Position).GetPosition2D();
		Engine.QueryInterface(data.lmv, IID_UnitAI).Walk(pos.x - 60, pos.y, false);
		this.DoAfterDelay(2000, "SelfTestLmv", { "lmv": data.lmv, "step": "moving" });
		return;
	}
	if (data.step == "moving")
	{
		this.SelfTestSay("LMV andando: torre " + (gun ? "montada" : "AUSENTE") + ", animacao da torre " + cmpRest.animation + " -> " + (cmpRest.animation == "walk" ? "ok" : "FALHA"));
		Engine.QueryInterface(data.lmv, IID_UnitAI).Stop(false);
		const pos = Engine.QueryInterface(data.lmv, IID_Position).GetPosition2D();
		const enemy = Engine.AddEntity("units/rfs/infantry_rifleman");
		Engine.QueryInterface(enemy, IID_Position).JumpTo(pos.x - 40, pos.y);
		Engine.QueryInterface(enemy, IID_Ownership).SetOwner(2);
		Engine.QueryInterface(enemy, IID_UnitAI).Stop(false);
		this.DoAfterDelay(6000, "SelfTestLmv", { "lmv": data.lmv, "step": "fire", "enemy": enemy,
			"before": Engine.QueryInterface(enemy, IID_Health).GetHitpoints() });
		return;
	}
	const cmpHealth = Engine.QueryInterface(data.enemy, IID_Health);
	const lost = data.before - (cmpHealth ? cmpHealth.GetHitpoints() : 0);
	this.SelfTestSay("LMV parado com um soldado inimigo a 40 m: a metralhadora tirou " + Math.round(lost) + " de " + data.before + " -> " + (lost > 0 ? "ok" : "FALHA"));
	if (cmpHealth)
		Engine.DestroyEntity(data.enemy);
	Engine.DestroyEntity(data.lmv);
};

Trigger.prototype.SelfTestEnd = function()
{
	if (this.selfTestBombVictim)
	{
		const alive = !!Engine.QueryInterface(this.selfTestBombVictim, IID_Health);
		this.SelfTestSay("bomba de paraquedas: blindado inimigo a 12 m do alvo " + (alive ? "SOBREVIVEU -> FALHA" : "destruido -> ok"));
	}
	this.SelfTestSay("fim");
};

{
	const cmpTrigger = Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger);
	cmpTrigger.DoAfterDelay(3000, "SelfTestCensus", { "label": "inicio" });
	cmpTrigger.DoAfterDelay(2500, "SelfTestGrenade", {});
	cmpTrigger.DoAfterDelay(3500, "SelfTestCover", {});
	cmpTrigger.DoAfterDelay(8000, "SelfTestEconomy", {});
	cmpTrigger.DoAfterDelay(9000, "SelfTestArmedDrone", {});
	cmpTrigger.DoAfterDelay(12000, "SelfTestPatrol", {});
	cmpTrigger.DoAfterDelay(13000, "SelfTestAstros", {});
	cmpTrigger.DoAfterDelay(14000, "SelfTestLmv", {});
	cmpTrigger.DoAfterDelay(4000, "SelfTestReinforce", {});
	cmpTrigger.DoAfterDelay(5000, "SelfTestPowers", {});
	cmpTrigger.DoAfterDelay(6000, "SelfTestCamouflage", {});
	cmpTrigger.DoAfterDelay(40000, "SelfTestCensus", { "label": "apos 40 s" });
	// RQ-900: 1 minuto em órbita. R-99: 2 minutos, e a visão dele cobre também o ponto do drone.
	cmpTrigger.DoAfterDelay(45000, "SelfTestReconCheck", { "label": "aos 40 s do pedido (RQ-900 e R-99 no ar)", "expect": true, "drones": 2 });
	cmpTrigger.DoAfterDelay(125000, "SelfTestReconCheck", { "label": "aos 120 s do pedido (so o R-99, no ponto dele)", "expect": true, "drones": 1, "aircraft": true });
	cmpTrigger.DoAfterDelay(215000, "SelfTestReconCheck", { "label": "aos 210 s do pedido (ninguem, ponto do R-99)", "expect": false, "drones": 0, "aircraft": true });
	cmpTrigger.DoAfterDelay(90000, "SelfTestCensus", { "label": "apos 90 s" });
	cmpTrigger.DoAfterDelay(216000, "SelfTestEnd", {});
}
