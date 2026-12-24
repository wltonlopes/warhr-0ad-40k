/* Gerado por tools/dow/gen_maps.py: tema do mapa "Mundo Gelado" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 6], "mountains": [2, 14, 24], "craters": [30, 80], "lakes": [3, 3.8, "polar_ice"], "forests": {"trees": ["gaia/tree/fir_winter", "gaia/tree/pine_w"], "count": [6, 22], "size": 14, "floor": "alpine_forrestfloor_snow"}, "decor": [{"t": "gaia/w40k/scenery/relay", "count": [1, 2], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/chapel_tower", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/supply_stack", "count": [1, 2], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/barricade", "count": [3, 8], "gap": 3}, {"t": "gaia/w40k/scenery/ship_wreck_wall_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_wall_b", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_gunport_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_gunport_b", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/wreck_tank", "count": [2, 8]}, {"t": "gaia/w40k/wreck_valkyrie", "count": [1, 3]}, {"t": "actor|particle/blowing_snow.xml", "count": [6, 20]}, {"t": "actor|geology/stone_granite_med.xml", "count": [20, 80], "group": [1, 3]}, {"t": "gaia/w40k/hive/hive_hab_bastion", "count": [0, 2], "avoidPlayer": 30, "gap": 20}, {"t": "gaia/w40k/hive/hive_marine_statue", "count": [1, 2], "avoidPlayer": 20}, {"t": "gaia/w40k/fauna/grox", "count": [2, 6], "group": [2, 4], "spread": 6, "avoidPlayer": 30, "gap": 6, "where": "open"}], "biome": "warhr/ice"});
}
