/**
 * Vitrine (rodada por tools/mars_port/showcase.sh; não faz parte do jogo):
 * põe as construções e unidades da civ do jogador 1 perto do centro dele e
 * leva a câmera por elas (notificação "showcase-camera", tratada por
 * zz_showcase_gui.js), para conferir os modelos no jogo.
 */
const SHOWCASE = {
	"imperial": {
		"units": ["member_cadian", "member_cadian", "member_kasrkin", "ogryn", "sentinel", "vehicle_leman_russ"],
	},
	"necron": {
		"units": ["member_warrior", "member_warrior", "member_immortal", "destroyer", "tomb_spyder", "monolith"],
	},
	"tau": {
		"units": ["builder", "member_fire_warrior", "member_pathfinder", "member_vespid", "member_vespid", "crisis"],
	},
	// Facções DoW (tools/dow/factions.py): templates de units/<civ>/.
	"eldar": {
		"units": ["builder", "member_swooping_hawk", "member_warp_spider", "member_swooping_hawk", "member_harlequin", "member_fire_dragon", "falcon", "brightlance_grav", "aircraft_nightwing"],
	},
	"orks": {
		"units": ["hero_warboss", "member_boy", "member_shoota", "member_meganob", "killa_kan", "wartrak", "looted_wagon", "aircraft_fighta_bommer"],
	},
	"chaos": {
		"units": ["member_havoc", "member_possessed", "member_horror", "member_obliterator", "hero_lord", "hero_sorcerer", "hero_daemon_prince", "bloodthirster", "defiler", "chaos_predator", "chaos_rhino", "aircraft_hell_talon"],
	},
	"dark_eldar": {
		"units": ["member_kabalite", "member_wych", "member_incubus", "member_trueborn", "raider", "raider"],
	},
	"marines_blood_angels": {
		"units": ["builder", "member_assault", "member_tactical", "member_tactical_flamer", "member_terminator", "dreadnought", "land_speeder", "land_raider"],
	},
	"marines": {
		"units": ["builder", "member_assault", "member_seraphim", "member_assault", "member_seraphim", "member_tactical", "land_speeder", "land_raider"],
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
	const flyers = [];
	units.forEach((name, i) => {
		const x = c.x + dx * (35 + (i % 3) * 22);
		const z = c.y + dz * (25 + Math.floor(i / 3) * 26);
		const ent = this.ShowcaseSpawn("units/" + civ + "/" + name, x, z, Math.PI);
		if (Engine.QueryInterface(ent, IID_JetPack))
			flyers.push({ "ent": ent, "x": x, "z": z });
	});
	// Quem voa (JetPack.js) só decola andando: vai e volta sem parar.
	if (flyers.length)
	{
		this.ShowcaseSay("voadores: " + flyers.length);
		this.DoAfterDelay(1500, "ShowcaseFly", { "flyers": flyers, "dx": dx, "dz": dz, "leg": 0 });
	}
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
		// Uma parada por prédio (câmera perto: efeitos e detalhes).
		stops.push({ "label": name, "x": c.x + dx * (i % 2 ? 60 : 5), "z": z });
	});
	stops.unshift({ "label": "centro", "x": c.x, "z": c.y });
	this.ShowcaseSay("civ " + civ + ", " + stops.length + " paradas");
	this.DoAfterDelay(2000, "ShowcaseCamera", { "stops": stops, "index": 0 });
};

Trigger.prototype.ShowcaseFly = function(data)
{
	const away = data.leg % 2 == 0;
	for (const f of data.flyers)
	{
		const cmpUnitAI = Engine.QueryInterface(f.ent, IID_UnitAI);
		if (cmpUnitAI)
			cmpUnitAI.Walk(f.x + (away ? data.dx * 60 : 0), f.z + (away ? data.dz * 15 : 0), false);
	}
	++data.leg;
	this.DoAfterDelay(1200, "ShowcaseFlyLog", data);
	this.DoAfterDelay(7000, "ShowcaseFly", data);
};

Trigger.prototype.ShowcaseFlyLog = function(data)
{
	const state = data.flyers.map(f => {
		const cmpJetPack = Engine.QueryInterface(f.ent, IID_JetPack);
		return cmpJetPack ? (cmpJetPack.IsFlying() ? "voando" : "no chão") + " h" + cmpJetPack.height.toFixed(1) + " comb " + cmpJetPack.GetFuel().toFixed(0) : "?";
	});
	this.ShowcaseSay("voo: " + state.join(", "));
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
	this.DoAfterDelay(6000, "ShowcaseCamera", data);
};

Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger).DoAfterDelay(1500, "ShowcaseStart", {});
