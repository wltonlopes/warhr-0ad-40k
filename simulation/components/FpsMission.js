/**
 * warhr (Modo FPS) — Warhammer 40.000 em primeira pessoa.
 *
 * Componente do sistema que conduz a partida:
 * - o avatar do jogador (classe escolhida da raça): movimento, armas com pente e
 *   recarga, granadas, golpe corpo a corpo, habilidade da classe, vida que se
 *   recupera fora de combate, vidas e renascimento;
 * - o esquadrão aliado (seguir / segurar / atacar ponto) e os reforços;
 * - a missão: estruturas, guarnições, fases (destruir, sobreviver, alcançar,
 *   matar, ondas sem fim), ondas inimigas e vitória/derrota.
 *
 * Dados: simulation/data/w40k/game.json (raças, classes, armas) e missions.json.
 * Comandos: simulation/helpers/ZZ_FpsCommands.js.  Interface: gui/session/zz_fps_*.js.
 */
function FpsMission() {}

FpsMission.prototype.Schema = "<a:component type='system'/><empty/>";

FpsMission.prototype.HUMAN = 1;
FpsMission.prototype.ENEMY = 2;
FpsMission.prototype.TICK = 100;
FpsMission.prototype.ENEMY_CLASSES = { "attack": ["Unit", "Defensive", "Objective", "Structure"] };
FpsMission.prototype.ALLY_CLASSES = { "attack": ["Unit", "Defensive", "Objective"] };

FpsMission.prototype.Init = function()
{
	this.active = false;
};

FpsMission.prototype.IsActive = function()
{
	return this.active;
};

/** Comprimento de (dx, dz) — Math.hypot e Math.pow não são determinísticos na simulação. */
FpsMission.prototype.Dist = function(dx, dz)
{
	return Math.sqrt(dx * dx + dz * dz);
};

FpsMission.prototype.Now = function()
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
};

// ------------------------------------------------------------------ início --

FpsMission.prototype.Start = function()
{
	const opts = (InitAttributes.settings && InitAttributes.settings.W40k) || {};
	this.data = Engine.ReadJSONFile("simulation/data/w40k/game.json");
	const missions = Engine.ReadJSONFile("simulation/data/w40k/missions.json").Missions;
	const playable = Object.keys(this.data.Races).filter(r => this.data.Races[r].playable);
	this.raceId = playable.indexOf(opts.race) != -1 ? opts.race : playable[0];
	this.race = this.data.Races[this.raceId];
	this.enemyId = this.data.Races[opts.enemy] && opts.enemy != this.raceId ? opts.enemy :
		Object.keys(this.data.Races).find(r => r != this.raceId);
	this.enemyRace = this.data.Races[this.enemyId];
	this.clsId = this.race.classes[opts.cls] ? opts.cls : Object.keys(this.race.classes)[0];
	this.cls = this.race.classes[this.clsId];
	this.squadId = this.race.squads[opts.squad] ? opts.squad : Object.keys(this.race.squads)[0];
	this.squadDef = this.race.squads[this.squadId];
	this.diffId = this.data.Difficulties[opts.difficulty] ? opts.difficulty : "veteran";
	this.diff = this.data.Difficulties[this.diffId];
	this.mission = this.FillMission(missions.find(m => m.id == opts.mission) || missions[0]);
	this.mapSize = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetMapSize();
	this.active = true;

	this.tags = {};           // tag -> [entidades]
	this.tagTotals = {};      // tag -> total inicial
	this.enemies = new Set(); // tropas inimigas que caçam o jogador
	this.allies = [];         // esquadrão
	this.squad = { "mode": "follow", "x": 0, "z": 0 };
	this.messages = [];
	this.msgSeq = 0;
	this.stats = { "kills": 0, "shots": 0, "hits": 0, "deaths": 0, "waves": 0, "start": this.Now() };
	this.hitSeq = 0;
	this.killSeq = 0;
	this.damageSeq = 0;
	this.damageDir = 0;
	this.outcome = null;
	this.lives = this.diff.lives;

	// Visão total: num FPS, a névoa de guerra só escureceria o horizonte.
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	cmpRangeManager.SetLosRevealWholeMap(this.HUMAN, true);

	if (opts.spawnAll)
		this.SpawnAllTest();
	this.SetupWeapons();
	this.SpawnStructures();
	this.SpawnGarrisons();

	const start = this.P(this.mission.start);
	this.checkpoint = { "x": start.x, "z": start.y };
	this.SpawnAvatar(start.x, start.y, (this.mission.startAngle || 0) * Math.PI / 180, false);
	this.SpawnAllies();
	if (opts.showcase)
		this.ShowcaseTest(start, (this.mission.startAngle || 0) * Math.PI / 180);

	this.phaseIndex = -1;
	this.NextPhase();

	const cmpTimer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer);
	this.timer = cmpTimer.SetInterval(SYSTEM_ENTITY, IID_FpsMission, "Tick", this.TICK, this.TICK, null);
	this.Message(this.mission.title, "title");
};

/** Teste (menu: fps.autotest.choice com ",spawnall"): cria e remove todo template das raças. */
FpsMission.prototype.SpawnAllTest = function()
{
	const list = [];
	for (const id in this.data.Races)
	{
		const R = this.data.Races[id];
		for (const u in R.units)
			list.push(R.units[u].template);
		for (const c in R.classes)
			list.push(R.classes[c].template);
		for (const t in R.structures)
			list.push(R.structures[t]);
	}
	for (const t of ["ruin_barracks", "ruin_storehouse", "ruin_hall"])
		list.push(this.StructureTemplate(t));
	list.push("special/w40k/fx_grenade", "special/w40k/fx_droppod", "special/w40k/fx_aircraft", "gaia/w40k/wreck_chimera", "gaia/w40k/wreck_tank");
	let ok = 0;
	for (const t of list)
	{
		const ent = this.Spawn(t, 0, 20 + (ok % 10) * 8, 20 + Math.floor(ok / 10) * 8);
		if (ent != INVALID_ENTITY)
		{
			++ok;
			Engine.DestroyEntity(ent);
		}
	}
	warn("w40k spawnall: " + ok + "/" + list.length + " templates criados.");
};

/** Teste visual (",showcase"): todas as unidades da raça inimiga em fila, 28 m à frente, paradas e invulneráveis. */
FpsMission.prototype.ShowcaseTest = function(start, angle)
{
	// Duas voltas de todas as unidades da raça inimiga, em pé e agachadas, olhando para o jogador.
	const list = Object.keys(this.enemyRace.units).map(u => this.enemyRace.units[u].template);
	const all = list.concat(list);
	all.forEach((t, i) => {
		const a = angle + i * 2 * Math.PI / all.length;
		const x = start.x + Math.sin(a) * 24, z = start.y + Math.cos(a) * 24;
		const ent = this.Spawn(t, 0, x, z, a + Math.PI);
		Engine.QueryInterface(ent, IID_Resistance)?.SetInvulnerability(true);
		Engine.QueryInterface(ent, IID_UnitAI)?.SwitchToStance("passive");
		if (i >= list.length)
			Engine.QueryInterface(ent, IID_Visual)?.SetVariant("fpscrouch", "fps_crouch");
	});
	warn("w40k showcase: " + all.length + " unidades em volta de " + Math.round(start.x) + "," + Math.round(start.y));
};

/** Células da planta do mapa (maps/random/w40k/ascension_plan.json), como nas missões. */
FpsMission.prototype.CELLS = 64;

/** Célula da planta -> posição no mundo. */
FpsMission.prototype.P = function(cell)
{
	return new Vector2D(cell[0] * this.mapSize / this.CELLS, cell[1] * this.mapSize / this.CELLS);
};

/** "@enemy:<papel>" / "@us:<papel>" -> template da raça; outros nomes passam direto. */
FpsMission.prototype.UnitTemplate = function(name)
{
	if (name[0] != "@")
		return name;
	const [side, role] = name.slice(1).split(":");
	const race = side == "us" ? this.race : this.enemyRace;
	const list = race.roles[role] || race.roles.line;
	return list[randIntExclusive(0, list.length)];
};

FpsMission.prototype.StructureTemplate = function(t)
{
	if (t.indexOf("/") != -1)
		return t;
	if (t.startsWith("ruin_"))
		return "structures/w40k/ruins/" + t;
	return this.enemyRace.structures[t] || "structures/w40k/" + this.enemyId + "/" + t;
};

/** Textos da missão com os nomes das raças escolhidas. */
FpsMission.prototype.FillText = function(text)
{
	if (!text)
		return text;
	const us = this.race, en = this.enemyRace;
	const vars = { "us": us.short, "usAdj": us.adj, "cry": us.cry, "enemy": en.short, "enemyAdj": en.adj, "leader": en.leader };
	return text.replace(/\{([A-Za-z]+)(?::([a-z_]+))?\}/g, (all, key, arg) => {
		if (key == "S")
			return en.structureNames[arg] || arg;
		if (key == "R")
			return en.roleNames[arg] || arg;
		return vars[key] !== undefined ? vars[key] : all;
	});
};

FpsMission.prototype.FillMission = function(src)
{
	const m = clone(src);
	for (const k of ["title", "brief", "outro"])
		m[k] = this.FillText(m[k]);
	for (const p of m.phases)
	{
		p.text = this.FillText(p.text);
		p.intro = this.FillText(p.intro);
	}
	return m;
};

FpsMission.prototype.Spawn = function(template, owner, x, z, angle)
{
	const ent = Engine.AddEntity(template);
	if (ent == INVALID_ENTITY)
	{
		warn("warhr (Modo FPS): n\u00e3o foi poss\u00edvel criar '" + template + "'.");
		return INVALID_ENTITY;
	}
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	if (cmpPosition)
	{
		// Tropas nunca nascem dentro de um prédio.
		if (Engine.QueryInterface(ent, IID_UnitMotion))
			({ x, z } = this.FreeSpot(x, z));
		cmpPosition.JumpTo(Math.max(8, Math.min(this.mapSize - 8, x)), Math.max(8, Math.min(this.mapSize - 8, z)));
		cmpPosition.SetYRotation(angle === undefined ? randFloat(0, 2 * Math.PI) : angle);
	}
	Engine.QueryInterface(ent, IID_Ownership)?.SetOwner(owner);
	return ent;
};

FpsMission.prototype.AddTag = function(tag, ent)
{
	if (!tag || ent == INVALID_ENTITY)
		return;
	(this.tags[tag] = this.tags[tag] || []).push(ent);
	this.tagTotals[tag] = (this.tagTotals[tag] || 0) + 1;
};

FpsMission.prototype.SpawnStructures = function()
{
	for (const s of this.mission.structures || [])
	{
		const p = this.P(s.pos);
		const owner = s.owner === undefined ? this.ENEMY : s.owner;
		const ent = this.Spawn(this.StructureTemplate(s.t), owner, p.x, p.y, (s.a || 0) * Math.PI / 180);
		if (s.invulnerable)
			Engine.QueryInterface(ent, IID_Resistance)?.SetInvulnerability(true);
		this.AddTag(s.tag, ent);
	}
};

/** Grupo de unidades em volta de um ponto.  units: [[template, n], ...] */
FpsMission.prototype.SpawnGroup = function(units, pos, owner, scale, tag)
{
	const ents = [];
	let i = 0;
	for (const [name, count] of units)
	{
		const n = Math.max(1, Math.round(count * (scale || 1)));
		for (let k = 0; k < n; ++k, ++i)
		{
			const a = i * 2.39996;
			const r = 3 + 2.2 * Math.sqrt(i);
			const ent = this.Spawn(this.UnitTemplate(name), owner, pos.x + r * Math.cos(a), pos.y + r * Math.sin(a));
			if (ent == INVALID_ENTITY)
				continue;
			this.AddTag(tag, ent);
			ents.push(ent);
		}
	}
	return ents;
};

FpsMission.prototype.SpawnGarrisons = function()
{
	for (const g of this.mission.garrison || [])
		for (const ent of this.SpawnGroup(g.units, this.P(g.pos), this.ENEMY, this.diff.waveScale > 1 ? 1.15 : 1))
			Engine.QueryInterface(ent, IID_UnitAI)?.SwitchToStance("defensive");
};

// ----------------------------------------------------------------- avatar --

FpsMission.prototype.SetupWeapons = function()
{
	this.weapons = this.cls.weapons.map(id => {
		const w = this.data.Weapons[id];
		return { "id": id, "mag": w.mag, "reserve": w.reserve, "reloadEnd": 0 };
	});
	this.slot = 0;
	this.nextShot = 0;
	this.nextMelee = 0;
	this.nextGrenade = 0;
	this.grenades = this.cls.grenades;
	this.abilityReady = 0;
	this.abilityEnd = 0;
	this.move = { "dx": 0, "dz": 0, "sprint": false, "sent": 0 };
};

FpsMission.prototype.SpawnAvatar = function(x, z, angle, pod)
{
	this.crouched = false;
	this.avatar = this.Spawn(this.cls.template, this.HUMAN, x, z, angle);
	this.yaw = angle;
	this.lastDamage = 0;
	this.dead = false;
	this.respawnAt = 0;
	const cmpUnitAI = Engine.QueryInterface(this.avatar, IID_UnitAI);
	cmpUnitAI?.SwitchToStance("passive");
	// Três segundos de proteção ao chegar.
	const cmpResistance = Engine.QueryInterface(this.avatar, IID_Resistance);
	cmpResistance?.SetInvulnerability(true);
	this.invulnerableUntil = this.Now() + 3000;
	if (pod)
		this.DropPodFx(x, z);
	// Pentes cheios a cada vida.
	for (const w of this.weapons)
	{
		const def = this.data.Weapons[w.id];
		w.mag = def.mag;
		w.reloadEnd = 0;
	}
	this.grenades = Math.max(this.grenades, Math.ceil(this.cls.grenades / 2));
	this.SetFirstPerson(this.firstPerson !== false);
};

/**
 * Comando "fps-view": na primeira pessoa o modelo do avatar fica oculto (variante
 * "fps_hidden" dos actors do jogador), para o corpo e as animações não entrarem
 * na frente da câmera; na terceira pessoa ele volta.
 */
/** Comando "fps-crouch": agachar (mais preciso, menos dano de tiro). Agachado o soldado não anda: só gira a mira. */
FpsMission.prototype.Crouch = function(on)
{
	this.crouched = !!on && this.AvatarAlive() && !this.charging;
	Engine.QueryInterface(this.avatar, IID_Visual)?.SetVariant("fpscrouch", this.crouched ? "fps_crouch" : "fps_stand");
	// Ao agachar, para; ao levantar, volta a andar se as teclas ainda estiverem apertadas.
	const want = this.moveInput || { "dx": 0, "dz": 0, "sprint": false };
	this.Move(want.dx, want.dz, want.sprint, this.yaw);
};

FpsMission.prototype.CROUCH_SPREAD = 0.45;
FpsMission.prototype.CROUCH_COVER = 0.7;

/**
 * Soldados de tiro (aliados e inimigos perto do jogador) se agacham quando
 * param para atirar e se levantam para andar ou lutar corpo a corpo.
 */
FpsMission.prototype.UpdateCrouch = function(now)
{
	if (this.nextCrouchCheck && now < this.nextCrouchCheck)
		return;
	this.nextCrouchCheck = now + 700;
	this.npcCrouch = this.npcCrouch || new Map();
	const pos = this.AvatarPos() || new Vector3D(this.checkpoint.x, 0, this.checkpoint.z);
	const units = this.allies.concat(Array.from(this.enemies));
	for (const ent of units)
	{
		const cmpPos = Engine.QueryInterface(ent, IID_Position);
		const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
		const cmpAttack = Engine.QueryInterface(ent, IID_Attack);
		if (!cmpPos || !cmpPos.IsInWorld() || !cmpUnitAI || !cmpAttack || cmpAttack.GetAttackTypes().indexOf("Ranged") == -1)
			continue;
		const p = cmpPos.GetPosition2D();
		if (this.Dist(p.x - pos.x, p.y - pos.z) > 140)
			continue;
		const state = cmpUnitAI.GetCurrentState() || "";
		const want = state.indexOf("COMBAT.ATTACKING") != -1 && !cmpUnitAI.IsWalking?.();
		if (!!this.npcCrouch.get(ent) == want)
			continue;
		this.npcCrouch.set(ent, want);
		Engine.QueryInterface(ent, IID_Visual)?.SetVariant("fpscrouch", want ? "fps_crouch" : "fps_stand");
	}
	for (const ent of this.npcCrouch.keys())
		if (!Engine.QueryInterface(ent, IID_Position))
			this.npcCrouch.delete(ent);
};

FpsMission.prototype.SetFirstPerson = function(first)
{
	this.firstPerson = !!first;
	const cmpVisual = this.avatar && Engine.QueryInterface(this.avatar, IID_Visual);
	if (cmpVisual)
		cmpVisual.SetVariant("fpsview", this.firstPerson ? "fps_hidden" : "fps_visible");
};

/**
 * Depois do movimento de cada turno: o avatar olha sempre para onde o jogador
 * mira, mesmo andando para trás ou de lado (o motor viraria o corpo para o lado
 * do passo e ele ficaria de costas para o alvo).
 */
FpsMission.prototype.OnUpdate_Final = function()
{
	if (!this.active || this.charging || !this.AvatarAlive())
		return;
	const cmpPosition = Engine.QueryInterface(this.avatar, IID_Position);
	if (Math.abs(cmpPosition.GetRotation().y - this.yaw) < 0.001)
		return;
	if (this.move.dx || this.move.dz)
		cmpPosition.SetYRotation(this.yaw);
	else
		cmpPosition.TurnTo(this.yaw);
};

FpsMission.prototype.AvatarAlive = function()
{
	return this.avatar && !this.dead && !!Engine.QueryInterface(this.avatar, IID_Position)?.IsInWorld();
};

FpsMission.prototype.AvatarPos = function()
{
	const cmpPosition = Engine.QueryInterface(this.avatar, IID_Position);
	return cmpPosition && cmpPosition.IsInWorld() ? cmpPosition.GetPosition() : null;
};

FpsMission.prototype.FuryActive = function()
{
	return this.abilityEnd > this.Now() && (this.cls.ability == "fury" || this.cls.ability == "warcry");
};

FpsMission.prototype.DamageMultiplier = function()
{
	return this.FuryActive() ? (this.cls.ability == "fury" ? 1.5 : 1.4) : 1;
};

/** Comando "fps-move": direção no mundo (já girada pela câmera), corrida e para onde olha. */
FpsMission.prototype.Move = function(dx, dz, sprint, yaw)
{
	this.moveInput = { "dx": dx, "dz": dz, "sprint": !!sprint };
	if (!this.AvatarAlive() || this.charging || this.dashing)
		return;
	if (isFinite(yaw))
		this.yaw = yaw;
	if (this.crouched)
	{
		// Agachado: fica no lugar, só a mira/direção muda.
		dx = 0;
		dz = 0;
		sprint = false;
	}
	const len = Math.sqrt(dx * dx + dz * dz);
	const cmpUnitAI = Engine.QueryInterface(this.avatar, IID_UnitAI);
	const cmpUnitMotion = Engine.QueryInterface(this.avatar, IID_UnitMotion);
	const speed = (sprint && len ? this.cls.sprint : 1) * (this.FuryActive() && this.cls.ability == "fury" ? 1.2 : 1) * this.MoveBoost();
	cmpUnitMotion?.SetSpeedMultiplier(speed);
	if (len < 0.01)
	{
		if (this.move.dx || this.move.dz)
		{
			cmpUnitAI?.Stop(false);
			this.FaceYaw();
		}
		this.move = { "dx": 0, "dz": 0, "sprint": false };
		return;
	}
	dx /= len;
	dz /= len;
	this.move = { "dx": dx, "dz": dz, "sprint": !!sprint };
	const pos = this.AvatarPos();
	if (!pos)
		return;
	this.Step(pos);
};

/** Anda na direção pedida (this.move) sem dar a volta em paredes; renova o destino antes de chegar nele. */
FpsMission.prototype.Step = function(pos)
{
	const target = this.StepTarget(pos, this.move.dx, this.move.dz, 20);
	const cmpUnitAI = Engine.QueryInterface(this.avatar, IID_UnitAI);
	if (target)
		cmpUnitAI?.Walk(target.x, target.z, false);
	else
		cmpUnitAI?.Stop(false);
	this.nextWalk = this.Now() + (target && !target.short ? 600 : 200);
};

FpsMission.prototype.Look = function(yaw)
{
	if (!isFinite(yaw))
		return;
	this.yaw = yaw;
	if (!this.move.dx && !this.move.dz)
		this.FaceYaw();
};

FpsMission.prototype.FaceYaw = function()
{
	if (!this.AvatarAlive() || this.move.dx || this.move.dz)
		return;
	Engine.QueryInterface(this.avatar, IID_Position)?.TurnTo(this.yaw);
};

FpsMission.prototype.Animate = function(name)
{
	if (this.move.dx || this.move.dz)
		return;
	const cmpVisual = Engine.QueryInterface(this.avatar, IID_Visual);
	if (!cmpVisual)
		return;
	cmpVisual.SelectAnimation(name, true, 1.0);
	this.animResetAt = this.Now() + 600;
};

FpsMission.prototype.SwitchWeapon = function(slot)
{
	if (slot < 0 || slot >= this.weapons.length || slot == this.slot)
		return;
	this.slot = slot;
	this.nextShot = Math.max(this.nextShot, this.Now() + 350);
	// Trocar cancela a recarga.
	for (const w of this.weapons)
		w.reloadEnd = 0;
};

FpsMission.prototype.Reload = function()
{
	const w = this.weapons[this.slot];
	const def = this.data.Weapons[w.id];
	if (def.mag < 0 || w.mag >= def.mag || w.reserve == 0 || w.reloadEnd)
		return;
	w.reloadEnd = this.Now() + def.reload;
};

FpsMission.prototype.UpdateReload = function(now)
{
	for (const w of this.weapons)
	{
		if (!w.reloadEnd || w.reloadEnd > now)
			continue;
		const def = this.data.Weapons[w.id];
		const need = def.mag - w.mag;
		const take = w.reserve < 0 ? need : Math.min(need, w.reserve);
		w.mag += take;
		if (w.reserve >= 0)
			w.reserve -= take;
		w.reloadEnd = 0;
	}
};

/**
 * Comando "fps-fire": dispara a arma atual.
 * target: entidade sob a mira (ou INVALID_ENTITY); x, y, z: ponto mirado no mundo.
 */
FpsMission.prototype.Fire = function(target, x, y, z, yaw)
{
	if (!this.AvatarAlive() || this.outcome)
		return;
	const now = this.Now();
	if (now < this.nextShot)
		return;
	const w = this.weapons[this.slot];
	const def = this.data.Weapons[w.id];
	if (w.reloadEnd)
		return;
	if (def.mag > 0 && w.mag <= 0)
	{
		this.Reload();
		return;
	}
	if (isFinite(yaw))
		this.yaw = yaw;
	this.nextShot = now + def.rof;
	if (def.mag > 0)
		--w.mag;
	this.FaceYaw();

	if (def.type == "melee")
	{
		this.MeleeSweep(def.damage, def.range, def.arc, false);
		this.Animate("attack_melee");
		return;
	}

	const pos = this.AvatarPos();
	if (!pos)
		return;
	const origin = new Vector3D(pos.x + Math.sin(this.yaw) * 1.2, pos.y + this.cls.eye - 0.5, pos.z + Math.cos(this.yaw) * 1.2);
	let aim = new Vector3D(+x, +y, +z);
	if (!isFinite(aim.x) || !isFinite(aim.z))
		aim = new Vector3D(pos.x + Math.sin(this.yaw) * def.range, pos.y, pos.z + Math.cos(this.yaw) * def.range);

	// Alvo válido: mira no corpo dele.
	if (target != INVALID_ENTITY && this.IsHostile(target))
	{
		const cmpTargetPos = Engine.QueryInterface(target, IID_Position);
		if (cmpTargetPos && cmpTargetPos.IsInWorld())
		{
			const tp = cmpTargetPos.GetPosition();
			aim = new Vector3D(tp.x, tp.y + 1.5, tp.z);
		}
	}
	else
		target = INVALID_ENTITY;

	let dist = aim.horizDistanceTo(origin);
	if (dist > def.range)
	{
		const k = def.range / dist;
		aim = new Vector3D(origin.x + (aim.x - origin.x) * k, aim.y, origin.z + (aim.z - origin.z) * k);
		dist = def.range;
		target = INVALID_ENTITY;
	}
	dist = Math.max(dist, 1);

	this.stats.shots++;
	this.Animate("attack_ranged");

	if (def.type == "flame")
	{
		this.FlameCone(origin, aim, def);
		return;
	}

	// Dispersão: maior correndo; menor parado.
	const moving = this.move.dx || this.move.dz;
	const spreadDeg = (moving ? def.moveSpread || def.spread * 2 : def.spread) * (this.move.sprint ? 2 : 1) * (this.crouched ? this.CROUCH_SPREAD : 1);
	const spread = spreadDeg * Math.PI / 180 * dist; // ângulo pequeno: tan(x) ≈ x (Math.tan não é determinístico)
	const [nx, nz] = randomNormal2D();
	const hit = new Vector3D(aim.x + nx * spread * 0.5, aim.y, aim.z + nz * spread * 0.5);
	const cmpProjectileManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager);
	const time = dist / def.speed;
	const data = {
		"type": "Ranged",
		"attackData": { "Damage": this.ScaleDamage(def.damage) },
		"splash": def.splash ? {
			"attackData": { "Damage": this.ScaleDamage(def.splash.damage) },
			"radius": def.splash.radius, "shape": "Circular", "friendlyFire": false
		} : undefined,
		"attacker": this.avatar,
		"attackerOwner": this.HUMAN,
		"target": target,
		"position": new Vector3D(hit.x, Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetGroundLevel(hit.x, hit.z), hit.z),
		"direction": Vector3D.sub(hit, origin).div(dist),
		"friendlyFire": false,
		"attackImpactSound": ""
	};
	data.projectileId = cmpProjectileManager.LaunchProjectileAtPoint(origin, data.position, def.speed, def.gravity || 1,
		def.projectile, def.impact || "", def.impact ? 0.6 : 0);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_DelayedDamage).ScheduleRemoval(data.projectileId, time);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_DelayedDamage, "Hit", Math.max(1, time * 1000), data);
};

/** Projétil só visual: some quando chega ao ponto (não fica cravado no chão). */
FpsMission.prototype.LaunchTemp = function(origin, target, speed, gravity, actor)
{
	const id = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager).LaunchProjectileAtPoint(origin, target, speed, gravity, actor, "", 0);
	const flight = this.Dist(target.x - origin.x, target.z - origin.z) / speed;
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "RemoveProjectile", flight * 1000 + 60, id);
	return id;
};

FpsMission.prototype.RemoveProjectile = function(id)
{
	Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager).RemoveProjectile(id);
};

FpsMission.prototype.ScaleDamage = function(damage)
{
	const k = this.DamageMultiplier();
	const out = {};
	for (const type in damage)
		out[type] = damage[type] * k;
	return out;
};

FpsMission.prototype.IsHostile = function(ent)
{
	const owner = Engine.QueryInterface(ent, IID_Ownership)?.GetOwner();
	if (owner === undefined || owner == this.HUMAN || owner == 0)
		return false;
	return !!Engine.QueryInterface(ent, IID_Health) && Engine.QueryInterface(ent, IID_Health).GetHitpoints() > 0;
};

FpsMission.prototype.Enemies = function(center, radius)
{
	return PositionHelper.EntitiesNearPoint(center, radius, [this.ENEMY]).filter(e => !!Engine.QueryInterface(e, IID_Health));
};

/** Golpe em cone à frente do avatar. */
FpsMission.prototype.MeleeSweep = function(damage, range, arc, knock)
{
	const pos = this.AvatarPos();
	if (!pos)
		return 0;
	const center = new Vector2D(pos.x, pos.z);
	const fwd = new Vector2D(Math.sin(this.yaw), Math.cos(this.yaw));
	const cosArc = Math.cos(arc * Math.PI / 180);
	let hits = 0;
	for (const ent of this.Enemies(center, range + 3))
	{
		const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
		if (!tp)
			continue;
		const d = Vector2D.sub(tp, center);
		const len = d.length();
		if (len > 1.5 && d.dot(fwd) / len < cosArc)
			continue;
		if (AttackHelper.HandleAttackEffects(ent, {
			"type": "Melee", "attackData": { "Damage": this.ScaleDamage(damage) },
			"attacker": this.avatar, "attackerOwner": this.HUMAN }))
		{
			++hits;
			if (knock && len > 0.1)
				this.Knockback(ent, d.div(len), 4);
		}
	}
	return hits;
};

FpsMission.prototype.Knockback = function(ent, dir, dist)
{
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld() || Engine.QueryInterface(ent, IID_Identity)?.HasClass("Mechanical"))
		return;
	const p = cmpPosition.GetPosition2D();
	dist = this.FreeDistance(p.x, p.y, dir.x, dir.y, dist);
	cmpPosition.JumpTo(Math.max(4, Math.min(this.mapSize - 4, p.x + dir.x * dist)), Math.max(4, Math.min(this.mapSize - 4, p.y + dir.y * dist)));
};

/** Lança-chamas: queima tudo num cone curto e lança rastros de fogo. */
FpsMission.prototype.FlameCone = function(origin, aim, def)
{
	const center = new Vector2D(origin.x, origin.z);
	let dir = new Vector2D(aim.x - origin.x, aim.z - origin.z);
	if (dir.length() < 0.1)
		dir = new Vector2D(Math.sin(this.yaw), Math.cos(this.yaw));
	dir.normalize();
	const cosArc = Math.cos(def.arc * Math.PI / 180);
	for (const ent of this.Enemies(center, def.range + 2))
	{
		const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
		if (!tp)
			continue;
		const d = Vector2D.sub(tp, center);
		const len = d.length();
		if (len > 2 && d.dot(dir) / len < cosArc)
			continue;
		const falloff = 1 - 0.5 * Math.min(1, len / def.range);
		const dmg = {};
		for (const type in def.damage)
			dmg[type] = def.damage[type] * falloff;
		AttackHelper.HandleAttackEffects(ent, {
			"type": "Ranged", "attackData": { "Damage": this.ScaleDamage(dmg) },
			"attacker": this.avatar, "attackerOwner": this.HUMAN });
	}
	const cmpProjectileManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager);
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	for (let i = 0; i < 2; ++i)
	{
		const a = Math.atan2(dir.x, dir.y) + randFloat(-1, 1) * def.spread * Math.PI / 180;
		const r = def.range * randFloat(0.6, 1);
		const px = origin.x + Math.sin(a) * r, pz = origin.z + Math.cos(a) * r;
		this.LaunchTemp(origin, new Vector3D(px, cmpTerrain.GetGroundLevel(px, pz) + 0.5, pz),
			def.speed, def.gravity, def.projectile);
	}
};

/** Comando "fps-melee": golpe rápido (V). */
FpsMission.prototype.Melee = function(yaw)
{
	if (!this.AvatarAlive())
		return;
	const now = this.Now();
	if (now < this.nextMelee)
		return;
	const m = this.data.Melee[this.cls.melee];
	this.nextMelee = now + m.cooldown;
	this.nextShot = Math.max(this.nextShot, now + 350);
	if (isFinite(yaw))
		this.yaw = yaw;
	this.FaceYaw();
	this.MeleeSweep(m.damage, m.range, m.arc, true);
	this.Animate("attack_melee");
};

/** Comando "fps-grenade": arremessa uma granada no ponto mirado. */
FpsMission.prototype.Grenade = function(x, z)
{
	if (!this.AvatarAlive() || this.grenades <= 0)
		return;
	const now = this.Now();
	const g = this.data.Grenade;
	if (now < this.nextGrenade)
		return;
	this.nextGrenade = now + g.cooldown;
	--this.grenades;
	const pos = this.AvatarPos();
	let d = new Vector2D(+x - pos.x, +z - pos.z);
	if (!isFinite(d.x) || !isFinite(d.y) || d.length() < 1)
		d = new Vector2D(Math.sin(this.yaw) * 20, Math.cos(this.yaw) * 20);
	if (d.length() > g.range)
		d.normalize().mult(g.range);
	const tx = pos.x + d.x, tz = pos.z + d.y;
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	const target = new Vector3D(tx, cmpTerrain.GetGroundLevel(tx, tz), tz);
	const origin = new Vector3D(pos.x, pos.y + this.cls.eye, pos.z);
	this.LaunchTemp(origin, target, g.speed, g.gravity, g.projectile);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "Explode", d.length() / g.speed * 1000,
		{ "x": tx, "z": tz, "radius": g.radius, "damage": this.ScaleDamage(g.damage), "attacker": this.avatar });
	this.Animate("attack_ranged");
};

FpsMission.prototype.Explode = function(data)
{
	AttackHelper.CauseDamageOverArea({
		"type": "Ranged",
		"attackData": { "Damage": data.damage },
		"attacker": data.attacker,
		"attackerOwner": this.HUMAN,
		"origin": new Vector2D(data.x, data.z),
		"radius": data.radius,
		"shape": "Circular",
		"friendlyFire": false
	});
	this.Fx("special/w40k/fx_grenade", data.x, data.z, 2500);
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager)?.PlaySoundGroupAtPosition("attack/weapon/cannon_heavy.xml",
		new Vector3D(data.x, cmpTerrain.GetGroundLevel(data.x, data.z), data.z));
	// Derruba a infantaria em volta.
	const center = new Vector2D(data.x, data.z);
	for (const ent of this.Enemies(center, data.radius))
	{
		const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
		if (!tp)
			continue;
		const d = Vector2D.sub(tp, center);
		if (d.length() > 0.2)
			this.Knockback(ent, d.normalize(), 2.5);
	}
};

FpsMission.prototype.Fx = function(template, x, z, lifetime)
{
	const ent = this.Spawn(template, 0, x, z, 0);
	if (ent != INVALID_ENTITY)
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "RemoveFx", lifetime, ent);
	return ent;
};

FpsMission.prototype.RemoveFx = function(ent)
{
	Engine.DestroyEntity(ent);
};

FpsMission.prototype.DropPodFx = function(x, z)
{
	if (this.race.arrival == "pod")
	{
		this.Fx("special/w40k/fx_droppod", x + 3, z + 3, 20000);
		this.Fx("special/w40k/fx_grenade", x + 3, z + 3, 2500);
	}
	else if (this.race.arrival == "teleport")
		this.Fx("special/w40k/fx_grenade", x + 3, z + 3, 1200);
	else
		return;
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager)?.PlaySoundGroupAtPosition("attack/weapon/cannon_heavy.xml",
		new Vector3D(x, cmpTerrain.GetGroundLevel(x, z), z));
};

FpsMission.prototype.AbilityTitle = function()
{
	const name = this.cls.abilityName || this.data.Abilities[this.cls.ability].name;
	return name.toUpperCase() + "!";
};

/** Comando "fps-ability": habilidade da classe (R). */
FpsMission.prototype.Ability = function(yaw)
{
	if (!this.AvatarAlive())
		return;
	const now = this.Now();
	if (now < this.abilityReady)
		return;
	const ab = this.data.Abilities[this.cls.ability];
	this.abilityReady = now + ab.cooldown;
	this.abilityEnd = now + ab.duration;
	if (isFinite(yaw))
		this.yaw = yaw;
	const cmpHealth = Engine.QueryInterface(this.avatar, IID_Health);
	if (this.cls.ability == "charge" && this.crouched)
		this.Crouch(false);
	switch (this.cls.ability)
	{
	case "fury":
		cmpHealth?.Increase(cmpHealth.GetMaxHitpoints() * 0.25);
		this.Message(this.AbilityTitle(), "ability");
		break;
	case "warcry":
	{
		cmpHealth?.Increase(cmpHealth.GetMaxHitpoints() * 0.3);
		const pos = this.AvatarPos();
		for (const ent of PositionHelper.EntitiesNearPoint(new Vector2D(pos.x, pos.z), 40, [this.HUMAN]))
		{
			const h = Engine.QueryInterface(ent, IID_Health);
			if (ent != this.avatar && h)
				h.Increase(h.GetMaxHitpoints() * 0.3);
		}
		this.Message(this.AbilityTitle() + " " + this.race.cry.toUpperCase(), "ability");
		break;
	}
	case "charge":
	{
		this.charging = true;
		this.chargeHit = new Set();
		const pos = this.AvatarPos();
		const free = this.FreeDistance(pos.x, pos.z, Math.sin(this.yaw), Math.cos(this.yaw), 30);
		const tx = pos.x + Math.sin(this.yaw) * free, tz = pos.z + Math.cos(this.yaw) * free;
		Engine.QueryInterface(this.avatar, IID_UnitMotion)?.SetSpeedMultiplier(3);
		Engine.QueryInterface(this.avatar, IID_UnitAI)?.Walk(tx, tz, false);
		this.Message(this.AbilityTitle(), "ability");
		break;
	}
	case "inferno":
	{
		const pos = this.AvatarPos();
		const center = new Vector2D(pos.x, pos.z);
		for (const ent of this.Enemies(center, 12))
			AttackHelper.HandleAttackEffects(ent, {
				"type": "Ranged", "attackData": { "Damage": this.ScaleDamage({ "Fire": 140 }) },
				"attacker": this.avatar, "attackerOwner": this.HUMAN });
		const cmpProjectileManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager);
		const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
		for (let i = 0; i < 16; ++i)
		{
			const a = i * Math.PI / 8;
			const px = pos.x + Math.sin(a) * 12, pz = pos.z + Math.cos(a) * 12;
			this.LaunchTemp(new Vector3D(pos.x, pos.y + 2, pos.z),
				new Vector3D(px, cmpTerrain.GetGroundLevel(px, pz), pz), 30, 4, "props/units/weapons/ammo/tracer_cannon.xml");
		}
		this.Message(this.AbilityTitle(), "ability");
		break;
	}
	}
};

FpsMission.prototype.UpdateCharge = function(now)
{
	if (!this.charging)
		return;
	if (now > this.abilityEnd || !this.AvatarAlive())
	{
		this.charging = false;
		Engine.QueryInterface(this.avatar, IID_UnitMotion)?.SetSpeedMultiplier(1);
		Engine.QueryInterface(this.avatar, IID_UnitAI)?.Stop(false);
		return;
	}
	const pos = this.AvatarPos();
	const center = new Vector2D(pos.x, pos.z);
	for (const ent of this.Enemies(center, 5))
	{
		if (this.chargeHit.has(ent))
			continue;
		this.chargeHit.add(ent);
		AttackHelper.HandleAttackEffects(ent, {
			"type": "Melee", "attackData": { "Damage": this.ScaleDamage({ "Hack": 90, "Crush": 60 }) },
			"attacker": this.avatar, "attackerOwner": this.HUMAN });
		const tp = Engine.QueryInterface(ent, IID_Position)?.GetPosition2D();
		if (tp)
		{
			const d = Vector2D.sub(tp, center);
			if (d.length() > 0.1)
				this.Knockback(ent, d.normalize(), 5);
		}
	}
};

// ------------------------------------------------- dano, morte e vida ------

/** Chamado pelo gancho em Health.TakeDamage antes do dano. */
FpsMission.prototype.ModifyDamage = function(target, amount, attacker)
{
	if (target == this.avatar)
	{
		let k = this.diff.damageTaken;
		if (this.FuryActive() && this.cls.ability == "fury")
			k *= 0.6;
		if (this.charging)
			k *= 0.3;
		if (this.crouched)
		{
			const a = Engine.QueryInterface(attacker, IID_Position), t = this.AvatarPos();
			if (a && a.IsInWorld() && t)
			{
				const ap = a.GetPosition2D();
				if (this.Dist(ap.x - t.x, ap.y - t.z) > 8)
					k *= this.CROUCH_COVER;
			}
		}
		return amount * k;
	}
	// Aliados aguentam um pouco mais nas dificuldades baixas.
	const owner = Engine.QueryInterface(target, IID_Ownership)?.GetOwner();
	if (owner == this.HUMAN)
		return amount * Math.min(1, 0.4 + this.diff.damageTaken * 0.6);
	return amount;
};

/** Chamado pelo gancho em Health.TakeDamage depois do dano. */
FpsMission.prototype.HandleDamage = function(target, attacker, killed)
{
	if (target == this.avatar)
	{
		this.lastDamage = this.Now();
		++this.damageSeq;
		const tp = this.AvatarPos();
		const ap = Engine.QueryInterface(attacker, IID_Position);
		if (tp && ap && ap.IsInWorld())
		{
			const p = ap.GetPosition();
			this.damageDir = Math.atan2(p.x - tp.x, p.z - tp.z);
		}
		return;
	}
	if (attacker == this.avatar && attacker !== undefined)
	{
		++this.hitSeq;
		this.stats.hits++;
		if (killed)
		{
			++this.killSeq;
			this.stats.kills++;
		}
	}
};

FpsMission.prototype.OnGlobalOwnershipChanged = function(msg)
{
	if (!this.active || msg.to != INVALID_PLAYER)
		return;
	const ent = msg.entity;
	if (ent == this.avatar && !this.dead)
		this.HandleAvatarDeath();
	this.enemies.delete(ent);
	const i = this.allies.indexOf(ent);
	if (i != -1)
		this.allies.splice(i, 1);
	for (const tag in this.tags)
	{
		const k = this.tags[tag].indexOf(ent);
		if (k != -1)
			this.tags[tag].splice(k, 1);
	}
};

FpsMission.prototype.HandleAvatarDeath = function()
{
	this.dead = true;
	this.charging = false;
	this.stats.deaths++;
	--this.lives;
	if (this.lives <= 0)
	{
		this.Message(this.cls.name + " caiu. As for\u00e7as " + this.race.adj + " recuam...", "fail");
		this.EndMission(false);
		return;
	}
	this.respawnAt = this.Now() + 8000;
	this.Message("Voc\u00ea caiu! De volta \u00e0 luta em 8 s (" + this.lives + " vidas restantes).", "fail");
};

FpsMission.prototype.Respawn = function()
{
	// Cai perto do esquadrão, se ainda houver alguém; senão no último ponto seguro.
	let x = this.checkpoint.x, z = this.checkpoint.z;
	const ally = this.allies.find(e => Engine.QueryInterface(e, IID_Position)?.IsInWorld());
	if (ally)
	{
		const p = Engine.QueryInterface(ally, IID_Position).GetPosition2D();
		x = p.x;
		z = p.y;
	}
	this.SpawnAvatar(x, z, this.yaw || 0, true);
	this.Message("De volta \u00e0 luta!", "info");
};

FpsMission.prototype.UpdateAvatar = function(now)
{
	if (this.dead)
	{
		if (this.respawnAt && now >= this.respawnAt && !this.outcome)
			this.Respawn();
		return;
	}
	if (!this.AvatarAlive())
		return;
	if (this.invulnerableUntil && now >= this.invulnerableUntil)
	{
		Engine.QueryInterface(this.avatar, IID_Resistance)?.SetInvulnerability(false);
		this.invulnerableUntil = 0;
	}
	// Vida volta fora de combate (e durante a Fúria).
	const cmpHealth = Engine.QueryInterface(this.avatar, IID_Health);
	if (cmpHealth && cmpHealth.GetHitpoints() < cmpHealth.GetMaxHitpoints())
	{
		const max = cmpHealth.GetMaxHitpoints();
		if (now - this.lastDamage > this.diff.regenDelay)
			cmpHealth.Increase(max * 0.012);
		else if (this.FuryActive())
			cmpHealth.Increase(max * 0.003);
	}
	if (this.animResetAt && now >= this.animResetAt)
	{
		this.animResetAt = 0;
		if (!this.move.dx && !this.move.dz)
			Engine.QueryInterface(this.avatar, IID_Visual)?.SelectAnimation("idle", false, 1.0);
	}
	// Movimento contínuo: renova o destino enquanto a tecla está apertada.
	if ((this.move.dx || this.move.dz) && !this.charging && !this.dashing)
	{
		if (!this.nextWalk || now >= this.nextWalk)
			this.Step(this.AvatarPos());
	}
	this.UpdateReload(now);
	this.UpdateCharge(now);
	// Recarga automática com o pente vazio.
	const w = this.weapons[this.slot];
	if (w.mag == 0 && !w.reloadEnd && w.reserve != 0)
		this.Reload();
};

// --------------------------------------------------------------- esquadrão --

FpsMission.prototype.SpawnAllies = function()
{
	const pos = this.AvatarPos();
	const behind = new Vector2D(pos.x - Math.sin(this.yaw) * 10, pos.z - Math.cos(this.yaw) * 10);
	for (const ent of this.SpawnGroup(this.squadDef.units, behind, this.HUMAN, 1))
		this.AddAlly(ent);
};

FpsMission.prototype.AddAlly = function(ent)
{
	this.allies.push(ent);
	Engine.QueryInterface(ent, IID_UnitAI)?.SwitchToStance("aggressive");
};

/** Comando "fps-squad": ordens ao esquadrão. */
FpsMission.prototype.SquadOrder = function(mode, x, z)
{
	if (["follow", "hold", "attack"].indexOf(mode) == -1)
		return;
	this.squad = { "mode": mode, "x": +x || 0, "z": +z || 0 };
	if (mode == "hold")
	{
		const pos = this.AvatarPos();
		if (pos)
			this.squad = { "mode": "hold", "x": pos.x, "z": pos.z };
	}
	this.squadIssued = 0;
	const text = { "follow": "Esquadr\u00e3o: comigo!", "hold": "Esquadr\u00e3o: segurem esta posi\u00e7\u00e3o!", "attack": "Esquadr\u00e3o: atacar aquele ponto!" }[mode];
	this.Message(text, "squad");
	for (const ent of this.allies)
		this.OrderAlly(ent, this.allies.indexOf(ent), true);
};

FpsMission.prototype.SlotFor = function(i)
{
	const pos = this.AvatarPos() || new Vector3D(this.checkpoint.x, 0, this.checkpoint.z);
	let cx = pos.x, cz = pos.z, ang = this.yaw;
	if (this.squad.mode != "follow")
	{
		cx = this.squad.x;
		cz = this.squad.z;
	}
	// Leque atrás e dos lados do jogador.
	const side = i % 2 ? 1 : -1;
	const row = Math.floor(i / 2);
	const back = this.squad.mode == "follow" ? 6 + row * 4 : row * 4 - 4;
	const lateral = side * (5 + row * 1.5);
	return new Vector2D(
		cx - Math.sin(ang) * back + Math.cos(ang) * lateral,
		cz - Math.cos(ang) * back - Math.sin(ang) * lateral);
};

FpsMission.prototype.OrderAlly = function(ent, i, force)
{
	const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
	const cmpPos = Engine.QueryInterface(ent, IID_Position);
	if (!cmpUnitAI || !cmpPos || !cmpPos.IsInWorld())
		return;
	const slot = this.SlotFor(i);
	const p = cmpPos.GetPosition2D();
	const d = slot.distanceTo(p);
	const avatar = this.AvatarPos();
	const farFromLeader = avatar && this.squad.mode == "follow" && this.Dist(avatar.x - p.x, avatar.z - p.y) > 55;
	if (farFromLeader)
		cmpUnitAI.Walk(slot.x, slot.y, false);
	else if (force || (cmpUnitAI.IsIdle() && d > 8))
		cmpUnitAI.WalkAndFight(slot.x, slot.y, this.ALLY_CLASSES, false, false);
};

FpsMission.prototype.UpdateSquad = function(now)
{
	if (this.squadIssued && now < this.squadIssued)
		return;
	this.squadIssued = now + 1500;
	this.allies.forEach((ent, i) => this.OrderAlly(ent, i, false));

	// Reforços do esquadrão (cápsula, teleporte ou a pé, conforme a raça).
	const rf = this.mission.reinforce;
	if (!rf || this.dead)
		return;
	if (!this.nextReinforce)
		this.nextReinforce = now + rf.every * 1000;
	if (now < this.nextReinforce)
		return;
	this.nextReinforce = now + rf.every * 1000;
	const missing = rf.max - this.allies.length;
	if (missing <= 0)
		return;
	const pos = this.AvatarPos();
	if (!pos)
		return;
	const n = Math.min(missing, 2);
	const back = this.FreeDistance(pos.x, pos.z, -Math.sin(this.yaw), -Math.cos(this.yaw), 14);
	const x = pos.x - Math.sin(this.yaw) * back, z = pos.z - Math.cos(this.yaw) * back;
	this.DropPodFx(x, z);
	for (let k = 0; k < n; ++k)
	{
		const pool = this.squadDef.units.filter(u => u[1] > 1).map(u => u[0]);
		const name = pool.length ? pool[randIntExclusive(0, pool.length)] : this.squadDef.units[0][0];
		const ent = this.Spawn(this.UnitTemplate(name), this.HUMAN, x + randFloat(-3, 3), z + randFloat(-3, 3));
		if (ent != INVALID_ENTITY)
			this.AddAlly(ent);
	}
	const how = { "pod": "c\u00e1psula de desembarque", "teleport": "teleporte", "none": "chegaram pela retaguarda" }[this.race.arrival] || "";
	this.Message("Refor\u00e7os (" + how + "): +" + n + " " + this.race.short + ".", "squad");
};

// ----------------------------------------------------------------- missão --

FpsMission.prototype.Phase = function()
{
	return this.mission.phases[this.phaseIndex];
};

FpsMission.prototype.NextPhase = function()
{
	++this.phaseIndex;
	const phase = this.Phase();
	if (!phase)
	{
		this.EndMission(true);
		return;
	}
	const now = this.Now();
	this.phaseStart = now;
	this.waveCount = 0;
	this.nextWave = phase.waves ? now + Math.min(15, phase.waves.every) * 1000 : 0;
	this.pendingSpawns = (phase.spawn || []).map(s => ({ "spec": s, "at": now + (s.delay || 0) * 1000 }));
	if (phase.intro)
		this.Message(phase.intro, "intro");
	this.Message("Objetivo: " + phase.text, "objective");
	// O ponto alcançado vira o novo ponto seguro.
	const pos = this.AvatarPos();
	if (pos && this.phaseIndex > 0)
		this.checkpoint = { "x": pos.x, "z": pos.z };
	this.UpdatePendingSpawns(now);
};

FpsMission.prototype.UpdatePendingSpawns = function(now)
{
	for (const p of this.pendingSpawns)
	{
		if (p.done || now < p.at)
			continue;
		p.done = true;
		const ents = this.SpawnGroup(p.spec.units, this.P(p.spec.pos), this.ENEMY, 1, p.spec.tag);
		if (p.spec.order == "hunt")
			for (const ent of ents)
				this.enemies.add(ent);
	}
};

FpsMission.prototype.TagAlive = function(tag)
{
	return (this.tags[tag] || []).filter(e => {
		const h = Engine.QueryInterface(e, IID_Health);
		return h && h.GetHitpoints() > 0;
	});
};

FpsMission.prototype.PhaseProgress = function()
{
	const phase = this.Phase();
	if (!phase)
		return "";
	switch (phase.type)
	{
	case "destroy":
	case "kill":
	{
		const total = this.tagTotals[phase.tag] || 0;
		const alive = this.TagAlive(phase.tag).length;
		return (total - alive) + "/" + total;
	}
	case "survive":
		return Math.max(0, Math.ceil(phase.time - (this.Now() - this.phaseStart) / 1000)) + " s";
	case "reach":
	{
		const pos = this.AvatarPos();
		const p = this.P(phase.pos);
		return pos ? Math.round(this.Dist(pos.x - p.x, pos.z - p.y)) + " m" : "";
	}
	case "endless":
		return "Onda " + this.waveCount;
	}
	return "";
};

FpsMission.prototype.UpdatePhase = function(now)
{
	const phase = this.Phase();
	if (!phase || this.outcome)
		return;
	this.UpdatePendingSpawns(now);
	let done = false;
	switch (phase.type)
	{
	case "destroy":
	case "kill":
		done = this.pendingSpawns.every(p => p.done) && this.TagAlive(phase.tag).length == 0 && (this.tagTotals[phase.tag] || 0) > 0;
		break;
	case "survive":
		done = now - this.phaseStart >= phase.time * 1000;
		break;
	case "reach":
	{
		const pos = this.AvatarPos();
		const p = this.P(phase.pos);
		done = pos && this.Dist(pos.x - p.x, pos.z - p.y) <= phase.radius;
		break;
	}
	case "endless":
		break;
	}
	if (done)
	{
		this.Message("Objetivo cumprido!", "done");
		this.NextPhase();
		return;
	}
	if (phase.waves && now >= this.nextWave)
	{
		this.nextWave = now + phase.waves.every * 1000;
		this.SpawnWave(phase.waves);
	}
};

FpsMission.prototype.SpawnWave = function(w)
{
	if (this.enemies.size >= (w.max || 40) * this.diff.waveScale)
		return;
	++this.waveCount;
	this.stats.waves = Math.max(this.stats.waves, this.waveCount);
	const scale = this.diff.waveScale * (1 + (w.escalate || 0) * (this.waveCount - 1));
	const from = w.from[randIntExclusive(0, w.from.length)];
	const ents = this.SpawnGroup(w.units, this.P(from), this.ENEMY, scale);
	for (const [every, name] of w.special || [])
		if (this.waveCount % every == 0)
			ents.push(...this.SpawnGroup([[name, 1]], this.P(from), this.ENEMY, 1));
	for (const ent of ents)
	{
		this.enemies.add(ent);
		this.Hunt(ent);
	}
	if (this.Phase().type == "endless")
		this.Message("Onda " + this.waveCount + " se aproxima!", "wave");
};

/** Manda o inimigo atrás do jogador (ou do esquadrão, se o jogador estiver caído). */
FpsMission.prototype.Hunt = function(ent)
{
	const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
	if (!cmpUnitAI)
		return;
	let target = this.AvatarPos();
	if (!target)
	{
		const ally = this.allies.find(e => Engine.QueryInterface(e, IID_Position)?.IsInWorld());
		target = ally ? Engine.QueryInterface(ally, IID_Position).GetPosition() : null;
	}
	if (!target)
		return;
	cmpUnitAI.WalkAndFight(target.x + randFloat(-8, 8), target.z + randFloat(-8, 8), this.ENEMY_CLASSES, false, false);
};

FpsMission.prototype.UpdateEnemies = function(now)
{
	if (this.nextHunt && now < this.nextHunt)
		return;
	this.nextHunt = now + 4000;
	for (const ent of this.enemies)
	{
		const cmpUnitAI = Engine.QueryInterface(ent, IID_UnitAI);
		if (cmpUnitAI && cmpUnitAI.IsIdle())
			this.Hunt(ent);
	}
	// A guarnição que vê o jogador chegar perto parte para cima dele.
	const pos = this.AvatarPos();
	if (!pos)
		return;
	for (const ent of this.Enemies(new Vector2D(pos.x, pos.z), 55))
	{
		if (this.enemies.has(ent) || !Engine.QueryInterface(ent, IID_UnitAI))
			continue;
		this.enemies.add(ent);
		Engine.QueryInterface(ent, IID_UnitAI).SwitchToStance("aggressive");
		this.Hunt(ent);
	}
};

FpsMission.prototype.EndMission = function(won)
{
	if (this.outcome)
		return;
	this.outcome = won ? "won" : "lost";
	this.stats.end = this.Now();
	if (won && this.mission.outro)
		this.Message(this.mission.outro, "outro");
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_FpsMission, "FinishGame", 6000, won);
};

FpsMission.prototype.FinishGame = function(won)
{
	const human = QueryPlayerIDInterface(this.HUMAN);
	const enemy = QueryPlayerIDInterface(this.ENEMY);
	if (won)
	{
		enemy?.Defeat(markForTranslation("%(player)s has been defeated (objective)."));
		if (human && human.IsActive())
			human.Win(markForTranslation("%(player)s has won (objective)."));
	}
	else
		human?.Defeat(markForTranslation("%(player)s has been defeated (objective)."));
};

FpsMission.prototype.Message = function(text, kind)
{
	this.messages.push({ "seq": ++this.msgSeq, "text": text, "kind": kind || "info", "time": this.Now() });
	if (this.messages.length > 12)
		this.messages.shift();
};

FpsMission.prototype.Tick = function()
{
	if (!this.active)
		return;
	const now = this.Now();
	this.UpdateAvatar(now);
	this.UpdateSquad(now);
	this.UpdateCrouch(now);
	this.UpdateTactics(now);
	this.UpdatePhase(now);
	this.UpdateEnemies(now);
};

// -------------------------------------------------------------- interface --

FpsMission.prototype.GetStatus = function()
{
	if (!this.active)
		return null;
	const now = this.Now();
	const cmpHealth = this.avatar && Engine.QueryInterface(this.avatar, IID_Health);
	const pos = this.AvatarPos();
	const phase = this.Phase();

	// Marcadores: objetivos, chefes e aliados (a interface projeta na tela).
	const markers = [];
	const mark = (ent, kind) => {
		const p = Engine.QueryInterface(ent, IID_Position);
		if (!p || !p.IsInWorld())
			return;
		const v = p.GetPosition();
		const h = Engine.QueryInterface(ent, IID_Health);
		markers.push({ "ent": ent, "kind": kind, "x": v.x, "y": v.y, "z": v.z,
			"hp": h ? h.GetHitpoints() / h.GetMaxHitpoints() : 1,
			"name": Engine.QueryInterface(ent, IID_Identity)?.GetGenericName() || "" });
	};
	if (phase && (phase.type == "destroy" || phase.type == "kill"))
		for (const ent of this.TagAlive(phase.tag))
			mark(ent, phase.type == "kill" ? "boss" : "objective");
	if (phase && phase.type == "reach")
	{
		const p = this.P(phase.pos);
		markers.push({ "kind": "reach", "x": p.x, "y": Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetGroundLevel(p.x, p.y), "z": p.y, "name": "Destino" });
	}
	for (const ent of this.allies)
		mark(ent, "ally");

	// Barra do chefe: o maior inimigo com a tag da fase de matar.
	let boss = null;
	if (phase && phase.type == "kill")
	{
		const alive = this.TagAlive(phase.tag);
		if (alive.length)
		{
			const h = Engine.QueryInterface(alive[0], IID_Health);
			boss = { "name": Engine.QueryInterface(alive[0], IID_Identity)?.GetGenericName() || "",
				"hp": h.GetHitpoints() / h.GetMaxHitpoints(), "count": alive.length };
		}
	}

	return {
		"active": true,
		"simTime": now,
		"mission": this.mission.id,
		"title": this.mission.title,
		"race": this.raceId,
		"enemy": this.enemyId,
		"squad": this.squadId,
		"cls": this.clsId,
		"difficulty": this.diffId,
		"avatar": this.avatar,
		"alive": this.AvatarAlive(),
		"dead": this.dead,
		"respawnIn": this.dead && this.respawnAt ? Math.max(0, Math.ceil((this.respawnAt - now) / 1000)) : 0,
		"x": pos ? pos.x : 0, "y": pos ? pos.y : 0, "z": pos ? pos.z : 0,
		"yaw": this.yaw,
		"hp": cmpHealth ? cmpHealth.GetHitpoints() : 0,
		"maxHp": cmpHealth ? cmpHealth.GetMaxHitpoints() : 1,
		"slot": this.slot,
		"crouched": !!this.crouched,
		"weapons": this.weapons.map(w => ({ "id": w.id, "mag": w.mag, "reserve": w.reserve,
			"reload": w.reloadEnd ? Math.max(0, w.reloadEnd - now) : 0 })),
		"grenades": this.grenades,
		"ability": this.cls.ability,
		"abilityCd": Math.max(0, this.abilityReady - now),
		"abilityActive": Math.max(0, this.abilityEnd - now),
		"lives": this.lives,
		"phase": phase ? phase.text : "",
		"phaseType": phase ? phase.type : "",
		"phaseIndex": this.phaseIndex,
		"phaseCount": this.mission.phases.length,
		"progress": this.PhaseProgress(),
		"nextWave": phase && phase.waves ? Math.max(0, Math.ceil((this.nextWave - now) / 1000)) : -1,
		"wave": this.waveCount,
		"enemies": this.enemies.size,
		"allies": this.allies.length,
		"squadMode": this.squad.mode,
		"messages": this.messages,
		"hitSeq": this.hitSeq,
		"killSeq": this.killSeq,
		"damageSeq": this.damageSeq,
		"damageDir": this.damageDir,
		"lastDamageAgo": now - this.lastDamage,
		"markers": markers,
		"boss": boss,
		"outcome": this.outcome,
		"stats": {
			"kills": this.stats.kills, "shots": this.stats.shots, "hits": this.stats.hits,
			"deaths": this.stats.deaths, "waves": this.stats.waves,
			"time": Math.floor(((this.stats.end || now) - this.stats.start) / 1000)
		},
		"time": now
	};
};

Engine.RegisterSystemComponentType(IID_FpsMission, "FpsMission", FpsMission);
