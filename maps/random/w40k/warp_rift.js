/* Gerado por tools/dow/gen_maps.py: tema do mapa "Fenda Disforme" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 6], "mountains": [1, 14, 24], "craters": [60, 160], "lakes": [2, 3.0, "dirt_burned"], "forests": {"trees": ["gaia/tree/cedar_atlas_4_dead", "gaia/tree/elm_dead"], "count": [2, 8], "size": 10, "gap": 16}, "decor": [{"t": "gaia/w40k/chaos_monument", "count": [3, 9], "avoidPlayer": 26}, {"t": "gaia/w40k/chaos_warp_gate", "count": [1, 3], "avoidPlayer": 34, "gap": 24}, {"t": "gaia/w40k/wreck_carriage", "count": [2, 6]}, {"t": "gaia/w40k/wreck_tank", "count": [2, 6]}, {"t": "actor|particle/flame_firepit_1.xml", "count": [8, 24], "where": "crater"}, {"t": "actor|particle/smoke_med.xml", "count": [6, 18], "where": "crater"}, {"t": "actor|geology/stone_desert_badlands_furrowed.xml", "count": [20, 80], "group": [1, 3]}], "biome": "warhr/warp"});
}
