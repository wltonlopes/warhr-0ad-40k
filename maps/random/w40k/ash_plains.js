/* Gerado por tools/dow/gen_maps.py: tema do mapa "Planícies de Cinza" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 5], "craters": [120, 300], "trenches": true, "roads": true, "forests": {"trees": ["gaia/tree/baobab_4_dead", "gaia/tree/bush_badlands"], "count": [2, 8], "size": 10, "gap": 16}, "decor": [{"t": "gaia/w40k/wreck_tank", "count": [4, 14]}, {"t": "gaia/w40k/wreck_chimera", "count": [4, 12]}, {"t": "gaia/w40k/wreck_valkyrie", "count": [1, 3]}, {"t": "gaia/w40k/helmet_monument", "count": [1, 2], "avoidPlayer": 30}, {"t": "rubble/rubble_stone_4x4", "count": [10, 40]}, {"t": "actor|geology/stone_desert_badlands_furrowed.xml", "count": [30, 100], "group": [1, 3]}, {"t": "actor|particle/smoke_med.xml", "count": [6, 18], "where": "crater"}, {"t": "actor|props/flora/bush_dry_a.xml", "count": [30, 120], "group": [2, 4]}], "biome": "warhr/ash"});
}
