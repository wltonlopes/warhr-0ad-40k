/**
 * Avisos do topo da tela (TimeNotificationOverlay.xml): o painel fica abaixo do
 * emblema da facção (e do placar, nas batalhas da campanha), tem a altura do
 * texto e some quando não há aviso. Avisos iguais viram uma linha com "xN".
 */
{
	const noticesTop = 142;
	const noticesMargin = 6;

	const rebuildNotices = TimeNotificationOverlay.prototype.rebuild;
	TimeNotificationOverlay.prototype.rebuild = function()
	{
		rebuildNotices.call(this);

		const lines = new Map();
		for (const line of this.notificationText.caption.split("\n"))
			if (line.trim())
				lines.set(line, (lines.get(line) || 0) + 1);

		const panel = Engine.GetGUIObjectByName("notificationPanel");
		panel.hidden = !lines.size;
		if (panel.hidden)
			return;

		this.notificationText.caption = Array.from(lines, ([line, count]) => count > 1 ? line + "  x" + count : line).join("\n");
		panel.size.top = noticesTop;
		// getTextSize conta a quebra automática de linha (getPreferredTextSize, não).
		panel.size.bottom = noticesTop + this.notificationText.getTextSize().height + 2 * noticesMargin;
	};
}
