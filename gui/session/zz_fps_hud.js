/**
 * warhr (Modo FPS) — interface em primeira pessoa (gui/session/session_objects/fps_hud.xml).
 *
 * Câmera: a cada quadro, Engine.SetCameraData põe a câmera na cabeça do avatar,
 * com guinada e arfagem controladas pelo jogador. A posição é interpolada pelo
 * relógio da simulação (cada turno traz a hora exata), não pela hora em que o
 * turno chegou, que varia e fazia a imagem tremer. A altura dos olhos vem de
 * "view.height.min" (gui/common/zz_fps_config.js).
 *
 * Mira: fica sempre no centro da tela. O cursor do sistema fica oculto e o
 * movimento do mouse gira a visão; como o motor não deixa recentralizar o
 * cursor, encostá-lo na borda continua girando. Botão direito arrastado e as
 * setas também giram. Na terceira pessoa, V liga a mira livre (cursor visível).
 *
 * Teclas: WASD andar, Shift correr, botão esquerdo atirar, R recarregar,
 * 1/2/3 ou roda trocar de arma, G granada, F golpe de espada-serra, Q habilidade, E atacar ponto
 * (esquadrão), Z comigo, X segurar, C primeira/terceira pessoa, V modo de mira,
 * [ ] sensibilidade, F1 ajuda, F10 menu.
 */
var g_FPS = {
	"active": false,
	"tries": 0,
	"status": null,
	"data": null,
	"keys": {},
	"mouse": { "x": 0, "y": 0, "left": false, "right": false, "dragX": 0, "dragY": 0, "lookX": 0, "lookY": 0, "seen": false, "moved": false },
	"yaw": 0,
	"pitch": 0.06,
	"view": "first",
	"freeAim": false,
	"clock": null,
	"lastRt": 0,
	"tpCam": null,
	"sens": 1,
	"samples": [],
	"lastFrame": 0,
	"move": { "dx": 0, "dz": 0, "sprint": false, "yaw": 0, "sent": 0 },
	"lookSent": 0,
	"lookYaw": 0,
	"nextFire": 0,
	"semiLatch": false,
	"shotsPending": 0,
	"recoil": 0,
	"shake": 0,
	"muzzleUntil": 0,
	"hitUntil": 0,
	"hitKill": false,
	"damageUntil": 0,
	"seen": { "hit": 0, "kill": 0, "damage": 0, "msg": 0 },
	"intro": { "text": "", "until": 0 },
	"feed": [],
	"helpOpen": false,
	"cursor": "",
	"outcomeShown": false
};

var FPS_KEY = {
	"forward": [119], "back": [115], "left": [97], "right": [100],
	"sprint": [1073742049, 1073742053],
	"turnLeft": [1073741904], "turnRight": [1073741903], "lookUp": [1073741906], "lookDown": [1073741905],
	"reload": [114], "grenade": [103], "melee": [102], "ability": [113],
	"weapon1": [49], "weapon2": [50], "weapon3": [51], "squadAttack": [101], "squadFollow": [122], "squadHold": [120],
	"view": [99], "aimMode": [118], "crouch": [1073742048, 1073742052], "jump": [32], "dash": [116],
	"support1": [52], "support2": [53], "support3": [54], "sensDown": [91], "sensUp": [93], "help": [1073741882], "objectives": [9]
};

/** Teclas de atalho do jogo que continuam valendo durante o modo. */
var FPS_HOTKEY_WHITELIST = ["session.gui.menu.toggle", "pause", "chat", "screenshot", "bigscreenshot", "togglefullscreen",
	"session.gui.toggle", "summary", "silhouettes", "session.savedgames.quicksave", "session.savedgames.quickload",
	"session.timewarp.fastforward", "session.timewarp.rewind", "camera.zoom.wheel.in", "camera.zoom.wheel.out",
	"profile.toggle", "profile2.toggle", "console.toggle", "showsky", "wireframe", "fps.toggle"];

var FPS_HIDE = ["minimapPanel", "supplementalSelectionDetails", "selectionDetails", "unitCommands", "topPanel", "panelEntityPanel", "researchProgress"];

var FPS_MSG_KINDS_BIG = ["title", "intro", "objective", "fail", "outro", "ability"];

function fpsObj(name)
{
	return Engine.GetGUIObjectByName(name);
}

/** Atribui um tamanho em unidades da interface só se os números forem válidos. */
function fpsSetSize(obj, l, t, r, b, what)
{
	if (![l, t, r, b].every(isFinite))
	{
		if (!g_FPS.warnedSize)
			warn("warhr (Modo FPS): tamanho inválido em " + what);
		g_FPS.warnedSize = true;
		return;
	}
	obj.size = l + " " + t + " " + r + " " + b;
}

function fpsInit()
{
	const status = Engine.GuiInterfaceCall("FpsGetStatus", {});
	if (!status)
	{
		// Talvez a simulação ainda não tenha começado: tenta mais algumas vezes.
		return;
	}
	g_FPS.active = true;
	g_FPS.status = status;
	g_FPS.data = Engine.ReadJSONFile("simulation/data/w40k/game.json");
	g_FPS.race = g_FPS.data.Races[status.race];
	g_FPS.enemyRace = g_FPS.data.Races[status.enemy];
	g_FPS.cls = g_FPS.race.classes[status.cls];
	g_FPS.yaw = status.yaw || 0;
	g_FPS.sens = +(Engine.ConfigDB_GetValue("user", "fps.sensitivity") || 1) || 1;
	g_FPS.freeAim = Engine.ConfigDB_GetValue("user", "fps.freeaim") == "true";

	for (const name of FPS_HIDE)
	{
		const obj = Engine.TryGetGUIObjectByName(name);
		if (obj)
			obj.hidden = true;
	}
	fpsObj("fpsHud").hidden = false;
	fpsObj("fpsPortrait").sprite = "stretched:" + (Engine.TextureExists("art/textures/ui/" + g_FPS.cls.portrait) ? g_FPS.cls.portrait : g_FPS.race.emblem);
	fpsObj("fpsClassName").caption = g_FPS.cls.name;
	fpsObj("fpsMissionTitle").caption = status.title;
	fpsObj("fpsHelpText").caption = fpsHelpText();

	// O mouse do RTS fica desligado; ao sair da partida, a câmera volta ao normal.
	const nextPage = getNextPageOpenRequest;
	getNextPageOpenRequest = function()
	{
		fpsRestoreCameraConfig();
		Engine.ResetCursor();
		return nextPage.apply(this, arguments);
	};
	const origCursor = updateCursorAndTooltip;
	updateCursorAndTooltip = function()
	{
		if (g_FPS.active && !fpsUiOpen())
			return;
		g_FPS.cursor = "";
		return origCursor.apply(this, arguments);
	};
	fpsSample(status);
	fpsUpdateHud();
	fpsCommand("fps-view", { "first": true });
	g_FPS.autotest = Engine.ConfigDB_GetValue("user", "fps.autotest") == "true";
	g_FPS.autotestStart = Date.now();
}

/**
 * Teste automático (configuração fps.autotest=true): anda, gira, atira, joga
 * granada, usa a habilidade e alterna a câmera, para conferir o modo sem mãos.
 */
function fpsAutotest(now)
{
	const t = (now - g_FPS.autotestStart) / 1000;
	const scr = fpsScreen();
	g_FPS.mouse.seen = true;
	g_FPS.mouse.x = scr.w / 2;
	g_FPS.mouse.y = scr.h / 2;
	if (t > 6 && t < 9)
		g_FPS.mouse.lookX += 9;
	g_FPS.keys[119] = t > 2 && t < 20;
	g_FPS.keys[115] = t > 21 && t < 25.5; // anda de costas na 3ª pessoa, atirando
	g_FPS.keys[1073742049] = t > 12 && t < 18;
	g_FPS.mouse.left = t > 4 && (Math.floor(t * 2) % 3) != 0;
	const once = (at, fn) => {
		if (t >= at && !g_FPS["auto" + at])
		{
			g_FPS["auto" + at] = true;
			fn();
		}
	};
	once(10, () => fpsKeyPressed(103));
	once(14, () => fpsKeyPressed(113));
	once(20, () => fpsKeyPressed(99));
	once(26, () => fpsKeyPressed(99));
	once(5, () => fpsKeyPressed(32)); // pula (se for leve)
	once(9.5, () => fpsKeyPressed(116)); // arrancada
	once(16, () => fpsKeyPressed(52)); // apoio: reconhecimento
	once(17, () => fpsKeyPressed(53)); // apoio: rajada
	once(19, () => fpsKeyPressed(54)); // apoio: bombardeio
	once(21, () => fpsKeyPressed(1073742048)); // agacha na 3ª pessoa: S apertado, mas deve ficar parado atirando
	once(25, () => fpsKeyPressed(1073742048));
	once(8.6, () => fpsKeyPressed(102));
	once(28, () => fpsKeyPressed(51));
	once(32, () => fpsKeyPressed(1073741882));
	once(35, () => fpsKeyPressed(1073741882));
}

/** Menu, chat ou janela aberta: o mouse volta a ser do jogo. */
function fpsUiOpen()
{
	return Engine.IsPaused() ||
		typeof g_Menu != "undefined" && g_Menu && g_Menu.isOpen ||
		typeof g_Chat != "undefined" && g_Chat && g_Chat.ChatWindow && g_Chat.ChatWindow.isOpen() ||
		false;
}

function fpsCanAct()
{
	const s = g_FPS.status;
	return g_FPS.active && s && s.alive && !s.outcome && !g_IsObserver && !fpsUiOpen();
}

// ------------------------------------------------------------- entrada ----

function fpsKeyIs(name, sym)
{
	return FPS_KEY[name].indexOf(sym) != -1;
}

function fpsHeld(name)
{
	return FPS_KEY[name].some(k => g_FPS.keys[k]);
}

{
	const origBefore = handleInputBeforeGui;
	handleInputBeforeGui = function(ev, hoveredObject)
	{
		if (g_FPS.active && fpsHandleBefore(ev))
			return true;
		return origBefore.apply(this, arguments);
	};
	const origAfter = handleInputAfterGui;
	handleInputAfterGui = function(ev)
	{
		if (g_FPS.active && fpsHandleAfter(ev))
			return true;
		return origAfter.apply(this, arguments);
	};
}

function fpsHandleBefore(ev)
{
	if (ev.type == "mousemotion")
	{
		const m = g_FPS.mouse;
		if (m.seen)
		{
			const dx = ev.x - m.x, dy = ev.y - m.y;
			if (m.right)
			{
				m.dragX += dx;
				m.dragY += dy;
			}
			else
			{
				m.lookX += dx;
				m.lookY += dy;
			}
			if (dx || dy)
				m.moved = true;
		}
		m.x = ev.x;
		m.y = ev.y;
		m.seen = true;
		return false;
	}
	if (ev.type == "mousebuttonup")
	{
		// Soltar os botões sempre vale, mesmo sobre a interface.
		if (ev.button == SDL_BUTTON_LEFT)
		{
			g_FPS.mouse.left = false;
			g_FPS.semiLatch = false;
		}
		if (ev.button == SDL_BUTTON_RIGHT)
			g_FPS.mouse.right = false;
		return false;
	}
	if (fpsUiOpen())
		return false;

	if (ev.type == "hotkeydown" || ev.type == "hotkeyup" || ev.type == "hotkeypress")
	{
		if (ev.type == "hotkeydown" && ev.hotkey == "camera.zoom.wheel.in")
			fpsCycleWeapon(-1);
		else if (ev.type == "hotkeydown" && ev.hotkey == "camera.zoom.wheel.out")
			fpsCycleWeapon(1);
		return FPS_HOTKEY_WHITELIST.indexOf(ev.hotkey) == -1;
	}

	if (ev.type == "keydown" || ev.type == "keyup")
	{
		const sym = ev.keysym && ev.keysym.sym;
		if (sym === undefined)
			return false;
		const down = ev.type == "keydown";
		const was = !!g_FPS.keys[sym];
		g_FPS.keys[sym] = down;
		if (down && !was)
			fpsKeyPressed(sym);
		// Deixa passar Esc, Enter (chat), F2 (captura), F10 (menu) etc.
		for (const name in FPS_KEY)
			if (fpsKeyIs(name, sym))
				return true;
		return false;
	}
	return false;
}

function fpsHandleAfter(ev)
{
	if (ev.type == "mousebuttondown")
	{
		if (ev.button == SDL_BUTTON_LEFT)
		{
			g_FPS.mouse.left = true;
		}
		else if (ev.button == SDL_BUTTON_RIGHT)
		{
			g_FPS.mouse.right = true;
			g_FPS.mouse.dragX = 0;
			g_FPS.mouse.dragY = 0;
		}
		else if (ev.button == SDL_BUTTON_MIDDLE && fpsCanAct())
			fpsMelee();
		return true;
	}
	if (ev.type == "mousebuttonup")
		return true;
	return false;
}

function fpsKeyPressed(sym)
{
	if (fpsKeyIs("help", sym))
	{
		g_FPS.helpOpen = !g_FPS.helpOpen;
		fpsObj("fpsHelp").hidden = !g_FPS.helpOpen;
		return;
	}
	if (fpsKeyIs("objectives", sym))
	{
		g_FPS.helpOpen = !g_FPS.helpOpen;
		fpsObj("fpsHelp").hidden = !g_FPS.helpOpen;
		return;
	}
	if (fpsKeyIs("crouch", sym))
	{
		g_FPS.crouched = !g_FPS.crouched;
		fpsCommand("fps-crouch", { "on": g_FPS.crouched });
		return;
	}
	if (fpsKeyIs("view", sym))
	{
		g_FPS.view = g_FPS.view == "first" ? "third" : "first";
		g_FPS.tpCam = null;
		fpsCommand("fps-view", { "first": g_FPS.view == "first" });
		return;
	}
	if (fpsKeyIs("aimMode", sym))
	{
		g_FPS.freeAim = !g_FPS.freeAim;
		Engine.ConfigDB_CreateAndSaveValue("user", "fps.freeaim", String(g_FPS.freeAim));
		fpsFeed(g_FPS.freeAim ? "Mira livre (só na 3ª pessoa): cursor visível, bordas giram a visão." : "Mira no centro: o mouse gira a visão.");
		return;
	}
	if (fpsKeyIs("sensUp", sym) || fpsKeyIs("sensDown", sym))
	{
		g_FPS.sens = Math.max(0.3, Math.min(3, g_FPS.sens * (fpsKeyIs("sensUp", sym) ? 1.15 : 1 / 1.15)));
		Engine.ConfigDB_CreateAndSaveValue("user", "fps.sensitivity", g_FPS.sens.toFixed(2));
		fpsFeed("Sensibilidade: " + g_FPS.sens.toFixed(2));
		return;
	}
	if (!fpsCanAct())
		return;
	const support = ["support1", "support2", "support3"].findIndex(k => fpsKeyIs(k, sym));
	if (support != -1)
	{
		const p = fpsAimGround();
		fpsCommand("fps-support", { "power": ["recon", "strafe", "bombard"][support], "x": p ? p.x : NaN, "z": p ? p.z : NaN, "yaw": g_FPS.yaw });
	}
	else if (fpsKeyIs("jump", sym) || fpsKeyIs("dash", sym))
		fpsLightMove(fpsKeyIs("jump", sym) ? "jump" : "dash");
	else if (fpsKeyIs("reload", sym))
		fpsCommand("fps-reload", {});
	else if (fpsKeyIs("weapon1", sym))
		fpsSwitch(0);
	else if (fpsKeyIs("weapon2", sym))
		fpsSwitch(1);
	else if (fpsKeyIs("weapon3", sym))
		fpsSwitch(2);
	else if (fpsKeyIs("melee", sym))
		fpsMelee();
	else if (fpsKeyIs("ability", sym))
		fpsCommand("fps-ability", { "yaw": g_FPS.yaw });
	else if (fpsKeyIs("grenade", sym))
	{
		const p = fpsAimGround();
		if (p)
			fpsCommand("fps-grenade", { "x": p.x, "z": p.z });
	}
	else if (fpsKeyIs("squadAttack", sym))
	{
		const p = fpsAimGround();
		if (p)
			fpsCommand("fps-squad", { "mode": "attack", "x": p.x, "z": p.z });
	}
	else if (fpsKeyIs("squadFollow", sym))
		fpsCommand("fps-squad", { "mode": "follow" });
	else if (fpsKeyIs("squadHold", sym))
		fpsCommand("fps-squad", { "mode": "hold" });
}

/** Pulo (Espaço) e arrancada (T): só classes leves. O arco do pulo na câmera é local (suave). */
function fpsLightMove(kind)
{
	const s = g_FPS.status;
	if (!g_FPS.cls || !g_FPS.cls.light)
	{
		fpsFeed("Só unidades leves podem " + (kind == "jump" ? "pular." : "dar arrancadas."));
		return;
	}
	const now = Date.now();
	const M = g_FPS.data.LightMoves[kind];
	if (kind == "jump")
	{
		if (g_FPS.crouched || now < (g_FPS.jumpNext || 0))
			return;
		g_FPS.jumpAt = now;
		g_FPS.jumpNext = now + M.cooldown;
		fpsCommand("fps-jump", {});
	}
	else
	{
		if (s && s.dashCd > 0)
			return;
		g_FPS.crouched = false;
		fpsCommand("fps-dash", { "yaw": g_FPS.yaw });
	}
}

/** Altura do pulo agora (m), pelo arco local. */
function fpsJumpHeight(now)
{
	const J = g_FPS.data && g_FPS.data.LightMoves && g_FPS.data.LightMoves.jump;
	if (!J || !g_FPS.jumpAt)
		return 0;
	const t = (now - g_FPS.jumpAt) / J.duration;
	return t > 0 && t < 1 ? 4 * J.height * t * (1 - t) : 0;
}

/** Golpe rápido (F): espada-serra (ou o punho do Centurião), com o golpe na tela. */
function fpsMelee()
{
	const now = Date.now();
	const m = g_FPS.data.Melee[g_FPS.cls.melee];
	if (now < (g_FPS.nextMelee || 0))
		return;
	g_FPS.nextMelee = now + m.cooldown;
	g_FPS.meleeStart = now;
	g_FPS.meleeViewmodel = m.viewmodel || "";
	if (m.sound)
		Engine.PlayUISound(m.sound, false);
	fpsCommand("fps-melee", { "yaw": g_FPS.yaw });
}

function fpsCommand(type, data)
{
	Engine.PostNetworkCommand(Object.assign({ "type": type }, data));
}

function fpsSwitch(slot)
{
	const s = g_FPS.status;
	if (!s || slot == s.slot || slot >= s.weapons.length)
		return;
	fpsCommand("fps-switch", { "slot": slot });
	s.slot = slot;
	g_FPS.nextFire = Date.now() + 350;
}

function fpsCycleWeapon(dir)
{
	const s = g_FPS.status;
	if (!fpsCanAct() || !s)
		return;
	fpsSwitch((s.slot + dir + s.weapons.length) % s.weapons.length);
}

// ---------------------------------------------------------------- mira ----

function fpsScreen()
{
	const size = fpsObj("fpsHud").getComputedSize();
	const scale = +Engine.ConfigDB_GetValue("user", "gui.scale") || 1;
	return { "w": size.right * scale, "h": size.bottom * scale, "scale": scale };
}

/** Mira livre (cursor visível): só na terceira pessoa e se o jogador ligou (V). */
function fpsFreeAim()
{
	return g_FPS.freeAim && g_FPS.view == "third";
}

/** Ponto da tela (pixels) para onde a arma aponta: o centro, salvo na mira livre. */
function fpsAimPoint()
{
	const scr = fpsScreen();
	if (!fpsFreeAim() || !g_FPS.mouse.seen)
		return { "x": scr.w / 2, "y": scr.h / 2 };
	return { "x": g_FPS.mouse.x, "y": g_FPS.mouse.y };
}

function fpsAimGround()
{
	const a = fpsAimPoint();
	const p = Engine.GetTerrainAtScreenPoint(a.x, a.y);
	return p && isFinite(p.x) ? p : null;
}

function fpsOwner(ent)
{
	const state = GetEntityState(ent);
	return state ? state.player : -1;
}

/** Entidade inimiga sob a mira (com uma pequena ajuda de mira em volta). */
function fpsAimTarget()
{
	const a = fpsAimPoint();
	let ent = Engine.PickEntityAtPoint(a.x, a.y);
	if (ent && ent != INVALID_ENTITY && fpsOwner(ent) > 1)
		return ent;
	const r = 22;
	for (let p = 2; p <= 2; ++p)
	{
		const near = Engine.PickPlayerEntitiesInRect(a.x - r, a.y - r, a.x + r, a.y + r, p);
		if (near && near.length)
			return near[0];
	}
	return INVALID_ENTITY;
}

function fpsFire(now)
{
	const s = g_FPS.status;
	const w = s.weapons[s.slot];
	const def = g_FPS.data.Weapons[w.id];
	if (!def.auto && g_FPS.semiLatch)
		return;
	if (now < g_FPS.nextFire || w.reload > 0)
		return;
	if (def.mag > 0 && w.mag - g_FPS.shotsPending <= 0)
	{
		if (w.reserve != 0 && !g_FPS.reloadAsked)
		{
			fpsCommand("fps-reload", {});
			g_FPS.reloadAsked = true;
		}
		return;
	}
	g_FPS.nextFire = now + def.rof;
	g_FPS.semiLatch = true;
	++g_FPS.shotsPending;
	const target = def.type == "melee" ? INVALID_ENTITY : fpsAimTarget();
	const p = fpsAimGround() || { "x": NaN, "y": NaN, "z": NaN };
	fpsCommand("fps-fire", { "target": target, "x": p.x, "y": p.y, "z": p.z, "yaw": g_FPS.yaw });
	if (def.sound)
		Engine.PlayUISound(def.sound, false);
	if (def.type != "melee")
		g_FPS.muzzleUntil = now + 60;
	else
	{
		g_FPS.meleeStart = now;
		g_FPS.meleeViewmodel = "";
	}
	// Coice: a mira sobe e desvia um pouco.
	g_FPS.recoil += (def.recoil || 0) * 0.012;
	g_FPS.yaw += (Math.random() - 0.5) * (def.recoil || 0) * 0.006;
	g_FPS.viewKick = now;
}

// -------------------------------------------------------------- câmera ----

/** Guarda a posição de cada turno da simulação com a hora da simulação. */
function fpsSample(status)
{
	const S = g_FPS.samples;
	const t = status.simTime;
	const last = S[S.length - 1];
	if (last && t <= last.t)
	{
		if (t == last.t)
			return;
		S.length = 0; // jogo carregado: recomeça
	}
	S.push({ "x": status.x, "y": status.y, "z": status.z, "t": t, "arrived": Date.now(), "alive": status.alive });
	if (S.length > 12)
		S.shift();
}

/**
 * Posição do avatar neste quadro. Um relógio local acompanha a hora da
 * simulação (corrigido aos poucos pela chegada dos turnos, que é irregular) e a
 * imagem mostra a simulação um turno atrás, sempre entre dois turnos conhecidos.
 */
function fpsInterpolatedPos(now, dt)
{
	const S = g_FPS.samples;
	if (!S.length)
		return null;
	const b = S[S.length - 1];
	if (S.length < 2 || !b.alive)
		return b;
	const rate = Engine.IsPaused() ? 0 : Engine.GetSimRate();
	const target = b.t + (now - b.arrived) * rate;
	if (g_FPS.clock === null || Math.abs(target - g_FPS.clock) > 500)
		g_FPS.clock = target;
	else
		g_FPS.clock += dt * 1000 * rate + (target - g_FPS.clock) * Math.min(1, dt * 4);
	const interval = Math.max(50, Math.min(500, b.t - S[S.length - 2].t));
	let rt = g_FPS.clock - interval - 40;
	if (rt < g_FPS.lastRt && g_FPS.lastRt - rt < 300)
		rt = g_FPS.lastRt; // nunca anda para trás
	g_FPS.lastRt = rt;

	const lerp = (a, c, k) => ({ "x": a.x + (c.x - a.x) * k, "y": a.y + (c.y - a.y) * k, "z": a.z + (c.z - a.z) * k });
	const jump = (a, c) => !a.alive || Math.hypot(c.x - a.x, c.z - a.z) > 12;
	if (rt >= b.t)
	{
		// Turno atrasado: segue em frente no mesmo passo, por pouco tempo.
		const a = S[S.length - 2];
		return jump(a, b) ? b : lerp(b, { "x": 2 * b.x - a.x, "y": 2 * b.y - a.y, "z": 2 * b.z - a.z }, Math.min(rt - b.t, 120) / (b.t - a.t));
	}
	for (let i = S.length - 1; i > 0; --i)
	{
		const a = S[i - 1], c = S[i];
		if (a.t <= rt)
			return jump(a, c) ? c : lerp(a, c, (rt - a.t) / (c.t - a.t));
	}
	return S[0];
}

function fpsSteer(dt)
{
	const ui = fpsUiOpen();
	let dyaw = 0, dpitch = 0;
	if (fpsHeld("turnLeft")) dyaw -= 1.9 * dt;
	if (fpsHeld("turnRight")) dyaw += 1.9 * dt;
	if (fpsHeld("lookUp")) dpitch -= 1.2 * dt;
	if (fpsHeld("lookDown")) dpitch += 1.2 * dt;

	const m = g_FPS.mouse;
	if (!ui && m.seen)
	{
		const scr = fpsScreen();
		const nx = (m.x - scr.w / 2) / (scr.w / 2);
		const ny = (m.y - scr.h / 2) / (scr.h / 2);
		dyaw += m.dragX * 0.0042 * g_FPS.sens;
		dpitch += m.dragY * 0.0042 * g_FPS.sens;
		if (fpsFreeAim())
		{
			// Mira livre: o cursor mira e as bordas giram (zona morta no meio).
			const dead = 0.42;
			const curve = v => {
				const a = Math.abs(v);
				return a <= dead ? 0 : Math.sign(v) * Math.pow(Math.min(1, (a - dead) / (1 - dead)), 1.6);
			};
			if (!m.right)
			{
				dyaw += curve(nx) * 2.6 * g_FPS.sens * dt;
				dpitch += curve(ny) * 1.4 * g_FPS.sens * dt;
			}
		}
		else
		{
			// Mira no centro: o movimento do mouse gira a visão...
			dyaw += m.lookX * 0.0026 * g_FPS.sens;
			dpitch += m.lookY * 0.0026 * g_FPS.sens;
			// ...e, com o cursor (oculto) preso na borda, continua girando.
			if (m.moved && !m.right)
			{
				const edge = v => {
					const a = Math.abs(v);
					return a < 0.96 ? 0 : Math.sign(v) * Math.min(1, (a - 0.96) / 0.035);
				};
				dyaw += edge(nx) * 2.4 * g_FPS.sens * dt;
				dpitch += edge(ny) * 1.3 * g_FPS.sens * dt;
			}
		}
	}
	m.dragX = m.dragY = m.lookX = m.lookY = 0;
	g_FPS.yaw += dyaw;
	if (g_FPS.yaw > Math.PI) g_FPS.yaw -= 2 * Math.PI;
	if (g_FPS.yaw < -Math.PI) g_FPS.yaw += 2 * Math.PI;
	g_FPS.pitch = Math.max(-0.9, Math.min(1.3, g_FPS.pitch + dpitch));
	// O coice volta sozinho.
	g_FPS.recoil *= Math.pow(0.0005, dt);
}

function fpsCamera(now, dt)
{
	const s = g_FPS.status;
	const pos = fpsInterpolatedPos(now, dt);
	if (!pos)
		return null;
	// Agachado: os olhos descem a ~60% da altura, sem salto.
	const crouchTarget = s && s.crouched ? 0.6 : 1;
	g_FPS.crouchK = g_FPS.crouchK === undefined ? 1 : g_FPS.crouchK + (crouchTarget - g_FPS.crouchK) * Math.min(1, dt * 8);
	const eye = (g_FPS.cls ? g_FPS.cls.eye : 3) * g_FPS.crouchK + (s && s.alive ? fpsJumpHeight(Date.now()) : 0);
	let yaw = g_FPS.yaw;
	let pitch = g_FPS.pitch - g_FPS.recoil;
	// Tremor ao levar dano ou com explosões perto (ondas suaves, sem saltos).
	if (g_FPS.shake > now)
	{
		const k = Math.min(1, (g_FPS.shake - now) / 300);
		yaw += Math.sin(now / 23) * 0.008 * k;
		pitch += Math.sin(now / 17 + 1.3) * 0.008 * k;
	}
	let cam;
	if (!s.alive)
	{
		// Caído: a câmera sobe e gira devagar sobre o lugar.
		const t = now / 6000;
		cam = { "x": pos.x - Math.sin(t) * 16, "z": pos.z - Math.cos(t) * 16, "pitch": 0.55, "yaw": t, "zoom": 22 };
		g_FPS.tpCam = null;
	}
	else if (g_FPS.view == "third")
	{
		// Atrás e à direita do ombro. A posição segue com suavidade (sem trancos
		// do terreno ou dos turnos); a direção acompanha o mouse na hora.
		const back = 7.5, side = 1.3;
		const p = Math.max(0.12, pitch + 0.2);
		const want = {
			"x": pos.x - Math.sin(yaw) * back * Math.cos(p) + Math.cos(yaw) * side,
			"z": pos.z - Math.cos(yaw) * back * Math.cos(p) - Math.sin(yaw) * side
		};
		const c = g_FPS.tpCam;
		if (!c || Math.hypot(want.x - c.x, want.z - c.z) > 20)
			g_FPS.tpCam = want;
		else
		{
			const k = 1 - Math.exp(-dt * 14);
			c.x += (want.x - c.x) * k;
			c.z += (want.z - c.z) * k;
		}
		// O motor põe a câmera a "zoom·sen(arfagem)" acima do chão filtrado (suave):
		// escolhe o zoom que dá a altura desejada sobre o ombro.
		const height = eye + back * Math.sin(p);
		cam = { "x": g_FPS.tpCam.x, "z": g_FPS.tpCam.z, "pitch": p, "yaw": yaw, "zoom": 0.4 + height / Math.sin(p) };
	}
	else
	{
		// Um pouco à frente do rosto, para não ver o capacete por dentro.
		const bob = (g_FPS.move.dx || g_FPS.move.dz) ? Math.sin(now / (g_FPS.move.sprint ? 90 : 140)) * 0.004 : 0;
		// O modelo fica oculto na primeira pessoa: a câmera fica nos olhos.
		const fwd = g_FPS.cls && g_FPS.cls.camForward || 0.35;
		cam = { "x": pos.x + Math.sin(yaw) * fwd, "z": pos.z + Math.cos(yaw) * fwd, "pitch": pitch + bob, "yaw": yaw, "zoom": 0.1 };
		g_FPS.tpCam = null;
	}
	Engine.SetCameraData(cam.x, pos.y + eye, cam.z, cam.pitch, cam.yaw, cam.zoom);
	// Posição real (o motor ajusta a altura ao terreno): usada para projetar marcadores.
	let real = Engine.GetCameraPosition();
	if (g_FPS.tpCam)
	{
		// 3ª pessoa: a altura que o motor dá acompanha cada morro sob a câmera.
		// Suaviza e corrige pelo zoom (altura = chão filtrado + zoom·sen(arfagem)).
		const y0 = real.y;
		if (g_FPS.tpY === undefined || g_FPS.tpY === null || Math.abs(y0 - g_FPS.tpY) > 15)
			g_FPS.tpY = y0;
		else
			g_FPS.tpY += (y0 - g_FPS.tpY) * (1 - Math.exp(-dt * 3));
		const zoom = Math.max(0.5, cam.zoom + (g_FPS.tpY - y0) / Math.sin(cam.pitch));
		Engine.SetCameraData(cam.x, pos.y + eye, cam.z, cam.pitch, cam.yaw, zoom);
		real = Engine.GetCameraPosition();
	}
	else
		g_FPS.tpY = null;
	cam.x = real.x;
	cam.y = real.y;
	cam.z = real.z;
	return cam;
}

/** Projeta um ponto do mundo na tela (unidades da interface). */
function fpsProject(cam, x, y, z, scr)
{
	const sy = Math.sin(cam.yaw), cy = Math.cos(cam.yaw);
	const sp = Math.sin(cam.pitch), cp = Math.cos(cam.pitch);
	const f = [sy * cp, -sp, cy * cp];
	const r = [cy, 0, -sy];
	const u = [f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0]];
	const v = [x - cam.x, y - cam.y, z - cam.z];
	const dz = v[0] * f[0] + v[1] * f[1] + v[2] * f[2];
	if (dz < 0.5)
		return null;
	const dx = v[0] * r[0] + v[1] * r[1] + v[2] * r[2];
	const dy = v[0] * u[0] + v[1] * u[1] + v[2] * u[2];
	const fov = (+Engine.ConfigDB_GetValue("user", "view.fov") || 68) * Math.PI / 180;
	const t = Math.sin(fov / 2) / Math.cos(fov / 2);
	const aspect = scr.w / scr.h;
	return {
		"x": (scr.w / 2 + dx / dz / (t * aspect) * scr.w / 2) / scr.scale,
		"y": (scr.h / 2 - dy / dz / t * scr.h / 2) / scr.scale,
		"dist": dz
	};
}

// ----------------------------------------------------------- movimento ----

function fpsUpdateMove(now)
{
	const can = fpsCanAct();
	// Agachado o soldado não anda: W A S D não fazem nada, só a mira/direção gira.
	const walk = can && !g_FPS.crouched;
	const f = walk ? (fpsHeld("forward") ? 1 : 0) - (fpsHeld("back") ? 1 : 0) : 0;
	const r = walk ? (fpsHeld("right") ? 1 : 0) - (fpsHeld("left") ? 1 : 0) : 0;
	const yaw = g_FPS.yaw;
	let dx = Math.sin(yaw) * f + Math.cos(yaw) * r;
	let dz = Math.cos(yaw) * f - Math.sin(yaw) * r;
	const len = Math.hypot(dx, dz);
	if (len > 0)
	{
		dx /= len;
		dz /= len;
	}
	const sprint = walk && fpsHeld("sprint") && f > 0;
	const m = g_FPS.move;
	const moving = len > 0;
	const wasMoving = m.dx || m.dz;
	const turned = moving && wasMoving && (dx * m.dx + dz * m.dz) < 0.985;
	// Mudar de direção a cada quadro fazia o avatar recalcular o caminho e parar:
	// no máximo uma correção por turno.
	if (moving != wasMoving || sprint != m.sprint || turned && now - m.sent > 220 || moving && now - m.sent > 450)
	{
		fpsCommand("fps-move", { "dx": dx, "dz": dz, "sprint": sprint, "yaw": yaw });
		g_FPS.move = { "dx": moving ? dx : 0, "dz": moving ? dz : 0, "sprint": sprint, "yaw": yaw, "sent": now };
	}
	else if (!moving && can && Math.abs(yaw - g_FPS.lookYaw) > 0.12 && now - g_FPS.lookSent > 250)
	{
		fpsCommand("fps-look", { "yaw": yaw });
		g_FPS.lookYaw = yaw;
		g_FPS.lookSent = now;
	}
}

// ---------------------------------------------------------------- quadro ----

function fpsTick()
{
	if (!g_FPS.active)
	{
		// A simulação liga o modo no OnInitGame; espera por ela uns instantes.
		if (g_FPS.tries++ < 300 && g_FPS.tries % 10 == 0)
			fpsInit();
		return;
	}
	const now = Date.now();
	const dt = Math.min(0.1, g_FPS.lastFrame ? (now - g_FPS.lastFrame) / 1000 : 0);
	g_FPS.lastFrame = now;
	if (g_Selection && g_Selection.size())
		g_Selection.reset();

	if (g_FPS.autotest)
		fpsAutotest(now);
	if (!Engine.IsPaused())
		fpsSteer(dt);
	const cam = fpsCamera(now, dt);
	fpsUpdateMove(now);
	if (fpsCanAct() && g_FPS.mouse.left)
		fpsFire(now);

	// Cursor de mira (troca de cor sobre inimigos e aliados).
	if (!fpsUiOpen())
	{
		let owner = -1;
		if (g_FPS.status && g_FPS.status.alive)
		{
			const a = fpsAimPoint();
			const ent = Engine.PickEntityAtPoint(a.x, a.y);
			owner = ent && ent != INVALID_ENTITY && ent != g_FPS.status.avatar ? fpsOwner(ent) : -1;
		}
		const free = fpsFreeAim();
		const cross = fpsObj("fpsCrosshair");
		cross.hidden = free || !(g_FPS.status && g_FPS.status.alive);
		cross.sprite = "stretched:fps/" + (owner > 1 ? "crosshair_enemy" : owner == 1 ? "crosshair_ally" : "crosshair") + ".png";
		let cursor = "action-blank";
		if (free)
			cursor = owner > 1 ? "fps-crosshair-enemy" : owner == 1 ? "fps-crosshair-ally" : "fps-crosshair";
		if (cursor != g_FPS.cursor)
		{
			Engine.SetCursor(cursor);
			g_FPS.cursor = cursor;
		}
	}
	fpsUpdateEffects(now, cam);
}

function fpsUpdate()
{
	if (!g_FPS.active)
		return;
	const status = Engine.GuiInterfaceCall("FpsGetStatus", {});
	if (!status)
		return;
	const old = g_FPS.status;
	g_FPS.status = status;
	g_FPS.shotsPending = 0;
	g_FPS.reloadAsked = false;
	fpsSample(status);
	// A simulação levantou o avatar (renasceu, investida): a tecla volta a agachar.
	if (old && old.crouched && !status.crouched)
		g_FPS.crouched = false;
	// Renasceu: olha para onde o avatar foi posto.
	if (old && !old.alive && status.alive)
	{
		g_FPS.yaw = status.yaw;
		g_FPS.samples = [];
		fpsSample(status);
	}
	fpsUpdateHud();
}

// ----------------------------------------------------------------- HUD ----

function fpsFeed(text)
{
	g_FPS.feed.push({ "text": text, "time": Date.now() });
	if (g_FPS.feed.length > 5)
		g_FPS.feed.shift();
}

function fpsFormatTime(s)
{
	return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0");
}

function fpsUpdateHud()
{
	const s = g_FPS.status;
	if (!s)
		return;
	const now = Date.now();

	// Mensagens novas da simulação.
	for (const msg of s.messages)
	{
		if (msg.seq <= g_FPS.seen.msg)
			continue;
		g_FPS.seen.msg = msg.seq;
		if (FPS_MSG_KINDS_BIG.indexOf(msg.kind) != -1)
			g_FPS.intro = { "text": msg.text, "until": now + (msg.kind == "outro" ? 12000 : 6000), "kind": msg.kind };
		else
			fpsFeed(msg.text);
	}
	if (s.hitSeq != g_FPS.seen.hit)
	{
		g_FPS.seen.hit = s.hitSeq;
		g_FPS.hitUntil = now + 160;
	}
	if (s.killSeq != g_FPS.seen.kill)
	{
		g_FPS.seen.kill = s.killSeq;
		g_FPS.hitUntil = now + 320;
		g_FPS.hitKill = true;
		g_FPS.hitKillUntil = now + 320;
	}
	if (s.damageSeq != g_FPS.seen.damage)
	{
		g_FPS.seen.damage = s.damageSeq;
		g_FPS.damageUntil = now + 900;
		g_FPS.shake = now + 250;
	}

	// Objetivo
	fpsObj("fpsObjective").caption = s.phase ? s.phase + (s.progress ? "  —  " + s.progress : "") : "";
	const info = ["Fase " + (s.phaseIndex + 1) + "/" + s.phaseCount, "Tempo " + fpsFormatTime(s.stats.time)];
	if (s.nextWave >= 0)
		info.push("Próxima onda: " + s.nextWave + " s");
	info.push("Abates: " + s.stats.kills);
	fpsObj("fpsObjectiveInfo").caption = info.join("   ");

	// Esquadrão
	const modes = { "follow": "seguindo você", "hold": "segurando posição", "attack": "atacando ponto" };
	fpsObj("fpsSquad").caption = "Esquadrão: " + s.allies + " aliados — " + modes[s.squadMode] + "\nZ comigo · X segurar · E atacar ponto";

	// Vida
	const hpFrac = Math.max(0, s.hp / s.maxHp);
	fpsObj("fpsHealthBar").size = "0 0 " + (hpFrac * 100).toFixed(1) + "% 100%";
	fpsObj("fpsHealthBar").sprite = hpFrac < 0.3 ? "stretched:fps/bar_health_low.png" : "stretched:fps/bar_health.png";
	fpsObj("fpsHealthText").caption = Math.ceil(s.hp) + " / " + Math.ceil(s.maxHp);
	const ab = g_FPS.data.Abilities[s.ability];
	const abFrac = s.abilityCd > 0 ? 1 - s.abilityCd / ab.cooldown : 1;
	fpsObj("fpsAbilityBar").size = "0 0 " + (abFrac * 100).toFixed(1) + "% 100%";
	fpsObj("fpsAbilityText").caption = "Q: " + (g_FPS.cls.abilityName || ab.name) + (s.abilityActive > 0 ? "  — ATIVA" : s.abilityCd > 0 ? "  — " + Math.ceil(s.abilityCd / 1000) + " s" : "  — PRONTA");
	fpsObj("fpsLives").caption = "Vidas: " + s.lives + "   Granadas (G): " + s.grenades + (s.crouched ? "   [color=\"140 220 140\"]AGACHADO[/color]" : "") +
		(s.cover ? "   [color=\"130 200 255\"]" + (s.coverHitAgo < 1200 ? "COBERTURA!" : "EM COBERTURA") + "[/color]" : "");

	// Apoio aéreo e movimentos de unidade leve
	if (s.support)
	{
		const sp = s.support;
		const lines = ["[font=\"sans-bold-stroke-13\"]APOIO AÉREO — " + sp.points + " / " + sp.max + " pontos[/font]" +
			(sp.streak >= 2 ? "   série: " + sp.streak : "")];
		for (const id of ["recon", "strafe", "bombard"])
		{
			const P = sp.powers[id];
			let state, color;
			if (P.unlockIn > 0)
			{
				state = "libera em " + Math.ceil(P.unlockIn / 1000) + " s";
				color = "150 150 150";
			}
			else if (P.cd > 0)
			{
				state = "recarga " + Math.ceil(P.cd / 1000) + " s";
				color = "200 170 120";
			}
			else if (sp.points < P.cost)
			{
				state = P.cost + " pts";
				color = "170 170 170";
			}
			else
			{
				state = "PRONTO (" + P.cost + ")";
				color = "140 230 140";
			}
			lines.push("[color=\"" + color + "\"]" + P.key + ": " + P.name + " — " + state + "[/color]");
		}
		if (s.light)
			lines.push("[color=\"200 210 230\"]Leve: Espaço pular" + (s.jumpCd > 0 ? " (" + (s.jumpCd / 1000).toFixed(1) + ")" : "") +
				" · T arrancada" + (s.dashCd > 0 ? " (" + Math.ceil(s.dashCd / 1000) + " s)" : "") + "[/color]");
		fpsObj("fpsSupport").caption = lines.join("\n");
	}

	// Arma
	const w = s.weapons[s.slot];
	const def = g_FPS.data.Weapons[w.id];
	fpsObj("fpsWeaponName").caption = (s.slot + 1) + ": " + def.name;
	fpsObj("fpsAmmo").caption = def.mag < 0 ? "∞" : w.mag + (w.reserve < 0 ? "  / ∞" : "  / " + w.reserve);
	fpsObj("fpsAmmo").textcolor = def.mag > 0 && w.mag <= def.mag * 0.2 ? "255 90 70" : "255 255 255";
	fpsObj("fpsReloadBar").size = "0 0 " + (w.reload > 0 ? (100 * (1 - w.reload / def.reload)).toFixed(1) : 0) + "% 100%";
	const others = s.weapons.map((o, i) => i == s.slot ? "" : (i + 1) + ": " + g_FPS.data.Weapons[o.id].name).filter(x => x);
	fpsObj("fpsWeaponInfo").caption = others.join(" · ") + (others.length < 2 ? " · R recarregar" : "");

	// Chefe
	fpsObj("fpsBoss").hidden = !s.boss;
	if (s.boss)
	{
		fpsObj("fpsBossName").caption = s.boss.name + (s.boss.count > 1 ? "  (" + s.boss.count + ")" : "");
		fpsObj("fpsBossBar").size = "0 0 " + (s.boss.hp * 100).toFixed(1) + "% 100%";
	}

	// Faixa grande: caído / fim da missão
	const banner = fpsObj("fpsBanner");
	if (s.outcome)
	{
		banner.hidden = false;
		fpsObj("fpsBannerTitle").caption = s.outcome == "won" ? "VITÓRIA — " + g_FPS.race.cry.toUpperCase() : "DERROTA";
		fpsObj("fpsBannerTitle").textcolor = s.outcome == "won" ? "255 215 120" : "255 110 90";
		const acc = s.stats.shots ? Math.round(100 * s.stats.hits / s.stats.shots) : 0;
		fpsObj("fpsBannerText").caption = [
			"Abates: " + s.stats.kills + "    Precisão: " + acc + "%    Quedas: " + s.stats.deaths + "    Tempo: " + fpsFormatTime(s.stats.time) +
				(s.phaseType == "endless" || s.stats.waves ? "    Ondas: " + s.stats.waves : ""),
			"",
			s.outcome == "won" ? "As forças " + g_FPS.race.adj + " avançam. Mais um mundo arrancado das garras " + g_FPS.enemyRace.adj + "." :
				"As forças " + g_FPS.enemyRace.adj + " resistem... por enquanto."
		].join("\n");
	}
	else if (s.dead)
	{
		banner.hidden = false;
		fpsObj("fpsBannerTitle").caption = "VOCÊ CAIU";
		fpsObj("fpsBannerTitle").textcolor = "255 110 90";
		fpsObj("fpsBannerText").caption = "De volta à luta em " + s.respawnIn + " s   ·   Vidas restantes: " + s.lives;
	}
	else
		banner.hidden = true;
}

function fpsUpdateEffects(now, cam)
{
	const s = g_FPS.status;
	if (!s)
		return;
	const scr = fpsScreen();

	// Vinhetas
	const hpFrac = s.maxHp ? s.hp / s.maxHp : 1;
	fpsObj("fpsVignetteDamage").hidden = !(now < g_FPS.damageUntil || hpFrac < 0.3 && s.alive);
	fpsObj("fpsVignetteFury").hidden = !(s.abilityActive > 0 && (s.ability == "fury" || s.ability == "warcry"));

	// Clarão do disparo e arma balançando
	fpsObj("fpsMuzzle").hidden = !(now < g_FPS.muzzleUntil && s.alive && g_FPS.view == "first");
	const vm = fpsObj("fpsViewmodel");
	// Golpe corpo a corpo: a espada-serra corta da direita para a esquerda.
	const swingT = g_FPS.meleeStart ? (now - g_FPS.meleeStart) / 380 : 1;
	const swinging = swingT < 1;
	const curDef = g_FPS.data.Weapons[s.weapons[s.slot].id];
	const vmName = swinging && g_FPS.meleeViewmodel ? g_FPS.meleeViewmodel : curDef.viewmodel;
	vm.sprite = s.alive && g_FPS.view == "first" ? "stretched:fps/vm_" + vmName + ".png" : "";
	const swing = swinging ? Math.sin(swingT * Math.PI) : 0;
	const moving = g_FPS.move.dx || g_FPS.move.dz;
	const sway = moving ? Math.sin(now / (g_FPS.move.sprint ? 85 : 130)) * (g_FPS.move.sprint ? 14 : 7) : Math.sin(now / 900) * 2;
	const kick = g_FPS.viewKick && now - g_FPS.viewKick < 90 ? 16 : 0;
	const reload = s.weapons[s.slot].reload > 0 ? 120 : 0;
	// A imagem (2048x1024) tem a arma no quarto inferior direito; o cano fica em (60%, 50%).
	const vx = sway + kick * 0.5 - swing * 330, vy = Math.abs(sway) * 0.6 + kick + reload - swing * 140;
	vm.size = "100%" + (-1200 + vx) + " 100%" + (-560 + vy) + " 100%" + (-250 + vx) + " 100%+" + (34 + vy);
	fpsObj("fpsMuzzle").size = "100%" + (-730 + vx) + " 100%" + (-363 + vy) + " 100%" + (-530 + vx) + " 100%" + (-163 + vy);

	// Marca de acerto junto da mira
	const hm = fpsObj("fpsHitmarker");
	hm.hidden = !(now < g_FPS.hitUntil);
	if (!hm.hidden)
	{
		const a = fpsAimPoint();
		const kill = g_FPS.hitKillUntil && now < g_FPS.hitKillUntil;
		hm.sprite = kill ? "stretched:fps/killmarker.png" : "stretched:fps/hitmarker.png";
		const half = kill ? 30 : 24;
		fpsSetSize(hm, a.x / scr.scale - half, a.y / scr.scale - half, a.x / scr.scale + half, a.y / scr.scale + half, "hitmarker");
	}

	// Direção do dano
	const dd = fpsObj("fpsDamageDir");
	dd.hidden = !(now < g_FPS.damageUntil && s.alive);
	if (!dd.hidden)
	{
		let rel = s.damageDir - g_FPS.yaw;
		while (rel < 0) rel += 2 * Math.PI;
		dd.sprite = "stretched:fps/damage_dir_" + (Math.round(rel / (Math.PI / 4)) % 8) + ".png";
	}

	// Bússola
	const deg = ((g_FPS.yaw * 180 / Math.PI) % 360 + 360) % 360;
	const marks = [];
	for (let k = -4; k <= 4; ++k)
	{
		const d = (Math.round(deg / 15) + k) * 15;
		const n = ((d % 360) + 360) % 360;
		const label = { "0": "N", "90": "L", "180": "S", "270": "O" }[n];
		marks.push(label ? label : n % 45 == 0 ? String(n) : "·");
	}
	fpsObj("fpsCompass").caption = marks.map(m => m.padStart(3, " ").padEnd(4, " ")).join("");

	// Marcadores
	let i = 0;
	if (cam)
		for (const mk of s.markers)
		{
			if (i >= 32)
				break;
			const h = mk.kind == "ally" ? 4.2 : mk.kind == "spotted" ? 3.5 : mk.kind == "reach" || mk.kind == "strike" ? 3 : 8;
			const p = fpsProject(cam, mk.x, mk.y + h, mk.z, scr);
			if (!p)
				continue;
			if ((mk.kind == "ally" || mk.kind == "spotted") && (p.dist > 160 || p.dist < 3))
				continue;
			const obj = fpsObj("fpsMarker[" + i + "]");
			const w = 120;
			const px = Math.max(10, Math.min(scr.w / scr.scale - 10, p.x));
			const py = Math.max(40, Math.min(scr.h / scr.scale - 140, p.y));
			fpsSetSize(obj, px - w / 2, py - 24, px + w / 2, py + 18, "marker " + mk.kind);
			obj.hidden = false;
			const icon = { "objective": "marker_objective", "boss": "marker_boss", "reach": "marker_reach", "ally": "marker_ally",
				"spotted": "marker_spotted", "strike": "marker_strike" }[mk.kind];
			fpsObj("fpsMarkerIcon[" + i + "]").sprite = "stretched:fps/" + icon + ".png";
			fpsObj("fpsMarkerText[" + i + "]").caption = mk.kind == "ally" || mk.kind == "spotted" ? "" : mk.name + " · " + Math.round(p.dist) + " m" +
				(mk.hp !== undefined && mk.kind != "reach" ? " · " + Math.round(mk.hp * 100) + "%" : "");
			++i;
		}
	for (; i < 32; ++i)
		fpsObj("fpsMarker[" + i + "]").hidden = true;

	// Textos
	const intro = fpsObj("fpsIntro");
	intro.caption = now < g_FPS.intro.until ? g_FPS.intro.text : "";
	fpsObj("fpsFeed").caption = g_FPS.feed.filter(f => now - f.time < 8000).map(f => f.text).join("\n");
	const w = s.weapons[s.slot];
	const def = g_FPS.data.Weapons[w.id];
	let center = "";
	if (s.alive && w.reload > 0)
		center = "RECARREGANDO...";
	else if (s.alive && def.mag > 0 && w.mag == 0 && w.reserve == 0)
		center = "SEM MUNIÇÃO — troque de arma (1/2)";
	else if (s.alive && def.mag > 0 && w.mag <= def.mag * 0.2)
		center = "Pouca munição (R)";
	fpsObj("fpsCenterText").caption = center;
}

function fpsHelpText()
{
	const cls = g_FPS.cls;
	const ab = g_FPS.data.Abilities[cls.ability];
	const melee = g_FPS.data.Melee[cls.melee];
	return [
		"[font=\"sans-bold-stroke-20\"]" + cls.name + "[/font]",
		cls.desc,
		"",
		"[font=\"sans-bold-stroke-16\"]Controles[/font]",
		"W A S D — andar      Shift — correr      Ctrl — agachar / levantar (parado: mais precisão, menos dano de tiro)",
		"Mouse — girar a visão (a mira fica no centro); continue empurrando na borda para seguir girando",
		"Botão direito (arrastar) — girar a visão direto      Setas — girar",
		"Botão esquerdo — atirar      R — recarregar      1 / 2 / 3 / roda — trocar arma",
		"F ou botão do meio — golpe corpo a corpo (" + melee.name + ")      G — granada no ponto mirado",
		"Q — " + (cls.abilityName || ab.name) + ": " + ab.desc,
		cls.light ? "Unidade leve: mais rápida · Espaço — pular (desvia de tiros) · T — arrancada contra o inimigo mirado" :
			"Unidade pesada: não pula nem dá arrancadas (só as leves)",
		"Cobertura: encoste numa estrutura, ruína, destroço ou rocha entre você e o inimigo — o tiro dele perde " +
			Math.round((1 - g_FPS.data.Cover.player) * 100) + "% do dano",
		"4 / 5 / 6 — apoio aéreo no ponto mirado (pontos vêm de abates e séries sem cair; cada um libera com o tempo de missão)",
		"",
		"[font=\"sans-bold-stroke-16\"]Esquadrão[/font]",
		"Z — comigo      X — segurar posição      E — atacar o ponto mirado",
		"",
		"C — primeira / terceira pessoa      V — mira livre com cursor (só na 3ª pessoa)",
		"Colchetes — sensibilidade      F1 ou Tab — esta ajuda      F10 — menu",
		"",
		"A vida volta sozinha fora de combate. Ao cair, você volta à luta",
		"enquanto houver vidas."
	].join("\n");
}

registerPlayersInitHandler(fpsInit);
registerSimulationUpdateHandler(fpsUpdate);
