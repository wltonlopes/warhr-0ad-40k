/**
 * Armas secundárias fixas de um veículo (os canhões laterais e as torretas do
 * Baneblade). Cada uma atira sozinha, ao mesmo tempo que o canhão principal
 * (Attack), no inimigo visível mais próximo dentro do seu alcance e do seu
 * setor: não giram o veículo nem precisam de ordem. O setor conta do centro do
 * veículo ou, com FromBarrel, da boca da própria arma (Monólito Necron: um
 * canhão por lado, que só atira até 30 graus do centro do seu lado).
 *
 * O dano usa AirSupportManager.BombImpact, na chegada do projétil. Com Beam, a
 * arma dispara o feixe do LaserBeam da entidade, e o dano é na hora.
 */
function SideWeapons() {}

SideWeapons.prototype.Schema =
	"<a:help>Fixed secondary weapons that fire on their own at enemies inside their arc.</a:help>" +
	"<oneOrMore>" +
		"<element>" +
			"<anyName/>" +
			"<interleave>" +
				"<element name='Range'><ref name='positiveDecimal'/></element>" +
				"<element name='Interval' a:help='Milliseconds between shots.'><ref name='positiveDecimal'/></element>" +
				"<element name='Direction' a:help='Degrees from the nose; positive to the local +X side.'><data type='decimal'/></element>" +
				"<element name='Arc' a:help='Degrees to each side of Direction.'><ref name='positiveDecimal'/></element>" +
				"<element name='Muzzle' a:help='Local x,y,z of the barrel.'><text/></element>" +
				"<element name='Damage'>" +
					"<oneOrMore><element><anyName/><ref name='nonNegativeDecimal'/></element></oneOrMore>" +
				"</element>" +
				"<element name='Radius' a:help='Splash radius.'><ref name='positiveDecimal'/></element>" +
				"<choice>" +
					"<element name='Beam' a:help='Fire the beam of the LaserBeam component instead of a projectile.'><empty/></element>" +
					"<interleave>" +
						"<element name='Projectile'><text/></element>" +
						"<element name='ProjectileSpeed'><ref name='positiveDecimal'/></element>" +
						"<element name='ImpactActor'><text/></element>" +
					"</interleave>" +
				"</choice>" +
				"<element name='Sound'><text/></element>" +
				"<optional><element name='FromBarrel' a:help='Measure the arc from the barrel instead of the centre of the vehicle.'><empty/></element></optional>" +
				"<optional><element name='FlashActor' a:help='Muzzle flash.'><text/></element></optional>" +
			"</interleave>" +
		"</element>" +
	"</oneOrMore>";

/** Sem alvo, a arma volta a procurar depois deste tempo (ms). */
SideWeapons.prototype.SCAN_DELAY = 600;
SideWeapons.prototype.FLASH_ACTOR = "particle/muzzleflash_1.xml";

SideWeapons.prototype.Init = function()
{
	this.cooldown = {};
	for (const name in this.template)
		this.cooldown[name] = this.SCAN_DELAY;
};

SideWeapons.prototype.OnUpdate = function(msg)
{
	let targets;
	for (const name in this.template)
	{
		this.cooldown[name] -= msg.turnLength * 1000;
		if (this.cooldown[name] > 0)
			continue;

		const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
		const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
		const cmpHealth = Engine.QueryInterface(this.entity, IID_Health);
		if (!cmpPosition || !cmpPosition.IsInWorld() || !cmpOwnership || cmpOwnership.GetOwner() <= 0 ||
			cmpHealth && !cmpHealth.GetHitpoints())
			return;

		if (!targets)
			targets = this.GetTargets(cmpOwnership.GetOwner(), cmpPosition);
		const weapon = this.template[name];
		const target = this.PickTarget(weapon, cmpPosition, targets);
		if (!target)
		{
			this.cooldown[name] = this.SCAN_DELAY;
			continue;
		}
		this.cooldown[name] = +weapon.Interval;
		this.Fire(weapon, cmpPosition, cmpOwnership.GetOwner(), target);
	}
};

/** @return {Object[]} Inimigos visíveis: { ent, x, y, z, distance, angle (rad, do nariz) }. */
SideWeapons.prototype.GetTargets = function(owner, cmpPosition)
{
	const cmpDiplomacy = QueryPlayerIDInterface(owner, IID_Diplomacy);
	const enemies = cmpDiplomacy ? cmpDiplomacy.GetEnemies().filter(player => player > 0) : [];
	if (!enemies.length)
		return [];

	let range = 0;
	for (const name in this.template)
		range = Math.max(range, +this.template[name].Range);

	const own = cmpPosition.GetPosition();
	const yaw = cmpPosition.GetRotation().y;
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const out = [];
	for (const ent of cmpRangeManager.ExecuteQueryAroundPos(new Vector2D(own.x, own.z), 0, range, enemies, IID_Health, false))
	{
		const cmpHealth = Engine.QueryInterface(ent, IID_Health);
		const cmpTarget = Engine.QueryInterface(ent, IID_Position);
		if (!cmpHealth || !cmpHealth.GetHitpoints() || !cmpTarget || !cmpTarget.IsInWorld() ||
			cmpRangeManager.GetLosVisibility(ent, owner) != "visible")
			continue;
		const pos = cmpTarget.GetPosition();
		const angle = Math.atan2(pos.x - own.x, pos.z - own.z) - yaw;
		out.push({
			"ent": ent,
			"x": pos.x, "y": pos.y, "z": pos.z,
			"distance": Math.hypot(pos.x - own.x, pos.z - own.z),
			"angle": Math.atan2(Math.sin(angle), Math.cos(angle))
		});
	}
	return out;
};

SideWeapons.prototype.PickTarget = function(weapon, cmpPosition, targets)
{
	const direction = +weapon.Direction * Math.PI / 180;
	const arc = +weapon.Arc * Math.PI / 180;
	// Um elemento vazio chega aqui como undefined: só o "in" diz se ele existe.
	const barrel = "FromBarrel" in weapon && this.GetMuzzle(weapon, cmpPosition);
	const yaw = cmpPosition.GetRotation().y;
	let best;
	for (const target of targets)
	{
		const angle = barrel ? Math.atan2(target.x - barrel.x, target.z - barrel.z) - yaw : target.angle;
		const off = angle - direction;
		if (target.distance <= +weapon.Range && Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) <= arc &&
			(!best || target.distance < best.distance))
			best = target;
	}
	return best;
};

/** @return {Vector3D} A boca da arma no mundo. */
SideWeapons.prototype.GetMuzzle = function(weapon, cmpPosition)
{
	const position = cmpPosition.GetPosition();
	const yaw = cmpPosition.GetRotation().y;
	const local = weapon.Muzzle.split(",").map(Number);
	const sin = Math.sin(yaw);
	const cos = Math.cos(yaw);
	return new Vector3D(
		position.x + local[0] * cos + local[2] * sin,
		position.y + local[1],
		position.z - local[0] * sin + local[2] * cos);
};

SideWeapons.prototype.Fire = function(weapon, cmpPosition, owner, target)
{
	const launch = this.GetMuzzle(weapon, cmpPosition);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager).PlaySoundGroupAtPosition(weapon.Sound, launch);

	let time = 0;
	if ("Beam" in weapon)
		// O feixe já traz o brilho da boca e o impacto.
		Engine.QueryInterface(this.entity, IID_LaserBeam)?.Fire(new Vector3D(target.x, target.y, target.z), target.ent, launch);
	else
	{
		const hit = new Vector3D(target.x, target.y + 1, target.z);
		time = Math.max(0.05, launch.distanceTo(hit) / +weapon.ProjectileSpeed);
		const projectile = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager).LaunchProjectileAtPoint(
			launch, hit, Math.max(1, launch.horizDistanceTo(hit)) / time, 0, weapon.Projectile, "", 0);
		Engine.QueryInterface(SYSTEM_ENTITY, IID_DelayedDamage).ScheduleRemoval(projectile, time);

		const ground = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetGroundLevel(launch.x, launch.z);
		Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).SpawnEffect({
			"actor": weapon.FlashActor || this.FLASH_ACTOR,
			"position": { "x": launch.x, "z": launch.z },
			"height": launch.y - ground,
			"lifetime": 0.5
		});
	}

	const damage = {};
	for (const type in weapon.Damage)
		damage[type] = +weapon.Damage[type];

	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(SYSTEM_ENTITY, IID_AirSupportManager, "BombImpact", time * 1000, {
		"position": { "x": target.x, "z": target.z },
		"attackData": { "Damage": damage },
		"attacker": this.entity,
		"attackerOwner": owner,
		"radius": +weapon.Radius,
		"friendlyFire": false,
		"impactSound": "",
		"impactActor": weapon.ImpactActor,
		"impactActorLifetime": 0.8
	});
};

Engine.RegisterComponentType(IID_SideWeapons, "SideWeapons", SideWeapons);
