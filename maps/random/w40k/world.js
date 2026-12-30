/**
 * Gerador comum dos mundos do 40k (maps/random/w40k_*.json): cada mapa passa
 * um tema (maps/random/w40k/<mapa>.js) e este arquivo monta o relevo, as
 * bases e a decoração. Os pontos estratégicos não saem daqui: a simulação os
 * espalha no começo da partida (simulation/components/DowStrategicPoints.js).
 *
 * Tema (todos os campos são opcionais, menos biome):
 *   biome       bioma de maps/random/rmbiome/ (ex. "warhr/ash")
 *   sky, sun    céu e [rotação, elevação] do sol
 *   relief      [colinas, altura] e mountains [quantas, altura mín., altura máx.]
 *   craters     [grandes, pequenas] (em mapa médio)
 *   trenches    trincheiras cruzando o meio do mapa
 *   lakes       [quantos, profundidade, terreno da margem]
 *   hive        quarteirões em ruínas (colmeia): tamanho do bloco em tiles
 *   roads       estradas de cada base até o centro
 *   forests     { trees: [...], floor, count: [mín, máx], size }
 *   decor       [{ t, count: [mín, máx], group: [mín, máx], spread, where }]
 *               where: "any" (padrão), "crater", "edge", "hive", "open"
 */
export function* generateWorld(mapSettings, theme)
{
	setBiome(theme.biome);
	if (theme.sky)
		setSkySet(theme.sky);
	if (theme.sun)
	{
		setSunRotation(theme.sun[0]);
		setSunElevation(theme.sun[1]);
	}

	const T = g_Terrains;
	const heightLand = 4;
	globalThis.g_Map = new RandomMap(heightLand, T.mainTerrain);
	const numPlayers = getNumPlayers();
	const mapSize = g_Map.getSize();
	const center = g_Map.getCenter();
	const scale = (a, b) => Math.round(scaleByMapSize(a, b));

	const clPlayer = g_Map.createTileClass();
	const clBase = g_Map.createTileClass();
	const clHill = g_Map.createTileClass();
	const clMountain = g_Map.createTileClass();
	const clCrater = g_Map.createTileClass();
	const clWater = g_Map.createTileClass();
	const clRoad = g_Map.createTileClass();
	const clHive = g_Map.createTileClass();
	const clForest = g_Map.createTileClass();
	const clDecor = g_Map.createTileClass();
	// manchas de terreno: classe própria (antes usavam clDecor, e o "gap" das
	// peças grandes não achava lugar no mapa)
	const clPatch = g_Map.createTileClass();
	const clEdge = g_Map.createTileClass();

	// --- bases ---------------------------------------------------------------
	const placement = playerPlacementByPattern(
		mapSettings.PlayerPlacement || "circle",
		fractionToTiles(theme.playerDistance || 0.36),
		fractionToTiles(0.1),
		randomAngle(),
		undefined);
	const playerIDs = placement.playerIDs;
	const playerPosition = placement.playerPosition;
	for (let i = 0; i < numPlayers; ++i)
	{
		const position = playerPosition[i];
		// Clareira plana e pavimentada para o QG e as primeiras obras.
		createArea(
			new ClumpPlacer(diskArea(scaleByMapSize(16, 22)), 0.8, 0.3, Infinity, position),
			[new LayeredPainter([T.roadWild, T.road], [3]),
				new SmoothElevationPainter(ELEVATION_SET, heightLand, 6),
				new TileClassPainter(clBase)]);
		createArea(new DiskPlacer(scaleByMapSize(26, 32), position), new TileClassPainter(clPlayer));
		if (!g_MapSettings.Nomad)
			placeStartingEntities(position, playerIDs[i], getStartingEntities(playerIDs[i]), 9, BUILDING_ORIENTATION);
	}
	yield 15;

	// --- borda (mapas quadrados): serras fecham o campo de batalha -----------
	if (!g_MapSettings.CircularMap)
	{
		const steps = 4 * Math.floor(mapSize / 10);
		for (let i = 0; i < steps; ++i)
		{
			const t = i / steps;
			const side = Math.floor(t * 4);
			const u = (t * 4) % 1;
			const edge = [
				new Vector2D(u * mapSize, 2), new Vector2D(mapSize - 2, u * mapSize),
				new Vector2D((1 - u) * mapSize, mapSize - 2), new Vector2D(2, (1 - u) * mapSize)][side];
			createArea(
				new ClumpPlacer(diskArea(randFloat(5, 9)), 0.7, 0.2, Infinity, edge),
				[new LayeredPainter([T.cliff, T.tier2Terrain], [2]),
					new SmoothElevationPainter(ELEVATION_MODIFY, randFloat(10, 20), 5),
					new TileClassPainter(clEdge)],
				avoidClasses(clPlayer, 4));
		}
	}

	// --- relevo ----------------------------------------------------------------
	g_Map.log("Relevo");
	const [hills, hillHeight] = theme.relief || [scale(6, 24), 5];
	createAreas(
		new ChainPlacer(2, Math.floor(scaleByMapSize(4, 7)), Math.floor(scaleByMapSize(8, 18)), 0.5),
		[new LayeredPainter([T.tier2Terrain, T.tier1Terrain], [3]),
			new SmoothElevationPainter(ELEVATION_MODIFY, hillHeight, 8),
			new TileClassPainter(clHill)],
		avoidClasses(clPlayer, 6, clEdge, 2, clHill, 6),
		hills);
	if (theme.mountains)
	{
		const [count, low, high] = theme.mountains;
		createAreas(
			new ChainPlacer(1, Math.floor(scaleByMapSize(3, 5)), Math.floor(scaleByMapSize(5, 12)), 0.4),
			[new LayeredPainter([T.cliff, T.tier2Terrain], [2]),
				new SmoothElevationPainter(ELEVATION_MODIFY, randFloat(low, high), 4),
				new TileClassPainter(clMountain)],
			avoidClasses(clPlayer, 12, clEdge, 2, clMountain, 14),
			scale(count, count * 3));
	}
	yield 30;

	// --- lagos (gelo, pântano, lava fria) ---------------------------------------
	if (theme.lakes)
	{
		const [count, depth, shore] = theme.lakes;
		createAreas(
			new ChainPlacer(2, Math.floor(scaleByMapSize(4, 6)), Math.floor(scaleByMapSize(10, 20)), 0.6),
			[new LayeredPainter([shore || T.tier1Terrain, T.water || T.tier1Terrain], [2]),
				new SmoothElevationPainter(ELEVATION_SET, depth, 4),
				new TileClassPainter(clWater)],
			avoidClasses(clPlayer, 14, clMountain, 4, clEdge, 4, clWater, 18),
			scale(count, count * 3));
	}

	// --- estradas ----------------------------------------------------------------
	if (theme.roads)
	{
		g_Map.log("Estradas");
		for (let i = 0; i < numPlayers; ++i)
			createArea(
				new PathPlacer(playerPosition[i], center, 3, 0.4, 3, 0.2, 0.05),
				[new LayeredPainter([T.roadWild, T.road], [1]), new TileClassPainter(clRoad)],
				avoidClasses(clWater, 2, clMountain, 2));
	}

	// --- colmeia: quarteirões em ruínas -----------------------------------------
	if (theme.hive)
	{
		g_Map.log("Colmeia");
		const block = theme.hive;
		for (let x = block; x < mapSize - block; x += block)
			for (let z = block; z < mapSize - block; z += block)
			{
				const position = new Vector2D(x + randFloat(-2, 2), z + randFloat(-2, 2));
				if (g_MapSettings.CircularMap && position.distanceTo(center) > mapSize / 2 - block)
					continue;
				if (randBool(0.25))
					continue;
				const half = block / 2 - 3;
				createArea(
					new RectPlacer(position.clone().sub(new Vector2D(half, half)), position.clone().add(new Vector2D(half, half))),
					[new TerrainPainter(T.pavement || T.road), new TileClassPainter(clHive)],
					avoidClasses(clPlayer, 2, clRoad, 1, clWater, 1));
			}
	}
	yield 45;

	// --- crateras e trincheiras --------------------------------------------------
	if (theme.craters)
	{
		g_Map.log("Crateras");
		const [big, small] = theme.craters;
		createAreas(
			new ClumpPlacer(diskArea(scaleByMapSize(3, 5)), 0.95, 0.6, Infinity),
			[new LayeredPainter([T.tier1Terrain, T.crater], [1]),
				new SmoothElevationPainter(ELEVATION_MODIFY, -3, 2),
				new TileClassPainter(clCrater)],
			avoidClasses(clPlayer, 4, clRoad, 1, clEdge, 2, clCrater, 3, clWater, 2),
			scale(big / 4, big));
		createAreas(
			new ClumpPlacer(diskArea(1.6), 0.95, 0.6, Infinity),
			[new TerrainPainter(T.crater), new SmoothElevationPainter(ELEVATION_MODIFY, -1.2, 1), new TileClassPainter(clCrater)],
			avoidClasses(clBase, 1, clEdge, 2, clCrater, 1, clWater, 1),
			scale(small / 4, small));
	}
	if (theme.trenches)
	{
		g_Map.log("Trincheiras");
		for (let i = 0; i < Math.max(2, numPlayers); ++i)
		{
			const angle = 2 * Math.PI * (i + 0.5) / Math.max(2, numPlayers) + (placement.startAngle ?? 0);
			const mid = Vector2D.add(center, new Vector2D(fractionToTiles(0.2), 0).rotate(-angle));
			const along = new Vector2D(fractionToTiles(0.08), 0).rotate(-angle - Math.PI / 2);
			createArea(
				new PathPlacer(Vector2D.sub(mid, along), Vector2D.add(mid, along), 2.2, 0.2, 2, 0.1, 0),
				[new TerrainPainter(T.crater), new SmoothElevationPainter(ELEVATION_MODIFY, -2.2, 1.5), new TileClassPainter(clCrater)],
				avoidClasses(clPlayer, 6, clRoad, 2, clWater, 2));
		}
	}
	yield 55;

	// --- manchas de terreno --------------------------------------------------------
	createLayeredPatches(
		[scaleByMapSize(3, 6), scaleByMapSize(5, 10), scaleByMapSize(8, 18)],
		[[T.mainTerrain, T.tier1Terrain], [T.tier1Terrain, T.tier2Terrain], [T.tier2Terrain, T.tier3Terrain || T.tier1Terrain]],
		[1, 1],
		avoidClasses(clBase, 4, clHill, 0, clWater, 2, clRoad, 1, clHive, 0, clCrater, 1),
		scale(15, 45),
		clPatch);
	yield 65;

	// --- florestas ------------------------------------------------------------------
	if (theme.forests)
	{
		g_Map.log("Florestas");
		const f = theme.forests;
		const floor = f.floor || T.forestFloor1 || T.tier1Terrain;
		const pattern = f.trees.map(tree => floor + TERRAIN_SEPARATOR + tree).concat([floor]);
		createAreas(
			new ChainPlacer(1, Math.floor(scaleByMapSize(3, 5)), Math.floor(scaleByMapSize(f.size || 18, (f.size || 18) * 2.5)), 0.5),
			[new LayeredPainter([floor, pattern], [2]), new TileClassPainter(clForest)],
			avoidClasses(clPlayer, 10, clForest, f.gap || 12, clMountain, 1, clWater, 2, clRoad, 1, clHive, 1, clEdge, 1),
			scale(f.count[0], f.count[1]));
		createObjectGroups(
			new SimpleGroup([new SimpleObject(pickRandom(f.trees), 1, 1, 0, 1)], true, clForest),
			0, avoidClasses(clPlayer, 8, clForest, 3, clMountain, 1, clWater, 1, clRoad, 1, clHive, 0),
			scale(f.count[0] * 3, f.count[1] * 3), 20);
	}
	yield 75;

	// --- decoração: destroços, ruínas, monumentos, rochas ---------------------------
	g_Map.log("Decora\u00e7\u00e3o");
	const where = {
		"any": [],
		"crater": [stayClasses(clCrater, 0)],
		"edge": [stayClasses(clEdge, 0)],
		"hive": [stayClasses(clHive, 1)],
		"mountain": [stayClasses(clMountain, 1)],
		"water": [stayClasses(clWater, 1)],
		"open": [avoidClasses(clHill, 0, clCrater, 1)]
	};
	for (const d of theme.decor || [])
	{
		const group = d.group || [1, 1];
		const big = !d.t.startsWith("actor|");
		createObjectGroups(
			new SimpleGroup([new SimpleObject(d.t, group[0], group[1], 0, d.spread || 2)], true, big ? clDecor : undefined),
			0,
			[avoidClasses(clPlayer, d.avoidPlayer ?? (big ? 14 : 6), clRoad, big ? 2 : 0, clWater, d.where == "water" ? 0 : 1,
				clDecor, d.gap ?? (big ? 8 : 0), clBase, 2)].concat(where[d.where || "any"]),
			scale(d.count[0], d.count[1]),
			50);
	}
	yield 90;

	placePlayersNomad(clPlayer, avoidClasses(clForest, 1, clMountain, 4, clWater, 4, clDecor, 2));
	return g_Map;
}
