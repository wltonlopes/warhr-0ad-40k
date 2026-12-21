/**
 * warhr: armadura direcional dos veículos e cobertura da infantaria.
 * AttackHelper.HandleAttackEffects (simulation/helpers/Attack.js) multiplica o
 * dano (só o de vida, não a captura) por GetDirectionalArmorMultiplier e
 * GetCoverMultiplier.
 *
 * Armadura direcional: veículos (classe Vehicle, menos aeronaves) têm a
 * blindagem mais grossa na frente e fina atrás. O lado de onde veio o golpe
 * é medido entre a frente do veículo e a direção do atacante (o ponto da
 * explosão, no dano de área): frente até 55°, traseira a partir de 125°.
 *
 * Cobertura: a infantaria atingida por tiros e estilhaços de longe perde menos
 * vida quando há algo sólido entre ela e quem atirou:
 *   - trincheira, cratera ou crista: o terreno entre os dois sobe acima da
 *     linha de tiro (as trincheiras e crateras dos mapas w40k são depressões
 *     no terreno);
 *   - prédio, muro, ruína, destroço ou barricada encostado nela (até 3 m) e
 *     virado para o atirador: alto (pegada com 3 m ou mais de altura) protege
 *     mais que baixo;
 *   - dentro de uma trincheira construída (classe Trench): cobertura de
 *     trincheira de qualquer direção.
 * Vale a melhor cobertura (o menor multiplicador). Corpo a corpo e tiros à
 * queima-roupa (menos de 8 m) ignoram a cobertura; a postura "cobertura" do
 * esquadrão reforça a proteção.
 */
var g_DirectionalArmor = {
	"Vehicle": { "front": 0.75, "side": 1.0, "rear": 1.4 },
	// Andadores (Sentinela, Dreadnought...) giram o tronco: diferença menor.
	"Walker": { "front": 0.85, "side": 1.0, "rear": 1.25 }
};
var g_DirectionalFrontCos = Math.cos(55 * Math.PI / 180);
var g_DirectionalRearCos = Math.cos(125 * Math.PI / 180);

var g_Cover = {
	"trench": 0.45,     // dentro de trincheira ou cratera, atrás de uma crista
	"heavy": 0.5,       // atrás de prédio, muro ou destroço alto
	"light": 0.7,       // atrás de barricada, entulho, sacos de areia
	"posture": 0.85,    // postura "cobertura" do esquadrão, além disso
	"minDistance": 8,   // tiro mais perto que isto ignora a cobertura
	"hug": 3,           // distância máxima da parede para se abrigar nela
	"heavyHeight": 3,
	"lightHeight": 0.8,
	"facing": 0.3       // cosseno mínimo entre "para a parede" e "para o atirador"
};

/**
 * Ponto de onde o golpe veio: o centro da explosão (dano de área), senão o atacante,
 * senão o oposto da direção do projétil.
 * @return {Object|undefined} { x, z, splash }
 */
function GetAttackSourcePoint(target, data)
{
	const cmpPosition = Engine.QueryInterface(target, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld())
		return undefined;
	const pos = cmpPosition.GetPosition2D();
	if (data.origin && (Math.abs(data.origin.x - pos.x) > 0.5 || Math.abs(data.origin.y - pos.y) > 0.5))
		return { "x": data.origin.x, "z": data.origin.y, "splash": true };
	const cmpAttacker = Engine.QueryInterface(data.attacker, IID_Position);
	if (cmpAttacker && cmpAttacker.IsInWorld())
	{
		const a = cmpAttacker.GetPosition2D();
		return { "x": a.x, "z": a.y, "splash": false };
	}
	if (data.direction)
		return { "x": pos.x - data.direction.x * 30, "z": pos.y - data.direction.z * 30, "splash": false };
	return undefined;
}

function GetDirectionalArmorMultiplier(target, data)
{
	const cmpIdentity = Engine.QueryInterface(target, IID_Identity);
	if (!cmpIdentity || !cmpIdentity.HasClass("Vehicle") || cmpIdentity.HasClass("Aircraft") || cmpIdentity.HasClass("Structure"))
		return 1;
	const table = cmpIdentity.HasClass("Walker") ? g_DirectionalArmor.Walker : g_DirectionalArmor.Vehicle;
	const source = GetAttackSourcePoint(target, data);
	if (!source)
		return 1;
	const cmpPosition = Engine.QueryInterface(target, IID_Position);
	const pos = cmpPosition.GetPosition2D();
	const dx = source.x - pos.x, dz = source.z - pos.y;
	const len = Math.sqrt(dx * dx + dz * dz);
	if (len < 0.5)
		return 1;
	const angle = cmpPosition.GetRotation().y;
	const cos = (Math.sin(angle) * dx + Math.cos(angle) * dz) / len;
	return cos >= g_DirectionalFrontCos ? table.front : cos <= g_DirectionalRearCos ? table.rear : table.side;
}

/** Lado do golpe para a interface e os testes: "front", "side", "rear" ou "". */
function GetDirectionalArmorSide(target, data)
{
	const m = GetDirectionalArmorMultiplier(target, data);
	for (const kind in g_DirectionalArmor)
		for (const side in g_DirectionalArmor[kind])
			if (g_DirectionalArmor[kind][side] == m)
				return side;
	return "";
}

var g_CoverHeightCache = {};
function GetCoverObstacleHeight(ent)
{
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const name = cmpTemplateManager.GetCurrentTemplateName(ent);
	if (!name)
		return 0;
	if (g_CoverHeightCache[name] === undefined)
	{
		const template = cmpTemplateManager.GetTemplate(name);
		g_CoverHeightCache[name] = template && template.Footprint && template.Footprint.Height ? +template.Footprint.Height : 0;
	}
	return g_CoverHeightCache[name];
}

/** Ponto da pegada (retângulo ou círculo girado) mais perto de p. */
function GetFootprintClosestPoint(ent, p)
{
	const cmpFootprint = Engine.QueryInterface(ent, IID_Footprint);
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	if (!cmpFootprint || !cmpPosition || !cmpPosition.IsInWorld())
		return undefined;
	const shape = cmpFootprint.GetShape();
	const c = cmpPosition.GetPosition2D();
	const dx = p.x - c.x, dz = p.y - c.y;
	if (shape.type == "circle")
	{
		const len = Math.sqrt(dx * dx + dz * dz);
		if (len <= shape.radius)
			return { "x": p.x, "z": p.y, "inside": true };
		return { "x": c.x + dx / len * shape.radius, "z": c.y + dz / len * shape.radius, "inside": false };
	}
	const a = cmpPosition.GetRotation().y;
	const cos = Math.cos(a), sin = Math.sin(a);
	const lx = dx * cos - dz * sin, lz = dx * sin + dz * cos;
	const hw = shape.width / 2, hd = shape.depth / 2;
	const cx = Math.max(-hw, Math.min(hw, lx)), cz = Math.max(-hd, Math.min(hd, lz));
	return { "x": c.x + cx * cos + cz * sin, "z": c.y - cx * sin + cz * cos, "inside": cx == lx && cz == lz };
}

/**
 * Terreno acima da linha de tiro entre o alvo e a origem (trincheira, cratera, crista).
 */
function IsTerrainCover(pos, source, dist)
{
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	if (!cmpTerrain)
		return false;
	const h0 = cmpTerrain.GetGroundLevel(pos.x, pos.y);
	const hs = cmpTerrain.GetGroundLevel(source.x, source.z);
	// do peito do alvo (1 m) à arma do atirador (1,5 m); o estilhaço vem do chão
	const from = h0 + 1.0, to = hs + (source.splash ? 0.5 : 1.5);
	const ux = (source.x - pos.x) / dist, uz = (source.z - pos.y) / dist;
	for (const s of [1.5, 2.5, 3.5, 5, 7])
	{
		if (s >= dist - 1)
			break;
		const ground = cmpTerrain.GetGroundLevel(pos.x + ux * s, pos.y + uz * s);
		if (ground > from + (to - from) * (s / dist) - 0.2)
			return true;
	}
	return false;
}

/**
 * Obstáculos (prédios, muros, destroços, trincheiras) cuja pegada fica a até
 * g_Cover.hug de pos. Unidades e o que não tem obstrução não contam, nem
 * fundações (trincheira ainda sendo cavada).
 */
function GetCoverObstaclesAround(pos, exclude)
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const players = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetAllPlayers();
	const result = [];
	for (const ent of cmpRangeManager.ExecuteQueryAroundPos(pos, 0, g_Cover.hug, players, IID_Footprint, true))
	{
		if (exclude.indexOf(ent) != -1 || Engine.QueryInterface(ent, IID_UnitAI) ||
		    !Engine.QueryInterface(ent, IID_Obstruction) || Engine.QueryInterface(ent, IID_Foundation))
			continue;
		const closest = GetFootprintClosestPoint(ent, pos);
		if (!closest)
			continue;
		const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
		result.push({
			"ent": ent,
			"closest": closest,
			"trench": !!cmpIdentity && cmpIdentity.HasClass("Trench"),
			"height": GetCoverObstacleHeight(ent)
		});
	}
	return result;
}

function GetCoverMultiplier(target, data)
{
	// tiros e estilhaços ("Ranged" e "Ranged.Splash"); corpo a corpo não
	if (data.type != "Ranged" && data.type != "Ranged.Splash")
		return 1;
	const cmpIdentity = Engine.QueryInterface(target, IID_Identity);
	if (!cmpIdentity || !cmpIdentity.HasClass("Infantry"))
		return 1;
	const source = GetAttackSourcePoint(target, data);
	if (!source)
		return 1;
	const pos = Engine.QueryInterface(target, IID_Position).GetPosition2D();
	const dx = source.x - pos.x, dz = source.z - pos.y;
	const dist = Math.sqrt(dx * dx + dz * dz);
	if (dist < (source.splash ? 1.5 : g_Cover.minDistance))
		return 1;
	const ux = dx / dist, uz = dz / dist;

	let best = 1;
	if (IsTerrainCover(pos, source, dist))
		best = g_Cover.trench;

	if (best > g_Cover.trench)
		for (const o of GetCoverObstaclesAround(pos, [target, data.attacker]))
		{
			// dentro da trincheira construída: protegido de qualquer lado
			if (o.closest.inside)
			{
				if (o.trench)
					best = Math.min(best, g_Cover.trench);
				continue;
			}
			if (o.height < g_Cover.lightHeight)
				continue;
			const value = o.height >= g_Cover.heavyHeight ? g_Cover.heavy : g_Cover.light;
			if (value >= best)
				continue;
			const cx = o.closest.x - pos.x, cz = o.closest.z - pos.y;
			const gap = Math.sqrt(cx * cx + cz * cz);
			if (gap < 1e-3)
				continue;
			// a parede tem de estar do lado do atirador, e o atirador do outro lado dela
			if ((cx * ux + cz * uz) / gap < g_Cover.facing || dist < gap + 2)
				continue;
			best = value;
		}

	if (best < 1)
	{
		const cmpTactics = GetBattalionTacticsOf(target);
		if (cmpTactics && cmpTactics.posture == "cover")
			best *= g_Cover.posture;
	}
	return best;
}

/**
 * Estado de cobertura para o aviso na tela (CoverTracker): "full" dentro de
 * trincheira ou cratera (terreno 1 m acima em 4 ou mais de 8 direções),
 * "partial" encostado em parede, barricada ou crista (2 ou 3 direções), ou "".
 */
var g_CoverDirs = [0, 1, 2, 3, 4, 5, 6, 7].map(i => [Math.sin(i * Math.PI / 4), Math.cos(i * Math.PI / 4)]);
function GetCoverState(ent)
{
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld())
		return "";
	const pos = cmpPosition.GetPosition2D();
	let partial = false;
	for (const o of GetCoverObstaclesAround(pos, [ent]))
	{
		if (o.closest.inside && o.trench)
			return "full";
		if (!o.closest.inside && o.height >= g_Cover.lightHeight)
			partial = true;
	}
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	if (cmpTerrain)
	{
		const h = cmpTerrain.GetGroundLevel(pos.x, pos.y) + 1.0;
		let n = 0;
		for (const [sx, sz] of g_CoverDirs)
			if (cmpTerrain.GetGroundLevel(pos.x + sx * 3, pos.y + sz * 3) >= h ||
			    cmpTerrain.GetGroundLevel(pos.x + sx * 5, pos.y + sz * 5) >= h)
				++n;
		if (n >= 4)
			return "full";
		if (n >= 2)
			partial = true;
	}
	return partial ? "partial" : "";
}

/** BattalionTactics do líder do esquadrão (ou do próprio líder). */
function GetBattalionTacticsOf(ent)
{
	const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
	const leader = cmpMember && cmpMember.GetLeader ? cmpMember.GetLeader() : ent;
	return Engine.QueryInterface(leader, IID_BattalionTactics);
}

Engine.RegisterGlobal("GetDirectionalArmorMultiplier", GetDirectionalArmorMultiplier);
Engine.RegisterGlobal("GetDirectionalArmorSide", GetDirectionalArmorSide);
Engine.RegisterGlobal("GetCoverMultiplier", GetCoverMultiplier);
Engine.RegisterGlobal("GetCoverState", GetCoverState);
