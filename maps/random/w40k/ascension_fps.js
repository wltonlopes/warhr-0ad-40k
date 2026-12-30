/* Praça da Ascensão do Modo FPS: a mesma planta de ascension.js, sem bases nem
   pontos estratégicos. As estruturas, as tropas e o avatar são criados pela
   simulação (simulation/components/FpsMission.js) nos lugares de
   simulation/data/w40k/missions.json, em células da planta; aqui eles só ficam
   livres de cobertura e enfeites. */
Engine.LoadLibrary("rmgen");
Engine.LoadLibrary("rmgen-common");
Engine.LoadLibrary("rmbiome");

import { generateUrban } from "maps/random/w40k/urban.js";

/** Raio (em metros) que cada estrutura precisa de chão livre. */
const STRUCTURE_RADIUS = {
	"fortress": 30, "reactor": 13, "comms": 14, "forge": 17, "bunker": 13, "gun_nest": 9, "sentry": 9
};

export function* generateMap(mapSettings)
{
	const missions = Engine.ReadJSONFile("simulation/data/w40k/missions.json").Missions;
	const opts = mapSettings.W40k || {};
	const mission = missions.find(m => m.id == opts.mission) || missions[0];
	const races = Engine.ReadJSONFile("simulation/data/w40k/game.json").Races;
	const enemyRadius = (races[opts.enemy] || races.orks).structureRadius || {};

	const clear = [[...mission.start, 16]];
	for (const s of mission.structures)
		clear.push([...s.pos, Math.max(STRUCTURE_RADIUS[s.t] || 12, enemyRadius[s.t] || 0)]);
	for (const phase of mission.phases)
		for (const sp of phase.spawn || [])
			clear.push([...sp.pos, 8]);
	return yield* generateUrban(mapSettings, "ascension", clear);
}
