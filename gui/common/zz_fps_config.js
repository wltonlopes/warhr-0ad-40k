/**
 * warhr (Modo FPS): ajustes de câmera para a primeira pessoa.
 *
 * O controlador de câmera do motor lê a configuração "view.*" quando a
 * partida começa. Antes de lançar uma missão (gui/w40k/), estes
 * valores são trocados só na memória (não vão para o arquivo do jogador):
 * câmera na altura dos olhos, sem rolagem/rotação/zoom do RTS, campo de
 * visão maior. Ao sair da partida (gui/session/zz_fps_hud.js) tudo volta.
 */
var FPS_CONFIG_KEY = "fps.savedconfig";

function fpsCameraConfig(eyeHeight)
{
	return {
		"view.height.min": String(eyeHeight),
		"view.height.smoothness": "0.5", // filtra o chão sob a câmera da 3ª pessoa
		"view.zoom.min": "0.1",
		"view.zoom.max": "40",
		"view.zoom.default": "0.1",
		"view.zoom.speed": "0",
		"view.zoom.speed.wheel": "0",
		"view.zoom.smoothness": "0",
		"view.rotate.x.min": "-55",
		"view.rotate.x.max": "80",
		"view.rotate.x.default": "4",
		"view.rotate.x.speed": "0",
		"view.rotate.y.speed": "0",
		"view.rotate.y.speed.wheel": "0",
		"view.rotate.x.smoothness": "0",
		"view.rotate.y.smoothness": "0",
		"view.pos.smoothness": "0",
		"view.scroll.speed": "0",
		"view.drag.speed": "0",
		"view.near": "0.4",
		"view.far": "2600",
		"view.fov": "68",
		// Teclas de câmera que agiriam num único quadro (reset, visão de cima, saltos).
		"hotkey.camera.reset": "",
		"hotkey.camera.togglebirdseyeview": "",
		"hotkey.camera.lastattackfocus": "",
		"hotkey.camera.jump.1": "",
		"hotkey.camera.jump.2": "",
		"hotkey.camera.jump.3": "",
		"hotkey.camera.jump.4": ""
	};
}

/** Aplica a configuração da primeira pessoa e guarda os valores anteriores. */
function fpsApplyCameraConfig(eyeHeight)
{
	fpsRestoreCameraConfig();
	const values = fpsCameraConfig(eyeHeight);
	const saved = {};
	for (const key in values)
	{
		saved[key] = Engine.ConfigDB_GetValue("user", key);
		Engine.ConfigDB_CreateValue("user", key, values[key]);
	}
	Engine.ConfigDB_CreateValue("user", FPS_CONFIG_KEY, JSON.stringify(saved));
	Engine.ReloadHotkeys();
}

/** Devolve os valores que o jogador tinha antes da missão. */
function fpsRestoreCameraConfig()
{
	const raw = Engine.ConfigDB_GetValue("user", FPS_CONFIG_KEY);
	if (!raw)
		return;
	let saved = {};
	try
	{
		saved = JSON.parse(raw);
	}
	catch (e)
	{
		saved = {};
	}
	const defaults = fpsCameraConfig(3);
	for (const key in defaults)
	{
		// O valor "user" que o jogador tinha; se era o padrão, remove a troca.
		if (saved[key] !== undefined && saved[key] !== Engine.ConfigDB_GetValue("default", key))
			Engine.ConfigDB_CreateValue("user", key, saved[key]);
		else
			Engine.ConfigDB_RemoveValue("user", key);
	}
	Engine.ConfigDB_RemoveValue("user", FPS_CONFIG_KEY);
	Engine.ReloadHotkeys();
}
