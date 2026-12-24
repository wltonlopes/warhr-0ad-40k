/* Gerado por tools/dow/gen_maps.py: tema do mapa "Mundo Mortal" (o gerador é world.js). */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateWorld } from "maps/random/w40k/world.js";

export function* generateMap(mapSettings)
{
	return yield* generateWorld(mapSettings, {"relief": [10, 6], "mountains": [2, 14, 22], "lakes": [3, -2.5, "tropic_mud_a"], "craters": [10, 40], "forests": {"trees": ["gaia/tree/tropic_rainforest", "gaia/tree/strangler", "gaia/tree/palm_tropical", "gaia/tree/banyan"], "count": [14, 44], "size": 16, "gap": 8}, "decor": [{"t": "gaia/w40k/scenery/relay", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/ork_fort", "count": [1, 1], "avoidPlayer": 18, "gap": 16}, {"t": "gaia/w40k/scenery/medieval_ruin", "count": [1, 3], "gap": 4}, {"t": "gaia/w40k/scenery/ship_wreck_wall_b", "count": [1, 2], "gap": 6}, {"t": "gaia/w40k/scenery/gothic_wall_16", "count": [1, 3], "gap": 3}, {"t": "gaia/w40k/wreck_chimera", "count": [1, 5]}, {"t": "gaia/w40k/eldar_spire", "count": [1, 4], "avoidPlayer": 30}, {"t": "actor|props/flora/ferns.xml", "count": [60, 200], "group": [2, 5]}, {"t": "actor|props/flora/plant_tropic_large.xml", "count": [30, 120], "group": [1, 3]}, {"t": "gaia/w40k/fauna/barking_toad", "count": [4, 10], "group": [1, 3], "spread": 4, "avoidPlayer": 24, "gap": 4}, {"t": "gaia/w40k/fauna/grox", "count": [2, 5], "group": [2, 4], "spread": 6, "avoidPlayer": 30, "gap": 6, "where": "open"}, {"t": "gaia/w40k/fauna/psychneuein", "count": [1, 3], "group": [1, 2], "spread": 5, "avoidPlayer": 45, "gap": 14}, {"t": "gaia/w40k/fauna/enslaver", "count": [1, 1], "avoidPlayer": 55, "gap": 20}], "biome": "warhr/jungle"});
}
