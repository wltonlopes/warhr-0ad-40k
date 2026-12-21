/**
 * Botões de reforço do esquadrão (painel de treino): mostram "atual/máximo" e
 * ficam cinza quando não há vaga. Continuam clicáveis: a simulação responde com
 * o motivo (helpers/ZZ_BattalionCommands.js).
 */
{
	const reinforceSetupButton = g_SelectionPanels.Training.setupButton;
	g_SelectionPanels.Training.setupButton = function(data)
	{
		const ret = reinforceSetupButton.call(this, data);
		if (!ret || typeof data.item != "string")
			return ret;

		const squads = data.unitEntStates.map(state => state.battalion?.reinforcement).filter(status => status?.slots[data.item]);
		if (!squads.length)
			return ret;

		if (squads.length == 1)
		{
			// Com um só tipo de soldado, o líder entra na conta (o que se vê em campo).
			const single = Object.keys(squads[0].slots).length == 1;
			const slot = single ? { "count": squads[0].total + 1, "max": squads[0].capacity + 1 } : squads[0].slots[data.item];
			data.countDisplay.caption = slot.count + "/" + slot.max;
			data.button.tooltip += "\n" + bodyFont("Neste esquadrão: " + slot.count + " de " + slot.max + " (contando a fila).");
		}
		if (squads.some(status => status.slots[data.item].room))
			return ret;

		data.icon.sprite = "color:0 0 0 127:grayscale:stretched:session/portraits/" + GetTemplateData(data.item, data.player).icon;
		data.button.tooltip += "\n" + objectionFont(squads.length > 1 ? "Os esquadrões não têm vaga para este soldado." : "O esquadrão não tem vaga para este soldado.");
		return ret;
	};
}
