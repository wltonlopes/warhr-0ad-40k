/**
 * Barra de poderes especiais (session_objects/powers_bar.xml): mostra, na
 * esquerda da tela, todos os poderes do jogador (de todas as estruturas com
 * AirSupportProvider), com o ícone, o nome, o estado (pronto, recarga em
 * segundos, em andamento, bloqueado até o nível) e o atalho F1 a F6.
 *
 * O clique (ou o atalho) entra direto no modo de mira, sem selecionar o
 * prédio: a ordem sai da estrutura que tem o poder pronto (g_DowPowerEnt,
 * lido por z_air_support.js). Sem nada selecionado, o prédio entra na seleção
 * (o modo de mira do jogo precisa de uma seleção).
 */

var g_DowPowers = [];
var g_DowPowerEnt;
const g_DowPowerSlots = 6;
const g_DowPowerRowHeight = 68;

function dowPowersInit()
{
	for (let i = 1; i <= g_DowPowerSlots; ++i)
	{
		const key = "hotkey.dowpower." + i;
		if (!Engine.ConfigDB_GetValue("user", key))
			Engine.ConfigDB_CreateValue("user", key, "F" + i);
	}
	Engine.ReloadHotkeys();
	for (let i = 0; i < g_DowPowerSlots; ++i)
	{
		const button = Engine.GetGUIObjectByName("dowPowerButton[" + i + "]");
		button.hotkey = "dowpower." + (i + 1);
		button.onPress = () => dowPowerPress(i);
	}
}

function dowPowersVisible()
{
	return g_ViewedPlayer > 0 && controlsPlayer(g_ViewedPlayer) &&
		!(g_InitAttributes && g_InitAttributes.settings && g_InitAttributes.settings.W40k);
}

function dowPowerState(power)
{
	if (power.locked)
		return power.requiredTechnology.startsWith("phase_city") ? "Bloqueado: Nível 3" :
			power.requiredTechnology.startsWith("phase_town") ? "Bloqueado: Nível 2" : "Bloqueado";
	if (power.available)
		return "[color=\"120 255 120\"]PRONTO[/color]";
	if (power.missionActive)
		return "[color=\"255 200 90\"]Em andamento[/color]";
	return "Recarga: " + timeToString(power.cooldown);
}

function dowPowersUpdate()
{
	const bar = Engine.GetGUIObjectByName("dowPowersBar");
	if (!dowPowersVisible())
	{
		bar.hidden = true;
		return;
	}
	g_DowPowers = (Engine.GuiInterfaceCall("GetDowPowers") || []).filter(power => g_AirSupportTypes[power.type]).slice(0, g_DowPowerSlots);
	bar.hidden = !g_DowPowers.length;
	if (bar.hidden)
		return;
	const size = bar.size;
	size.bottom = size.top + 24 + g_DowPowers.length * g_DowPowerRowHeight;
	bar.size = size;

	for (let i = 0; i < g_DowPowerSlots; ++i)
	{
		const n = i;
		const row = Engine.GetGUIObjectByName("dowPower[" + n + "]");
		const power = g_DowPowers[i];
		row.hidden = !power;
		if (!power)
			continue;
		const rowSize = row.size;
		rowSize.top = 24 + i * g_DowPowerRowHeight;
		rowSize.bottom = rowSize.top + g_DowPowerRowHeight - 4;
		row.size = rowSize;

		const info = g_AirSupportTypes[power.type];
		const name = translate(power.name || info.name);
		const icon = power.icon || info.icon;
		const hotkey = "F" + (i + 1);
		Engine.GetGUIObjectByName("dowPowerName[" + n + "]").caption = name;
		Engine.GetGUIObjectByName("dowPowerState[" + n + "]").caption = dowPowerState(power) + "   [color=\"170 170 170\"](" + hotkey + ")[/color]";
		Engine.GetGUIObjectByName("dowPowerFrame[" + n + "]").hidden = !power.available;
		Engine.GetGUIObjectByName("dowPowerIcon[" + n + "]").sprite =
			(power.available ? "" : "color:0 0 0 127:grayscale:") + "stretched:session/icons/" + icon;
		Engine.GetGUIObjectByName("dowPowerCount[" + n + "]").caption =
			!power.available && !power.locked && !power.missionActive && power.cooldown ? Math.ceil(power.cooldown / 1000) : "";

		const button = Engine.GetGUIObjectByName("dowPowerButton[" + n + "]");
		button.enabled = power.available;
		let tip = sprintf(translate(power.tooltip || info.readyText), {
			"pop": power.popCost,
			"distance": power.minDistanceFromEnemyStructures
		});
		if (power.battalions && power.battalions.length)
			tip += "\n" + g_AirSupportTroopsNote;
		// O atalho vai entre parênteses: colchetes soltos são lidos como tag de formatação.
		button.tooltip = setStringTags(name, g_HotkeyTags) + " " + sprintf("[color=\"255 251 131\"](%(key)s)[/color]", { "key": hotkey }) +
			"\n" + bodyFont(power.available ? tip : dowPowerState(power));
	}
}

function dowPowerPress(i)
{
	const power = g_DowPowers[i];
	if (!power || !power.available || !dowPowersVisible())
		return;
	const info = g_AirSupportTypes[power.type];
	g_AirSupportBattalion = power.battalions && power.battalions.length ? power.battalions[0].template : undefined;
	if (!g_Selection.size())
		g_Selection.addList([power.entity]);
	g_DowPowerEnt = power.entity;
	inputState = INPUT_PRESELECTEDACTION;
	preSelectedAction = info.action;
}

registerPlayersInitHandler(dowPowersInit);
registerSimulationUpdateHandler(dowPowersUpdate);
