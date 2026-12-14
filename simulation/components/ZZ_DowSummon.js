/**
 * Estruturas invocadas (warhr, tools/dow/gen_dow.py): a planta de uma
 * estrutura com a classe DowSummoned (Eldar, Eldar Sombrios, Caos) ganha o
 * efeito de invocação (special/dow/warp_in_fx) enquanto se forma. A obra em
 * si é a do AutoBuildable do jogo base (a planta se constrói sozinha).
 */
{
	const initialise = Foundation.prototype.InitialiseConstruction;
	Foundation.prototype.InitialiseConstruction = function(template)
	{
		initialise.call(this, template);
		const data = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager).GetTemplate(template);
		const classes = data?.Identity?.Classes?._string || "";
		if (classes.split(/\s+/).indexOf("DowSummoned") == -1)
			return;
		const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
		if (!cmpPosition || !cmpPosition.IsInWorld())
			return;
		const fx = Engine.AddEntity("special/dow/warp_in_fx");
		const pos = cmpPosition.GetPosition2D();
		Engine.QueryInterface(fx, IID_Position)?.JumpTo(pos.x, pos.y);
		this.dowSummonFx = fx;
	};

	const ownershipChanged = Foundation.prototype.OnOwnershipChanged;
	Foundation.prototype.OnOwnershipChanged = function(msg)
	{
		if (msg.to == INVALID_PLAYER && this.dowSummonFx)
		{
			Engine.DestroyEntity(this.dowSummonFx);
			delete this.dowSummonFx;
		}
		ownershipChanged.call(this, msg);
	};
}

/**
 * Plantas com AutoBuildable: o temporizador da obra começa assim que a planta
 * de teste ganha dono (TryConstructBuilding), no mesmo turno; se a ordem é
 * recusada (lugar, custo), a planta ainda não foi inicializada e não pode
 * avançar (senão a prévia nasce de "construction|undefined").
 */
{
	const build = Foundation.prototype.Build;
	Foundation.prototype.Build = function(builderEnt, work)
	{
		if (!this.initialised)
			return;
		return build.call(this, builderEnt, work);
	};
}
