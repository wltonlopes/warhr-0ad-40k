/**
 * Táticas de batalhão, no líder (mixin battalion_leader):
 *
 * - Moral e supressão: tiros recebidos, baixas e a morte do líder derrubam o
 *   moral (atacantes da classe Suppressive, como LMG e gás, pesam mais).
 *   Abalado, o batalhão perde precisão, cadência e velocidade; quebrado,
 *   recua sozinho para o ponto de reforço mais próximo (exceto em "manter
 *   posição"). O moral se recupera quando o batalhão para de ser atingido.
 * - Posturas: normal, linha (mais precisão e cadência), coluna (mais
 *   velocidade) e cobertura (formação espaçada, metade do dano de área).
 * - Níveis: o XP acumulado no líder dá até 3 níveis, que melhoram precisão,
 *   cadência e resistência do moral do batalhão inteiro.
 * - Reforço automático: pede reforço sozinho perto de um ponto de reforço.
 * - XP de combate (helpers/Attack.js, GrantVeterancyXp) × XpRate; VeteranBonus
 *   multiplica os efeitos por nível (Guarda Imperial e Tau: 1,5).
 * - Melhorias do esquadrão (simulation/data/squad_upgrades.json): líder,
 *   arma e equipamento, uma de cada espaço, compradas com o esquadrão
 *   selecionado. Valem também para os reforços; a do líder se perde se ele morrer.
 * - Determinação (CasualtyResolve, Space Marines): cada irmão que cai, em vez
 *   de abalar o esquadrão, dá moral e um nível de armadura aos que restam
 *   (até MaxStacks); cada reforço que chega tira um nível.
 *
 * Os efeitos são aplicados como modificadores (ModifiersManager) em todos os
 * soldados do batalhão. BattalionLeader chama Update() no seu próprio tick.
 */
function BattalionTactics() {}

BattalionTactics.prototype.Schema =
	"<a:help>Battalion morale, postures, experience levels and automatic reinforcement.</a:help>" +
	"<optional><element name='MoraleRecoveryRate' a:help='Morale per second once no longer under fire.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='HitMoraleLoss' a:help='Morale lost per hit taken by any soldier.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='CasualtyMoraleLoss' a:help='Morale lost per soldier killed.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='LeaderLossMoraleLoss' a:help='Morale lost when the leader dies.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='SuppressiveMultiplier' a:help='Hit morale loss multiplier for attackers of class Suppressive.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='ShakenThreshold'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='BrokenThreshold' a:help='Below this, the battalion retreats.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='XpRate' a:help='Multiplier of the combat experience gained.'><ref name='nonNegativeDecimal'/></element></optional>" +
	"<optional><element name='VeteranBonus' a:help='Multiplier of the per-level effects.'><ref name='nonNegativeDecimal'/></element></optional>" +
"<optional><element name='CasualtyResolve' a:help='Each casualty raises morale and armour instead of lowering morale.'>" +
		"<interleave>" +
			"<element name='Morale'><ref name='nonNegativeDecimal'/></element>" +
			"<element name='Armor' a:help='Armour levels per stack, all damage types.'><ref name='nonNegativeDecimal'/></element>" +
			"<element name='MaxStacks'><data type='positiveInteger'/></element>" +
		"</interleave>" +
	"</element></optional>" +
	"<optional><element name='Upgrades' a:help='Upgrade ids (simulation/data/squad_upgrades.json) this squad can buy.'><attribute name='datatype'><value>tokens</value></attribute><text/></element></optional>";

BattalionTactics.prototype.UPGRADES_FILE = "simulation/data/squad_upgrades.json";
BattalionTactics.prototype.UPGRADE_SLOTS = ["leader", "weapon", "equipment"];

BattalionTactics.prototype.POSTURES = ["normal", "line", "column", "cover"];

/** Multiplicadores por postura. columns: null = padrão do batalhão; "all" = uma linha só. */
BattalionTactics.prototype.POSTURE_EFFECTS = {
	"normal": { "spread": 1, "repeat": 1, "walk": 1, "columns": null, "spacing": 1, "splash": 1, "moraleLoss": 1 },
	"line": { "spread": 0.85, "repeat": 0.9, "walk": 0.9, "columns": "all", "spacing": 1, "splash": 1, "moraleLoss": 1 },
	"column": { "spread": 1, "repeat": 1, "walk": 1.2, "columns": 1, "spacing": 0.8, "splash": 1, "moraleLoss": 1 },
	"cover": { "spread": 1, "repeat": 1, "walk": 0.85, "columns": null, "spacing": 1.8, "splash": 0.5, "moraleLoss": 0.6 }
};

/** Multiplicadores por estado de moral. */
BattalionTactics.prototype.MORALE_EFFECTS = {
	"steady": { "spread": 1, "repeat": 1, "walk": 1 },
	"shaken": { "spread": 1.3, "repeat": 1.15, "walk": 0.85 },
	"broken": { "spread": 1.6, "repeat": 1.3, "walk": 1 }
};

/** XP (em múltiplos de RequiredXp do líder) para cada nível. */
BattalionTactics.prototype.LEVEL_THRESHOLDS = [1, 3, 6];

/** Segundos sem ser atingido antes do moral começar a subir. */
BattalionTactics.prototype.RECOVERY_DELAY = 4;
BattalionTactics.prototype.AUTO_REINFORCE_INTERVAL = 2;
BattalionTactics.prototype.MODIFIER_ID = "battalion_tactics";

BattalionTactics.prototype.Init = function()
{
	this.morale = 100;
	this.lastHitTime = -Infinity;
	this.posture = "normal";
	this.autoReinforce = false;
	this.retreating = false;
	this.lastMemberCount = -1;
	this.autoReinforceTimer = 0;
	this.appliedKey = "";
	this.appliedEntities = [];
	this.upgrades = [];
	this.lastLevel = 0;
	this.resolveStacks = 0;
};

BattalionTactics.prototype.GetResolve = function()
{
	return this.template && this.template.CasualtyResolve;
};

/** Determinação: soldados perdidos (>0) ou reforços chegando (<0). */
BattalionTactics.prototype.ChangeResolve = function(casualties)
{
	const resolve = this.GetResolve();
	if (!resolve)
		return false;
	const before = this.resolveStacks;
	this.resolveStacks = Math.max(0, Math.min(+resolve.MaxStacks, this.resolveStacks + casualties));
	if (casualties > 0)
		this.RestoreMorale(+resolve.Morale * casualties);
	if (this.resolveStacks != before)
	{
		this.appliedKey = "";
		this.ApplyModifiers();
	}
	return true;
};

BattalionTactics.prototype.GetUpgradeData = function()
{
	if (BattalionTactics.prototype.upgradeData === undefined)
		BattalionTactics.prototype.upgradeData = Engine.FileExists(this.UPGRADES_FILE) ? Engine.ReadJSONFile(this.UPGRADES_FILE) : {};
	return BattalionTactics.prototype.upgradeData;
};

/** Melhorias que o esquadrão pode comprar, com o estado de cada uma. */
BattalionTactics.prototype.GetUpgradeOptions = function()
{
	const data = this.GetUpgradeData();
	const ids = this.template && this.template.Upgrades ? this.template.Upgrades._string.split(/\s+/).filter(id => data[id]) : [];
	return ids.map(id => {
		const u = data[id];
		const slotTaken = this.upgrades.some(other => other != id && data[other] && data[other].slot == u.slot);
		return {
			"id": id,
			"slot": u.slot,
			"name": u.name,
			"description": u.description,
			"icon": u.icon,
			"cost": u.cost,
			"owned": this.upgrades.indexOf(id) != -1,
			"blocked": slotTaken
		};
	});
};

/**
 * Compra uma melhoria: um item por espaço (líder, arma, equipamento).
 * @return {boolean} se foi comprada.
 */
BattalionTactics.prototype.BuyUpgrade = function(id, player)
{
	const option = this.GetUpgradeOptions().find(o => o.id == id);
	if (!option || option.owned || option.blocked)
		return false;
	const cmpPlayer = QueryPlayerIDInterface(player);
	if (!cmpPlayer || !cmpPlayer.TrySubtractResources(option.cost || {}))
		return false;
	this.upgrades.push(id);
	this.appliedKey = "";
	this.ApplyModifiers();
	const cmpGuiInterface = Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface);
	cmpGuiInterface.PushNotification({
		"type": "aichat",
		"players": [player],
		"message": option.name + ": " + option.description
	});
	return true;
};

BattalionTactics.prototype.GetUpgradeEffects = function()
{
	const data = this.GetUpgradeData();
	return this.upgrades.map(id => data[id]).filter(u => u);
};

/** XP de combate, já multiplicado por XpRate. */
BattalionTactics.prototype.AddCombatXp = function(amount)
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	if (!cmpLeader)
		return;
	cmpLeader.AddExperience(amount * this.Get("XpRate", 1));
	this.CheckLevelUp();
};

BattalionTactics.prototype.OnExperienceChanged = function()
{
	this.CheckLevelUp();
};

BattalionTactics.prototype.CheckLevelUp = function()
{
	const level = this.GetLevel();
	if (level == this.lastLevel)
		return;
	const up = level > this.lastLevel;
	this.lastLevel = level;
	this.ApplyModifiers();
	if (!up)
		return;
	// Promoção: recupera parte do moral.
	this.morale = Math.min(100, this.morale + 20);
	const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
	const cmpIdentity = Engine.QueryInterface(this.entity, IID_Identity);
	if (cmpOwnership && cmpIdentity)
		Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).PushNotification({
			"type": "aichat",
			"players": [cmpOwnership.GetOwner()],
			"message": cmpIdentity.GetGenericName() + ": veteran rank " + level + " (better aim, rate of fire and morale)."
		});
};

/** Restaura moral (poderes de herói). */
BattalionTactics.prototype.RestoreMorale = function(amount)
{
	const before = this.GetMoraleState();
	this.morale = Math.min(100, this.morale + amount);
	if (this.GetMoraleState() != before)
		this.ApplyModifiers();
};

/** Soma de um campo numérico das melhorias (moraleResist etc.). */
BattalionTactics.prototype.UpgradeSum = function(field)
{
	return this.GetUpgradeEffects().reduce((sum, u) => sum + (+u[field] || 0), 0);
};

BattalionTactics.prototype.Get = function(name, fallback)
{
	return this.template && this.template[name] !== undefined ? +this.template[name] : fallback;
};

BattalionTactics.prototype.GetTime = function()
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
};

BattalionTactics.prototype.GetMoraleState = function()
{
	if (this.morale < this.Get("BrokenThreshold", 25))
		return "broken";
	if (this.morale < this.Get("ShakenThreshold", 60))
		return "shaken";
	return "steady";
};

BattalionTactics.prototype.GetLevel = function()
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	if (!cmpLeader)
		return 0;
	const xp = cmpLeader.GetCurrentXp();
	const required = Math.max(1, cmpLeader.GetRequiredXp());
	let level = 0;
	while (level < this.LEVEL_THRESHOLDS.length && xp >= this.LEVEL_THRESHOLDS[level] * required)
		++level;
	return level;
};

BattalionTactics.prototype.GetNextLevelXp = function()
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	const level = this.GetLevel();
	if (!cmpLeader || level >= this.LEVEL_THRESHOLDS.length)
		return undefined;
	return this.LEVEL_THRESHOLDS[level] * cmpLeader.GetRequiredXp();
};

BattalionTactics.prototype.GetPostureEffects = function()
{
	return this.POSTURE_EFFECTS[this.posture] || this.POSTURE_EFFECTS.normal;
};

/**
 * Colunas e espaçamento da formação para BattalionLeader.
 * @return {Object} { columns (número ou null), spacingScale }
 */
BattalionTactics.prototype.GetFormationOverride = function(memberCount)
{
	const effects = this.GetPostureEffects();
	return {
		"columns": effects.columns == "all" ? Math.max(1, memberCount) : effects.columns,
		"spacingScale": effects.spacing
	};
};

BattalionTactics.prototype.GetSplashDamageMultiplier = function()
{
	return this.GetPostureEffects().splash;
};

BattalionTactics.prototype.SetPosture = function(posture)
{
	if (this.POSTURES.indexOf(posture) == -1)
		return;
	this.posture = posture;
	this.ApplyModifiers();
};

BattalionTactics.prototype.SetAutoReinforce = function(enabled)
{
	this.autoReinforce = !!enabled;
	this.autoReinforceTimer = 0;
};

/**
 * Chamado quando o líder ou um membro é atingido.
 */
BattalionTactics.prototype.SoldierAttacked = function(msg)
{
	if (msg.fromStatusEffect && !msg.damage)
		return;

	let loss = this.Get("HitMoraleLoss", 1.5) + (msg.damage || 0) / 20;

	const cmpAttackerIdentity = Engine.QueryInterface(msg.attacker, IID_Identity);
	if (cmpAttackerIdentity && cmpAttackerIdentity.HasClass("Suppressive"))
		loss *= this.Get("SuppressiveMultiplier", 3);

	this.ReduceMorale(loss);
	this.lastHitTime = this.GetTime();
};

BattalionTactics.prototype.OnAttacked = function(msg)
{
	this.SoldierAttacked(msg);
};

/**
 * Perda de moral, atenuada pela postura (cobertura) e pelo nível.
 */
BattalionTactics.prototype.ReduceMorale = function(amount)
{
	const resistance = this.GetPostureEffects().moraleLoss *
		Math.max(0.2, 1 - 0.15 * this.GetLevel() * this.Get("VeteranBonus", 1) - this.UpgradeSum("moraleResist"));
	const before = this.GetMoraleState();
	this.morale = Math.max(0, this.morale - amount * resistance);
	if (this.GetMoraleState() != before)
		this.ApplyModifiers();
};

/**
 * Tick do batalhão (a cada 0,5 s), chamado por BattalionLeader.UpdateBattalion.
 */
BattalionTactics.prototype.Update = function(dt)
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	if (!cmpLeader)
		return;

	// Baixas desde o último tick.
	const count = cmpLeader.members.length;
	if (this.lastMemberCount >= 0 && count < this.lastMemberCount)
	{
		if (!this.ChangeResolve(this.lastMemberCount - count))
			this.ReduceMorale(this.Get("CasualtyMoraleLoss", 12) * (this.lastMemberCount - count));
	}
	else if (this.lastMemberCount >= 0 && count > this.lastMemberCount && this.resolveStacks)
		this.ChangeResolve(this.lastMemberCount - count);
	this.lastMemberCount = count;

	// Recuperação quando não está mais sob fogo.
	const stateBefore = this.GetMoraleState();
	if (this.GetTime() - this.lastHitTime > this.RECOVERY_DELAY * 1000)
		this.morale = Math.min(100, this.morale + this.Get("MoraleRecoveryRate", 4) * (1 + 0.25 * this.GetLevel() * this.Get("VeteranBonus", 1) + this.UpgradeSum("moraleRecovery")) * dt);

	const state = this.GetMoraleState();
	if (state == "broken" && !this.retreating)
		this.Retreat(cmpLeader);
	else if (this.retreating && state == "steady")
		this.retreating = false;

	if (this.autoReinforce && !cmpLeader.pendingReinforcement)
	{
		this.autoReinforceTimer -= dt;
		if (this.autoReinforceTimer <= 0)
		{
			this.autoReinforceTimer = this.AUTO_REINFORCE_INTERVAL;
			cmpLeader.RequestReinforcement();
		}
	}

	if (state != stateBefore)
		this.ApplyModifiers();
	else
		this.ApplyModifiers(true);
};

/**
 * Recuo: todo o batalhão corre para o ponto de reforço (ou centro cívico)
 * mais próximo. Não recua em "manter posição" nem em postura passiva.
 */
BattalionTactics.prototype.Retreat = function(cmpLeader)
{
	this.retreating = true;

	const cmpUnitAI = Engine.QueryInterface(this.entity, IID_UnitAI);
	const stance = cmpUnitAI && cmpUnitAI.GetStanceName();
	if (stance == "standground" || stance == "passive")
		return;

	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
	if (!cmpPosition || !cmpPosition.IsInWorld() || !cmpOwnership)
		return;

	const leaderPos = cmpPosition.GetPosition2D();
	let destination;
	let nearest = Infinity;
	for (const ent of Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager).GetEntitiesByPlayer(cmpOwnership.GetOwner()))
	{
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		if (!cmpIdentity || !cmpIdentity.HasClass("BattalionResupplyPoint") && !cmpIdentity.HasClass("CivCentre"))
			continue;
		const cmpPos = Engine.QueryInterface(ent, IID_Position);
		if (!cmpPos || !cmpPos.IsInWorld())
			continue;
		const distance = cmpPos.GetPosition2D().distanceToSquared(leaderPos);
		if (distance < nearest)
		{
			nearest = distance;
			destination = cmpPos.GetPosition2D();
		}
	}
	if (!destination)
		return;

	for (const ent of cmpLeader.GetBattalionEntities())
	{
		const cmpEntUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
		if (cmpEntUnitAI)
			cmpEntUnitAI.Walk(destination.x, destination.y, false, false);
	}

	const cmpGuiInterface = Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface);
	cmpGuiInterface.PushNotification({
		"type": "aichat",
		"players": [cmpOwnership.GetOwner()],
		"message": markForTranslation("A battalion's morale broke and it is retreating!"),
		"translateMessage": true
	});
};

/**
 * Soma postura, moral e nível num único conjunto de modificadores e o aplica
 * a todos os soldados. Só reaplica quando algo mudou.
 * @param {boolean} onlyIfMembersChanged - Reaplica só se a lista de soldados mudou.
 */
BattalionTactics.prototype.ApplyModifiers = function(onlyIfMembersChanged = false)
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	if (!cmpLeader)
		return;

	const posture = this.GetPostureEffects();
	const morale = this.MORALE_EFFECTS[this.GetMoraleState()];
	const level = this.GetLevel() * this.Get("VeteranBonus", 1);

	const spread = posture.spread * morale.spread * Math.max(0.5, 1 - 0.08 * level);
	const repeat = posture.repeat * morale.repeat * Math.max(0.7, 1 - 0.05 * level);
	const walk = posture.walk * morale.walk;
	const key = [spread, repeat, walk].map(v => v.toFixed(3)).join("|") + "|" + this.upgrades.join(",") + "|" + this.entity + "|" + this.resolveStacks;

	const entities = cmpLeader.GetBattalionEntities();
	const entitiesKey = entities.join(",");
	if (onlyIfMembersChanged && entitiesKey == this.appliedEntities.join(",") && key == this.appliedKey)
		return;

	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	for (const ent of this.appliedEntities)
		if (Engine.QueryInterface(ent, IID_Identity))
			cmpModifiersManager.RemoveAllModifiers(this.MODIFIER_ID, ent);

	const modifiers = {};
	const add = (path, value) => {
		if (Math.abs(value - 1) > 0.0005)
			modifiers[path] = [{ "multiply": value, "affects": [] }];
	};
	add("Attack/Ranged/Projectile/Spread", spread);
	add("Attack/Ranged/RepeatTime", repeat);
	add("UnitMotion/WalkSpeed", walk);
	const resolve = this.GetResolve();
	if (resolve && this.resolveStacks)
		for (const type of ["Hack", "Pierce", "Crush", "Fire"])
			modifiers["Resistance/Entity/Damage/" + type] = [{ "add": this.resolveStacks * +resolve.Armor, "affects": [] }];
	// Melhorias: modificadores extra (líder: só no líder).
	const leaderModifiers = {};
	for (const upgrade of this.GetUpgradeEffects())
	{
		for (const path in upgrade.modifiers || {})
			modifiers[path] = (modifiers[path] || []).concat(upgrade.modifiers[path].map(m => Object.assign({ "affects": [] }, m)));
		for (const path in upgrade.leaderModifiers || {})
			leaderModifiers[path] = (leaderModifiers[path] || []).concat(upgrade.leaderModifiers[path].map(m => Object.assign({ "affects": [] }, m)));
	}

	const hasModifiers = Object.keys(modifiers).length > 0 || Object.keys(leaderModifiers).length > 0;
	if (hasModifiers)
		for (const ent of entities)
		{
			const own = ent == this.entity ? Object.assign({}, modifiers) : modifiers;
			if (ent == this.entity)
				for (const path in leaderModifiers)
					own[path] = (own[path] || []).concat(leaderModifiers[path]);
			if (Object.keys(own).length)
				cmpModifiersManager.AddModifiers(this.MODIFIER_ID, own, ent);
		}

	this.appliedEntities = hasModifiers ? entities : [];
	this.appliedKey = key;
};

/**
 * Chamado pelo novo líder quando o anterior morre: mantém postura, reforço
 * automático e moral (com a penalidade pela perda do líder).
 */
BattalionTactics.prototype.InheritFrom = function(cmpOld, formerLeader)
{
	this.posture = cmpOld.posture;
	this.autoReinforce = cmpOld.autoReinforce;
	this.morale = cmpOld.morale;
	this.lastHitTime = this.GetTime();
	this.retreating = cmpOld.retreating;
	// Os membros ainda têm os modificadores do líder anterior.
	this.appliedEntities = cmpOld.appliedEntities.filter(ent => ent != formerLeader);
	this.appliedKey = "";
	this.lastLevel = cmpOld.lastLevel;
	// A melhoria de líder morre com ele; armas e equipamento ficam.
	const data = this.GetUpgradeData();
	this.upgrades = cmpOld.upgrades.filter(id => !data[id] || data[id].slot != "leader");
	this.resolveStacks = cmpOld.resolveStacks || 0;
	// Space Marines: o sargento que cai inflama os irmãos.
	if (!this.ChangeResolve(1))
		this.ReduceMorale(this.Get("LeaderLossMoraleLoss", 25));
};

BattalionTactics.prototype.GetStatus = function()
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	return {
		"morale": Math.round(this.morale),
		"moraleState": this.GetMoraleState(),
		"retreating": this.retreating,
		"posture": this.posture,
		"autoReinforce": this.autoReinforce,
		"level": this.GetLevel(),
		"xp": cmpLeader ? Math.round(cmpLeader.GetCurrentXp()) : 0,
		"nextLevelXp": this.GetNextLevelXp(),
		"veteranBonus": this.Get("VeteranBonus", 1),
		"resolve": this.resolveStacks,
		"resolveArmor": this.GetResolve() ? this.resolveStacks * +this.GetResolve().Armor : 0,
		"upgrades": this.GetUpgradeOptions()
	};
};

Engine.RegisterComponentType(IID_BattalionTactics, "BattalionTactics", BattalionTactics);
