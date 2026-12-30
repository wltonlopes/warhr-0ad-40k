/**
 * Poeira, fumaça e fogo da morte duram DURATION e param.
 *
 * Essas partículas são props da variante "death" e o motor só para de as emitir
 * quando o cadáver some, o que leva minutos. Passado o tempo, o cadáver recebe a
 * variante "death_fx_off", que os atores de partícula usados nas mortes têm
 * (art/actors/particle: destruction_dust_small, destruction_smoke_small,
 * flame_med e dragon_smolder). Um efeito novo de morte precisa dela também.
 */
{
	const DURATION = 10000;

	// Cadáveres são entidades locais: o número delas pode variar entre os
	// jogadores, então a espera fica fora do estado sincronizado (e do Timer).
	const pending = [];

	Identity.prototype.EndDeathFx = function()
	{
		const cmpVisual = Engine.QueryInterface(this.entity, IID_Visual);
		if (cmpVisual)
			cmpVisual.SetVariant("death_fx", "death_fx_off");
	};

	const init = Identity.prototype.Init;
	Identity.prototype.Init = function()
	{
		init.call(this);
		const template = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager).GetCurrentTemplateName(this.entity);
		if (template && template.startsWith("corpse|"))
			pending.push({ "entity": this.entity, "time": Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime() + DURATION });
	};

	const onUpdate = Timer.prototype.OnUpdate;
	Timer.prototype.OnUpdate = function(msg)
	{
		onUpdate.call(this, msg);
		while (pending.length && pending[0].time <= this.GetTime())
		{
			const cmpIdentity = Engine.QueryInterface(pending.shift().entity, IID_Identity);
			if (cmpIdentity)
				cmpIdentity.EndDeathFx();
		}
	};
}
