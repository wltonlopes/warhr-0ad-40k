/**
 * Mecânicas exclusivas das facções, lidas de simulation/data/factions/{civ}.json
 * (geradas por tools/dow/gen_mechanics.py). Portado do Mars Wars e adaptado
 * ao 40K:
 *
 * - Doutrina: modificadores permanentes aplicados no começo da partida.
 * - Ímpeto (Orks: WAAAGH!): abates enchem um medidor; cada nível dá
 *   armadura, dano e velocidade. Sem combate, o medidor cai.
 * - Saque (Orks): veículos e estruturas inimigos destruídos perto de
 *   tropas do jogador viram recursos ("Looted").
 * - Favor dos Deuses (Caos): abates acumulam favor; cada limiar concede,
 *   para sempre, a bênção do próximo deus (Khorne, Nurgle, Tzeentch,
 *   Slaanesh).
 * - Protocolos de Reanimação (Necrons): soldados mortos têm chance de se
 *   levantar de novo no mesmo lugar, voltando ao esquadrão se houver vaga.
 * - A Queda (Badab, tools/dow/badab.py): ao pesquisar a tecnologia "Tech"
 *   (o Nível 3), os grupos de modificadores são aplicados para sempre: o
 *   actor de cada tipo de Astartes passa a ser o dos Red Corsairs
 *   (VisualActor/Actor) e eles ganham dano. As entidades não são trocadas.
 * - Favor com "RequiresTech": só acumula depois dessa tecnologia.
 * - Decalque de solo (Tirânidas: biomassa; Necrons: circuitos da tumba;
 *   tools/dow/creep.py): cada estrutura pronta projeta o decalque num raio
 *   que cresce com o número de estruturas e com as fases. Quem está em cima
 *   recebe "Own" (do dono) ou "Foe" (inimigos); mortes em cima usam a chance
 *   de reanimação CreepChance.
 * - Rituais (Badab): cada prédio das classes "Classes" soma
 *   "PointsPerBuilding" de favor por atualização e mostra o vórtice do Caos
 *   ("Effect") enquanto o favor está ativo.
 *
 * Os textos já estão em português (translateMessage false).
 */
function FactionMechanics() {}

FactionMechanics.prototype.Schema = "<a:component type='system'/><empty/>";

FactionMechanics.prototype.FactionPath = "simulation/data/factions/";
/** Intervalo de atualização do ímpeto e do favor (ms). */
FactionMechanics.prototype.TickInterval = 3000;

FactionMechanics.prototype.Init = function()
{
	this.initialised = false;
	this.elapsed = 0;
	// Ímpeto por jogador: { value, level, lastKills, lastKillTime }
	this.momentum = {};
	// Favor por jogador: { value, blessings, lastKills, ritual }
	this.favor = {};
	// A Queda por jogador: { done }
	this.fall = {};
	// Vórtices dos rituais: { prédio: efeito }
	this.ritualFx = {};
	// Decalque por jogador: { sources: { prédio: {x, z, r, size, fx} }, own: {ent}, foe: {ent}, notified }
	this.creep = {};
	this.creepElapsed = 0;
	// Reanimações pendentes: { time, template, owner, x, z, angle, leader, health }
	this.reanimations = [];
	// Contadores por jogador (testes e interface): { reanimated, looted }.
	this.stats = {};
};

FactionMechanics.prototype.Count = function(playerID, key, amount = 1)
{
	if (!this.stats[playerID])
		this.stats[playerID] = {};
	this.stats[playerID][key] = (this.stats[playerID][key] || 0) + amount;
};

FactionMechanics.prototype.GetStats = function(playerID)
{
	return Object.assign({
		"momentum": this.GetMomentum(playerID),
		"favor": this.GetFavor(playerID),
		"fallen": !!this.fall[playerID]?.done,
		"rituals": Object.keys(this.ritualFx).filter(ent => QueryOwnerInterface(+ent, IID_Player)?.GetPlayerID() == playerID).length,
		"pendingReanimations": this.reanimations.filter(r => r.owner == playerID).length
	}, this.stats[playerID] || {});
};

FactionMechanics.prototype.GetFactionData = function(civ)
{
	if (!this.factionData)
		this.factionData = {};
	if (!(civ in this.factionData))
	{
		const path = this.FactionPath + civ + ".json";
		this.factionData[civ] = Engine.FileExists(path) ? Engine.ReadJSONFile(path) : null;
	}
	return this.factionData[civ];
};

FactionMechanics.prototype.GetCiv = function(playerID)
{
	return QueryPlayerIDInterface(playerID, IID_Identity)?.GetCiv();
};

FactionMechanics.prototype.GetData = function(playerID)
{
	return this.GetFactionData(this.GetCiv(playerID));
};

FactionMechanics.prototype.Notify = function(playerID, message, parameters)
{
	if (!message)
		return;
	// O aviso vira notificação de tempo, que passa por sprintf na interface:
	// o "%" solto ("+20% de dano") precisa ser "%%".
	const text = message.replace(/%\((\w+)\)s/g, (all, key) => parameters && key in parameters ? parameters[key] : all)
		.replace(/%/g, "%%");
	Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).PushNotification({
		"type": "text",
		"players": [playerID],
		"message": text,
		"translateMessage": false
	});
};

FactionMechanics.prototype.ApplyModifiers = function(name, playerID, groups)
{
	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	const playerEnt = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetPlayerByID(playerID);
	for (let i = 0; i < 16; ++i)
		cmpModifiersManager.RemoveAllModifiers(name + "/" + i, playerEnt);
	for (let i = 0; i < groups.length; ++i)
	{
		const derived = DeriveModificationsFromTech({
			"affects": groups[i].affects,
			"modifications": groups[i].modifications
		});
		cmpModifiersManager.AddModifiers(name + "/" + i, derived, playerEnt);
	}
};

/**
 * Doutrinas: aplicadas uma vez, quando a partida começa.
 */
FactionMechanics.prototype.Initialise = function()
{
	this.initialised = true;
	const numPlayers = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetNumPlayers();
	for (let playerID = 1; playerID < numPlayers; ++playerID)
	{
		const data = this.GetData(playerID);
		if (!data)
			continue;
		if (data.Doctrine)
			this.ApplyModifiers("faction_doctrine", playerID, data.Doctrine);
		if (data.Momentum)
			this.momentum[playerID] = { "value": 0, "level": 0, "lastKills": this.GetKills(playerID), "lastKillTime": 0 };
		if (data.Favor)
			this.favor[playerID] = { "value": 0, "blessings": 0, "lastKills": this.GetKills(playerID), "ritual": 0 };
		if (data.Fall)
			this.fall[playerID] = { "done": false };
		if (data.Creep)
			this.creep[playerID] = { "sources": {}, "own": {}, "foe": {}, "notified": -1 };
	}
};

FactionMechanics.prototype.OnUpdate = function(msg)
{
	if (!this.initialised)
		this.Initialise();

	this.UpdateReanimations();

	this.creepElapsed += msg.turnLength * 1000;
	if (this.creepElapsed >= 1000)
	{
		this.creepElapsed = 0;
		for (const playerID in this.creep)
			this.UpdateCreep(+playerID);
	}

	this.elapsed += msg.turnLength * 1000;
	if (this.elapsed < this.TickInterval)
		return;
	this.elapsed = 0;

	for (const playerID in this.momentum)
		this.UpdateMomentum(+playerID);
	for (const playerID in this.fall)
		this.UpdateFall(+playerID);
	for (const playerID in this.favor)
		this.UpdateFavor(+playerID);
	this.UpdateRitualEffects();
};

FactionMechanics.prototype.HasTech = function(playerID, tech)
{
	const cmpTechnologyManager = QueryPlayerIDInterface(playerID, IID_TechnologyManager);
	return !!cmpTechnologyManager && (cmpTechnologyManager.IsTechnologyResearched(tech) ||
		cmpTechnologyManager.IsTechnologyResearched(tech + "_generic"));
};

// ------------------------------------------------ Decalque de solo (Tirânidas, Necrons)

/** Metade do lado maior da planta da estrutura (m). */
FactionMechanics.prototype.FootprintRadius = function(ent)
{
	const shape = Engine.QueryInterface(ent, IID_Footprint)?.GetShape();
	if (!shape)
		return 4;
	return shape.type == "circle" ? shape.radius : Math.max(shape.width, shape.depth) / 2;
};

FactionMechanics.prototype.UpdateCreep = function(playerID)
{
	const state = this.creep[playerID];
	const config = this.GetData(playerID)?.Creep;
	if (!state || !config)
		return;
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const active = this.IsActive(playerID);
	const buildings = !active ? [] : cmpRangeManager.GetEntitiesByPlayer(playerID).filter(ent => {
		if (Engine.QueryInterface(ent, IID_Foundation))
			return false;
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		if (!cmpIdentity || !config.Classes.some(cls => cmpIdentity.HasClass(cls)) ||
			config.ExcludeClasses.some(cls => cmpIdentity.HasClass(cls)))
			return false;
		return !!Engine.QueryInterface(ent, IID_Position)?.IsInWorld();
	});

	// O império cresce: estruturas prontas e fases.
	const phase = this.HasTech(playerID, "phase_city") ? 2 : this.HasTech(playerID, "phase_town") ? 1 : 0;
	const level = buildings.length + config.PhaseLevels * phase;
	const extra = Math.min(config.MaxExtra, config.Base + config.PerLevel * level);
	if (state.notified < 0)
		state.notified = extra;
	else if (extra >= state.notified + 4 || (extra >= config.MaxExtra && state.notified < config.MaxExtra))
	{
		state.notified = extra;
		this.Notify(playerID, config.GrowMessage, { "radius": Math.round(extra) });
	}

	const keep = {};
	for (const ent of buildings)
	{
		const wanted = 2 * (this.FootprintRadius(ent) + extra);
		const size = config.Sizes.find(d => d >= wanted) || config.Sizes[config.Sizes.length - 1];
		let src = state.sources[ent];
		if (src && src.size == size && Engine.QueryInterface(src.fx, IID_Position))
		{
			keep[ent] = src;
			continue;
		}
		if (src)
			Engine.DestroyEntity(src.fx);
		const pos = Engine.QueryInterface(ent, IID_Position).GetPosition2D();
		const fx = Engine.AddLocalEntity("actor|" + config.Actor.replace("%d", size));
		Engine.QueryInterface(fx, IID_Position)?.JumpTo(pos.x, pos.y);
		keep[ent] = { "x": pos.x, "z": pos.y, "r": size / 2, "size": size, "fx": fx };
	}
	for (const ent in state.sources)
		if (!keep[ent])
			Engine.DestroyEntity(state.sources[ent].fx);
	state.sources = keep;

	// Quem pisa no decalque: os do dono (Own) e os inimigos (Foe).
	const enemies = [];
	if (config.Foe)
	{
		const numPlayers = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetNumPlayers();
		for (let other = 1; other < numPlayers; ++other)
			if (other != playerID && QueryPlayerIDInterface(playerID, IID_Diplomacy)?.IsEnemy(other))
				enemies.push(other);
	}
	const own = {};
	const foe = {};
	for (const ent in keep)
	{
		const src = keep[ent];
		if (config.Own)
			for (const unit of cmpRangeManager.ExecuteQueryAroundPos(new Vector2D(src.x, src.z), 0, src.r, [playerID], IID_UnitMotion, false))
				own[unit] = true;
		if (enemies.length)
			for (const unit of cmpRangeManager.ExecuteQueryAroundPos(new Vector2D(src.x, src.z), 0, src.r, enemies, IID_UnitMotion, false))
				foe[unit] = true;
	}
	this.SetCreepModifiers("faction_creep_own_" + playerID, config.Own, config.UnitClasses, state.own, own);
	this.SetCreepModifiers("faction_creep_foe_" + playerID, config.Foe, config.UnitClasses, state.foe, foe);
	state.own = own;
	state.foe = foe;
};

/** Põe os modificadores em quem entrou no decalque e tira de quem saiu. */
FactionMechanics.prototype.SetCreepModifiers = function(name, group, classes, before, now)
{
	if (!group)
		return;
	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	for (const ent in before)
		if (!now[ent] && Engine.QueryInterface(+ent, IID_Identity))
			cmpModifiersManager.RemoveAllModifiers(name, +ent);
	const derived = DeriveModificationsFromTech({ "affects": group.affects, "modifications": group.modifications });
	for (const ent in now)
	{
		if (before[ent])
			continue;
		const cmpIdentity = Engine.QueryInterface(+ent, IID_Identity);
		if (!cmpIdentity || !classes.some(cls => cmpIdentity.HasClass(cls)))
		{
			delete now[ent];
			continue;
		}
		cmpModifiersManager.AddModifiers(name, derived, +ent);
	}
};

/** O ponto está em cima do decalque do jogador? */
FactionMechanics.prototype.IsOnCreep = function(playerID, position)
{
	const state = this.creep[playerID];
	if (!state)
		return false;
	for (const ent in state.sources)
	{
		const src = state.sources[ent];
		const dx = position.x - src.x;
		const dz = position.y - src.z;
		if (dx * dx + dz * dz <= src.r * src.r)
			return true;
	}
	return false;
};

// ------------------------------------------------ A Queda (Badab)

FactionMechanics.prototype.UpdateFall = function(playerID)
{
	const state = this.fall[playerID];
	const config = this.GetData(playerID)?.Fall;
	if (!state || state.done || !config || !this.HasTech(playerID, config.Tech))
		return;
	state.done = true;
	this.ApplyModifiers("faction_fall", playerID, config.Groups);
	this.Notify(playerID, config.Message);
};

// ------------------------------------------------ Rituais (Badab)

/** Prédios prontos do jogador que fazem os rituais. */
FactionMechanics.prototype.GetRitualBuildings = function(playerID, config)
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	return cmpRangeManager.GetEntitiesByPlayer(playerID).filter(ent => {
		if (Engine.QueryInterface(ent, IID_Foundation))
			return false;
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		return cmpIdentity && config.Classes.some(cls => cmpIdentity.HasClass(cls));
	});
};

/** Vórtice do Caos sobre cada prédio ritual dos jogadores com o favor ativo. */
FactionMechanics.prototype.UpdateRitualEffects = function()
{
	const wanted = {};
	for (const playerID in this.favor)
	{
		const data = this.GetData(+playerID);
		if (!data?.Rituals?.Effect || !this.FavorActive(+playerID, data.Favor))
			continue;
		for (const ent of this.GetRitualBuildings(+playerID, data.Rituals))
			wanted[ent] = data.Rituals.Effect;
	}
	for (const ent in this.ritualFx)
		if (!wanted[ent])
		{
			Engine.DestroyEntity(this.ritualFx[ent]);
			delete this.ritualFx[ent];
		}
	for (const ent in wanted)
	{
		if (this.ritualFx[ent])
			continue;
		const cmpPosition = Engine.QueryInterface(+ent, IID_Position);
		if (!cmpPosition || !cmpPosition.IsInWorld())
			continue;
		const fx = Engine.AddEntity(wanted[ent]);
		const pos = cmpPosition.GetPosition2D();
		Engine.QueryInterface(fx, IID_Position)?.JumpTo(pos.x, pos.y);
		this.ritualFx[ent] = fx;
	}
};

FactionMechanics.prototype.FavorActive = function(playerID, config)
{
	return !!config && (!config.RequiresTech || this.HasTech(playerID, config.RequiresTech));
};

/** Valor (em recursos) de tudo que o jogador já destruiu do inimigo. */
FactionMechanics.prototype.GetKills = function(playerID)
{
	const cmpStatistics = QueryPlayerIDInterface(playerID, IID_StatisticsTracker);
	if (!cmpStatistics)
		return 0;
	return (cmpStatistics.enemyUnitsKilledValue || 0) + (cmpStatistics.enemyBuildingsDestroyedValue || 0);
};

FactionMechanics.prototype.IsActive = function(playerID)
{
	const cmpPlayer = QueryPlayerIDInterface(playerID);
	return cmpPlayer && cmpPlayer.GetState() == "active";
};

// ------------------------------------------------ Ímpeto (WAAAGH!)

FactionMechanics.prototype.UpdateMomentum = function(playerID)
{
	const state = this.momentum[playerID];
	const config = this.GetData(playerID)?.Momentum;
	if (!state || !config || !this.IsActive(playerID))
		return;

	const now = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
	const kills = this.GetKills(playerID);
	const destroyed = kills - state.lastKills;
	state.lastKills = kills;

	if (destroyed > 0)
	{
		state.value += destroyed / config.ValuePerPoint;
		state.lastKillTime = now;
	}
	else if (now - state.lastKillTime > config.DecayDelay * 1000)
		state.value -= config.Decay;
	state.value = Math.max(0, Math.min(config.Max, state.value));

	const level = Math.floor(state.value / config.LevelSize);
	if (level == state.level)
		return;
	if (level > state.level)
		this.Count(playerID, "momentumRises");

	const rising = level > state.level;
	state.level = level;
	this.ApplyModifiers("faction_momentum", playerID, level ? [this.GetMomentumModifiers(config, level)] : []);
	this.Notify(playerID, rising ? config.RiseMessage : config.FallMessage, { "level": level });
};

/** Cada nível: armadura, dano e velocidade (PerLevel no JSON). */
FactionMechanics.prototype.GetMomentumModifiers = function(config, level)
{
	const per = config.PerLevel || {};
	const modifications = [
		{ "value": "UnitMotion/WalkSpeed", "multiply": 1 + (per.Speed || 0) * level },
		{ "value": "UnitMotion/RunMultiplier", "multiply": 1 + (per.Speed || 0) * level }
	];
	for (const type of ["Hack", "Pierce", "Crush"])
		modifications.push({ "value": "Resistance/Entity/Damage/" + type, "add": (per.Armour || 0) * level });
	for (const attack of ["Melee", "Ranged"])
		for (const type of ["Hack", "Pierce", "Crush", "Fire"])
			modifications.push({ "value": "Attack/" + attack + "/Damage/" + type, "multiply": 1 + (per.Damage || 0) * level });
	return { "affects": config.Affects || ["Soldier", "Vehicle"], "modifications": modifications };
};

FactionMechanics.prototype.GetMomentum = function(playerID)
{
	const state = this.momentum[playerID];
	return state ? { "value": state.value, "level": state.level } : undefined;
};

// ------------------------------------------------ Favor dos Deuses (Caos)

FactionMechanics.prototype.UpdateFavor = function(playerID)
{
	const state = this.favor[playerID];
	const config = this.GetData(playerID)?.Favor;
	if (!state || !config || !this.IsActive(playerID))
		return;

	const kills = this.GetKills(playerID);
	if (!this.FavorActive(playerID, config))
	{
		// Antes da tecnologia (a Queda de Badab) os abates não contam.
		state.lastKills = kills;
		return;
	}
	state.value += Math.max(0, kills - state.lastKills) / config.ValuePerPoint;
	state.lastKills = kills;
	const rituals = this.GetData(playerID).Rituals;
	if (rituals)
	{
		const points = this.GetRitualBuildings(playerID, rituals).length * rituals.PointsPerBuilding;
		state.value += points;
		state.ritual += points;
	}

	const blessings = config.Blessings;
	if (state.blessings >= blessings.length)
		return;
	// Cada bênção custa mais que a anterior.
	const needed = config.Threshold * (1 + config.Growth * state.blessings);
	if (state.value < needed)
		return;

	state.value -= needed;
	const blessing = blessings[state.blessings++];
	this.ApplyModifiers("faction_favor_" + state.blessings, playerID, blessing.Groups);
	this.Notify(playerID, blessing.Message);
};

FactionMechanics.prototype.GetFavor = function(playerID)
{
	const state = this.favor[playerID];
	return state ? { "value": state.value, "blessings": state.blessings, "ritual": state.ritual } : undefined;
};

// ------------------------------------------------ Mortes: saque e reanimação

FactionMechanics.prototype.OnGlobalOwnershipChanged = function(msg)
{
	// Só entidades destruídas (dono passa a ser -1) de jogadores de verdade.
	if (msg.to != INVALID_PLAYER || msg.from <= 0)
		return;

	const cmpIdentity = Engine.QueryInterface(msg.entity, IID_Identity);
	const cmpPosition = Engine.QueryInterface(msg.entity, IID_Position);
	if (!cmpIdentity || !cmpPosition || !cmpPosition.IsInWorld() ||
		Engine.QueryInterface(msg.entity, IID_Foundation))
		return;

	this.TryLoot(msg, cmpIdentity, cmpPosition);
	this.TryReanimate(msg, cmpIdentity, cmpPosition);
};

FactionMechanics.prototype.TryLoot = function(msg, cmpIdentity, cmpPosition)
{
	const cmpCost = Engine.QueryInterface(msg.entity, IID_Cost);
	if (!cmpCost)
		return;

	const cmpPlayerManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager);
	const position = cmpPosition.GetPosition2D();
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	for (let playerID = 1; playerID < cmpPlayerManager.GetNumPlayers(); ++playerID)
	{
		const loot = this.GetData(playerID)?.Loot;
		if (!loot || playerID == msg.from || !QueryPlayerIDInterface(playerID, IID_Diplomacy)?.IsEnemy(msg.from))
			continue;
		if (!loot.Classes.some(cls => cmpIdentity.HasClass(cls)))
			continue;

		const looters = cmpRangeManager.ExecuteQueryAroundPos(position, 0, loot.Range, [playerID], IID_UnitAI, false);
		if (!looters.length)
			continue;

		// Sem custo em recursos: vale um tanto fixo por população.
		let costs = cmpCost.GetResourceCosts();
		if (!Object.keys(costs).some(type => costs[type] > 0))
		{
			const pop = Math.max(1, cmpCost.GetPopCost());
			costs = {};
			for (const type of loot.FallbackResources)
				costs[type] = loot.FallbackPerPop * pop;
		}
		const gained = {};
		let total = 0;
		for (const type in costs)
		{
			const amount = Math.round(costs[type] * loot.Share);
			if (amount > 0)
			{
				gained[type] = amount;
				total += amount;
			}
		}
		if (!total)
			continue;

		QueryPlayerIDInterface(playerID).AddResources(gained);
		this.Count(playerID, "looted", total);
		this.Notify(playerID, loot.Message, { "amount": total });
	}
};

FactionMechanics.prototype.TryReanimate = function(msg, cmpIdentity, cmpPosition)
{
	const config = this.GetData(msg.from)?.Reanimation;
	if (!config || !this.IsActive(msg.from))
		return;
	if (!config.Classes.some(cls => cmpIdentity.HasClass(cls)) ||
		(config.ExcludeClasses || []).some(cls => cmpIdentity.HasClass(cls)))
		return;

	// Só mortes de verdade: promoções e trocas de modelo também passam o dono
	// para -1, mas com vida sobrando.
	const cmpHealth = Engine.QueryInterface(msg.entity, IID_Health);
	if (!cmpHealth || cmpHealth.GetHitpoints() > 0)
		return;
	const position = cmpPosition.GetPosition2D();
	// Em cima do decalque do dono (biomassa, circuitos): CreepChance e CreepDelay.
	const onCreep = config.CreepChance !== undefined && this.IsOnCreep(msg.from, position);
	const chance = onCreep ? config.CreepChance : config.Chance;
	const delay = onCreep && config.CreepDelay !== undefined ? config.CreepDelay : config.Delay;
	if (randFloat(0, 1) >= chance)
		return;

	const template = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager).GetCurrentTemplateName(msg.entity);
	if (!template)
		return;
	const cmpMember = Engine.QueryInterface(msg.entity, IID_BattalionMember);
	this.reanimations.push({
		"time": Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime() + delay * 1000,
		"template": template,
		"owner": msg.from,
		"x": position.x,
		"z": position.y,
		"angle": cmpPosition.GetRotation().y,
		"leader": cmpMember ? cmpMember.GetLeader() : INVALID_ENTITY,
		"health": config.Health,
		"effect": config.Effect,
		"message": config.Message
	});
};

FactionMechanics.prototype.UpdateReanimations = function()
{
	if (!this.reanimations.length)
		return;
	const now = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
	const due = this.reanimations.filter(r => r.time <= now);
	if (!due.length)
		return;
	this.reanimations = this.reanimations.filter(r => r.time > now);

	for (const r of due)
	{
		if (!this.IsActive(r.owner))
			continue;
		const ent = Engine.AddEntity(r.template);
		if (ent == INVALID_ENTITY)
			continue;
		const cmpPosition = Engine.QueryInterface(ent, IID_Position);
		cmpPosition.JumpTo(r.x, r.z);
		cmpPosition.SetYRotation(r.angle);
		Engine.QueryInterface(ent, IID_Ownership)?.SetOwner(r.owner);

		this.Count(r.owner, "reanimated");
		const cmpHealth = Engine.QueryInterface(ent, IID_Health);
		if (cmpHealth)
			cmpHealth.SetHitpoints(Math.max(1, Math.round(cmpHealth.GetMaxHitpoints() * r.health)));

		// Volta ao esquadrão de origem, se ele ainda existe e tem vaga.
		const cmpLeader = r.leader != INVALID_ENTITY && Engine.QueryInterface(r.leader, IID_BattalionLeader);
		if (cmpLeader && cmpLeader.AdoptMember)
			cmpLeader.AdoptMember(ent, r.template);

		if (r.effect)
		{
			const fx = Engine.AddLocalEntity("actor|" + r.effect);
			const cmpFxPos = Engine.QueryInterface(fx, IID_Position);
			if (cmpFxPos)
				cmpFxPos.JumpTo(r.x, r.z);
			Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_FactionMechanics, "RemoveEffect", 3000, fx);
		}
		if (r.message && randFloat(0, 1) < 0.25)
			this.Notify(r.owner, r.message);
	}
};

FactionMechanics.prototype.RemoveEffect = function(fx)
{
	Engine.DestroyEntity(fx);
};

Engine.RegisterSystemComponentType(IID_FactionMechanics, "FactionMechanics", FactionMechanics);
