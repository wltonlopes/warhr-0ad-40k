/**
 * Poderes especiais temporários (heróis, Aranhas da Disformidade): cada um
 * dura alguns segundos e recarrega depois de um tempo. Definidos em
 * simulation/data/abilities.json (gerado por tools/dow/abilities.py) e
 * listados no template: <Abilities><List datatype="tokens">id id</List></Abilities>.
 *
 * Tipos ("kind"):
 *  - aura:     modificadores nos aliados (ou inimigos, "targets": "enemies")
 *              num raio, durante "duration" s; pode curar e restaurar moral;
 *  - blast:    dano e knockback nos inimigos em volta (ou no ponto escolhido,
 *              com "range");
 *  - teleport: leva a unidade (e o esquadrão inteiro) até o ponto escolhido,
 *              a no máximo "range" m.
 * Poderes com "range" pedem um ponto no mapa; os outros saem na hora.
 * Para donos IA, os poderes são usados sozinhos em combate.
 */
function Abilities() {}

Abilities.prototype.Schema =
	"<a:help>Temporary special powers with cooldowns (simulation/data/abilities.json).</a:help>" +
	"<element name='List' a:help='Ability ids.'><attribute name='datatype'><value>tokens</value></attribute><text/></element>";

Abilities.prototype.DATA_FILE = "simulation/data/abilities.json";
Abilities.prototype.AI_INTERVAL = 1500;

Abilities.prototype.Init = function()
{
	// id -> momento (ms) em que fica pronto de novo.
	this.readyAt = {};
	// id -> momento em que o efeito termina.
	this.activeUntil = {};
	this.timer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetInterval(
		this.entity, IID_Abilities, "AutoCast", 3000 + this.entity % 1000, this.AI_INTERVAL, null);
};

Abilities.prototype.OnDestroy = function()
{
	if (this.timer)
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).CancelTimer(this.timer);
	this.ClearAll();
};

Abilities.prototype.OnOwnershipChanged = function(msg)
{
	if (msg.to == INVALID_PLAYER)
		this.ClearAll();
};

Abilities.prototype.GetData = function()
{
	if (Abilities.prototype.data === undefined)
		Abilities.prototype.data = Engine.FileExists(this.DATA_FILE) ? Engine.ReadJSONFile(this.DATA_FILE) : {};
	return Abilities.prototype.data;
};

Abilities.prototype.GetIds = function()
{
	const data = this.GetData();
	return this.template.List._string.split(/\s+/).filter(id => data[id]);
};

Abilities.prototype.GetTime = function()
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
};

Abilities.prototype.GetOwner = function()
{
	const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
	return cmpOwnership ? cmpOwnership.GetOwner() : INVALID_PLAYER;
};

Abilities.prototype.GetStatus = function()
{
	const now = this.GetTime();
	const data = this.GetData();
	return this.GetIds().map(id => ({
		"id": id,
		"name": data[id].name,
		"description": data[id].description,
		"icon": data[id].icon,
		"targeted": !!data[id].range,
		"range": data[id].range || 0,
		"duration": data[id].duration || 0,
		"cooldown": Math.max(0, (this.readyAt[id] || 0) - now),
		"totalCooldown": data[id].cooldown * 1000,
		"active": (this.activeUntil[id] || 0) > now
	}));
};

Abilities.prototype.IsReady = function(id)
{
	return this.GetIds().indexOf(id) != -1 && (this.readyAt[id] || 0) <= this.GetTime();
};

Abilities.prototype.GetPosition = function()
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	return cmpPosition && cmpPosition.IsInWorld() ? cmpPosition.GetPosition2D() : undefined;
};

/**
 * Usa um poder.
 * @param {string} id
 * @param {Object} [target] - {x, z} para poderes com alcance.
 * @return {boolean}
 */
Abilities.prototype.Activate = function(id, target)
{
	if (!this.IsReady(id))
		return false;
	const ability = this.GetData()[id];
	const pos = this.GetPosition();
	if (!pos)
		return false;

	let point = pos;
	if (ability.range)
	{
		if (!target)
			return false;
		point = new Vector2D(target.x, target.z);
		// Longe demais: vai até o limite, na direção escolhida.
		const offset = Vector2D.sub(point, pos);
		if (offset.length() > ability.range)
			point = Vector2D.add(pos, offset.normalize().mult(ability.range));
	}

	if (ability.kind == "teleport" && !this.Teleport(point))
		return false;
	if (ability.kind == "blast")
		this.Blast(ability, point);
	if (ability.kind == "aura")
		this.Aura(id, ability, point);

	if (ability.effect)
		this.SpawnEffect(ability.effect, point, 3000);
	if (ability.kind == "teleport" && ability.effect)
		this.SpawnEffect(ability.effect, pos, 3000);

	const now = this.GetTime();
	this.readyAt[id] = now + ability.cooldown * 1000;
	this.activeUntil[id] = now + (ability.duration || 0) * 1000;

	const cmpSound = ability.sound && Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager);
	if (cmpSound)
		cmpSound.PlaySoundGroup(ability.sound, this.entity);
	return true;
};

Abilities.prototype.SpawnEffect = function(actor, point, lifetime)
{
	const fx = Engine.AddLocalEntity("actor|" + actor);
	const cmpFxPos = fx != INVALID_ENTITY && Engine.QueryInterface(fx, IID_Position);
	if (!cmpFxPos)
		return;
	cmpFxPos.JumpTo(point.x, point.y);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(this.entity, IID_Abilities, "RemoveEffect", lifetime, fx);
};

Abilities.prototype.RemoveEffect = function(fx)
{
	Engine.DestroyEntity(fx);
};

/** Entidades (unidades) dos jogadores alvo num raio. */
Abilities.prototype.EntitiesAround = function(point, radius, enemies)
{
	const owner = this.GetOwner();
	const cmpDiplomacy = QueryPlayerIDInterface(owner, IID_Diplomacy);
	if (!cmpDiplomacy)
		return [];
	const cmpPlayerManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager);
	const players = [];
	for (let p = 1; p < cmpPlayerManager.GetNumPlayers(); ++p)
		if (enemies ? cmpDiplomacy.IsEnemy(p) : (p == owner || cmpDiplomacy.IsAlly(p)))
			players.push(p);
	if (!players.length)
		return [];
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager).ExecuteQueryAroundPos(
		point, 0, radius, players, IID_Identity, true).filter(ent => {
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		return cmpIdentity.HasClass("Unit");
	});
};

Abilities.prototype.ModifierId = function(id)
{
	return "ability_" + id + "_" + this.entity;
};

Abilities.prototype.Aura = function(id, ability, point)
{
	const enemies = ability.targets == "enemies";
	const ents = ability.targets == "self" ? this.SelfAndSquad() : this.EntitiesAround(point, ability.radius || 30, enemies);
	const modifierId = this.ModifierId(id);
	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	const modifiers = {};
	for (const path in ability.modifiers || {})
		modifiers[path] = ability.modifiers[path].map(m => Object.assign({ "affects": [] }, m));
	const hasModifiers = Object.keys(modifiers).length > 0;
	const leaders = new Set();
	// Ágeis (Eldar) não sofrem lentidão de poderes inimigos.
	const agileModifiers = {};
	for (const path in modifiers)
		if (path != "UnitMotion/WalkSpeed")
			agileModifiers[path] = modifiers[path];
	for (const ent of ents)
	{
		if (hasModifiers)
		{
			const own = enemies && Engine.QueryInterface(ent, IID_Identity).HasClass("Agile") ? agileModifiers : modifiers;
			cmpModifiersManager.RemoveAllModifiers(modifierId, ent);
			if (Object.keys(own).length)
				cmpModifiersManager.AddModifiers(modifierId, own, ent);
		}
		if (ability.heal)
		{
			const cmpHealth = Engine.QueryInterface(ent, IID_Health);
			const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
			if (cmpHealth && !cmpHealth.IsUnhealable() && (ability.healMechanical || !cmpIdentity.HasClass("Mechanical")))
				cmpHealth.Increase(ability.heal);
		}
		if (ability.morale)
		{
			const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
			leaders.add(cmpMember ? cmpMember.GetLeader() : ent);
		}
	}
	for (const leader of leaders)
	{
		const cmpTactics = Engine.QueryInterface(leader, IID_BattalionTactics);
		if (cmpTactics)
			enemies ? cmpTactics.ReduceMorale(ability.morale) : cmpTactics.RestoreMorale(ability.morale);
	}
	if (hasModifiers && ability.duration)
	{
		this.affected = this.affected || {};
		this.affected[id] = (this.affected[id] || []).concat(ents);
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(
			this.entity, IID_Abilities, "EndAura", ability.duration * 1000, { "id": id, "ents": ents });
	}
};

Abilities.prototype.EndAura = function(data)
{
	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	const modifierId = this.ModifierId(data.id);
	for (const ent of data.ents)
		if (Engine.QueryInterface(ent, IID_Identity))
			cmpModifiersManager.RemoveAllModifiers(modifierId, ent);
	if (this.affected && this.affected[data.id])
		this.affected[data.id] = this.affected[data.id].filter(ent => data.ents.indexOf(ent) == -1);
};

Abilities.prototype.ClearAll = function()
{
	if (!this.affected)
		return;
	for (const id in this.affected)
		this.EndAura({ "id": id, "ents": this.affected[id] });
	this.affected = {};
};

Abilities.prototype.Blast = function(ability, point)
{
	const owner = this.GetOwner();
	const radius = ability.radius || 10;
	for (const ent of this.EntitiesAround(point, radius, true))
	{
		const cmpPos = Engine.QueryInterface(ent, IID_Position);
		if (!cmpPos || !cmpPos.IsInWorld())
			continue;
		const distance = cmpPos.GetPosition2D().distanceTo(point);
		const falloff = Math.max(0.25, 1 - distance * distance / (radius * radius));
		AttackHelper.HandleAttackEffects(ent, {
			"type": "Ranged",
			"attackData": { "Damage": ability.damage },
			"attacker": this.entity,
			"attackerOwner": owner,
			"origin": point,
			"Knockback": ability.knockback ? { "distance": ability.knockback, "chance": 100 } : null
		}, falloff);
	}
};

/** O próprio herói/líder e, se for líder, o esquadrão inteiro. */
Abilities.prototype.SelfAndSquad = function()
{
	const cmpLeader = Engine.QueryInterface(this.entity, IID_BattalionLeader);
	return cmpLeader ? cmpLeader.GetBattalionEntities() : [this.entity];
};

Abilities.prototype.Teleport = function(point)
{
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	const cmpWater = Engine.QueryInterface(SYSTEM_ENTITY, IID_WaterManager);
	const size = cmpTerrain ? cmpTerrain.GetMapSize() : 0;
	const passable = p => {
		if (size && (p.x < 8 || p.y < 8 || p.x > size - 8 || p.y > size - 8))
			return false;
		return !cmpTerrain || !cmpWater || cmpWater.GetWaterLevel(p.x, p.y) < cmpTerrain.GetGroundLevel(p.x, p.y);
	};
	if (!passable(point))
		return false;
	const pos = this.GetPosition();
	const angle = Math.atan2(point.x - pos.x, point.y - pos.y);
	let moved = false;
	for (const ent of this.SelfAndSquad())
	{
		const cmpPos = Engine.QueryInterface(ent, IID_Position);
		if (!cmpPos || !cmpPos.IsInWorld())
			continue;
		// Mantém a formação: cada um aparece na mesma posição relativa.
		const offset = Vector2D.sub(cmpPos.GetPosition2D(), pos);
		if (offset.length() > 12)
			offset.normalize().mult(12);
		let dest = Vector2D.add(point, offset);
		if (!passable(dest))
			dest = point;
		cmpPos.JumpTo(dest.x, dest.y);
		cmpPos.TurnTo(angle);
		const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
		if (cmpUnitAI && ent == this.entity)
			cmpUnitAI.Stop(false);
		moved = true;
	}
	return moved;
};

/**
 * Donos IA: usa os poderes sozinho quando há inimigos por perto.
 * (Jogadores humanos usam os botões do painel.)
 */
Abilities.prototype.AutoCast = function()
{
	const owner = this.GetOwner();
	const cmpPlayer = owner > 0 && QueryPlayerIDInterface(owner);
	if (!cmpPlayer || !cmpPlayer.IsAI())
		return;
	const pos = this.GetPosition();
	if (!pos)
		return;
	const data = this.GetData();
	for (const id of this.GetIds())
	{
		if (!this.IsReady(id))
			continue;
		const ability = data[id];
		const enemies = this.EntitiesAround(pos, ability.range ? ability.range + 10 : (ability.radius || 30), true);
		if (enemies.length < (ability.aiMinEnemies || 1))
			continue;
		if (ability.kind == "teleport")
		{
			// Salta para perto do inimigo mais próximo (a uns 15 m dele).
			const target = enemies.map(ent => Engine.QueryInterface(ent, IID_Position)).filter(p => p && p.IsInWorld())
				.map(p => p.GetPosition2D()).sort((a, b) => a.distanceToSquared(pos) - b.distanceToSquared(pos))[0];
			if (!target || target.distanceTo(pos) < 30)
				continue;
			const dest = Vector2D.add(target, Vector2D.sub(pos, target).normalize().mult(15));
			this.Activate(id, { "x": dest.x, "z": dest.y });
		}
		else if (ability.range)
		{
			const target = Engine.QueryInterface(enemies[0], IID_Position).GetPosition2D();
			this.Activate(id, { "x": target.x, "z": target.y });
		}
		else
			this.Activate(id);
		return;
	}
};

Engine.RegisterComponentType(IID_Abilities, "Abilities", Abilities);
