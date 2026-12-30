/**
 * Cidade Colmeia (Hive City): mapa de cidade planejada, montado da planta tática
 * do usuário (refs/hive/atlas/). A planta (ruas, zonas, bases, pontos, marcos e
 * o estilo de cada faixa da cidade) vem de hive_city_plan.json, gravado por
 * tools/dow/gen_hive.py; aqui ela vira terreno e entidades no tamanho do mapa.
 *
 *  - avenida principal leste-oeste com os cinco pontos estratégicos;
 *  - duas avenidas norte-sul com portais nas entradas do pátio e do distrito;
 *  - pátio ferroviário ao norte (trilhos, vagões, guaritas), praça central com a
 *    estátua e distrito industrial ao sul (bombas, reatores, cogitadores);
 *  - quarteirões com fachadas viradas para as ruas e becos entre os prédios;
 *  - cinturão de ruínas na borda.
 *
 * Coordenadas da planta: frações do mapa, x para leste, y para o sul (como no
 * desenho); no mapa z = (1 - y). Giro: 0 = frente para o norte (+z).
 */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

export function* generateMap(mapSettings)
{
	setBiome("warhr/hive");
	const P = Engine.ReadJSONFile("maps/random/w40k/hive_city_plan.json");
	const heightLand = 10;
	globalThis.g_Map = new RandomMap(heightLand, "warhr_hive_soot");
	const S = g_Map.getSize();
	const numPlayers = getNumPlayers();

	const clRoad = g_Map.createTileClass();      // ruas, zonas, bases: nada de prédio aqui
	const clBuilt = g_Map.createTileClass();     // pegadas dos prédios (com beco)
	const clKeep = g_Map.createTileClass();      // em volta dos pontos e marcos
	const clBase = g_Map.createTileClass();
	const clBorder = g_Map.createTileClass();

	const at = (x, y) => new Vector2D(x * S, (1 - y) * S);
	const rad = deg => deg * Math.PI / 180;
	const rect = (x0, z0, x1, z1) => new RectPlacer(new Vector2D(Math.min(x0, x1), Math.min(z0, z1)), new Vector2D(Math.max(x0, x1), Math.max(z0, z1)));
	const paint = (placer, terrain, cls) => createArea(placer, [new TerrainPainter(terrain)].concat(cls ? [new TileClassPainter(cls)] : []));
	const fp = t => P.catalog[t] || P.catalog[P.prefix + t];
	const tpl = t => t.startsWith("gaia/") ? t : P.prefix + t;

	// --- borda: cinturão de ruínas, mais alto e irregular ------------------------
	g_Map.log("Borda");
	const border = P.border * S;
	for (const [a, b] of [[[0, 0], [S, border]], [[0, S - border], [S, S]], [[0, 0], [border, S]], [[S - border, 0], [S, S]]])
		createArea(rect(a[0], a[1], b[0], b[1]), [new TerrainPainter("warhr_hive_soot"), new TileClassPainter(clBorder)]);
	const steps = 4 * Math.floor(S / 8);
	for (let i = 0; i < steps; ++i)
	{
		const t = i / steps, side = Math.floor(t * 4), u = (t * 4) % 1;
		const edge = [new Vector2D(u * S, 2), new Vector2D(S - 2, u * S), new Vector2D((1 - u) * S, S - 2), new Vector2D(2, (1 - u) * S)][side];
		createArea(new ClumpPlacer(diskArea(randFloat(4, 8)), 0.7, 0.2, Infinity, edge),
			[new SmoothElevationPainter(ELEVATION_MODIFY, randFloat(3, 9), 4), new TileClassPainter(clBorder)]);
	}
	yield 10;

	// --- zonas e ruas -------------------------------------------------------------
	g_Map.log("Ruas");
	for (const [terrain, x0, y0, x1, y1] of P.zones)
		paint(rect(x0 * S, (1 - y0) * S, x1 * S, (1 - y1) * S), terrain, clRoad);
	for (const [terrain, axis, pos, a, b, width] of P.roads)
	{
		const half = width / 2;
		// calçada de pedra gótica de um tile em volta, a pista por cima
		const box = (h) => axis == "x" ?
			rect(a * S, (1 - pos) * S - h, b * S, (1 - pos) * S + h) :
			rect(pos * S - h, (1 - a) * S, pos * S + h, (1 - b) * S);
		paint(box(half + 1), "warhr_hive_gothic", clRoad);
		paint(box(half), terrain, clRoad);
	}
	// a praça por cima das ruas (é a mesma pedra das calçadas)
	for (const [terrain, x0, y0, x1, y1, kind] of P.zones)
		if (kind == "plaza")
			paint(rect(x0 * S, (1 - y0) * S, x1 * S, (1 - y1) * S), terrain, clRoad);
	// trilhos do pátio
	for (const y of P.rails.y)
		paint(rect(P.rails.from * S, (1 - y) * S - P.rails.width / 2, P.rails.to * S, (1 - y) * S + P.rails.width / 2), "warhr_hive_grate_ew", clRoad);
	yield 25;

	// --- bases ---------------------------------------------------------------------
	g_Map.log("Bases");
	const [playerIDs] = [sortAllPlayers()];
	const slots = P.bases.slice(0, Math.max(numPlayers, 4));
	// dois jogadores: cantos opostos (A1 contra B2)
	const order = numPlayers == 2 ? [0, 3] : numPlayers == 3 ? [0, 1, 2] : slots.map((_, i) => i);
	const playerPosition = [];
	for (let i = 0; i < numPlayers; ++i)
	{
		const [x, y] = P.bases[order[i] ?? i];
		const pos = at(x, y);
		playerPosition.push(pos);
		const r = P.baseRadius;
		paint(rect(pos.x - r - 1, pos.y - r - 1, pos.x + r + 1, pos.y + r + 1), "warhr_hive_gothic", clRoad);
		paint(rect(pos.x - r, pos.y - r, pos.x + r, pos.y + r), "warhr_hive_metal", clRoad);
		createArea(new DiskPlacer(r + 6, pos), new TileClassPainter(clBase));
		createArea(rect(pos.x - r, pos.y - r, pos.x + r, pos.y + r), new SmoothElevationPainter(ELEVATION_SET, heightLand, 4));
		if (!g_MapSettings.Nomad)
			placeStartingEntities(pos, playerIDs[i], getStartingEntities(playerIDs[i]), 9, BUILDING_ORIENTATION);
	}
	yield 35;

	// --- pontos estratégicos e marcos -----------------------------------------------
	g_Map.log("Pontos");
	// o rmgen conta o ângulo a partir do leste; a planta, a partir do norte
	const place = (t, pos, angle) => g_Map.placeEntityAnywhere(tpl(t), 0, pos, Math.PI / 2 - angle);
	for (const [x, y] of P.points)
	{
		const pos = at(x, y);
		g_Map.placeEntityAnywhere("special/dow/strategic_point", 0, pos, 0);
		createArea(new DiskPlacer(7, pos), new TileClassPainter(clKeep));
		// cobertura: duas barricadas de sacos de areia e duas barreiras
		for (const k of [0, 1, 2, 3])
		{
			const a = k * Math.PI / 2 + Math.PI / 4;
			place(k % 2 ? "hive_barrier" : "hive_sandbags", Vector2D.add(pos, new Vector2D(4.2, 0).rotate(-a)), a + Math.PI / 2);
		}
	}
	for (const [t, x, y, deg] of P.landmarks)
	{
		const pos = at(x, y);
		place(t, pos, rad(deg));
		const [w, d] = fp(t);
		createArea(rect(pos.x - w / 8 - 1, pos.y - d / 8 - 1, pos.x + w / 8 + 1, pos.y + d / 8 + 1), new TileClassPainter(clKeep));
		if (t == "hive_gate")
			// lanternas nos pilares, dos dois lados
			for (const side of [-1, 1])
				for (const face of [-1, 1])
					place("hive_lantern", Vector2D.add(pos, new Vector2D(side * 2.3, face * (d / 8 + 0.4))), face > 0 ? 0 : Math.PI);
		if (t == "hive_statue")
		{
			// postes em volta da estátua e guaritas nos cantos da praça
			for (let k = 0; k < 6; ++k)
				place("hive_streetlamp", Vector2D.add(pos, new Vector2D(5.5, 0).rotate(k * Math.PI / 3)), k * Math.PI / 3);
		}
	}
	for (const [t, x0, y0, x1, y1, kind] of P.zones)
		if (kind == "plaza")
			for (const [x, y] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]])
			{
				const pos = at(x + (x < 0.5 ? 0.02 : -0.02), y + (y < 0.5 ? 0.02 : -0.02));
				place("hive_kiosk", pos, Math.atan2(S / 2 - pos.x, S / 2 - pos.y));
			}
	yield 45;

	// --- postes ao longo da avenida principal ---------------------------------------
	const main = P.roads[0];
	for (let x = main[3] * S + 6; x < main[4] * S - 6; x += 9)
		for (const side of [-1, 1])
		{
			const pos = new Vector2D(x, (1 - main[2]) * S + side * (main[5] / 2 + 0.3));
			if (!clKeep.has(pos.clone().round()) && !clBase.has(pos.clone().round()))
				place("hive_streetlamp", pos, side > 0 ? Math.PI : 0);
		}

	// --- pátio ferroviário: composições nos trilhos -------------------------------------
	g_Map.log("P\u00e1tio");
	for (const y of P.rails.y)
	{
		let x = P.rails.from * S + randFloat(2, 8);
		while (x < P.rails.to * S - 6)
		{
			const cars = randIntInclusive(2, 4);
			for (let c = 0; c < cars && x < P.rails.to * S - 6; ++c)
			{
				const flat = randBool(0.4);
				const len = flat ? fp("hive_flatcar")[1] / 4 : fp("hive_boxcar")[0] / 4;
				const pos = new Vector2D(x + len / 2, (1 - y) * S);
				if (!clKeep.countMembersInRadius(pos, len / 2 + 1))
				{
					place(flat ? "hive_flatcar" : "hive_boxcar", pos, flat ? Math.PI / 2 : 0);
					createArea(rect(pos.x - len / 2, pos.y - 2, pos.x + len / 2, pos.y + 2), new TileClassPainter(clKeep));
				}
				x += len + 0.6;
			}
			x += randFloat(8, 16);
		}
	}
	yield 55;

	// --- fachadas: prédios virados para as ruas ---------------------------------------------
	g_Map.log("Quarteir\u00f5es");
	const styleAt = (pos) =>
	{
		const y = 1 - pos.y / S;
		if (clBorder.has(pos.clone().round()))
			return "ruin";
		for (const [y0, y1, style] of P.bands)
			if (y >= y0 && y < y1)
				return style;
		return "ruin";
	};
	// livre: dentro do mapa, sem rua/zona/base/ponto/prédio na pegada
	const free = (cx, cz, hw, hd) =>
	{
		if (cx - hw < 1 || cz - hd < 1 || cx + hw > S - 2 || cz + hd > S - 2)
			return false;
		for (let x = Math.floor(cx - hw); x <= Math.ceil(cx + hw); ++x)
			for (let z = Math.floor(cz - hd); z <= Math.ceil(cz + hd); ++z)
			{
				const p = new Vector2D(x, z);
				if (!g_Map.validTile(p) || clRoad.has(p) || clBuilt.has(p) || clKeep.has(p) || clBase.has(p))
					return false;
			}
		return true;
	};
	const build = (t, cx, cz, hw, hd, angle) =>
	{
		place(t, new Vector2D(cx, cz), angle);
		createArea(rect(cx - hw - 1, cz - hd - 1, cx + hw + 1, cz + hd + 1), new TileClassPainter(clBuilt));
	};
	// cada lado de cada rua e de cada zona: anda pela frente pondo prédios
	const frontages = [];
	for (const [terrain, axis, pos, a, b, width] of P.roads)
		for (const side of [-1, 1])
			frontages.push({ "axis": axis, "line": axis == "x" ? (1 - pos) * S + side * (width / 2 + 1.5) : pos * S + side * (width / 2 + 1.5),
				"from": Math.min(a, b) * S, "to": Math.max(a, b) * S, "side": side });
	for (const [terrain, x0, y0, x1, y1, kind] of P.zones)
	{
		frontages.push({ "axis": "x", "line": (1 - y0) * S + 1.5, "from": x0 * S, "to": x1 * S, "side": 1, "style": kind == "yard" ? "yard" : undefined });
		frontages.push({ "axis": "x", "line": (1 - y1) * S - 1.5, "from": x0 * S, "to": x1 * S, "side": -1, "style": kind == "yard" ? "yard" : undefined });
	}
	for (const f of frontages)
	{
		let u = f.from + randFloat(0, 3);
		while (u < f.to)
		{
			const probe = f.axis == "x" ? new Vector2D(u, f.line + f.side * 4) : new Vector2D(f.line + f.side * 4, u);
			if (!g_Map.validTile(probe.clone().round()))
			{
				u += 3;
				continue;
			}
			const style = f.style || styleAt(probe);
			const t = pickRandom(P.facades[style]);
			const [w, d] = fp(t).map(m => m / 4);
			// frente para a rua: rua ao norte (side +1 em x) -> o prédio olha para o sul
			let cx, cz, hw, hd, angle;
			if (f.axis == "x")
			{
				cx = u + w / 2;
				cz = f.line + f.side * (d / 2 + 0.5);
				hw = w / 2; hd = d / 2;
				angle = f.side > 0 ? Math.PI : 0;
			}
			else
			{
				cz = u + w / 2;
				cx = f.line + f.side * (d / 2 + 0.5);
				hw = d / 2; hd = w / 2;
				angle = f.side > 0 ? -Math.PI / 2 : Math.PI / 2;
			}
			if (free(cx, cz, hw, hd))
			{
				build(t, cx, cz, hw, hd, angle);
				u += w + randFloat(1.5, 3.5);   // beco
			}
			else
				u += 2;
		}
	}
	yield 65;

	// --- miolo dos quarteirões: prédios em grade, com becos e alguns pátios ------------
	g_Map.log("Miolo");
	const cell = P.interior.cell;
	for (let gx = cell / 2; gx < S; gx += cell)
		for (let gz = cell / 2; gz < S; gz += cell)
		{
			if (randBool(P.interior.courtyard))
				continue;
			const pos = new Vector2D(gx + randFloat(-1.5, 1.5), gz + randFloat(-1.5, 1.5));
			const style = styleAt(pos);
			const t = pickRandom(P.interior[style] || P.facades[style]);
			const [w, d] = fp(t).map(m => m / 4);
			const angle = randIntInclusive(0, 3) * Math.PI / 2;
			const [hw, hd] = angle % Math.PI ? [d / 2, w / 2] : [w / 2, d / 2];
			if (free(pos.x, pos.y, hw, hd))
				build(t, pos.x, pos.y, hw, hd, angle);
		}
	yield 70;

	// --- miolo dos quarteirões e a borda: entulho e miudezas -------------------------
	g_Map.log("Miudezas");
	const tries = Math.round(S * S / 70);
	for (let i = 0; i < tries; ++i)
	{
		const pos = new Vector2D(randFloat(2, S - 3), randFloat(2, S - 3));
		const style = styleAt(pos);
		let t = pickRandom(P.clutter[style]);
		// a borda: ruínas grandes também
		if (style == "ruin" && randBool(0.25))
			t = pickRandom(P.facades.ruin);
		const [w, d] = fp(t).map(m => m / 4);
		const angle = randIntInclusive(0, 3) * Math.PI / 2;
		const [hw, hd] = angle % Math.PI ? [d / 2, w / 2] : [w / 2, d / 2];
		if (free(pos.x, pos.y, hw, hd))
			build(t, pos.x, pos.y, hw, hd, angle + randFloat(-0.15, 0.15));
	}
	// pátio e distrito: caixas, barris e cogitadores espalhados (sem pegada de beco)
	for (const [terrain, x0, y0, x1, y1, kind] of P.zones)
	{
		if (kind == "plaza")
			continue;
		const count = Math.round((x1 - x0) * (y1 - y0) * S * S / 90);
		for (let i = 0; i < count; ++i)
		{
			const pos = new Vector2D(randFloat(x0, x1) * S, (1 - randFloat(y0, y1)) * S);
			if (clKeep.countMembersInRadius(pos, 2) || P.rails.y.some(y => kind == "yard" && Math.abs(pos.y - (1 - y) * S) < 3))
				continue;
			// não fecha a rua do distrito
			if (P.roads.some(([t, axis, p, a, b, width]) => axis == "x" && Math.abs(pos.y - (1 - p) * S) < width / 2 + 1 && pos.x > a * S && pos.x < b * S))
				continue;
			const t = pickRandom(P.clutter[kind]);
			place(t, pos, randFloat(0, 2 * Math.PI));
			createArea(new DiskPlacer(1.5, pos), new TileClassPainter(clKeep));
		}
	}
	yield 90;

	placePlayersNomad(clBase, avoidClasses(clBuilt, 2, clBorder, 2));
	return g_Map;
}
