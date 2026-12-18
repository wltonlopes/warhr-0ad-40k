/**
 * Observação da IA (rodado por tools/mars_port/aitest.sh; não faz parte do
 * jogo): partida comum, imperial contra necron, as duas pela IA. A cada 2 minutos de
 * jogo escreve no log, por jogador: fase, recursos, população, estruturas,
 * unidades, tecnologias pesquisadas e quantos suportes especiais já pediu.
 */
Trigger.prototype.AITestIncome = function(player)
{
	const cmpStatisticsTracker = QueryPlayerIDInterface(player, IID_StatisticsTracker);
	const cmpEntityLimits = QueryPlayerIDInterface(player, IID_EntityLimits);
	if (!cmpStatisticsTracker || !cmpEntityLimits)
		return "";
	return "limites: armazens " + (cmpEntityLimits.GetCounts().Field || 0) + "/" + cmpEntityLimits.GetLimits().Field +
		", trabalhadores " + (cmpEntityLimits.GetCounts().Worker || 0) + "/" + cmpEntityLimits.GetLimits().Worker;
};

Trigger.prototype.AITestCensus = function(data)
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const minutes = Math.round(Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime() / 60000);
	for (const player of [1, 2])
	{
		const cmpPlayer = QueryPlayerIDInterface(player);
		if (!cmpPlayer)
			continue;
		const structures = {};
		const units = {};
		let foundations = 0;
		for (const ent of cmpRangeManager.GetEntitiesByPlayer(player))
		{
			let name = cmpTemplateManager.GetCurrentTemplateName(ent);
			if (name.startsWith("mirage|") || !Engine.QueryInterface(ent, IID_Identity))
				continue;
			if (name.startsWith("foundation|"))
			{
				++foundations;
				continue;
			}
			if (Engine.QueryInterface(ent, IID_BattalionMember) || name.indexOf("_turret") != -1 || name.indexOf("_launcher") != -1)
				continue;
			const group = name.indexOf("structures/") == 0 ? structures : units;
			name = name.replace(/^.*\//, "");
			group[name] = (group[name] || 0) + 1;
		}
		const list = group => Object.keys(group).sort().map(name => name + " x" + group[name]).join(", ") || "-";
		const cmpTechnologyManager = QueryPlayerIDInterface(player, IID_TechnologyManager);
		const techs = cmpTechnologyManager ? Array.from(cmpTechnologyManager.GetResearchedTechs()).filter(tech => tech.indexOf("phase_village") == -1) : [];
		const counts = cmpPlayer.GetResourceCounts();
		const cmpManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_AIStrategist);
		const used = cmpManager && cmpManager.players[player] && cmpManager.players[player].powersUsed || {};
		warn("[aitest] " + minutes + " min jogador " + player + " (" + cmpPlayer.GetState() + "): req " + Math.floor(counts.requisition) + ", energia " + Math.floor(counts.energy) +
			", pop " + cmpPlayer.GetPopulationCount() + "/" + cmpPlayer.GetPopulationLimit() +
			" | estruturas: " + list(structures) + (foundations ? " (+" + foundations + " obras)" : "") +
			" | unidades: " + list(units) +
			" | tecnologias: " + (techs.join(", ") || "-") +
			" | suportes: " + (Object.keys(used).map(type => type + " x" + used[type]).join(", ") || "-") +
			" | ondas " + (cmpManager && cmpManager.players[player] && cmpManager.players[player].waves || 0) +
			" | " + this.AITestIncome(player) +
			" | mecânicas: " + uneval(Engine.QueryInterface(SYSTEM_ENTITY, IID_FactionMechanics)?.GetStats?.(player) || {}));
	}
	if (minutes >= data.until)
		warn("[aitest] fim");
	else
		this.DoAfterDelay(120000, "AITestCensus", data);
};

Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger).DoAfterDelay(120000, "AITestCensus", { "until": 30 });
