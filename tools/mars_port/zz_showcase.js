/**
 * Vitrine (rodada por tools/mars_port/showcase.sh; não faz parte do jogo):
 * põe as construções e unidades da civ do jogador 1 perto do centro dele e
 * leva a câmera por elas (notificação "showcase-camera", tratada por
 * zz_showcase_gui.js), para conferir os modelos no jogo.
 */
const SHOWCASE = {
	"imperial": {
		"units": ["support_worker", "battalion_infantry_guardsman", "battalion_infantry_grenadier", "vehicle_chimera", "vehicle_leman_russ", "aircraft_valkyrie"],
	},
	"necron": {
		"units": ["support_worker", "support_worker", "battalion_infantry_warrior", "battalion_infantry_immortal", "hero_necron_lord", "vehicle_monolith"],
	},
	"tau": {
		"units": ["support_worker", "battalion_infantry_fire_warrior", "battalion_infantry_pathfinder", "hero_shasel", "vehicle_xv8_crisis", "vehicle_xv8_crisis"],
	},
	// Facções DoW (tools/dow/factions.py): templates de units/<civ>/.
	"eldar": {
		"units": ["builder", "member_guardian", "wraithlord", "brightlance_grav", "falcon", "aircraft_nightwing"],
	},
	"marines": {
		"units": ["builder", "member_scout", "member_tactical", "land_speeder", "land_raider", "dreadnought"],
	},
	"structures": ["fortress", "reactor", "field", "barracks", "stable", "storehouse", "arsenal", "range", "comms_centre", "forge", "sentry_tower", "defense_tower", "at_position", "outpost",
		// Papéis das facções DoW (tools/dow/factions.py).
		"generator", "thermo", "armory", "banner", "fortress_dow", "turret", "listening_post"],
};

Trigger.prototype.ShowcaseSay = function(text)
{
	warn("[showcase] " + text);
};

Trigger.prototype.ShowcaseSpawn = function(template, x, z, angle)
{
	const ent = Engine.AddEntity(template);
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	cmpPosition.JumpTo(x, z);
	cmpPosition.SetYRotation(angle);
	Engine.QueryInterface(ent, IID_Ownership).SetOwner(1);
	return ent;
};

Trigger.prototype.ShowcaseStart = function()
{
	const civ = QueryPlayerIDInterface(1, IID_Identity).GetCiv();
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const centre = cmpRangeManager.GetEntitiesByPlayer(1).find(ent => /\/(civil_centre|hq)$/.test(cmpTemplateManager.GetCurrentTemplateName(ent)));
	const c = Engine.QueryInterface(centre, IID_Position).GetPosition2D();
	// Para dentro do mapa: as fileiras crescem na direção do centro dele.
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	const half = cmpTerrain.GetMapSize() / 2;
	const dz = c.y > half ? -1 : 1;
	const dx = c.x > half ? -1 : 1;
	// Limpa a área (árvores, pedras, animais).
	for (const ent of cmpRangeManager.ExecuteQuery(centre, 0, 260, [0], IID_Position, false))
		Engine.DestroyEntity(ent);

	const stops = [];
	const units = (SHOWCASE[civ] || { "units": [] }).units;
	units.forEach((name, i) => {
		const x = c.x + dx * (35 + (i % 3) * 22);
		const z = c.y + dz * (25 + Math.floor(i / 3) * 26);
		this.ShowcaseSpawn("units/" + civ + "/" + name, x, z, Math.PI);
	});
	stops.push({ "label": "unidades", "x": c.x + dx * 57, "z": c.y + dz * 38 });
	const structures = SHOWCASE.structures.filter(name => cmpTemplateManager.TemplateExists("structures/" + civ + "/" + name));
	structures.forEach((name, i) => {
		const row = Math.floor(i / 2);
		const z = c.y + dz * (85 + row * 48);
		const ent = this.ShowcaseSpawn("structures/" + civ + "/" + name, c.x + dx * (i % 2 ? 60 : 5), z, Math.PI + 0.5);
		// Limite de inclinação (ZZ_BuildSlope.js): desnível medido e resultado.
		const cmpBuild = Engine.QueryInterface(ent, IID_BuildRestrictions);
		if (cmpBuild)
		{
			const ground = cmpBuild.GetGroundDrop();
			const check = cmpBuild.CheckPlacement();
			this.ShowcaseSay("inclinação " + name + ": desnível " + (ground ? ground.drop.toFixed(1) + " de " + cmpBuild.MaxGroundDrop(ground.size).toFixed(1) : "?") +
				" -> " + (check.success ? "aceita" : check.message));
		}
		if (i % 2)
			stops.push({ "label": structures[i - 1] + " e " + name, "x": c.x + dx * 32, "z": z });
	});
	stops.unshift({ "label": "centro", "x": c.x, "z": c.y });
	this.ShowcaseSay("civ " + civ + ", " + stops.length + " paradas");
	this.DoAfterDelay(2000, "ShowcaseCamera", { "stops": stops, "index": 0 });
};

Trigger.prototype.ShowcaseCamera = function(data)
{
	const stop = data.stops[data.index];
	if (!stop)
	{
		this.ShowcaseSay("fim");
		return;
	}
	this.ShowcaseSay("camera " + data.index + " " + stop.label);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).PushNotification({
		"type": "showcase-camera", "players": [1], "x": stop.x, "z": stop.z
	});
	++data.index;
	this.DoAfterDelay(9000, "ShowcaseCamera", data);
};

Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger).DoAfterDelay(1500, "ShowcaseStart", {});
