/* Gerado por tools/dow/gen_maps.py: tema do mapa "Fenda Disforme" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 6], "mountains": [1, 14, 24], "craters": [60, 160], "lakes": [2, 3.0, "dirt_burned"], "forests": {"trees": ["gaia/tree/cedar_atlas_4_dead", "gaia/tree/elm_dead"], "count": [2, 8], "size": 10, "gap": 16}, "decor": [{"t": "gaia/w40k/scenery/reliquary", "count": [1, 1], "avoidPlayer": 22, "gap": 20}, {"t": "gaia/w40k/scenery/chapel_tower", "count": [1, 2], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/ork_fort", "count": [0, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/titan_wreck_c", "count": [1, 2], "avoidPlayer": 16, "gap": 12}, {"t": "gaia/w40k/scenery/palace_ruin", "count": [0, 1], "avoidPlayer": 22, "gap": 16}, {"t": "gaia/w40k/scenery/gothic_wall_01", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/scenery/gothic_wall_03", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/scenery/gothic_wall_13", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/scenery/gothic_wall_16", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/scenery/gothic_wall_17", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/scenery/ship_wreck_wall_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_wall_b", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/chaos_monument", "count": [3, 9], "avoidPlayer": 26}, {"t": "gaia/w40k/chaos_warp_gate", "count": [1, 3], "avoidPlayer": 34, "gap": 24}, {"t": "gaia/w40k/wreck_tank", "count": [4, 10]}, {"t": "actor|particle/flame_firepit_1.xml", "count": [8, 24], "where": "crater"}, {"t": "actor|particle/smoke_med.xml", "count": [6, 18], "where": "crater"}, {"t": "actor|geology/stone_desert_badlands_furrowed.xml", "count": [20, 80], "group": [1, 3]}, {"t": "gaia/w40k/fauna/enslaver", "count": [1, 3], "avoidPlayer": 55, "gap": 20}, {"t": "gaia/w40k/fauna/psychneuein", "count": [2, 4], "group": [1, 2], "spread": 5, "avoidPlayer": 45, "gap": 14}], "biome": "warhr/warp"});
}
