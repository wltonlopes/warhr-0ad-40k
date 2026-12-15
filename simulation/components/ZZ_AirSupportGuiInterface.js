{
	const airSupportGetEntityState = GuiInterface.prototype.GetEntityState;

	GuiInterface.prototype.GetEntityState = function(player, ent)
	{
		const ret = airSupportGetEntityState.call(this, player, ent);
		if (!ret)
			return ret;

		const cmpProvider = Engine.QueryInterface(ent, IID_AirSupportProvider);
		if (cmpProvider)
			ret.airSupport = cmpProvider.GetStatus();

		return ret;
	};
}

/**
 * Barra de poderes (gui/session/zz_powers_bar.js): todos os poderes especiais
 * do jogador, de todas as estruturas, um por tipo. Entre várias estruturas
 * com o mesmo poder vale a que está pronta (ou a que fica pronta primeiro).
 */
GuiInterface.prototype.GetDowPowers = function(player)
{
	const best = {};
	const order = [];
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	for (const ent of cmpRangeManager.GetEntitiesByPlayer(player))
	{
		const cmpProvider = Engine.QueryInterface(ent, IID_AirSupportProvider);
		if (!cmpProvider)
			continue;
		for (const status of cmpProvider.GetStatus())
		{
			status.entity = ent;
			const rank = s => s.available ? 0 : s.locked ? 2e9 : s.missionActive ? 1e9 : 1 + s.cooldown;
			const old = best[status.type];
			if (!old)
				order.push(status.type);
			if (!old || rank(status) < rank(old))
				best[status.type] = status;
		}
	}
	return order.map(type => best[type]);
};
GuiInterface.prototype.exposedFunctions.GetDowPowers = 1;
