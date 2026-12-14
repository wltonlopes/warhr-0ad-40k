/* Gerado por tools/dow/gen_maps.py: tema do mapa "Colmeia em Ruínas" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [6, 3], "craters": [50, 140], "roads": true, "hive": 14, "decor": [{"t": "gaia/w40k/cathedral", "count": [1, 3], "avoidPlayer": 30, "gap": 20}, {"t": "gaia/w40k/cathedral_colossal", "count": [0, 1], "avoidPlayer": 40, "gap": 30}, {"t": "rubble/rubble_stone_6x6", "count": [40, 140], "where": "hive", "gap": 1}, {"t": "rubble/rubble_stone_wall_long", "count": [40, 120], "where": "hive", "gap": 1}, {"t": "rubble/rubble_stone_5x5", "count": [40, 120], "where": "hive", "gap": 1}, {"t": "rubble/rubble_stone_wall_medium", "count": [30, 100], "where": "hive", "gap": 1}, {"t": "actor|geology/stone_granite_small.xml", "count": [60, 200], "group": [2, 5], "where": "hive"}, {"t": "gaia/w40k/wreck_tank", "count": [2, 6]}, {"t": "gaia/ruins/stone_structure_tower", "count": [4, 14], "where": "hive"}, {"t": "gaia/ruins/stone_structure_house", "count": [6, 20], "where": "hive"}, {"t": "gaia/w40k/wreck_chimera", "count": [3, 9]}, {"t": "gaia/w40k/helmet_monument", "count": [1, 2], "avoidPlayer": 30}, {"t": "actor|particle/smoke_med.xml", "count": [4, 14], "where": "hive"}], "biome": "warhr/ruins"});
}
