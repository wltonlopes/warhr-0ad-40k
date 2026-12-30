/**
 * Entrega de um batalhão em qualquer ponto já explorado do mapa, criada pelo
 * AirSupportManager.
 *
 * Orbital: a cápsula cai do céu, freia perto do solo, causa dano em volta
 * do ponto de queda e libera o batalhão.
 * Tunnel: a saída do túnel é escavada no ponto (poeira visível para quem
 * tiver visão) e, após DeployTime, o batalhão sai por ela.
 *
 * Dropship (Orca dos T'au): a nave entra pela borda do mapa atrás do prédio
 * que a chamou, desce em diagonal, pousa no ponto, o batalhão sai pela rampa
 * traseira e ela decola subindo até a borda oposta.
 *
 * Nos dois primeiros casos a cápsula/túnel continua no mapa por LingerTime segundos
 * e depois é removida, liberando o prédio para o cooldown.
 */
function ReinforcementDelivery() {}

ReinforcementDelivery.prototype.Schema =
	"<a:help>Delivers a battalion anywhere on the map, by orbital drop pod or by tunnel.</a:help>" +
	"<element name='Mode'>" +
		"<choice>" +
			"<value>orbital</value>" +
			"<value>tunnel</value>" +
			"<value>dropship</value>" +
		"</choice>" +
	"</element>" +
	"<optional>" +
		"<element name='Flight' a:help='dropship only.'>" +
			"<interleave>" +
				"<element name='Speed' a:help='Metres per second.'><ref name='positiveDecimal'/></element>" +
				"<element name='Altitude' a:help='Cruise height.'><ref name='positiveDecimal'/></element>" +
				"<element name='GlideDistance' a:help='Horizontal length of the descent and of the climb.'><ref name='positiveDecimal'/></element>" +
			"</interleave>" +
		"</element>" +
	"</optional>" +
	"<element name='DeployTime' a:help='Seconds between arrival (landing / start of digging) and the battalion coming out.'>" +
		"<ref name='nonNegativeDecimal'/>" +
	"</element>" +
	"<element name='LingerTime' a:help='Seconds the pod / tunnel exit stays after unloading.'>" +
		"<ref name='nonNegativeDecimal'/>" +
	"</element>" +
	"<optional>" +
		"<element name='ExitDistance' a:help='Metres from the centre where the battalion appears.'>" +
			"<ref name='nonNegativeDecimal'/>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='Descent' a:help='orbital only.'>" +
			"<interleave>" +
				"<element name='StartHeight'><ref name='positiveDecimal'/></element>" +
				"<element name='FallSpeed' a:help='Metres per second.'><ref name='positiveDecimal'/></element>" +
				"<element name='BrakeHeight' a:help='Retro-rockets fire below this height; the speed eases from FallSpeed down to BrakeSpeed at touchdown.'><ref name='nonNegativeDecimal'/></element>" +
				"<element name='BrakeSpeed' a:help='Touchdown speed, metres per second.'><ref name='positiveDecimal'/></element>" +
			"</interleave>" +
		"</element>" +
	"</optional>" +
	"<optional>" +
		"<element name='Impact' a:help='Damage around the landing / exit point.'>" +
			"<interleave>" +
				"<element name='Damage'>" +
					"<oneOrMore>" +
						"<element>" +
							"<anyName/>" +
							"<ref name='nonNegativeDecimal'/>" +
						"</element>" +
					"</oneOrMore>" +
				"</element>" +
				"<element name='Radius'><ref name='positiveDecimal'/></element>" +
				"<element name='FriendlyFire'><data type='boolean'/></element>" +
				"<optional>" +
					"<element name='ImpactActorName'><text/></element>" +
				"</optional>" +
				"<optional>" +
					"<element name='ImpactAnimationLifetime'><ref name='nonNegativeDecimal'/></element>" +
				"</optional>" +
				"<optional>" +
					"<element name='ImpactSound'><text/></element>" +
				"</optional>" +
				"<optional>" +
					"<element name='ImpactEffects' a:help='Modern Wars: staged effects, one child element per stage (any name), each spawning Actor after Delay seconds for Lifetime seconds (as in IcbmMissile/Warhead).'>" +
						"<oneOrMore>" +
							"<element>" +
								"<anyName/>" +
								"<interleave>" +
									"<element name='Actor'><text/></element>" +
									"<element name='Delay'><ref name='nonNegativeDecimal'/></element>" +
									"<element name='Lifetime'><ref name='positiveDecimal'/></element>" +
								"</interleave>" +
							"</element>" +
						"</oneOrMore>" +
					"</element>" +
				"</optional>" +
			"</interleave>" +
		"</element>" +
	"</optional>";

ReinforcementDelivery.prototype.Init = function()
{
	this.missionId = 0;
	this.provider = INVALID_ENTITY;
	this.target = null;
	this.battalion = "";
	// "descending" -> "deploying" -> "lingering"
	this.state = "";
	this.height = 0;
	this.timer = 0;
	this.phase = "";
};

/**
 * @param {Object} [options] - Missão avulsa (modo batalha): "standalone"
 *   (sem AirSupportManager; a cápsula se remove sozinha no fim) e "rally"
 *   ({x, z}: para onde a unidade vai depois de sair).
 */
ReinforcementDelivery.prototype.StartMission = function(missionId, provider, target, battalion, options)
{
	this.missionId = missionId;
	this.provider = provider;
	this.target = target;
	this.battalion = battalion;
	this.standalone = !!(options && options.standalone);
	this.rally = options && options.rally;

	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (this.template.Mode == "dropship")
	{
		this.StartFlight(cmpPosition);
		return;
	}
	cmpPosition.JumpTo(target.x, target.z);

	if (this.template.Mode == "orbital")
	{
		this.state = "descending";
		this.height = +this.template.Descent.StartHeight;
		cmpPosition.SetHeightOffset(this.height);
		this.SetPhase("reentry");
	}
	else
		this.Arrive();
};

ReinforcementDelivery.prototype.OnUpdate = function(msg)
{
	if (!this.missionId)
		return;

	if (this.state == "approaching" || this.state == "departing")
	{
		this.Fly(msg.turnLength);
		return;
	}

	if (this.state == "descending")
	{
		const descent = this.template.Descent;
		const brakeHeight = +descent.BrakeHeight;
		const fallSpeed = +descent.FallSpeed;
		const brakeSpeed = +descent.BrakeSpeed;
		let speed = fallSpeed;
		if (this.height <= brakeHeight)
		{
			// Queima de frenagem: a velocidade cai suavemente da de queda até
			// a de pouso conforme a cápsula se aproxima do chão.
			const t = brakeHeight > 0 ? this.height / brakeHeight : 0;
			speed = brakeSpeed + (fallSpeed - brakeSpeed) * t * t;
			this.SetPhase("braking");
		}
		this.height = Math.max(0, this.height - speed * msg.turnLength);
		Engine.QueryInterface(this.entity, IID_Position).SetHeightOffset(this.height);
		if (this.height <= 0)
			this.Arrive();
		return;
	}

	this.timer -= msg.turnLength;
	if (this.timer > 0)
		return;

	if (this.state == "deploying")
	{
		this.SpawnBattalion();
		this.state = "lingering";
		this.timer = +this.template.LingerTime;
	}
	else if (this.state == "lingering")
	{
		if (this.template.Mode == "dropship")
			this.TakeOff();
		else
			this.FinishMission();
	}
};

/** Dropship: entra pela borda atrás do prédio, voando na direção do alvo. */
ReinforcementDelivery.prototype.StartFlight = function(cmpPosition)
{
	let direction = { "x": 0, "z": 1 };
	const cmpProviderPosition = Engine.QueryInterface(this.provider, IID_Position);
	if (cmpProviderPosition && cmpProviderPosition.IsInWorld())
	{
		const home = cmpProviderPosition.GetPosition2D();
		direction = { "x": this.target.x - home.x, "z": this.target.z - home.y };
	}
	const margin = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).MAP_EDGE_MARGIN;
	this.path = AirSupport.CreateFlightPath(this.target, direction, margin);
	this.travelled = 0;
	this.state = "approaching";

	const altitude = +this.template.Flight.Altitude;
	cmpPosition.JumpTo(this.path.entry.x, this.path.entry.z);
	cmpPosition.SetYRotation(Math.atan2(this.path.direction.x, this.path.direction.z));
	cmpPosition.SetHeightOffset(altitude);
	this.SelectAnimation("walk");
};

ReinforcementDelivery.prototype.Fly = function(turnLength)
{
	const flight = this.template.Flight;
	const approaching = this.state == "approaching";
	const span = +flight.GlideDistance;
	// Distância ao ponto de pouso: freia chegando, acelera saindo.
	const away = Math.abs(this.path.targetDistance - this.travelled);
	const speed = +flight.Speed * Math.max(0.15, Math.min(1, 1.3 * away / span));
	this.travelled += speed * turnLength;
	this.travelled = Math.min(this.travelled, approaching ? this.path.targetDistance : this.path.length);

	const distance = Math.abs(this.path.targetDistance - this.travelled);
	const profile = AirSupport.GlideProfile(distance, span, +flight.Altitude);
	const point = AirSupport.Offset(this.path.entry, this.path.direction, this.travelled);
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	cmpPosition.MoveTo(point.x, point.z);
	cmpPosition.SetHeightOffset(profile.height);
	// Nariz para baixo na descida, para cima na subida.
	cmpPosition.SetXZRotation(approaching ? profile.pitch : -profile.pitch, 0);

	if (approaching)
	{
		if (distance < 0.5)
		{
			cmpPosition.SetHeightOffset(0);
			cmpPosition.SetXZRotation(0, 0);
			this.SelectAnimation("idle");
			this.RaiseDust();
			this.Arrive();
		}
	}
	else if (this.travelled >= this.path.length)
		this.FinishMission();
};

ReinforcementDelivery.prototype.TakeOff = function()
{
	this.state = "departing";
	this.SelectAnimation("walk");
	this.RaiseDust();
};

ReinforcementDelivery.prototype.SelectAnimation = function(name)
{
	const cmpVisual = Engine.QueryInterface(this.entity, IID_Visual);
	if (cmpVisual)
		cmpVisual.SelectAnimation(name, false, 1);
};

/** Poeira levantada pelos jatos no pouso e na decolagem. */
ReinforcementDelivery.prototype.RaiseDust = function()
{
	const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager);
	for (const offset of [[-5, -5], [5, -5], [-5, 5], [5, 5]])
		cmpManager.SpawnEffect({
			"actor": "particle/destruction_dust_small.xml",
			"position": { "x": this.target.x + offset[0], "z": this.target.z + offset[1] },
			"lifetime": 4
		});
};

/**
 * Troca os efeitos visuais do actor (grupo "phase": reentry, braking, landed).
 * Actors sem esse grupo, como o do túnel, ignoram a troca.
 */
ReinforcementDelivery.prototype.SetPhase = function(phase)
{
	if (this.phase == phase)
		return;
	this.phase = phase;
	const cmpVisual = Engine.QueryInterface(this.entity, IID_Visual);
	if (cmpVisual)
		cmpVisual.SetVariant("phase", phase);
};

/**
 * Pouso da cápsula ou início da escavação do túnel.
 */
ReinforcementDelivery.prototype.Arrive = function()
{
	this.state = "deploying";
	this.SetPhase("landed");
	this.timer = +this.template.DeployTime;

	const impact = this.template.Impact;
	if (!impact)
		return;

	const damage = {};
	for (const type in impact.Damage)
		damage[type] = +impact.Damage[type];

	Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).BombImpact({
		"position": this.target,
		"attackData": { "Damage": damage },
		"attacker": this.provider,
		"attackerOwner": Engine.QueryInterface(this.entity, IID_Ownership).GetOwner(),
		"radius": +impact.Radius,
		"friendlyFire": impact.FriendlyFire == "true",
		"impactSound": impact.ImpactSound || "",
		"impactActor": impact.ImpactActorName || "",
		"impactActorLifetime": +(impact.ImpactAnimationLifetime || 0),
		"impactEffects": Object.keys(impact.ImpactEffects || {}).map(stage => ({
			"actor": impact.ImpactEffects[stage].Actor,
			"delay": +impact.ImpactEffects[stage].Delay,
			"lifetime": +impact.ImpactEffects[stage].Lifetime
		}))
	});
};

ReinforcementDelivery.prototype.SpawnBattalion = function()
{
	const owner = Engine.QueryInterface(this.entity, IID_Ownership).GetOwner();
	if (!this.battalion || owner <= 0)
		return;

	const leader = Engine.AddEntity(this.battalion);
	const cmpPosition = leader != INVALID_ENTITY && Engine.QueryInterface(leader, IID_Position);
	if (!cmpPosition)
	{
		error("ReinforcementDelivery: could not create battalion '" + this.battalion + "'.");
		return;
	}

	// O batalhão sai do lado virado para o prédio que o chamou.
	let direction = { "x": 0, "z": -1 };
	const cmpProviderPosition = Engine.QueryInterface(this.provider, IID_Position);
	if (cmpProviderPosition && cmpProviderPosition.IsInWorld())
	{
		const home = cmpProviderPosition.GetPosition2D();
		direction = AirSupport.Normalize({ "x": home.x - this.target.x, "z": home.y - this.target.z });
	}
	const exit = AirSupport.Offset(this.target, direction, +(this.template.ExitDistance || 0));

	cmpPosition.JumpTo(exit.x, exit.z);
	cmpPosition.SetYRotation(Math.atan2(-direction.x, -direction.z));
	// Ao receber dono, o BattalionLeader cria os membros em volta do líder.
	Engine.QueryInterface(leader, IID_Ownership).SetOwner(owner);

	if (this.rally)
		ProcessCommand(owner, {
			"type": "walk",
			"entities": [leader],
			"x": this.rally.x,
			"z": this.rally.z,
			"queued": false
		});
};

/**
 * Se a cápsula/túnel for removido por outro motivo, libera o prédio.
 */
ReinforcementDelivery.prototype.OnDestroy = function()
{
	this.FinishMission();
};

ReinforcementDelivery.prototype.FinishMission = function()
{
	if (!this.missionId)
		return;

	const missionId = this.missionId;
	this.missionId = 0;
	if (this.standalone)
	{
		Engine.DestroyEntity(this.entity);
		return;
	}
	Engine.QueryInterface(SYSTEM_ENTITY, IID_AirSupportManager).FinishMission(missionId);
};

Engine.RegisterComponentType(IID_ReinforcementDelivery, "ReinforcementDelivery", ReinforcementDelivery);
