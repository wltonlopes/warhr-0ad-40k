/**
 * Torre de tanque (Astraeus). Fica na entidade da torre, presa ao casco por um
 * TurretPoint. Diferente da torre comum (TurretRest):
 *  - gira na velocidade de Position/TurnRate e só dispara com os canos
 *    alinhados com o alvo (Attack.js espera por IsAimed);
 *  - acompanha o alvo o tempo todo, mesmo com o casco andando ou virando;
 *  - dispara todos os canos juntos, da boca de cada um; o dano é um só;
 *  - sem alvo, volta para a frente do casco e vira junto com ele.
 * O alvo vem da ordem dada ao casco (TurretCommand) ou, sem ordem, do inimigo
 * que a própria torre achar no alcance.
 */
function TankTurret() {}

TankTurret.prototype.Schema =
	"<a:help>Tank turret: tracks its target at a limited speed and fires only when aligned.</a:help>" +
	"<element name='Muzzles' a:help='Local x,y,z of each barrel tip, separated by spaces.'><text/></element>" +
	"<element name='Tolerance' a:help='Degrees off the target at which the gun may fire.'><ref name='positiveDecimal'/></element>" +
	"<element name='Sound'><text/></element>";

TankTurret.prototype.FLASH_ACTOR = "particle/muzzleflash_1.xml";

TankTurret.prototype.Init = function()
{
	// Para onde os canos apontam agora: a rotação da Position é o destino, e o
	// motor leva a malha até lá na velocidade de TurnRate.
	this.aim = undefined;
};

function TankTurretAngle(angle)
{
	return Math.atan2(Math.sin(angle), Math.cos(angle));
}

/** @return {number|undefined} O rumo do alvo (rad, no mundo). */
TankTurret.prototype.GetBearing = function(target)
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	const cmpTargetPosition = Engine.QueryInterface(target, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld() || !cmpTargetPosition || !cmpTargetPosition.IsInWorld())
		return undefined;
	return cmpPosition.GetPosition2D().angleTo(cmpTargetPosition.GetPosition2D());
};

TankTurret.prototype.OnUpdate = function(msg)
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld())
		return;

	const target = Engine.QueryInterface(this.entity, IID_Attack)?.target;
	let desired = target ? this.GetBearing(target) : undefined;
	if (desired === undefined)
	{
		const holder = Engine.QueryInterface(this.entity, IID_Turretable)?.HolderID();
		const cmpHolderPosition = holder && holder != INVALID_ENTITY && Engine.QueryInterface(holder, IID_Position);
		if (!cmpHolderPosition || !cmpHolderPosition.IsInWorld())
			return;
		desired = cmpHolderPosition.GetRotation().y;
	}

	if (this.aim === undefined)
		this.aim = cmpPosition.GetRotation().y;
	const step = cmpPosition.GetTurnRate() * msg.turnLength;
	this.aim += Math.max(-step, Math.min(step, TankTurretAngle(desired - this.aim)));

	if (Math.abs(TankTurretAngle(desired - cmpPosition.GetRotation().y)) > 0.005)
		cmpPosition.TurnTo(desired);
};

TankTurret.prototype.IsAimed = function(target)
{
	const bearing = this.GetBearing(target);
	return bearing === undefined || this.aim !== undefined &&
		Math.abs(TankTurretAngle(bearing - this.aim)) <= +this.template.Tolerance * Math.PI / 180;
};

/** @return {Vector3D[]} As bocas dos canos no mundo. */
TankTurret.prototype.GetMuzzles = function()
{
	const position = Engine.QueryInterface(this.entity, IID_Position).GetPosition();
	const sin = Math.sin(this.aim || 0);
	const cos = Math.cos(this.aim || 0);
	return this.template.Muzzles.trim().split(/\s+/).map(muzzle => {
		const [x, y, z] = muzzle.split(",").map(Number);
		return new Vector3D(position.x + x * cos + z * sin, position.y + y, position.z - x * sin + z * cos);
	});
};

/**
 * O disparo saiu do primeiro cano (Attack.js): o clarão em todos, o som e o
 * projétil dos outros, só visual.
 */
TankTurret.prototype.FireBarrels = function(muzzles, hit, speed, gravity, actor)
{
	const cmpProjectileManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager);
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	const cmpAirSupportManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	muzzles.forEach((muzzle, i) => {
		if (i)
			Engine.QueryInterface(SYSTEM_ENTITY, IID_DelayedDamage).ScheduleRemoval(
				cmpProjectileManager.LaunchProjectileAtPoint(muzzle, hit, speed, gravity, actor, "", 0),
				muzzle.horizDistanceTo(hit) / speed);
		cmpAirSupportManager.SpawnEffect({
			"actor": this.FLASH_ACTOR,
			"position": { "x": muzzle.x, "z": muzzle.z },
			"height": muzzle.y - cmpTerrain.GetGroundLevel(muzzle.x, muzzle.z),
			"lifetime": 0.5
		});
	});
	Engine.QueryInterface(SYSTEM_ENTITY, IID_SoundManager).PlaySoundGroupAtPosition(this.template.Sound, muzzles[0]);
};

Engine.RegisterComponentType(IID_TankTurret, "TankTurret", TankTurret);
