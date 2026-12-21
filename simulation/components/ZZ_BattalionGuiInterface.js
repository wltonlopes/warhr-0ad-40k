{
	const cmpGuiInterfaceGetEntityState = GuiInterface.prototype.GetEntityState;

	GuiInterface.prototype.GetEntityState = function(player, ent)
	{
		const ret = cmpGuiInterfaceGetEntityState.call(this, player, ent);
		if (!ret)
			return ret;

		// Expose the same current/max ammunition state used by Grapejuice. This
		// lets session UI extensions display a counter without querying sim state.
		const cmpAmmo = Engine.QueryInterface(ent, IID_Ammo);
		if (cmpAmmo)
			ret.ammo = {
				"currAmmo": cmpAmmo.GetAmmo(),
				"maxAmmo": cmpAmmo.GetMaxAmmo()
			};

		// Poderes especiais, veterania e infiltração/detecção.
		const cmpAbilities = Engine.QueryInterface(ent, IID_Abilities);
		if (cmpAbilities)
			ret.abilities = cmpAbilities.GetStatus();
		const cmpVeterancy = Engine.QueryInterface(ent, IID_Veterancy);
		if (cmpVeterancy && !Engine.QueryInterface(ent, IID_BattalionLeader) && !Engine.QueryInterface(ent, IID_BattalionMember))
			ret.veterancy = cmpVeterancy.GetStatus();
		const cmpCamouflage = Engine.QueryInterface(ent, IID_Camouflage);
		if (cmpCamouflage)
			ret.stealth = { "infiltrator": cmpCamouflage.IsInfiltrator(), "hidden": cmpCamouflage.IsConcealed() };
		const cmpDetector = Engine.QueryInterface(ent, IID_Detector);
		if (cmpDetector)
			ret.detector = cmpDetector.GetRange();

		const cmpLeader = Engine.QueryInterface(ent, IID_BattalionLeader);
		if (cmpLeader)
		{
			ret.battalion = {
				"leader": ent,
				"members": cmpLeader.GetBattalionEntities(),
				"pending": cmpLeader.pendingReinforcement,
				"reinforcement": cmpLeader.GetReinforcementStatus(),
				"nearReinforcementPoint": cmpLeader.IsNearReinforcementPoint(),
				"xp": cmpLeader.GetCurrentXp(),
				"requiredXp": cmpLeader.GetRequiredXp()
			};
			const cmpTactics = Engine.QueryInterface(ent, IID_BattalionTactics);
			if (cmpTactics)
				ret.battalion.tactics = cmpTactics.GetStatus();
			return ret;
		}

		const cmpMember = Engine.QueryInterface(ent, IID_BattalionMember);
		if (!cmpMember)
			return ret;

		const leader = cmpMember.GetLeader();
		if (leader == INVALID_ENTITY)
			return ret;

		ret.battalion = {
			"leader": leader,
			"member": ent
		};

		return ret;
	};
}
