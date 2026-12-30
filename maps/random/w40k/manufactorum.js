/* Mundo-forja — Manufatora Kheled-IX: setor industrial fechado em quatro níveis
   (tools/dow/gen_manufactorum.py).
   A planta é maps/random/w40k/manufactorum_plan.json; o gerador é urban.js. */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateUrban } from "maps/random/w40k/urban.js";

export function* generateMap(mapSettings)
{
	return yield* generateUrban(mapSettings, "manufactorum");
}
