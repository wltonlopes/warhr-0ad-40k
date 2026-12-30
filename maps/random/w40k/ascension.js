/* Distrito Imperial — Praça da Ascensão: combate urbano 2 contra 2 em três níveis
   (tools/dow/gen_ascension.py).
   A planta é maps/random/w40k/ascension_plan.json; o gerador é urban.js. */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateUrban } from "maps/random/w40k/urban.js";

export function* generateMap(mapSettings)
{
	return yield* generateUrban(mapSettings, "ascension");
}
