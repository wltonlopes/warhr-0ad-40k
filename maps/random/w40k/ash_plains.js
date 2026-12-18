/* Gerado por tools/dow/gen_maps.py: tema do mapa "Planícies de Cinza" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 5], "craters": [120, 300], "trenches": true, "roads": true, "forests": {"trees": ["gaia/tree/baobab_4_dead", "gaia/tree/bush_badlands"], "count": [2, 8], "size": 10, "gap": 16}, "decor": [{"t": "gaia/w40k/scenery/titan_wreck_a", "count": [1, 1], "avoidPlayer": 22, "gap": 20}, {"t": "gaia/w40k/scenery/titan_wreck_b", "count": [1, 2], "avoidPlayer": 16, "gap": 12}, {"t": "gaia/w40k/scenery/titan_wreck_c", "count": [1, 2], "avoidPlayer": 16, "gap": 12}, {"t": "gaia/w40k/scenery/ork_fort", "count": [1, 2], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/gun_platform", "count": [1, 2], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/relay", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/barricade", "count": [4, 12], "gap": 3}, {"t": "gaia/w40k/scenery/medieval_ruin", "count": [1, 3], "gap": 4}, {"t": "gaia/w40k/scenery/ship_wreck_wall_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/ship_wreck_gunport_a", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/wreck_tank", "count": [4, 14]}, {"t": "gaia/w40k/wreck_chimera", "count": [4, 12]}, {"t": "gaia/w40k/wreck_valkyrie", "count": [1, 3]}, {"t": "rubble/rubble_stone_4x4", "count": [10, 40]}, {"t": "actor|geology/stone_desert_badlands_furrowed.xml", "count": [30, 100], "group": [1, 3]}, {"t": "actor|particle/smoke_med.xml", "count": [6, 18], "where": "crater"}, {"t": "actor|props/flora/bush_dry_a.xml", "count": [30, 120], "group": [2, 4]}, {"t": "gaia/w40k/hive/hive_bastion_deck", "count": [1, 3], "avoidPlayer": 26, "gap": 16}, {"t": "gaia/w40k/hive/hive_obelisk", "count": [1, 4], "avoidPlayer": 16}], "biome": "warhr/ash"});
}
