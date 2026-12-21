// Battalions use the regular production buttons, but a trained unit is added
// to the selected squad instead of becoming an independent unit.
{
	const battalionTrainCommand = g_Commands.train;
	g_Commands.train = function(player, cmd, data)
	{
		const ordinaryEntities = [];
		const isAI = data.cmpPlayer.IsAI();
		// Clique com Shift: vários reforços de uma vez, até encher.
		const count = isAI || !Number.isInteger(cmd.count) ? 1 : cmd.count;
		let accepted = false;
		let problem;
		for (const ent of data.entities)
		{
			const cmpLeader = Engine.QueryInterface(ent, IID_BattalionLeader);
			if (!cmpLeader)
			{
				ordinaryEntities.push(ent);
				continue;
			}
			for (let i = 0; i < count; ++i)
			{
				const refusal = cmpLeader.GetReinforcementProblem(cmd.template);
				if (refusal)
				{
					problem = refusal;
					break;
				}
				// Vaga existe: outras recusas (recursos, fila cheia) já avisam o jogador.
				accepted = true;
				if (!cmpLeader.QueueReinforcement(cmd.template))
					break;
			}
		}

		// Nenhum esquadrão pôde aceitar o reforço: diz o motivo.
		if (problem && !accepted && !isAI)
			Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).AddTimeNotification({
				"players": [player],
				"message": problem
			}, 5000);

		if (ordinaryEntities.length)
		{
			const ordinaryData = Object.assign({}, data, { "entities": ordinaryEntities });
			battalionTrainCommand(player, cmd, ordinaryData);
		}
	};
}

// Táticas de batalhão (BattalionTactics): postura e reforço automático.
// Aceita líderes ou membros; cada batalhão é alterado uma vez.
{
	const forEachBattalionTactics = (entities, callback) => {
		const seen = {};
		for (const ent of entities)
		{
			let leader = ent;
			const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
			if (cmpMember && cmpMember.GetLeader() != INVALID_ENTITY)
				leader = cmpMember.GetLeader();
			if (seen[leader])
				continue;
			seen[leader] = true;
			const cmpTactics = Engine.QueryInterface(leader, IID_BattalionTactics);
			if (cmpTactics)
				callback(cmpTactics);
		}
	};

	g_Commands["battalion-posture"] = function(player, cmd, data)
	{
		forEachBattalionTactics(data.entities, cmpTactics => cmpTactics.SetPosture(cmd.posture));
	};

	g_Commands["battalion-auto-reinforce"] = function(player, cmd, data)
	{
		forEachBattalionTactics(data.entities, cmpTactics => cmpTactics.SetAutoReinforce(!!cmd.enabled));
	};

	// Melhoria do esquadrão (BattalionTactics.BuyUpgrade): paga uma vez por esquadrão.
	g_Commands["squad-upgrade"] = function(player, cmd, data)
	{
		forEachBattalionTactics(data.entities, cmpTactics => cmpTactics.BuyUpgrade(cmd.upgrade, player));
	};

	// Poder especial (Abilities.js): heróis ou o líder do esquadrão.
	g_Commands["ability"] = function(player, cmd, data)
	{
		const seen = {};
		for (const ent of data.entities)
		{
			let caster = ent;
			const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
			if (cmpMember && cmpMember.GetLeader() != INVALID_ENTITY)
				caster = cmpMember.GetLeader();
			if (seen[caster])
				continue;
			seen[caster] = true;
			const cmpAbilities = Engine.QueryInterface(caster, IID_Abilities);
			if (cmpAbilities)
				cmpAbilities.Activate(cmd.ability, cmd.x !== undefined ? { "x": +cmd.x, "z": +cmd.z } : undefined);
		}
	};
}
