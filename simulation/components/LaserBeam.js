/**
 * Arma de feixe laser (ex.: torre do vehicle_special mcc).
 *
 * Com este componente, o ataque Ranged da entidade deixa de lançar
 * projétil (ver Attack.js): o dano é instantâneo e um feixe é desenhado da
 * boca da arma até o alvo por Duration segundos.
 *
 * O feixe é uma entidade de efeito criada a partir de um actor de partículas
 * em espaço local (art/actors/props/units/weapons/laser_beam/beam_NNN.xml),
 * (ou de malha: tools/dow/heat_ray.py, raio térmico dos Necrons),
 * girada e inclinada na direção do alvo; o feixe é desenhado ao longo do
 * eixo local -Z, que é a frente de qualquer modelo no 0 A.D. Como actors não podem ser
 * escalados, há um actor por comprimento, de BeamStep em BeamStep metros.
 */
function LaserBeam() {}

LaserBeam.prototype.Schema =
	"<a:help>Turns the Ranged attack into an instant laser beam.</a:help>" +
	"<element name='BeamActorPrefix' a:help='Actor path prefix; the beam length in metres (3 digits) and .xml are appended.'>" +
		"<text/>" +
	"</element>" +
	"<element name='BeamStep' a:help='Metres between available beam lengths.'>" +
		"<ref name='positiveDecimal'/>" +
	"</element>" +
	"<element name='MaxBeamLength'>" +
		"<ref name='positiveDecimal'/>" +
	"</element>" +
	"<element name='Duration' a:help='Seconds the beam stays visible.'>" +
		"<ref name='positiveDecimal'/>" +
	"</element>" +
	"<optional>" +
		"<element name='MuzzleHeight' a:help='Metres above the entity. Defaults to the Ranged projectile LaunchPoint.'>" +
			"<ref name='nonNegativeDecimal'/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='TargetHeight' a:help='Metres above the target position that the beam aims at.'>" +
			"<ref name='nonNegativeDecimal'/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='ImpactActor'>" +
			"<text/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='Muzzle' a:help='Local x,y,z of the barrel; used instead of MuzzleHeight.'>" +
			"<text/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='GroundFire' a:help='Template (BurningGround) left where the beam hits, unless the target is flying.'>" +
			"<text/>" +
		"</element>" +
	"</optional>";

/** Alvo mais alto que isto (m) está voando: não deixa fogo no chão. */
LaserBeam.prototype.FLYING_HEIGHT = 4;

LaserBeam.prototype.GetMuzzlePosition = function()
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld())
		return undefined;

	if (this.template.Muzzle)
	{
		const position = cmpPosition.GetPosition();
		const yaw = cmpPosition.GetRotation().y;
		const [x, y, z] = this.template.Muzzle.split(",").map(Number);
		return new Vector3D(
			position.x + x * Math.cos(yaw) + z * Math.sin(yaw),
			position.y + y,
			position.z - x * Math.sin(yaw) + z * Math.cos(yaw));
	}

	const cmpVisual = Engine.QueryInterface(this.entity, IID_Visual);
	if (cmpVisual)
	{
		const launchPoint = cmpVisual.GetProjectileLaunchPoint();
		if (launchPoint.length() > 0)
			return launchPoint;
	}

	let height = this.template.MuzzleHeight;
	if (height === undefined)
	{
		const cmpAttack = Engine.QueryInterface(this.entity, IID_Attack);
		const projectile = cmpAttack && cmpAttack.template.Ranged && cmpAttack.template.Ranged.Projectile;
		height = projectile && projectile.LaunchPoint ? projectile.LaunchPoint["@y"] : 2;
	}
	return Vector3D.add(cmpPosition.GetPosition(), new Vector3D(0, +height, 0));
};

/**
 * O ponto da borda do alvo virado para a arma: num prédio, o centro fica dentro
 * das paredes e esconderia o impacto.
 */
LaserBeam.prototype.GetHitPosition = function(muzzle, targetPosition, target)
{
	const cmpFootprint = Engine.QueryInterface(target, IID_Footprint);
	const cmpPosition = Engine.QueryInterface(target, IID_Position);
	if (!cmpFootprint || !cmpPosition)
		return targetPosition;

	const dx = muzzle.x - targetPosition.x;
	const dz = muzzle.z - targetPosition.z;
	const distance = Math.hypot(dx, dz);
	if (distance < 1)
		return targetPosition;

	const shape = cmpFootprint.GetShape();
	let depth = shape.radius;
	if (shape.type == "square")
	{
		const yaw = cmpPosition.GetRotation().y;
		const localX = Math.abs(dx * Math.cos(yaw) - dz * Math.sin(yaw)) / distance;
		const localZ = Math.abs(dx * Math.sin(yaw) + dz * Math.cos(yaw)) / distance;
		depth = Math.min(shape.width / 2 / Math.max(localX, 0.001), shape.depth / 2 / Math.max(localZ, 0.001));
	}
	const k = Math.min(depth, distance * 0.8) / distance;
	return new Vector3D(targetPosition.x + dx * k, targetPosition.y, targetPosition.z + dz * k);
};

/**
 * Desenha o feixe até o alvo. O dano é aplicado pelo Attack.
 * @param {Vector3D} targetPosition - Posição do alvo (no chão).
 * @param {number} target - O alvo.
 * @param {Vector3D} [muzzle] - De onde sai, se não for da arma principal (SideWeapons.js).
 */
LaserBeam.prototype.Fire = function(targetPosition, target, muzzle = this.GetMuzzlePosition())
{
	if (!muzzle)
		return;
	targetPosition = this.GetHitPosition(muzzle, targetPosition, target);

	const end = new Vector3D(targetPosition.x, targetPosition.y + +(this.template.TargetHeight || 1.2), targetPosition.z);
	const dx = end.x - muzzle.x;
	const dy = end.y - muzzle.y;
	const dz = end.z - muzzle.z;
	const horizontal = Math.hypot(dx, dz);
	const length = Math.hypot(horizontal, dy);

	const step = +this.template.BeamStep;
	const bucket = Math.max(step, Math.min(+this.template.MaxBeamLength, Math.round(length / step) * step));
	const actor = this.template.BeamActorPrefix + String(Math.round(bucket)).padStart(3, "0") + ".xml";

	const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	const beam = Engine.AddEntity("actor|" + actor);
	const cmpBeamPosition = beam != INVALID_ENTITY && Engine.QueryInterface(beam, IID_Position);
	if (cmpBeamPosition)
	{
		cmpBeamPosition.JumpTo(muzzle.x, muzzle.z);
		// O motor desliza da altura anterior até a nova durante um turno (o feixe
		// subiria do chão até a boca); repetir a mesma altura zera essa diferença.
		cmpBeamPosition.SetHeightFixed(muzzle.y);
		cmpBeamPosition.SetHeightFixed(muzzle.y);
		cmpBeamPosition.SetYRotation(Math.atan2(dx, dz));
		// O engine soma 180° à rotação Y, então a frente do actor é o eixo
		// local -Z; nele, rotação positiva em X levanta a ponta.
		cmpBeamPosition.SetXZRotation(Math.atan2(dy, horizontal), 0);
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(
			SYSTEM_ENTITY, IID_AirSupportManager, "RemoveEffect", +this.template.Duration * 1000, beam);
	}

	const height = targetPosition.y - Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetGroundLevel(targetPosition.x, targetPosition.z);
	const flying = height > this.FLYING_HEIGHT;
	if (this.template.GroundFire && !flying)
	{
		const fire = Engine.AddEntity(this.template.GroundFire);
		if (fire != INVALID_ENTITY)
		{
			Engine.QueryInterface(fire, IID_Position).JumpTo(targetPosition.x, targetPosition.z);
			Engine.QueryInterface(fire, IID_Ownership).SetOwner(Engine.QueryInterface(this.entity, IID_Ownership).GetOwner());
		}
	}

	if (this.template.ImpactActor)
		cmpManager.SpawnEffect({
			"actor": this.template.ImpactActor,
			"position": { "x": targetPosition.x, "z": targetPosition.z },
			"height": flying ? height : 0,
			"lifetime": +this.template.Duration
		});
};

Engine.RegisterComponentType(IID_LaserBeam, "LaserBeam", LaserBeam);
