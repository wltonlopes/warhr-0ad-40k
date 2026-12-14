/**
 * warhr (Modo FPS): ganchos nos componentes do jogo (só agem com o modo ativo).
 * - Health.TakeDamage: dificuldade, Fúria, Investida; marcas de acerto e
 *   direção do dano para a interface; abates do jogador.
 * - GuiInterface: FpsGetStatus para gui/session/zz_fps_*.js.
 * - DelayedDamage.Hit: projétil que erra some ao tocar o chão (o motor o
 *   deixaria cravado no solo por muito tempo, como uma flecha).
 */
{
	const fpsSystem = function()
	{
		const cmp = Engine.QueryInterface(SYSTEM_ENTITY, IID_FpsMission);
		return cmp && cmp.IsActive() ? cmp : undefined;
	};

	const fpsTakeDamage = Health.prototype.TakeDamage;
	Health.prototype.TakeDamage = function(amount, attacker, attackerOwner)
	{
		const cmp = fpsSystem();
		if (!cmp || !amount || !this.hitpoints)
			return fpsTakeDamage.call(this, amount, attacker, attackerOwner);
		amount = cmp.ModifyDamage(this.entity, amount, attacker);
		const result = fpsTakeDamage.call(this, amount, attacker, attackerOwner);
		cmp.HandleDamage(this.entity, attacker, !this.hitpoints);
		return result;
	};

	const fpsHit = DelayedDamage.prototype.Hit;
	DelayedDamage.prototype.Hit = function(data, lateness)
	{
		fpsHit.call(this, data, lateness);
		if (data && data.projectileId && fpsSystem())
			Engine.QueryInterface(SYSTEM_ENTITY, IID_ProjectileManager)?.RemoveProjectile(data.projectileId);
	};

	GuiInterface.prototype.FpsGetStatus = function(player, data)
	{
		const cmp = fpsSystem();
		return cmp ? cmp.GetStatus() : null;
	};
	GuiInterface.prototype.exposedFunctions.FpsGetStatus = 1;
}
