/**
 * Minas de Esporos Tirânidas (units/tyranids/spore_mine): a mina flutua até o
 * inimigo e estoura no primeiro golpe corpo a corpo. O golpe em si dá o dano
 * no alvo; a morte da mina dispara o DeathDamage (estouro em área, ácido e
 * estilhaços), como uma explosão.
 *
 * Vale para toda entidade com a classe SporeMine.
 */
{
	const sporeMinePerformAttack = Attack.prototype.PerformAttack;

	Attack.prototype.PerformAttack = function(type, target)
	{
		const ret = sporeMinePerformAttack.call(this, type, target);
		if (type != "Melee")
			return ret;
		const cmpIdentity = Engine.QueryInterface(this.entity, IID_Identity);
		if (!cmpIdentity || !cmpIdentity.HasClass("SporeMine"))
			return ret;
		const cmpHealth = Engine.QueryInterface(this.entity, IID_Health);
		if (cmpHealth && cmpHealth.GetHitpoints() > 0)
			cmpHealth.Kill();
		return ret;
	};
}
