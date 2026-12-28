/**
 * Nave de apoio pesada chamada ao campo de batalha (o Manta dos T'au),
 * criada pelo AirSupportManager (missão "gunship").
 *
 * Entra pela borda do mapa atrás do prédio que a chamou, desce em diagonal
 * até pairar sobre o ponto pedido, ataca com os canhões os inimigos em volta
 * por HoverTime segundos e vai embora subindo.
 *
 * Não usa UnitMotion nem Health: só a defesa aérea (AirDefense) e as
 * patrulhas de caças a atingem; AirEvasion diz quantos acertos aguenta.
 */
function GunshipSupport() {}

GunshipSupport.prototype.Schema =
	"<a:help>Heavy gunship that hovers over a point, shoots the enemies around it and leaves.</a:help>" +
	"<element name='Speed' a:help='Metres per second.'><ref name='positiveDecimal'/></element>" +
	"<element name='FlightAltitude'><ref name='positiveDecimal'/></element>" +
	"<element name='HoverAltitude'><ref name='positiveDecimal'/></element>" +
	"<element name='GlideDistance' a:help='Horizontal length of the descent and of the climb.'><ref name='positiveDecimal'/></element>" +
	"<element name='HoverTime' a:help='Seconds over the target.'><ref name='positiveDecimal'/></element>" +
	"<element name='AttackRange' a:help='Radius around the requested point.'><ref name='positiveDecimal'/></element>" +
	"<element name='Weapons'>" +
		"<oneOrMore>" +
			"<element>" +
				"<anyName/>" +
				"<interleave>" +
					"<element name='Interval' a:help='Seconds between shots.'><ref name='positiveDecimal'/></element>" +
					"<element name='Priority' a:help='Which enemy to shoot.'>" +
						"<choice><value>toughest</value><value>nearest</value></choice>" +
					"</element>" +
					"<element name='Damage'>" +
						"<oneOrMore><element><anyName/><ref name='nonNegativeDecimal'/></element></oneOrMore>" +
					"</element>" +
					"<element name='Radius' a:help='Splash radius.'><ref name='positiveDecimal'/></element>" +
					"<element name='Muzzles' a:help='Local x,y,z of each barrel, separated by spaces.'><text/></element>" +
					"<element name='Projectile'><text/></element>" +
					"<element name='ProjectileSpeed'><ref name='positiveDecimal'/></element>" +
					"<element name='ImpactActor'><text/></element>" +
					"<element name='Sound'><text/></element>" +
				"</interleave>" +
			"</element>" +
		"</oneOrMore>" +
	"</element>";

/** Velocidade de giro enquanto paira, em radianos por segundo. */
GunshipSupport.prototype.TURN_SPEED = 0.7;

GunshipSupport.prototype.Init = function()
{
	this.missionId = 0;
	this.provider = INVALID_ENTITY;
	this.path = null;
	this.target = null;
	// "approaching" -> "hovering" -> "departing"
	this.state = "";
	this.travelled = 0;
	this.hoverLeft = 0;
	this.yaw = 0;
	// Por arma: { cooldown, muzzle (próximo cano) }.
	this.weapons = {};
	// { time (ms do jogo), airDefense } quando uma torre já disparou.
	this.interception = null;
};

GunshipSupport.prototype.StartMission = function(missionId, provider, path, target)
{
	this.missionId = missionId;
	this.provider = provider;
	this.path = path;
	this.target = target;
	this.state = "approaching";
	this.travelled = 0;
	this.yaw = Math.atan2(path.direction.x, path.direction.z);
	for (const name in this.template.Weapons)
		this.weapons[name] = { "cooldown": 0, "muzzle": 0 };

	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	cmpPosition.JumpTo(path.entry.x, path.entry.z);
	cmpPosition.SetYRotation(this.yaw);
	cmpPosition.SetHeightOffset(+this.template.FlightAltitude);
	this.SelectAnimation("walk");
};

GunshipSupport.prototype.OnUpdate = function(msg)
{
	if (!this.missionId)
		return;

	const dt = msg.turnLength;
	if (this.state == "approaching")
		this.Approach(dt);
	else if (this.state == "hovering")
		this.Hover(dt);
	else
		this.Depart(dt);

	// Depart pode ter encerrado a missão.
	if (!this.missionId)
		return;

	if (this.interception)
	{
		if (this.GetTime() >= this.interception.time)
			this.ShotDown();
	}
	else
		this.CheckAirDefense();
};

GunshipSupport.prototype.Approach = function(dt)
{
	const span = +this.template.GlideDistance;
	const away = this.path.targetDistance - this.travelled;
	const speed = +this.template.Speed * Math.max(0.15, Math.min(1, 1.3 * away / span));
	this.travelled = Math.min(this.path.targetDistance, this.travelled + speed * dt);
	const distance = this.path.targetDistance - this.travelled;
	this.Place(distance, AirSupport.Offset(this.path.entry, this.path.direction, this.travelled), 1);

	if (distance < 0.5)
	{
		this.state = "hovering";
		this.hoverLeft = +this.template.HoverTime;
		this.SelectAnimation("idle");
	}
};

GunshipSupport.prototype.Hover = function(dt)
{
	this.hoverLeft -= dt;
	if (this.hoverLeft <= 0)
	{
		this.state = "departing";
		this.SelectAnimation("walk");
		return;
	}

	const enemies = this.GetTargets();
	for (const name in this.weapons)
		this.UpdateWeapon(name, dt, enemies);

	// Vira o nariz devagar para o alvo principal.
	if (!enemies.length)
		return;
	const pick = this.PickTarget("toughest", enemies);
	const wanted = Math.atan2(pick.x - this.target.x, pick.z - this.target.z);
	// Alvo bem embaixo: não há para onde virar.
	if (Math.hypot(pick.x - this.target.x, pick.z - this.target.z) > 8)
		this.TurnTowards(wanted, dt);
};

GunshipSupport.prototype.Depart = function(dt)
{
	const span = +this.template.GlideDistance;
	const distance = this.travelled - this.path.targetDistance;
	const speed = +this.template.Speed * Math.max(0.15, Math.min(1, 1.3 * distance / span));
	this.TurnTowards(Math.atan2(this.path.direction.x, this.path.direction.z), dt);
	this.travelled = Math.min(this.path.length, this.travelled + speed * dt);
	this.Place(this.travelled - this.path.targetDistance,
		AirSupport.Offset(this.path.entry, this.path.direction, this.travelled), -1);

	if (this.travelled >= this.path.length)
		this.FinishMission();
};

/**
 * @param {number} distance - Metros até o ponto de pairar.
 * @param {number} nose - 1 descendo, -1 subindo.
 */
GunshipSupport.prototype.Place = function(distance, point, nose)
{
	const hover = +this.template.HoverAltitude;
	const profile = AirSupport.GlideProfile(distance, +this.template.GlideDistance, +this.template.FlightAltitude - hover);
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	cmpPosition.MoveTo(point.x, point.z);
	cmpPosition.SetHeightOffset(hover + profile.height);
	cmpPosition.SetXZRotation(nose * profile.pitch, 0);
};

GunshipSupport.prototype.TurnTowards = function(wanted, dt)
{
	const difference = Math.atan2(Math.sin(wanted - this.yaw), Math.cos(wanted - this.yaw));
	const step = this.TURN_SPEED * dt;
	this.yaw += Math.max(-step, Math.min(step, difference));
	Engine.QueryInterface(this.entity, IID_Position).TurnTo(this.yaw);
};

/** @return {Object[]} Inimigos ao alcance: { x, z, y, health, distance }. */
GunshipSupport.prototype.GetTargets = function()
{
	const owner = this.GetOwner();
	const cmpDiplomacy = QueryPlayerIDInterface(owner, IID_Diplomacy);
	const players = cmpDiplomacy ? cmpDiplomacy.GetEnemies().filter(player => player > 0) : [];
	if (!players.length)
		return [];

	const out = [];
	const entities = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager).ExecuteQueryAroundPos(
		new Vector2D(this.target.x, this.target.z), 0, +this.template.AttackRange, players, IID_Health, false);
	for (const ent of entities)
	{
		const cmpHealth = Engine.QueryInterface(ent, IID_Health);
		const cmpPosition = Engine.QueryInterface(ent, IID_Position);
		if (!cmpHealth || !cmpHealth.GetHitpoints() || !cmpPosition || !cmpPosition.IsInWorld())
			continue;
		const pos = cmpPosition.GetPosition();
		out.push({
			"x": pos.x, "y": pos.y, "z": pos.z,
			"health": cmpHealth.GetMaxHitpoints(),
			"distance": Math.hypot(pos.x - this.target.x, pos.z - this.target.z)
		});
	}
	return out;
};

GunshipSupport.prototype.PickTarget = function(priority, enemies)
{
	return enemies.reduce((best, enemy) => {
		if (priority == "toughest" && enemy.health != best.health)
			return enemy.health > best.health ? enemy : best;
		return enemy.distance < best.distance ? enemy : best;
	});
};

GunshipSupport.prototype.UpdateWeapon = function(name, dt, enemies)
{
	const state = this.weapons[name];
	state.cooldown -= dt;
	if (state.cooldown > 0 || !enemies.length)
		return;

	const weapon = this.template.Weapons[name];
	state.cooldown = +weapon.Interval;

	const muzzles = weapon.Muzzles.trim().split(/\s+/);
	const local = muzzles[state.muzzle++ % muzzles.length].split(",").map(Number);
	// Turretas espalham o fogo; os canhões vão no alvo mais resistente.
	const enemy = weapon.Priority == "toughest" ?
		this.PickTarget("toughest", enemies) :
		enemies[randIntExclusive(0, enemies.length)];

	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	const position = cmpPosition.GetPosition();
	const sin = Math.sin(this.yaw);
	const cos = Math.cos(this.yaw);
	const launch = new Vector3D(
		position.x + local[0] * cos + local[2] * sin,
		position.y + local[1],
		position.z - local[0] * sin + local[2] * cos);
	const hit = new Vector3D(enemy.x, enemy.y + 1, enemy.z);

	const speed = +weapon.ProjectileSpeed;
	const time = Math.max(0.1, launch.distanceTo(hit) / speed);
	const projectile = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager).LaunchProjectileAtPoint(
		launch, hit, Math.max(1, launch.horizDistanceTo(hit)) / time, 0, weapon.Projectile, "", 0);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_DelayedDamage).ScheduleRemoval(projectile, time);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager).PlaySoundGroupAtPosition(weapon.Sound, launch);

	const damage = {};
	for (const type in weapon.Damage)
		damage[type] = +weapon.Damage[type];

	// O dano é do AirSupportManager: acontece mesmo se a nave cair antes.
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_AirSupportManager, "BombImpact", time * 1000, {
		"position": { "x": enemy.x, "z": enemy.z },
		"attackData": { "Damage": damage },
		"attacker": this.provider,
		"attackerOwner": this.GetOwner(),
		"radius": +weapon.Radius,
		"friendlyFire": false,
		"impactSound": "",
		"impactActor": weapon.ImpactActor,
		"impactActorLifetime": 2
	});
};

GunshipSupport.prototype.CheckAirDefense = function()
{
	const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	const pos = Engine.QueryInterface(this.entity, IID_Position).GetPosition2D();
	const airDefense = cmpManager.FindAirDefense("gunship", this.GetOwner(), { "x": pos.x, "z": pos.y });
	if (airDefense == INVALID_ENTITY)
		return;

	// A nave é lenta perto do míssil: mira onde ela está.
	const time = Engine.QueryInterface(airDefense, IID_AirDefense).Engage(() => this.GetWorldPosition(), 10);
	this.interception = { "time": this.GetTime() + time * 1000, "airDefense": airDefense };
};

GunshipSupport.prototype.GetWorldPosition = function()
{
	const pos = Engine.QueryInterface(this.entity, IID_Position).GetPosition();
	return new Vector3D(pos.x, pos.y + 3, pos.z);
};

GunshipSupport.prototype.ShotDown = function()
{
	const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	const cmpAirDefense = Engine.QueryInterface(this.interception.airDefense, IID_AirDefense);
	if (cmpManager.ResolveInterception(this.missionId,
		cmpAirDefense ? cmpAirDefense.GetAccuracy() : 0.55, this.GetWorldPosition()) != "destroyed")
	{
		this.interception = null;
		return;
	}
	cmpManager.MissionIntercepted(this.missionId, this.interception.airDefense, this.GetWorldPosition());
	this.FinishMission();
};

GunshipSupport.prototype.SelectAnimation = function(name)
{
	const cmpVisual = Engine.QueryInterface(this.entity, IID_Visual);
	if (cmpVisual)
		cmpVisual.SelectAnimation(name, false, 1);
};

GunshipSupport.prototype.GetTime = function()
{
	return Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
};

GunshipSupport.prototype.GetOwner = function()
{
	return Engine.QueryInterface(this.entity, IID_Ownership).GetOwner();
};

GunshipSupport.prototype.OnDestroy = function()
{
	this.FinishMission();
};

GunshipSupport.prototype.FinishMission = function()
{
	if (!this.missionId)
		return;

	const missionId = this.missionId;
	this.missionId = 0;
	Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).FinishMission(missionId);
};

Engine.RegisterComponentType(IID_GunshipSupport, "GunshipSupport", GunshipSupport);
