/**
 * Ícones maiores no painel de comandos (direita): unidades, tecnologias,
 * construções, melhorias e fila de produção.
 *
 * O jogo base usa botões de 38 px num painel feito para telas de 1024 px. Aqui o
 * botão cresce até DOW_ICON_MAX conforme a largura livre à direita e a altura da
 * tela, mantendo as 10 colunas e 4 linhas de que selection_panels.js depende.
 */
const DOW_ICON_BASE = 38;
const DOW_ICON_MAX = 60;
/** Início do painel, a partir do centro da tela (session.xml). */
const DOW_PANEL_LEFT = 110;
/** Parte da altura da tela que o painel pode ocupar. */
const DOW_PANEL_HEIGHT = 0.27;
/** Nas batalhas da campanha o quadro de ordens começa 214 px acima do rodapé. */
const DOW_PANEL_HEIGHT_CAMPAIGN = 212;

/** [objeto, tamanho original] de tudo o que cresce junto com os botões. */
var g_DowScaledObjects = [];
var g_DowIconSize = 0;

function dowCollectScaled(object)
{
	for (const child of object.children)
	{
		const { left, top, right, bottom } = child.size;
		g_DowScaledObjects.push([child, { left, top, right, bottom }]);
		dowCollectScaled(child);
	}
}

function dowIconSize()
{
	const screen = Engine.GetGUIObjectByName("session").getComputedSize();
	const width = (screen.right - screen.left) / 2 - DOW_PANEL_LEFT - 4;
	const height = Engine.GetGUIObjectByName("wh40kBattle").hidden ?
		(screen.bottom - screen.top) * DOW_PANEL_HEIGHT : DOW_PANEL_HEIGHT_CAMPAIGN;
	const fits = Math.floor(Math.min((width - 12) / 10, (height - 17) / 4)) - 1;
	return Math.max(DOW_ICON_BASE, Math.min(DOW_ICON_MAX, fits));
}

function dowResizeCommandPanel()
{
	if (!g_DowScaledObjects.length)
		for (const name of ["Construction", "Training", "Research", "Pack", "Gate", "Upgrade", "Queue"])
			dowCollectScaled(Engine.GetGUIObjectByName("unit" + name + "Panel"));

	const icon = dowIconSize();
	if (icon == g_DowIconSize)
		return;
	g_DowIconSize = icon;

	const factor = icon / DOW_ICON_BASE;
	for (const [object, size] of g_DowScaledObjects)
		for (const side in size)
			object.size[side] = Math.round(size[side] * factor);

	const panel = Engine.GetGUIObjectByName("unitCommands");
	panel.size.right = DOW_PANEL_LEFT + 10 * (icon + 1) + 12;
	panel.size.top = -(4 * (icon + 1) + 17);
	// As tecnologias começam na segunda linha de botões.
	Engine.GetGUIObjectByName("unitResearchPanel").size.top = 6 + icon + 1;

	const font = icon >= 48 ? "sans-bold-stroke-18" : "sans-bold-stroke-14";
	for (const [name, count] of [["Training", 40], ["Queue", 16], ["Upgrade", 10]])
		for (let i = 0; i < count; ++i)
			Engine.GetGUIObjectByName("unit" + name + "Count[" + i + "]").font = font;
}

registerPlayersInitHandler(() => {
	dowResizeCommandPanel();
	Engine.GetGUIObjectByName("unitCommands").onWindowResized = dowResizeCommandPanel;
});
// O quadro da campanha só aparece depois da primeira atualização.
registerSimulationUpdateHandler(dowResizeCommandPanel);
