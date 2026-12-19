/**
 * Poderes especiais (simulation/components/Abilities.js) e melhorias de
 * esquadrão (BattalionTactics: líder, arma, equipamento) na interface.
 *
 * Os botões ficam no painel de treino, depois dos reforços (como os poderes
 * de suporte: z_air_support.js trata os nomes "unit-ability-*" e
 * "squad-upgrade-*"). Poder em recarga mostra os segundos que faltam;
 * poder com alcance pede um ponto no mapa (clique esquerdo; direito cancela).
 */

var g_UnitAbilitySlots = 4;
var g_SquadUpgradeSlots = 6;
/** preSelectedAction dos poderes com alvo: 150 + espaço. */
var g_UnitAbilityActionBase = 150;

function GetAbilityCasters(entStates)
{
	return entStates.filter(entState => entState.abilities && entState.abilities.length);
}

function AbilityTooltip(ability)
{
	let status;
	if (ability.active && ability.duration)
		status = "Active.";
	else if (ability.cooldown > 0)
		status = sprintf("Ready in %(time)s.", { "time": timeToString(ability.cooldown) });
	else
		status = ability.targeted ? "Ready: click, then choose a point on the map." : "Ready.";
	let details = "Cooldown: " + timeToString(ability.totalCooldown);
	if (ability.duration)
		details += " — lasts " + ability.duration + " s";
	if (ability.range)
		details += " — range " + ability.range + " m";
	return setStringTags(ability.name, g_HotkeyTags) + "\n" + bodyFont(ability.description + "\n" + details + "\n" + status);
}

for (let slot = 0; slot < g_UnitAbilitySlots; ++slot)
{
	const actionName = "unit-ability-target-" + slot;
	const actionId = g_UnitAbilityActionBase + slot;
	// Poder escolhido no último clique (id e quem lança).
	const abilityOf = entState => entState.abilities && entState.abilities[slot];

	g_EntityCommands["unit-ability-" + slot] = {
		"getInfo": function(entStates)
		{
			const casters = GetAbilityCasters(entStates);
			if (!casters.length || !abilityOf(casters[0]))
				return false;
			const id = abilityOf(casters[0]).id;
			const same = casters.map(entState => entState.abilities.find(a => a.id == id)).filter(a => a);
			const best = same.reduce((a, b) => a.cooldown <= b.cooldown ? a : b);
			return {
				"tooltip": AbilityTooltip(best),
				"portrait": best.icon,
				"count": best.cooldown > 0 ? Math.ceil(best.cooldown / 1000) : "",
				"enabled": best.cooldown <= 0
			};
		},
		"execute": function(entStates)
		{
			const casters = GetAbilityCasters(entStates);
			const ability = casters.length && abilityOf(casters[0]);
			if (!ability)
				return;
			const ready = casters.filter(entState => entState.abilities.some(a => a.id == ability.id && a.cooldown <= 0));
			if (!ready.length)
				return;
			if (ability.targeted)
			{
				inputState = INPUT_PRESELECTEDACTION;
				preSelectedAction = actionId;
				return;
			}
			Engine.PostNetworkCommand({
				"type": "ability",
				"entities": ready.map(entState => entState.id),
				"ability": ability.id
			});
		},
		"allowedPlayers": ["Player"]
	};

	g_UnitActions[actionName] = {
		"execute": function(position, action, selection, queued, pushFront)
		{
			Engine.PostNetworkCommand({
				"type": "ability",
				"entities": [action.firstAbleEntity],
				"ability": action.abilityId,
				"x": position.x,
				"z": position.z
			});
			DrawTargetMarker(position);
			return true;
		},
		"getActionInfo": function(entState, targetState)
		{
			const ability = abilityOf(entState);
			return { "possible": !!ability && ability.targeted && ability.cooldown <= 0 };
		},
		"preSelectedActionCheck": function(target, selection)
		{
			if (preSelectedAction != actionId)
				return false;
			const actionInfo = getActionInfo(actionName, target, selection);
			if (!actionInfo.possible)
				return false;
			const ability = abilityOf(GetEntityState(actionInfo.entity));
			return {
				"type": actionName,
				"cursor": "action-attack",
				"tooltip": ability.name + ": left-click to choose the point, right-click to cancel.",
				"target": target,
				"firstAbleEntity": actionInfo.entity,
				"abilityId": ability.id
			};
		},
		"specificness": 0
	};
}

g_UnitActionsSortedKeys = Object.keys(g_UnitActions).sort((a, b) => g_UnitActions[a].specificness - g_UnitActions[b].specificness);

// ---------------------------------------------------------------------------
// Melhorias do esquadrão.

var g_SquadUpgradeSlotNames = {
	"leader": "Leader",
	"weapon": "Weapons",
	"equipment": "Equipment"
};

function GetSquadUpgradeLeaders(entStates)
{
	return entStates.filter(entState => entState.battalion && entState.battalion.tactics &&
		entState.battalion.leader == entState.id && entState.battalion.tactics.upgrades &&
		entState.battalion.tactics.upgrades.length);
}

for (let slot = 0; slot < g_SquadUpgradeSlots; ++slot)
	g_EntityCommands["squad-upgrade-" + slot] = {
		"getInfo": function(entStates)
		{
			const leaders = GetSquadUpgradeLeaders(entStates);
			const option = leaders.length && leaders[0].battalion.tactics.upgrades[slot];
			if (!option)
				return false;
			// Com vários esquadrões, compra para os que ainda não têm.
			const buyers = leaders.filter(entState => entState.battalion.tactics.upgrades.some(o => o.id == option.id && !o.owned && !o.blocked));
			const owned = !buyers.length && leaders.every(entState => entState.battalion.tactics.upgrades.some(o => o.id == option.id && o.owned));
			let status;
			if (owned)
				status = "Already equipped.";
			else if (!buyers.length)
				status = "This squad already has another " + g_SquadUpgradeSlotNames[option.slot].toLowerCase() + " upgrade.";
			else
				status = "Cost: " + Object.keys(option.cost || {}).filter(r => option.cost[r] > 0).map(r => option.cost[r] + " " + r).join(", ") + (buyers.length > 1 ? " (each of " + buyers.length + " squads)" : "");
			let tooltip = setStringTags(g_SquadUpgradeSlotNames[option.slot] + ": " + option.name, g_HotkeyTags) + "\n" +
				bodyFont(option.description + "\n" + status);
			if (option.slot == "leader")
				tooltip += "\n" + bodyFont("Lost if the squad leader dies.");
			return {
				"tooltip": tooltip,
				"portrait": option.icon,
				"count": owned ? "OK" : "",
				"enabled": buyers.length > 0
			};
		},
		"execute": function(entStates)
		{
			const leaders = GetSquadUpgradeLeaders(entStates);
			const option = leaders.length && leaders[0].battalion.tactics.upgrades[slot];
			if (!option)
				return;
			Engine.PostNetworkCommand({
				"type": "squad-upgrade",
				"entities": leaders.filter(entState => entState.battalion.tactics.upgrades.some(o => o.id == option.id && !o.owned && !o.blocked))
					.map(entState => entState.id),
				"upgrade": option.id
			});
		},
		"allowedPlayers": ["Player"]
	};
