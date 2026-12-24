/* Gerado por tools/dow/gen_maps.py: tema do mapa "Mundo-Tumba" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [14, 6], "craters": [10, 40], "roads": true, "decor": [{"t": "gaia/w40k/scenery/reliquary", "count": [0, 1], "avoidPlayer": 22, "gap": 20}, {"t": "gaia/w40k/scenery/relay", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/gun_platform", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/ship_wreck_wall_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_gunport_b", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/necron_obelisk", "count": [4, 12], "avoidPlayer": 24}, {"t": "gaia/w40k/necron_pylon", "count": [3, 9], "avoidPlayer": 24}, {"t": "gaia/w40k/necron_tomb", "count": [1, 3], "avoidPlayer": 34, "gap": 24}, {"t": "gaia/w40k/monolith_dormant", "count": [1, 1], "avoidPlayer": 40, "gap": 30}, {"t": "gaia/ruins/pyramid_minor", "count": [1, 3], "avoidPlayer": 34, "gap": 24}, {"t": "actor|geology/stone_desert_med.xml", "count": [60, 200], "group": [1, 3]}, {"t": "actor|geology/stone_desert_boulder.xml", "count": [20, 70]}, {"t": "gaia/ruins/stone_statues_egyptian", "count": [3, 10], "avoidPlayer": 20}, {"t": "gaia/tree/date_palm_dead", "count": [20, 60], "group": [1, 3], "avoidPlayer": 10}, {"t": "actor|props/flora/bush_desert_dry_a.xml", "count": [30, 100], "group": [2, 4]}, {"t": "gaia/w40k/wreck_tank", "count": [1, 4]}, {"t": "gaia/w40k/fauna/psychneuein", "count": [1, 2], "group": [1, 2], "spread": 5, "avoidPlayer": 45, "gap": 14}], "biome": "warhr/tomb"});
}
