/**
 * Mapas urbanos de planta fixa, em vários níveis: Praça da Ascensão
 * (ascension.js, e ascension_fps.js para o Modo FPS) e Manufatora Kheled-IX
 * (manufactorum.js).
 *
 * A planta (áreas, escadarias, bases, pontos, cobertura) vem do JSON do mapa,
 * gravado por tools/dow/gen_ascension.py ou gen_manufactorum.py numa grade de
 * 64 x 64 células; aqui ela vira terreno e entidades no tamanho do mapa.
 *
 *  - o que não é área jogável é quarteirão: bloqueio invisível por baixo, com
 *    fachadas encostadas na rua e prédios no miolo;
 *  - entre níveis há um barranco de um tile, íngreme demais para andar, coberto
 *    por muralhas; só se sobe pelas escadarias (rampas do terreno);
 *  - a câmera olha para o norte: prédio ao sul de uma rua tem altura limitada
 *    para não esconder a luta (hides).
 *
 * Coordenadas em tiles, x para leste, y para o norte. Ângulo de uma peça = o
 * lado para onde a frente olha (0 = leste, pi/2 = norte).
 *
 * clear (só no Modo FPS): lugares [x, z, raio em metros] que a missão ocupa. O
 * mapa sai sem bases nem pontos estratégicos e sem cobertura nesses lugares.
 */
export function* generateUrban(mapSettings, id, clear)
{
	setBiome("warhr/" + id);
	const P = Engine.ReadJSONFile("maps/random/w40k/" + id + "_plan.json");
	// chão dos quarteirões e a guia em volta das áreas jogáveis
	const waste = P.waste || "warhr_hive_soot";
	const curb = P.curb || "warhr_hive_gothic";
	const heightStreet = 10;
	globalThis.g_Map = new RandomMap(heightStreet, waste);
	const S = g_Map.getSize();
	const C = S / P.cells;
	const numPlayers = getNumPlayers();
	const TILE = TERRAIN_TILE_SIZE;

	const at = (x, z) => new Vector2D(x * C, z * C);
	const facing = ([dx, dz]) => Math.atan2(dz, dx);
	const inMap = (x, z) => x >= 0 && z >= 0 && x < S && z < S;
	const place = (name, pos, dir) => g_Map.placeEntityAnywhere(P.catalog[name].t, 0, pos, facing(dir));
	const grid = value => Array.from({ "length": S }, () => new Array(S).fill(value));
	/** Largura e fundo da peça em tiles. */
	const tiles = name => P.catalog[name].size.map(m => m / TILE);

	// --- áreas jogáveis --------------------------------------------------------
	g_Map.log("Planta");
	const BLOCK = -1;
	const level = grid(BLOCK);     // nível de cada tile jogável
	const ground = grid(0);        // nível do chão, também sob os quarteirões
	const taken = grid(false);     // tile com prédio, ponto, base ou cobertura
	const terrain = grid(waste);
	const paint = (x, z, l, t) => {
		level[x][z] = l;
		terrain[x][z] = t;
	};
	for (const [l, t, x0, z0, x1, z1] of P.areas)
		for (let x = Math.round(x0 * C); x < Math.round(x1 * C); ++x)
			for (let z = Math.round(z0 * C); z < Math.round(z1 * C); ++z)
				paint(x, z, l, t);
	const Z = P.plaza;
	for (let x = Z.x0 * C; x < Z.x1 * C; ++x)
		for (let z = Z.z0 * C; z < Z.z1 * C; ++z)
		{
			const dx = Math.min(x + 0.5 - Z.x0 * C, Z.x1 * C - x - 0.5);
			const dz = Math.min(z + 0.5 - Z.z0 * C, Z.z1 * C - z - 0.5);
			if (dx + dz < Z.cut * C)
				continue;
			// distância à borda do octógono, também nos cantos cortados
			const rim = Math.min(dx, dz, (dx + dz - Z.cut * C) / Math.SQRT2) / C;
			paint(x, z, Z.level || 0, rim >= Z.ring[0] && rim < Z.ring[1] ? Z.ringTerrain : Z.terrain);
		}
	const playable = (x, z) => inMap(x, z) && level[x][z] != BLOCK;

	// o chão do quarteirão segue o nível da área jogável mais próxima
	let front = [];
	const seen = grid(false);
	for (let x = 0; x < S; ++x)
		for (let z = 0; z < S; ++z)
			if (playable(x, z))
			{
				ground[x][z] = level[x][z];
				seen[x][z] = true;
				front.push([x, z]);
			}
	while (front.length)
	{
		const next = [];
		for (const [x, z] of front)
			for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]])
				if (inMap(x + dx, z + dz) && !seen[x + dx][z + dz])
				{
					seen[x + dx][z + dz] = true;
					ground[x + dx][z + dz] = ground[x][z];
					next.push([x + dx, z + dz]);
				}
		front = next;
	}
	yield 10;

	// --- terreno: guia de pedra em volta das ruas, vértices no nível mais alto --
	g_Map.log("Terreno");
	for (let x = 0; x < S; ++x)
		for (let z = 0; z < S; ++z)
		{
			let t = terrain[x][z];
			if (playable(x, z) && t != curb &&
				[[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dz]) => !playable(x + dx, z + dz)))
				t = curb;
			g_Map.setTexture(new Vector2D(x, z), t);
		}
	const heightOf = l => heightStreet + l * P.level;
	for (let x = 0; x <= S; ++x)
		for (let z = 0; z <= S; ++z)
		{
			let top = 0;
			for (const [dx, dz] of [[0, 0], [-1, 0], [0, -1], [-1, -1]])
				if (inMap(x + dx, z + dz))
					top = Math.max(top, ground[x + dx][z + dz]);
			g_Map.setHeight(new Vector2D(x, z), heightOf(top));
		}
	yield 20;

	// --- escadarias ----------------------------------------------------------------
	g_Map.log("Escadarias");
	const onStairs = grid(false);
	for (const [kind, up, edge, a, b, low] of P.ramps)
	{
		const stair = P.stairs[kind];
		const alongX = up[1] != 0;
		const sign = alongX ? up[1] : up[0];
		const span = (b - a) * C;
		const count = Math.max(1, Math.min(stair.max, Math.floor(span / stair.every)));
		for (let i = 0; i < count; ++i)
		{
			const mid = Math.round(a * C + span * (i + 0.5) / count);
			const top = Math.round(edge * C);
			const point = (u, v) => alongX ? new Vector2D(u, v) : new Vector2D(v, u);
			for (let step = 0; step <= stair.run; ++step)
				for (let u = mid - stair.walk / 2; u <= mid + stair.walk / 2; ++u)
					g_Map.setHeight(point(u, top - sign * step), heightOf(low + 1 - step / stair.run));
			for (let step = 0; step < stair.run + 2; ++step)
				for (let u = mid - stair.total / 2; u < mid + stair.total / 2; ++u)
				{
					const t = point(u, sign > 0 ? top - 1 - step : top + step);
					if (!inMap(t.x, t.y))
						continue;
					taken[t.x][t.y] = true;
					if (step < stair.run)
						onStairs[t.x][t.y] = true;
				}
			place(stair.piece, point(mid, top - sign * stair.run / 2), [-up[0], -up[1]]);
		}
	}
	yield 30;

	// --- muralhas: cobrem os barrancos entre níveis -----------------------------------
	g_Map.log("Muralhas");
	const ramparts = P.ramparts || [["asc_rampart", 4], ["asc_rampart_half", 2], ["asc_rampart_post", 1]];
	for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]])
	{
		// tile de baixo (x, z) com um nível mais alto do lado (dx, dz)
		const steep = (x, z) => inMap(x, z) && inMap(x + dx, z + dz) && !onStairs[x][z] &&
			ground[x + dx][z + dz] > ground[x][z] && (playable(x, z) || playable(x + dx, z + dz));
		for (let v = 0; v < S; ++v)
			for (let u = 0; u < S; ++u)
			{
				const tile = k => dz ? [k, v] : [v, k];
				if (!steep(...tile(u)))
					continue;
				let end = u;
				while (steep(...tile(end)))
					++end;
				while (u < end)
				{
					const [name, len] = ramparts.find(r => r[1] <= end - u);
					place(name, dz ? new Vector2D(u + len / 2, v + 0.5) : new Vector2D(v + 0.5, u + len / 2), [-dx, -dz]);
					for (let k = u; k < u + len; ++k)
						taken[tile(k)[0]][tile(k)[1]] = true;
					u += len;
				}
			}
	}
	yield 35;

	// --- bases e pontos estratégicos ------------------------------------------------------
	g_Map.log("Bases");
	const reserve = (pos, r) => {
		for (let x = Math.floor(pos.x - r); x < pos.x + r; ++x)
			for (let z = Math.floor(pos.y - r); z < pos.y + r; ++z)
				if (inMap(x, z))
					taken[x][z] = true;
	};
	const clBase = g_Map.createTileClass();
	if (clear)
		for (const [x, z, radius] of clear)
			reserve(at(x, z), radius / TILE);
	else
	{
		const slots = (P.bases[numPlayers] || P.bases.more).map(b => at(...b));
		const playerIDs = sortAllPlayers();
		for (let i = 0; i < numPlayers; ++i)
		{
			reserve(slots[i], P.baseClear * C);
			createArea(new DiskPlacer(P.baseClear * C, slots[i]), new TileClassPainter(clBase));
			if (!g_MapSettings.Nomad)
				placeStartingEntities(slots[i], playerIDs[i], getStartingEntities(playerIDs[i]), 9, BUILDING_ORIENTATION);
		}
		for (const p of P.points)
		{
			const pos = at(...p);
			if (slots.slice(0, numPlayers).some(s => s.distanceTo(pos) < 2 * C))
				continue;
			g_Map.placeEntityAnywhere("special/dow/strategic_point", 0, pos, 0);
			reserve(pos, 3);
		}
	}
	yield 45;

	// --- marcos, cobertura e postes --------------------------------------------------------
	g_Map.log("Cobertura");
	/** Põe a peça na área jogável se a pegada estiver livre e sobre um nível só. */
	const furnish = (name, pos, dir) => {
		const [w, d] = tiles(name);
		const [hw, hd] = dir[0] ? [d / 2, w / 2] : [w / 2, d / 2];
		const cells = [];
		for (let x = Math.floor(pos.x - hw); x < pos.x + hw; ++x)
			for (let z = Math.floor(pos.y - hd); z < pos.y + hd; ++z)
			{
				if (!playable(x, z) || taken[x][z] || level[x][z] != level[Math.floor(pos.x)][Math.floor(pos.y)])
					return;
				cells.push([x, z]);
			}
		place(name, pos, dir);
		for (const [x, z] of cells)
			taken[x][z] = true;
	};
	// portais, passarelas e pontes sobre as ruas: passa-se por baixo, pelo meio
	for (const [name, x, z, dir] of P.gates || [])
	{
		const pos = at(x, z);
		const [w, d] = tiles(name);
		const [hw, hd] = dir[0] ? [d / 2, w / 2] : [w / 2, d / 2];
		place(name, pos, dir);
		for (let i = Math.floor(pos.x - hw); i < pos.x + hw; ++i)
			for (let j = Math.floor(pos.y - hd); j < pos.y + hd; ++j)
				if (inMap(i, j))
					taken[i][j] = true;
	}
	for (const [name, x, z, dir] of P.landmarks)
		furnish(name, at(x, z), dir);
	for (const [name, x, z, dir] of P.cover)
		furnish(name, at(x, z), dir);
	for (const [name, x, z, dir] of P.lamps.concat(P.banners))
		furnish(name, at(x, z), dir);
	yield 50;

	// --- quarteirões: prédios ------------------------------------------------------------------
	g_Map.log("Quarteir\u00f5es");
	/** O prédio esconderia uma rua logo ao norte? (a câmera olha para o norte) */
	const hides = (x0, x1, zTop, height, base) => {
		const reach = Math.floor((height * 1.3 - 12) / TILE);
		for (let z = zTop; z < Math.min(S, zTop + reach); ++z)
			for (let x = x0; x < x1; ++x)
				if (playable(x, z) && (z - zTop) * TILE < (height - (level[x][z] - base) * P.level) * 1.3 - 12)
					return true;
		return false;
	};
	/** Põe o prédio com o centro em (cx, cz) se couber no quarteirão, num chão plano. */
	const build = (name, cx, cz, dir) => {
		const [w, d, h] = tiles(name);
		const [hw, hd] = dir[0] ? [d / 2, w / 2] : [w / 2, d / 2];
		const x0 = Math.floor(cx - hw + 0.3), x1 = Math.ceil(cx + hw - 0.3);
		const z0 = Math.floor(cz - hd + 0.3), z1 = Math.ceil(cz + hd - 0.3);
		if (!inMap(x0, z0) || !inMap(x1 - 1, z1 - 1))
			return false;
		const base = ground[x0][z0];
		for (let x = x0; x < x1; ++x)
			for (let z = z0; z < z1; ++z)
				if (playable(x, z) || taken[x][z] || ground[x][z] != base)
					return false;
		if (hides(x0, x1, z1, h * TILE, base))
			return false;
		place(name, new Vector2D(cx, cz), dir);
		for (let x = x0; x < x1; ++x)
			for (let z = z0; z < z1; ++z)
				taken[x][z] = true;
		return true;
	};
	// marcos encostados numa rua: [peça, x, z da linha da rua, frente]
	for (const [name, x, z, dir] of P.monuments || [])
	{
		const back = tiles(name)[1] / 2 + 0.2;
		build(name, x * C - dir[0] * back, z * C - dir[1] * back, dir);
	}
	const cathedral = P.cathedral;
	if (cathedral)
		build(cathedral.piece, cathedral.x * C, cathedral.edge * C + tiles(cathedral.piece)[1] / 2 + 0.2, [0, -1]);

	// frentes: trechos de quarteirão encostados numa área jogável do mesmo nível
	const frontages = [];
	for (const [dx, dz] of [[0, -1], [1, 0], [-1, 0], [0, 1]])
		for (let v = 0; v < S; ++v)
			for (let u = 0; u < S; ++u)
			{
				const isFront = k => {
					const [x, z] = dz ? [k, v] : [v, k];
					return inMap(x, z) && !playable(x, z) && playable(x + dx, z + dz) && ground[x][z] == level[x + dx][z + dz];
				};
				if (!isFront(u))
					continue;
				const from = u;
				while (isFront(u))
					++u;
				frontages.push({ "dir": [dx, dz], "v": v, "from": from, "to": u });
			}
	const catalogWidth = name => tiles(name)[0];
	const line = (f, names, tries) => {
		for (let u = f.from; u < f.to;)
		{
			let used = 0;
			for (let i = 0; i < tries && !used; ++i)
			{
				const name = pickRandom(names);
				const [w, d] = tiles(name);
				const [dx, dz] = f.dir;
				// o fundo do prédio entra no quarteirão a partir da linha da rua
				const depth = (dx + dz > 0 ? f.v + 1 : f.v) - (dx + dz) * (d / 2 + 0.05);
				const along = u + w / 2;
				if (u + w <= f.to + 1.5 && build(name, dz ? along : depth, dz ? depth : along, f.dir))
					used = w;
			}
			u += used ? Math.ceil(used) : 1;
		}
	};
	const sorted = names => Array.from(new Set(names)).sort((a, b) => catalogWidth(b) - catalogWidth(a));
	for (const f of frontages)
		line(f, P.facades.tall, 5);
	yield 60;
	for (const f of frontages)
		line(f, P.facades.low, 3);
	for (const name of sorted(P.facades.fill))
		for (const f of frontages)
			line(f, [name], 1);
	for (const name of sorted(P.facades.rubble))
		for (const f of frontages)
			line(f, [name], 1);
	yield 70;

	// miolo dos quarteirões: do maior para o menor, em posições sorteadas
	g_Map.log("Miolo");
	const fill = (names, tries) => {
		for (let i = 0; i < tries; ++i)
			build(pickRandom(names), randFloat(1, S - 1), randFloat(1, S - 1), pickRandom([[0, -1], [0, -1], [1, 0], [-1, 0]]));
	};
	fill(P.facades.tall, S * S / 12);
	fill(P.facades.low, S * S / 20);
	fill(P.facades.fill.concat(P.facades.rubble), S * S / 30);
	yield 85;

	// --- bloqueio dos quarteirões: quadrados do maior ao menor --------------------------------------
	g_Map.log("Bloqueios");
	const covered = grid(false);
	// primeiro os múltiplos da célula, alinhados à grade; os outros tapam as sobras
	const aligned = P.blockers.sizes.filter(n => n % C == 0);
	for (const [n, step] of aligned.map(n => [n, C]).concat(P.blockers.sizes.map(n => [n, 1])))
		for (let x = 0; x + n <= S; x += step)
			for (let z = 0; z + n <= S; z += step)
			{
				let ok = !covered[x][z];
				for (let i = x; i < x + n && ok; ++i)
					for (let j = z; j < z + n && ok; ++j)
						ok = !playable(i, j) && !covered[i][j];
				if (!ok)
					continue;
				for (let i = x; i < x + n; ++i)
					for (let j = z; j < z + n; ++j)
						covered[i][j] = true;
				g_Map.placeEntityAnywhere(P.blockers.prefix + n, 0, new Vector2D(x + n / 2, z + n / 2), 0);
			}

	if (!clear)
		placePlayersNomad(clBase, new NullConstraint());
	return g_Map;
}
