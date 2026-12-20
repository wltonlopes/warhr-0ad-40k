/**
 * Batalha jogada da campanha: terreno (feições), desdobramento, plano,
 * apoio, opções da batalha 2D (core/Combat.js) e volta do resultado.
 *
 * O jogador é sempre o jogador 1 (sul da tela e do mapa) e o inimigo o 2.
 * Coordenadas do desdobramento: x, y de 0 a 1, y = 0 no norte (inimigo).
 */
const WH40K_FEATURES = {
	"hive": { "ruins": 9, "crater": 3, "rocks": 1 },
	"industrial": { "ruins": 6, "crater": 5 },
	"ash": { "rocks": 4, "crater": 3, "hill": 2 },
	"jungle": { "forest": 9, "hill": 1 },
	"mire": { "water": 5, "forest": 3 },
	"mountains": { "hill": 6, "rocks": 3 },
	"plains": { "forest": 3, "hill": 2, "crater": 1 },
	"ice": { "hill": 3, "rocks": 3, "crater": 1 },
	"rok": { "crater": 7, "rocks": 3 },
	"station": { "ruins": 11 },
	"biomass": { "forest": 5, "crater": 3, "water": 2 },
	"warp": { "ruins": 4, "crater": 4, "rocks": 2 },
	"tomb": { "ruins": 6, "rocks": 3, "hill": 1 }
};
const WH40K_FEATURE_NAMES = {
	"ruins": "Ruínas: cobertura e obstáculo", "crater": "Cratera", "rocks": "Rochedos", "hill": "Colina: vantagem de altura",
	"forest": "Floresta: bloqueia a visão", "water": "Água rasa e lama: lenta", "wall": "Muralha: cobertura forte para quem está nela; os tiros a derrubam",
	"trench": "Trincheira: cavada na batalha; cobertura forte para a infantaria"
};
/** Clima possível por terreno (pesos). */
const WH40K_WEATHER_BY_TERRAIN = {
	"ash": { "clear": 3, "ash": 3, "night": 2, "acid": 1 }, "plains": { "clear": 4, "night": 2, "ash": 1, "acid": 1 },
	"ice": { "clear": 3, "snow": 4, "night": 2 }, "industrial": { "clear": 3, "acid": 3, "night": 2, "ash": 1 },
	"hive": { "clear": 3, "night": 3, "acid": 2 }, "warp": { "warpstorm": 4, "night": 2, "clear": 1 },
	"jungle": { "clear": 3, "acid": 2, "night": 2 }, "mire": { "clear": 2, "acid": 3, "night": 2 }, "biomass": { "acid": 3, "clear": 2, "night": 2 },
	"mountains": { "clear": 3, "snow": 2, "night": 2 }, "station": { "clear": 5, "night": 1 }, "rok": { "clear": 4, "night": 2 }, "tomb": { "clear": 3, "night": 3 }
};
const WH40K_PLANS = {
	"assault": { "name": "Ataque Total", "desc": "Todos avançam juntos contra o inimigo." },
	"line": { "name": "Linha Defensiva", "desc": "A linha segura a posição e espera o inimigo; aeronaves atacam." },
	"hammer": { "name": "Martelo e Bigorna", "desc": "A infantaria segura (bigorna) e os veículos flanqueiam (martelo)." },
	"pincer": { "name": "Pinça", "desc": "As alas flanqueiam pelos dois lados; o centro fica na reserva." }
};

class WH40KBattleSetup
{
	constructor(game, battle)
	{
		this.g = game;
		this.D = game.D;
		this.battle = battle;
		this.playerRole = battle.attacker.faction == game.player ? "attacker" : "defender";
		this.enemyRole = this.playerRole == "attacker" ? "defender" : "attacker";
		this.sides = game.battleSides(battle);
		this.pdef = game.pdef(battle.province);
		this.rng = WH40KBattleSetup.seeded(battle.id + ":" + battle.province);
	}

	static seeded(text)
	{
		let h = 2166136261;
		for (let i = 0; i < text.length; ++i)
			h = Math.imul(h ^ text.charCodeAt(i), 16777619);
		return () => {
			h = Math.imul(h ^ (h >>> 15), 2246822507) ^ Math.imul(h ^ (h >>> 13), 3266489909);
			return ((h ^= h >>> 16) >>> 0) / 4294967296;
		};
	}

	factionOf(role)
	{
		return this.sides[role].faction || this.D.bodies[this.pdef.body].neutralCiv || this.D.scenario.factions[0];
	}

	/** Feições do campo (mesma semente da batalha: iguais na tela e no mapa). */
	features()
	{
		if (this.cachedFeatures)
			return this.cachedFeatures;
		const counts = WH40K_FEATURES[this.pdef.terrain] || { "hill": 3, "forest": 3 };
		const list = [];
		for (const type in counts)
			for (let i = 0; i < counts[type]; ++i)
			{
				let f;
				for (let tries = 0; tries < 12; ++tries)
				{
					f = {
						"type": type,
						"x": 0.07 + this.rng() * 0.86,
						"y": 0.28 + this.rng() * 0.44,
						"r": (type == "ruins" ? 0.04 : 0.035) + this.rng() * 0.035
					};
					if (!list.some(o => Math.hypot(o.x - f.x, o.y - f.y) < o.r + f.r))
						break;
				}
				list.push(f);
			}
		// Muralhas do defensor com fortificações, na linha da infantaria dele.
		const forts = this.g.province(this.battle.province).forts || 0;
		if (forts > 0)
		{
			const n = 2 + 2 * forts;
			const y = this.playerRole == "defender" ? 0.79 : 0.21;
			for (let i = 0; i < n; ++i)
				list.push({ "type": "wall", "x": 0.12 + 0.76 * (i + 0.5) / n, "y": y, "r": 0.045 });
		}
		this.cachedFeatures = list.map(f => ({ "type": f.type, "x": +f.x.toFixed(3), "y": +f.y.toFixed(3), "r": +f.r.toFixed(3) }));
		return this.cachedFeatures;
	}

	/** Clima da batalha (mesma semente: igual na tela e no mapa). */
	weather()
	{
		if (this.cachedWeather)
			return this.cachedWeather;
		const table = WH40K_WEATHER_BY_TERRAIN[this.pdef.terrain] || { "clear": 1 };
		const rnd = WH40KBattleSetup.seeded(this.battle.id + ":weather")();
		const total = Object.values(table).reduce((s, v) => s + v, 0);
		let acc = 0;
		for (const k in table)
		{
			acc += table[k] / total;
			if (rnd <= acc)
				return this.cachedWeather = k;
		}
		return this.cachedWeather = "clear";
	}

	entryOf(e, role)
	{
		const unit = this.g.unit(e.bat);
		return {
			"id": e.bat.id,
			"unit": unit.id,
			"icon": unit.icon || unit.portrait,
			"unitName": unit.name,
			"name": e.bat.leader,
			"portrait": unit.portrait,
			"quotes": unit.quotes,
			"category": unit.category,
			"strength": e.bat.strength,
			"level": this.g.level(e.bat),
			"garrison": !!e.garrison,
			"order": "advance",
			"x": 0.5,
			"y": 0.5
		};
	}

	generalEntry(role)
	{
		const g = this.sides[role].general;
		if (!g)
			return null;
		const def = this.g.generalStats(g.id);
		const faction = this.sides[role].faction;
		let ability = def.ability ? Object.assign({}, def.ability) : null;
		if (ability && ability.type == "summon")
		{
			// Invocação: a unidade dada, ou a infantaria mais barata da facção.
			const units = this.D.unitsOf(faction).filter(u => !u.noRecruit);
			const unit = this.D.unitById[ability.unit] || units.filter(u => u.category == "infantry").sort((a, b) => a.cost - b.cost)[0] || units[0];
			if (unit)
				ability.summon = { "name": unit.name, "unitName": unit.name, "unit": unit.id, "portrait": unit.portrait, "power": unit.power, "men": unit.men, "range": unit.range, "speed": unit.speed, "armor": unit.armor };
		}
		return {
			"ability": ability,
			"id": "general",
			"general": true,
			"gid": g.id,
			"name": def.title + " " + def.name,
			"unitName": def.title,
			"portrait": def.portrait,
			"quotes": def.quotes,
			"category": "general",
			"strength": 1,
			"order": "hold",
			"x": 0.5,
			"y": 0.5
		};
	}

	/** Desdobramento inicial dos dois lados (posições e ordens). */
	deployment()
	{
		const deploy = { "player": [], "enemy": [] };
		for (const [key, role] of [["player", this.playerRole], ["enemy", this.enemyRole]])
		{
			const list = this.sides[role].entries.filter(e => !e.reserve).map(e => this.entryOf(e, role));
			const general = this.generalEntry(role);
			if (general)
				list.push(general);
			this.arrange(list, key == "player");
			deploy[key] = list;
		}
		this.applyPlan(deploy.player, this.playerRole == "defender" ? "line" : "assault");
		this.applyPlan(deploy.enemy, this.enemyAIPlan());
		return deploy;
	}

	/** Fileiras: infantaria na frente, veículos atrás, aeronaves e general no fundo. */
	arrange(list, south)
	{
		const rows = { "infantry": -0.01, "vehicle": 0.065, "air": 0.13, "general": 0.13 };
		const groups = {};
		for (const e of list)
			(groups[e.category] = groups[e.category] || []).push(e);
		for (const cat in groups)
		{
			const g = groups[cat];
			const spacing = Math.min(0.1, 0.84 / Math.max(1, g.length));
			g.forEach((e, i) => {
				e.x = +(0.5 + (i - (g.length - 1) / 2) * spacing).toFixed(3);
				const depth = 0.80 + (rows[cat] || 0);
				e.y = +(south ? Math.min(0.95, depth) : Math.max(0.05, 1 - depth)).toFixed(3);
			});
		}
	}

	enemyAIPlan()
	{
		if (this.enemyRole == "defender" && (this.g.province(this.battle.province).forts || this.pdef.hive))
			return "line";
		return pickFrom(["assault", "assault", "hammer", "pincer"]);
	}

	applyPlan(list, plan)
	{
		const vehicles = list.filter(e => e.category == "vehicle");
		list.forEach(e => {
			if (e.general)
			{
				e.order = "hold";
				return;
			}
			switch (plan)
			{
			case "line":
				e.order = e.category == "air" ? "advance" : "hold";
				break;
			case "hammer":
				e.order = e.category == "infantry" ? "hold" : e.category == "vehicle" ? (vehicles.indexOf(e) % 2 ? "flank_right" : "flank_left") : "advance";
				break;
			case "pincer":
				e.order = e.x < 0.4 ? "flank_left" : e.x > 0.6 ? "flank_right" : "reserve";
				break;
			case "assault":
			default:
				e.order = "advance";
			}
		});
	}

	/** Poderes de apoio de um lado (killstreak) e quantos começam prontos. */
	supportFor(role)
	{
		const faction = this.sides[role].faction;
		if (!faction)
			return { "powers": [], "ready": 0 };
		const hasAir = this.sides[role].entries.some(e => this.g.unit(e.bat)?.category == "air");
		const orbit = this.g.orbitalControl(this.pdef.body, faction);
		const powers = this.D.supportOf(faction).filter(p => p.requires == "orbit" ? orbit : p.requires == "air" ? hasAir : true);
		const general = this.sides[role].general && this.g.generalStats(this.sides[role].general.id);
		return { "powers": powers, "ready": general ? general.support || 0 : 0, "orbit": orbit, "air": hasAir };
	}

	killsNeeded(power, role)
	{
		const hasAir = this.sides[role].entries.some(e => this.g.unit(e.bat)?.category == "air");
		return Math.max(3, power.kills - (hasAir ? power.airDiscount || 0 : 0));
	}

	/** Opções da batalha 2D (core/Combat.js). O jogador é sempre o lado 1. */
	combatOptions(deploy, aspect)
	{
		const unitStats = e => {
			if (e.general)
				return { "power": 14, "men": 1 };
			const unit = this.D.unitById[e.unit] || {};
			return { "power": unit.power || 10, "men": unit.men || 1, "range": unit.range, "speed": unit.speed, "armor": unit.armor, "terrain": unit.terrain, "allTerrain": unit.allTerrain, "entrench": unit.entrench,
				"vsVehicle": unit.vsVehicle, "vsInfantry": unit.vsInfantry, "vsAir": unit.vsAir };
		};
		const prov = this.g.province(this.battle.province);
		const sideOpts = (list, role) => {
			const faction = this.sides[role].faction;
			const g = this.sides[role].general && this.g.generalStats(this.sides[role].general.id);
			const sup = this.supportFor(role);
			let armor = 1;
			if (role == "defender")
				armor += 0.12 * prov.forts + (this.pdef.hive == 2 ? 0.1 : 0) + (this.pdef.terrain == "mountains" ? 0.1 : 0) + (g ? g.defense * 0.5 : 0);
			// Bônus dos rituais (exércitos do lado): metade do valor, como os do general.
			let buffAtk = 0;
			let buffDef = 0;
			for (const aid of this.battle[role].armies)
			{
				const army = this.g.s.armies[aid];
				if (army)
				{
					buffAtk = Math.max(buffAtk, this.g.buffBonus(army, "attack"));
					buffDef = Math.max(buffDef, this.g.buffBonus(army, "defense"));
				}
			}
			armor = Math.max(0.5, armor + buffDef * 0.5 + (faction ? this.g.upgradeBonus(faction, "defense") : 0));
			return {
				"units": list.map(e => Object.assign({}, e, unitStats(e))).concat(
					// Reforços: os do aliado chegam um pouco antes (aos 40 s), os próprios aos 50 s.
					this.sides[role].entries.filter(e => e.reserve).map((e, i) => Object.assign(this.entryOf(e, role), unitStats(this.entryOf(e, role)),
						{ "arrive": (e.ally ? 40 : 50) + 6 * i, "allyName": e.ally ? this.D.factionName(e.ally) : null }))),
				"support": sup.powers.map(p => ({ "id": p.id, "type": p.type, "name": p.name, "icon": p.icon, "desc": p.desc, "kills": this.killsNeeded(p, role) })),
				"ready": sup.ready,
				"dps": Math.max(0.5, 1 + (this.D.factions[faction]?.attackBonus || 0) + (role == "attacker" && g ? g.attack * 0.5 : 0) + buffAtk * 0.5 + (faction ? this.g.upgradeBonus(faction, "attack") : 0)),
				"morale": this.D.factions[faction]?.morale ?? 1,
				"armor": armor,
				"regen": this.D.factions[faction]?.regen || 0,
				"landing": role == "attacker" && this.battle.kind == "landing"
			};
		};
		return {
			"features": this.features(),
			"aspect": aspect || 1,
			"terrain": this.pdef.terrain,
			"weather": this.weather(),
			"defender": this.playerRole == "defender" ? 1 : 2,
			"seed": Math.floor(this.rng() * 1e9) + 1,
			"sides": {
				"1": sideOpts(deploy.player, this.playerRole),
				"2": sideOpts(deploy.enemy, this.enemyRole)
			}
		};
	}

	/** Unidades 3D de cada unidade e facção (tools/art/build_3d.py). */
	static units3D()
	{
		if (!WH40KBattleSetup.cached3D)
			WH40KBattleSetup.cached3D = Engine.ReadJSONFile(WH40K_DATA_DIR + "units3d.json");
		return WH40KBattleSetup.cached3D;
	}

	/**
	 * Configuração da batalha 3D (mapa maps/random/wh40k_battle, trigger
	 * maps/scripts/WH40KBattle.js): os mesmos batalhões, posições, ordens e
	 * apoio do desdobramento, com as unidades 3D. O jogador é o jogador 1.
	 * Os reforços (aliados) entram na reserva, no fundo da zona.
	 */
	battle3DSettings(deploy)
	{
		const map = WH40KBattleSetup.units3D();
		const settings = { "armies": {}, "generals": {}, "support": {}, "supportReady": {}, "pod": {}, "terrain": this.pdef.terrain, "features": this.features() };
		const civs = {};
		const names = {};
		for (const [p, list, role] of [[1, deploy.player, this.playerRole], [2, deploy.enemy, this.enemyRole]])
		{
			const faction = this.factionOf(role);
			const fac = map.factions[faction] || map.factions.imperial;
			civs[p] = fac.civ;
			names[p] = this.D.factionName(faction);
			const reserves = this.sides[role].entries.filter(e => e.reserve).map((e, i, all) => Object.assign(this.entryOf(e, role), {
				"order": "reserve",
				"x": +(0.5 + (i - (all.length - 1) / 2) * Math.min(0.1, 0.84 / Math.max(1, all.length))).toFixed(3),
				"y": p == 1 ? 0.96 : 0.04
			}));
			settings.armies[p] = [];
			for (const e of list.concat(reserves))
			{
				if (e.general)
				{
					settings.generals[p] = { "template": fac.general, "name": e.name, "title": "", "portrait": e.portrait, "quotes": e.quotes, "x": e.x, "y": e.y, "order": e.order };
					continue;
				}
				const u = map.units[e.unit];
				if (!u)
					continue;
				settings.armies[p].push({
					"id": e.id, "template": u.template, "squad": u.squad, "lead": u.lead, "count": u.count, "x": e.x, "y": e.y, "order": e.order,
					"strength": e.strength, "name": e.name, "portrait": e.portrait, "quotes": e.quotes, "unitName": e.unitName, "category": e.category
				});
			}
			const sup = this.supportFor(role);
			settings.support[p] = sup.powers.map(pw => ({ "id": pw.id, "type": pw.type, "name": pw.name, "icon": pw.icon, "desc": pw.desc, "kills": this.killsNeeded(pw, role) }));
			settings.supportReady[p] = sup.ready;
			settings.pod[p] = fac.pod;
		}
		return { "settings": settings, "civs": civs, "names": names };
	}

	/**
	 * Resultado da batalha 2D -> resultado da campanha.
	 * res: { winner: 1|2, battalions: {1: {id: força}, 2: {...}}, generals: {1, 2}, kills }
	 */
	applyCombat(res)
	{
		const battle = this.g.refreshBattle(this.battle) || this.battle;
		const strengths = Object.assign({}, res.battalions[1] || {}, res.battalions[2] || {});
		const generalsAlive = {};
		if (res.generals[1] !== null && res.generals[1] !== undefined)
			generalsAlive[this.playerRole] = !!res.generals[1];
		if (res.generals[2] !== null && res.generals[2] !== undefined)
			generalsAlive[this.enemyRole] = !!res.generals[2];
		const powers = {};
		if (res.powers)
		{
			powers[this.playerRole] = res.powers[1] || 0;
			powers[this.enemyRole] = res.powers[2] || 0;
		}
		const report = this.g.applyBattle(battle, {
			"winner": res.winner == 1 ? this.playerRole : this.enemyRole,
			"strengths": strengths,
			"generalsAlive": generalsAlive,
			"powers": powers
		});
		report.lines.unshift("Baixas causadas: você " + (res.kills[1] || 0) + ", inimigo " + (res.kills[2] || 0) + " (" + Math.floor(res.time / 60) + " min " + (res.time % 60) + " s de combate).");
		return report;
	}
}
