/**
 * warhr (Modo FPS): comandos do modo em primeira pessoa (enviados por gui/session/zz_fps_*.js).
 * Só o jogador humano (1) comanda o avatar.
 */
{
	const fps = function(player)
	{
		const cmp = Engine.QueryInterface(SYSTEM_ENTITY, IID_FpsMission);
		return cmp && cmp.IsActive() && player == cmp.HUMAN ? cmp : undefined;
	};
	const num = v => (typeof v == "number" && isFinite(v) ? v : NaN);

	g_Commands["fps-move"] = (player, cmd) => fps(player)?.Move(num(cmd.dx) || 0, num(cmd.dz) || 0, !!cmd.sprint, num(cmd.yaw));
	g_Commands["fps-look"] = (player, cmd) => fps(player)?.Look(num(cmd.yaw));
	g_Commands["fps-fire"] = (player, cmd) => fps(player)?.Fire(
		typeof cmd.target == "number" ? cmd.target : INVALID_ENTITY, num(cmd.x), num(cmd.y), num(cmd.z), num(cmd.yaw));
	g_Commands["fps-melee"] = (player, cmd) => fps(player)?.Melee(num(cmd.yaw));
	g_Commands["fps-grenade"] = (player, cmd) => fps(player)?.Grenade(num(cmd.x), num(cmd.z));
	g_Commands["fps-ability"] = (player, cmd) => fps(player)?.Ability(num(cmd.yaw));
	g_Commands["fps-reload"] = (player, cmd) => fps(player)?.Reload();
	g_Commands["fps-switch"] = (player, cmd) => fps(player)?.SwitchWeapon(Math.floor(num(cmd.slot)));
	g_Commands["fps-jump"] = (player, cmd) => fps(player)?.Jump();
	g_Commands["fps-dash"] = (player, cmd) => fps(player)?.Dash(num(cmd.yaw));
	g_Commands["fps-support"] = (player, cmd) => fps(player)?.Support(String(cmd.power), num(cmd.x), num(cmd.z), num(cmd.yaw));
	g_Commands["fps-crouch"] = (player, cmd) => fps(player)?.Crouch(!!cmd.on);
	g_Commands["fps-view"] = (player, cmd) => fps(player)?.SetFirstPerson(!!cmd.first);
	g_Commands["fps-squad"] = (player, cmd) => fps(player)?.SquadOrder(String(cmd.mode), num(cmd.x), num(cmd.z));
}
