/**
 * Campo de batalha do Modo FPS do warhr.
 *
 * O terreno sai daqui; as estruturas, tropas e o avatar são criados pela
 * simulação no início (simulation/components/FpsMission.js), nas posições de
 * simulation/data/w40k/missions.json — as mesmas lidas aqui para
 * aplainar e limpar os lugares das construções.
 */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

/** Raio (em metros) que cada estrutura precisa de chão plano e limpo. */
const STRUCTURE_RADIUS = {
	"fortress": 30, "reactor": 13, "comms": 14, "forge": 17, "bunker": 13, "gun_nest": 9, "sentry": 9,
	"ruin_barracks": 21, "ruin_storehouse": 18, "ruin_hall": 27, "monument": 7
};

export function* generateMap(mapSettings)
{
	const missions = Engine.ReadJSONFile("simulation/data/w40k/missions.json").Missions;
	const opts = mapSettings.W40k || {};
	const mission = missions.find(m => m.id == opts.mission) || missions[0];
	const races = Engine.ReadJSONFile("simulation/data/w40k/game.json").Races;
	const enemyRadius = (races[opts.enemy] || races.orks).structureRadius || {};

	setBiome("w40k/" + (mission.biome || "ash"));
	setSkySet(mission.biome == "ruins" ? "overcast" : mission.biome == "industrial" ? "fog" : "stormy");
	setSunRotation(-0.6);
	setSunElevation(0.42);

	const T = g_Terrains;
	const D = g_Decoratives;
	const heightLand = 10;
	globalThis.g_Map = new RandomMap(heightLand, T.mainTerrain);
	const mapSize = g_Map.getSize();
	const center = g_Map.getCenter();
	const tiles = p => new Vector2D(p[0] * mapSize, p[1] * mapSize);
	const metersToTiles = m => m / 4;

	const clClear = g_Map.createTileClass();
	const clRoad = g_Map.createTileClass();
	const clHill = g_Map.createTileClass();
	const clCrater = g_Map.createTileClass();
	const clDecor = g_Map.createTileClass();
	const clEdge = g_Map.createTileClass();
	const clTrench = g_Map.createTileClass();

	// --- borda: serras de rocha queimada fecham o campo de batalha ---------
	g_Map.log("Bordas");
	createArea(
		new MapBoundsPlacer(),
		[new SmoothElevationPainter(ELEVATION_MODIFY, 0, 1)]);
	for (let i = 0; i < 4 * Math.floor(mapSize / 12); ++i)
	{
		const t = i / (4 * Math.floor(mapSize / 12));
		const side = Math.floor(t * 4);
		const u = (t * 4) % 1;
		const edge = [
			new Vector2D(u * mapSize, 2), new Vector2D(mapSize - 2, u * mapSize),
			new Vector2D((1 - u) * mapSize, mapSize - 2), new Vector2D(2, (1 - u) * mapSize)][side];
		createArea(
			new ClumpPlacer(diskArea(randFloat(7, 12)), 0.7, 0.2, 0, edge),
			[new LayeredPainter([T.cliff, T.tier2Terrain], [2]),
				new SmoothElevationPainter(ELEVATION_MODIFY, randFloat(14, 26), 6),
				new TileClassPainter(clEdge)]);
	}
	yield 15;

	// --- relevo suave: colinas e depressões ---------------------------------
	g_Map.log("Colinas");
	createAreas(
		new ChainPlacer(2, Math.floor(scaleByMapSize(4, 8)), Math.floor(scaleByMapSize(8, 20)), 0.5),
		[new LayeredPainter([T.tier2Terrain, T.tier1Terrain], [3]),
			new SmoothElevationPainter(ELEVATION_MODIFY, 5, 8),
			new TileClassPainter(clHill)],
		avoidClasses(clEdge, 4, clHill, 6),
		scaleByMapSize(8, 30));
	yield 25;

	// --- estrada em ruínas do ponto de partida até o fundo do mapa ----------
	g_Map.log("Estrada");
	const start = tiles(mission.start);
	const far = mission.phases.some(p => p.type == "endless") ? tiles([0.5, 0.1]) : tiles([0.9, mission.start[1]]);
	createArea(
		new PathPlacer(start, far, 5, 0.4, 3, 0.2, 0.05),
		[new LayeredPainter([T.roadWild, T.road], [2]), new TileClassPainter(clRoad)]);
	if (mission.phases.some(p => p.type == "endless"))
		createArea(
			new PathPlacer(tiles([0.1, 0.5]), tiles([0.9, 0.5]), 5, 0.4, 3, 0.2, 0.05),
			[new LayeredPainter([T.roadWild, T.road], [2]), new TileClassPainter(clRoad)]);

	// --- trincheiras diante das linhas de casamatas -------------------------
	const lines = {};
	for (const s of mission.structures || [])
		if (s.t == "bunker" || s.t == "gun_nest")
		{
			const key = Math.round(s.pos[0] * 20);
			(lines[key] = lines[key] || []).push(s.pos);
		}
	for (const key in lines)
	{
		const pts = lines[key];
		if (pts.length < 2)
			continue;
		const x = Math.min(...pts.map(p => p[0])) - 0.04;
		const z0 = Math.min(...pts.map(p => p[1])) - 0.06, z1 = Math.max(...pts.map(p => p[1])) + 0.06;
		createArea(
			new PathPlacer(tiles([x, z0]), tiles([x, z1]), 2.2, 0.15, 2, 0.1, 0),
			[new TerrainPainter(T.crater), new SmoothElevationPainter(ELEVATION_MODIFY, -2.2, 1.5), new TileClassPainter(clTrench)],
			avoidClasses(clRoad, 2));
	}
	yield 35;

	// --- clareiras planas para as construções e para a chegada --------------
	g_Map.log("Clareiras");
	const flatten = (pos, radiusMeters, terrain) => {
		const r = metersToTiles(radiusMeters);
		const h = g_Map.getHeight(pos.clone().round());
		createArea(
			new DiskPlacer(r, pos),
			[new LayeredPainter([T.tier1Terrain, terrain], [2]),
				new SmoothElevationPainter(ELEVATION_SET, h, Math.max(2, r * 0.5)),
				new TileClassPainter(clClear)]);
	};
	for (const s of mission.structures || [])
		flatten(tiles(s.pos), Math.max(STRUCTURE_RADIUS[s.t] || 12, enemyRadius[s.t] || 0), s.owner === 0 ? T.roadWild : T.pavement);
	flatten(start, 30, T.roadWild);
	for (const g of mission.garrison || [])
		createArea(new DiskPlacer(metersToTiles(14), tiles(g.pos)), [new TileClassPainter(clClear)]);
	for (const phase of mission.phases)
	{
		for (const from of (phase.waves && phase.waves.from) || [])
			createArea(new DiskPlacer(metersToTiles(18), tiles(from)), [new TerrainPainter(T.roadWild), new TileClassPainter(clClear)]);
		for (const sp of phase.spawn || [])
			createArea(new DiskPlacer(metersToTiles(16), tiles(sp.pos)), [new TileClassPainter(clClear)]);
		if (phase.pos)
			createArea(new DiskPlacer(metersToTiles(phase.radius || 20), tiles(phase.pos)), [new TerrainPainter(T.pavement), new TileClassPainter(clClear)]);
	}
	yield 50;

	// --- crateras de artilharia --------------------------------------------
	g_Map.log("Crateras");
	createAreas(
		new ClumpPlacer(diskArea(3), 0.95, 0.6, 0),
		[new LayeredPainter([T.tier1Terrain, T.crater], [1]),
			new SmoothElevationPainter(ELEVATION_MODIFY, -2.5, 2),
			new TileClassPainter(clCrater)],
		avoidClasses(clClear, 2, clRoad, 1, clEdge, 2, clCrater, 3),
		scaleByMapSize(40, 160));
	createAreas(
		new ClumpPlacer(diskArea(1.6), 0.95, 0.6, 0),
		[new TerrainPainter(T.crater), new SmoothElevationPainter(ELEVATION_MODIFY, -1.2, 1), new TileClassPainter(clCrater)],
		avoidClasses(clClear, 1, clEdge, 2, clCrater, 1),
		scaleByMapSize(80, 300));
	yield 65;

	// --- destroços, rochas, árvores mortas e fumaça --------------------------
	g_Map.log("Destro\u00e7os");
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.wreck, 1, 1, 0, 1)], true, clDecor),
		0, avoidClasses(clClear, 3, clRoad, 1, clEdge, 2, clDecor, 12), scaleByMapSize(6, 18), 30);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.wreck2, 1, 1, 0, 1)], true, clDecor),
		0, avoidClasses(clClear, 3, clRoad, 1, clEdge, 2, clDecor, 12), scaleByMapSize(3, 10), 30);
	createObjectGroups(
		new SimpleGroup([new SimpleObject("rubble/rubble_stone_6x6", 1, 1, 0, 1), new SimpleObject("rubble/rubble_stone_4x4", 0, 2, 2, 5)], true, clDecor),
		0, avoidClasses(clClear, 2, clRoad, 1, clEdge, 1, clDecor, 6), scaleByMapSize(12, 50), 20);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.rockLarge, 1, 2, 0, 2), new SimpleObject(D.rockMedium, 1, 3, 1, 4)], true, clDecor),
		0, avoidClasses(clClear, 2, clRoad, 1, clDecor, 4), scaleByMapSize(30, 120), 20);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.boulder, 1, 1, 0, 1)], true, clDecor),
		0, [stayClasses(clEdge, 1), avoidClasses(clDecor, 3)], scaleByMapSize(30, 120), 20);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(g_Gaia.tree1, 1, 2, 0, 3), new SimpleObject(g_Gaia.tree2, 0, 3, 1, 4)], true, clDecor),
		0, avoidClasses(clClear, 2, clRoad, 1, clDecor, 5), scaleByMapSize(25, 90), 20);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.bush, 2, 4, 0, 2)], true),
		0, avoidClasses(clClear, 1, clRoad, 0), scaleByMapSize(40, 160), 10);
	createObjectGroups(
		new SimpleGroup([new SimpleObject(D.smoke, 1, 1, 0, 1)], true, clDecor),
		0, [stayClasses(clCrater, 0), avoidClasses(clClear, 4, clDecor, 20)], scaleByMapSize(5, 16), 30);
	yield 90;

	return g_Map;
}
