/* Gerado por tools/dow/gen_maps.py: tema do mapa "Mundo-Forja" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [8, 4], "mountains": [2, 16, 26], "craters": [30, 90], "roads": true, "lakes": [2, 2.6, "dirt_burned"], "decor": [{"t": "gaia/w40k/imperial_reactor", "count": [3, 10], "avoidPlayer": 24}, {"t": "gaia/w40k/imperial_generator", "count": [3, 10], "avoidPlayer": 24}, {"t": "gaia/w40k/wreck_tank", "count": [2, 8]}, {"t": "rubble/rubble_stone_4x6", "count": [10, 30]}, {"t": "actor|particle/smoke_volcano.xml", "count": [3, 8], "avoidPlayer": 30}, {"t": "actor|particle/smoke_med.xml", "count": [6, 16]}, {"t": "actor|geology/stone_desert_med.xml", "count": [60, 200], "group": [1, 3]}, {"t": "rubble/rubble_stone_6x4", "count": [20, 60]}, {"t": "gaia/w40k/wreck_chimera", "count": [2, 8]}, {"t": "actor|props/flora/bush_dry_a.xml", "count": [30, 100], "group": [2, 4]}, {"t": "gaia/tree/pine_black_dead", "count": [20, 60], "group": [1, 3], "avoidPlayer": 10}], "biome": "warhr/forge"});
}
