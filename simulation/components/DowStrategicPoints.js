/**
 * Pontos estratégicos (warhr): nos mapas sem pontos de controle, espalha
 * pontos neutros (special/dow/strategic_point) no começo da partida (MT_InitGame):
 * dois perto de cada base, na direção do centro, e um anel no meio do mapa
 * (dois por jogador, mais o centro). Os pontos são a fonte principal de
 * Requisição. Não age no editor Atlas (sem configuração de partida).
 */
function DowStrategicPoints() {}

DowStrategicPoints.prototype.Schema = "<a:component type='system'/><empty/>";

DowStrategicPoints.prototype.Init = function()
{
};

DowStrategicPoints.prototype.OnInitGame = function()
{
	if (typeof InitAttributes == "undefined" || !InitAttributes.settings || !InitAttributes.settings.PlayerData)
		return;
	if (InitAttributes.settings.DowStrategicPoints === false)
		return;
	try
	{
		DowSpawnStrategicPoints();
	}
	catch (e)
	{
		error("Pontos estrat\u00e9gicos: " + e);
	}
};

var g_DowPointTemplate = "special/dow/strategic_point";

function DowFindStartPositions(numPlayers)
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const starts = [];
	for (let player = 1; player < numPlayers; ++player)
	{
		let best;
		for (const ent of cmpRangeManager.GetEntitiesByPlayer(player))
		{
			const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
			const cmpPosition = Engine.QueryInterface(ent, IID_Position);
			if (!cmpIdentity || !cmpPosition || !cmpPosition.IsInWorld())
				continue;
			if (cmpIdentity.HasClass("CivCentre"))
			{
				best = cmpPosition.GetPosition2D();
				break;
			}
			if (!best)
				best = cmpPosition.GetPosition2D();
		}
		if (best)
			starts.push(best);
	}
	return starts;
}

function DowMapHasPoints()
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	for (const ent of cmpRangeManager.GetEntitiesByPlayer(0))
	{
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		if (cmpIdentity && (cmpIdentity.HasClass("StrategicPoint") || cmpIdentity.HasClass("ControlPoint")))
			return true;
	}
	return false;
}

/** Cria o ponto em (x, z) se o lugar servir; devolve a entidade ou INVALID_ENTITY. */
function DowTryPlacePoint(x, z, placed, starts)
{
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	const cmpWater = Engine.QueryInterface(SYSTEM_ENTITY, IID_WaterManager);
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const size = cmpTerrain.GetMapSize();
	const margin = 20;
	if (x < margin || z < margin || x > size - margin || z > size - margin)
		return INVALID_ENTITY;
	if (cmpRangeManager.GetLosCircular())
	{
		const dx = x - size / 2, dz = z - size / 2;
		if (dx * dx + dz * dz > (size / 2 - margin) * (size / 2 - margin))
			return INVALID_ENTITY;
	}
	const ground = cmpTerrain.GetGroundLevel(x, z);
	if (cmpWater && ground < cmpWater.GetWaterLevel(x, z) + 0.5)
		return INVALID_ENTITY;
	for (const p of placed)
		if ((p.x - x) * (p.x - x) + (p.y - z) * (p.y - z) < 35 * 35)
			return INVALID_ENTITY;
	for (const s of starts)
		if ((s.x - x) * (s.x - x) + (s.y - z) * (s.y - z) < 30 * 30)
			return INVALID_ENTITY;
	const ent = Engine.AddEntity(g_DowPointTemplate);
	if (ent == INVALID_ENTITY)
		return ent;
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	cmpPosition.JumpTo(x, z);
	const cmpObstruction = Engine.QueryInterface(ent, IID_Obstruction);
	if (cmpObstruction && cmpObstruction.CheckFoundation("building-land") != "success")
	{
		Engine.DestroyEntity(ent);
		return INVALID_ENTITY;
	}
	Engine.QueryInterface(ent, IID_Ownership)?.SetOwner(0);
	placed.push({ "x": x, "y": z });
	return ent;
}

/** Tenta o ponto e, se não der, uma espiral de lugares em volta. */
function DowPlaceNear(x, z, placed, starts)
{
	for (let ring = 0; ring < 5; ++ring)
	{
		const tries = ring == 0 ? 1 : 8;
		for (let i = 0; i < tries; ++i)
		{
			const a = 2 * Math.PI * i / tries + ring;
			const r = ring * 8;
			if (DowTryPlacePoint(x + r * Math.cos(a), z + r * Math.sin(a), placed, starts) != INVALID_ENTITY)
				return true;
		}
	}
	return false;
}

function DowSpawnStrategicPoints()
{
	if (DowMapHasPoints())
		return;
	const cmpPlayerManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager);
	const numPlayers = cmpPlayerManager.GetNumPlayers();
	const starts = DowFindStartPositions(numPlayers);
	if (!starts.length)
		return;
	const size = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain).GetMapSize();
	const c = size / 2;
	const placed = [];
	// Dois perto de cada base, abertos na direção do centro.
	for (const s of starts)
	{
		const toCentre = Math.atan2(c - s.y, c - s.x);
		const dist = Math.min(55, size * 0.12);
		for (const side of [-0.8, 0.8])
			DowPlaceNear(s.x + dist * Math.cos(toCentre + side), s.y + dist * Math.sin(toCentre + side), placed, starts);
	}
	// Anel no meio do mapa e o centro.
	const ring = Math.max(4, 2 * starts.length);
	const radius = size * 0.22;
	const offset = Math.atan2(starts[0].y - c, starts[0].x - c) + Math.PI / ring;
	for (let i = 0; i < ring; ++i)
	{
		const a = offset + 2 * Math.PI * i / ring;
		DowPlaceNear(c + radius * Math.cos(a), c + radius * Math.sin(a), placed, starts);
	}
	DowPlaceNear(c, c, placed, starts);
}

Engine.RegisterSystemComponentType(IID_DowStrategicPoints, "DowStrategicPoints", DowStrategicPoints);
