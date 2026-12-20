/**
 * Som da campanha: músicas (campanha e batalha) e efeitos da batalha 2D.
 * Músicas: audio/music/w40k/*.ogg (as do mod) (Kevin MacLeod, incompetech.com, CC-BY 4.0).
 * Efeitos: audio/interface/wh40k/*.ogg, sintetizados por tools/audio/gen_sfx.py.
 * Os efeitos têm limite de frequência para a batalha não virar ruído.
 */
const WH40K_MUSIC = {
	"campaign": ["w40k/Crusade_Heavy_Industry.ogg", "w40k/Dark_Times.ogg", "w40k/Death_of_Kings.ogg", "w40k/Gregorian_Chant.ogg"],
	"battle": ["w40k/Five_Armies.ogg", "w40k/Black_Vortex.ogg", "w40k/Volatile_Reaction.ogg", "w40k/Clash_Defiant.ogg"]
};
/** Tema de cada grupo de facções (tocado junto com as faixas da campanha). */
const WH40K_MUSIC_THEMES = {
	"imperium": ["w40k/Heroic_Age.ogg"], "secessionists": ["w40k/Heroic_Age.ogg"],
	"chaos": ["w40k/Unholy_Knight.ogg", "w40k/Darkest_Child.ogg"], "orks": ["w40k/Rites.ogg"],
	"mechanicus": ["w40k/Mechanolith.ogg"], "necrons": ["w40k/Crypto.ogg"],
	"tyranids": ["w40k/Lightless_Dawn.ogg"], "xenos": ["w40k/Gathering_Darkness.ogg", "w40k/Lightless_Dawn.ogg"]
};
const WH40K_SFX_DIR = "audio/interface/wh40k/";
const WH40K_SFX_VARIANTS = { "las": 3, "bolt": 3, "auto": 2, "cannon": 2, "explosion": 3 };
/** Intervalo mínimo (ms) entre dois sons do mesmo grupo. */
const WH40K_SFX_GAP = {
	"las": 70, "bolt": 90, "auto": 260, "cannon": 350, "explosion": 160, "flamer": 600, "chainsword": 300,
	"artillery": 900, "bomber": 3000, "bombs": 1500, "orbital": 1200, "drop_pod": 600, "warp": 800, "horn": 3000,
	"ui_card": 150, "ui_click": 60, "panic": 2500
};
/** Ambiente de cada paleta de planeta (audio/interface/wh40k/amb_<nome>.ogg, ~20 s). */
const WH40K_AMBIENT = {
	"hive": "hive", "fortress": "hive", "tau": "hive", "agri": "jungle", "bio": "jungle", "ice": "wind", "station": "station",
	"rok": "station", "volcanic": "lava", "forge": "lava", "tomb": "tomb", "warp": "warp", "khorne": "warp", "nurgle": "warp",
	"tzeentch": "warp", "slaanesh": "warp", "dark": "warp"
};
const WH40K_AMBIENT_EVERY = 21000;
/** Unidades com lança-chamas (pelo id). */
const WH40K_FLAME_RE = /flame|burna|infernus|blightspawn|hellhound|redeemer|warpflamer|aggressor|bommer/;

class WH40KSound
{
	constructor()
	{
		this.last = {};
		this.musicState = null;
		this.window = [];
	}

	/** Tema musical da facção do jogador (WH40K_MUSIC_THEMES). */
	setTheme(faction, D)
	{
		const group = faction == "mechanicus" ? "mechanicus" : faction == "necrons" ? "necrons" : faction == "tyranids" ? "tyranids" :
			D?.factions[faction]?.pact?.group;
		this.theme = WH40K_MUSIC_THEMES[group] || WH40K_MUSIC_THEMES[["imperium", "chaos", "orks", "secessionists"].indexOf(group) == -1 ? "xenos" : group] || [];
		this.musicState = null;
	}

	music(state)
	{
		if (this.musicState == state || !WH40K_MUSIC[state])
			return;
		this.musicState = state;
		try
		{
			// O tema da facção abre a campanha e volta entre as faixas gerais.
			const tracks = state == "campaign" && this.theme ? this.theme.concat(WH40K_MUSIC[state]) : WH40K_MUSIC[state].slice();
			// Começa por uma faixa diferente a cada vez.
			const k = Math.floor(Math.random() * tracks.length);
			Engine.ClearPlaylist();
			for (const t of tracks.slice(k).concat(tracks.slice(0, k)))
				Engine.AddPlaylistItem("audio/music/" + t);
			Engine.StartPlaylist(true);
		}
		catch (e)
		{
			warn("40k Wars: música indisponível: " + e);
		}
	}

	/** Toca um efeito, respeitando o intervalo do grupo e no máximo 7 sons a cada 400 ms. */
	play(group, force)
	{
		const now = Date.now();
		if (!force && now - (this.last[group] || 0) < (WH40K_SFX_GAP[group] || 100))
			return false;
		this.window = this.window.filter(t => now - t < 400);
		if (!force && this.window.length >= 7)
			return false;
		this.last[group] = now;
		this.window.push(now);
		const n = WH40K_SFX_VARIANTS[group];
		const file = WH40K_SFX_DIR + group + (n ? "_" + (1 + Math.floor(Math.random() * n)) : "") + ".ogg";
		try
		{
			Engine.PlayUISound(file, false);
		}
		catch (e)
		{
			return false;
		}
		return true;
	}

	/** Gritos de guerra dos dois lados no início da batalha (factions.json: warcry). */
	warcry(mine, theirs)
	{
		this.play("horn", true);
		for (const cry of [mine, theirs])
			if (cry)
				try
				{
					Engine.PlayUISound(WH40K_SFX_DIR + "warcry_" + cry + ".ogg", false);
				}
				catch (e)
				{
					// sem o arquivo: só a trompa
				}
	}

	/** Som ambiente do planeta aberto (chamado no tique; um trecho a cada ~21 s). */
	ambient(palette)
	{
		const name = WH40K_AMBIENT[palette];
		const now = Date.now();
		if (!name || (this.ambientName == name && now - (this.ambientAt || 0) < WH40K_AMBIENT_EVERY))
			return;
		this.ambientName = name;
		this.ambientAt = now;
		try
		{
			Engine.PlayUISound(WH40K_SFX_DIR + "amb_" + name + ".ogg", false);
		}
		catch (e)
		{
			// sem ambiente
		}
	}

	ui(name)
	{
		this.play("ui_" + name);
	}

	/** Som do disparo de uma unidade da batalha 2D (u: unidade do WH40KCombat). */
	shot(u, melee, D)
	{
		if (melee)
			return this.play("chainsword");
		const def = D && D.unitById[u.unit];
		const id = u.unit || "";
		if (WH40K_FLAME_RE.test(id))
			return this.play("flamer");
		if (u.category == "air")
			return this.play("auto");
		if (u.category == "vehicle" || u.category == "general")
			return this.play(u.range >= 0.18 ? "artillery" : u.range >= 0.12 ? "cannon" : "auto");
		const f = def ? def.faction : "";
		if (f == "imperial" && def.group == "guard" || f == "tau" || f == "eldar" || f == "necrons")
			return this.play("las");
		if (f == "thousand_sons" && /shaman|horror/.test(id))
			return this.play("warp");
		return this.play("bolt");
	}

	/** Eventos da batalha 2D (os mesmos dos efeitos visuais). */
	battleEvent(ev, D)
	{
		switch (ev.type)
		{
		case "shot":
			if (ev.from)
				this.shot(ev.from, false, D);
			break;
		case "melee":
			this.shot(ev.from || {}, true, D);
			break;
		case "death":
			if (ev.category != "infantry")
				this.play("explosion");
			break;
		case "droppod":
			this.play("drop_pod", true);
			break;
		case "flyover":
			this.play("bomber", true);
			break;
		case "explosion":
		case "impact":
		case "orbital":
			this.play("explosion");
			break;
		case "laser":
			this.play("orbital", true);
			break;
		case "ability":
			this.play(ev.kind == "smite" || ev.kind == "teleport" ? "warp" : ev.kind == "warcry" || ev.kind == "inspire" ? "horn" : "ui_card", true);
			break;
		case "wallbreak":
			this.play("explosion", true);
			break;
		case "panic":
			this.play("panic");
			break;
		}
	}
}
