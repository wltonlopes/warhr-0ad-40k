/**
 * Estruturas invocadas (warhr, tools/dow/gen_dow.py): a planta de uma
 * estrutura com a classe DowSummoned (Eldar, Eldar Sombrios, Caos) ganha o
 * efeito de invocação enquanto se forma (special/dow/summon_fx_<família>
 * no Caos e nos Dark Eldar, special/dow/warp_in_fx nos outros). A obra em
 * si é a do AutoBuildable do jogo base (a planta se constrói sozinha).
 *
 * Imperium (Guarda Imperial e Space Marines com os capítulos): o ritual
 * holográfico de engrenagens (special/dow/summon_fx_imperium) aparece na
 * planta enquanto há construtores trabalhando nela, e um menor
 * (special/dow/repair_fx_imperium) sobre o veículo que está sendo consertado.
 * Efeitos de tools/dow/ritual_fx.py.
 */
var DowFx = {
	"Family": function(civ)
	{
		const families = { "chaos": ["chaos"], "dark_eldar": ["dark_eldar"], "imperium": ["imperial", "marines"] };
		for (const family in families)
			if (families[family].some(name => civ == name || civ.startsWith(name + "_")))
				return family;
		return undefined;
	},

	"Spawn": function(template, ent)
	{
		const cmpPosition = Engine.QueryInterface(ent, IID_Position);
		if (!cmpPosition || !cmpPosition.IsInWorld())
			return INVALID_ENTITY;
		const fx = Engine.AddEntity(template);
		const pos = cmpPosition.GetPosition2D();
		Engine.QueryInterface(fx, IID_Position)?.JumpTo(pos.x, pos.y);
		return fx;
	},

	"Destroy": function(cmp)
	{
		if (cmp.dowSummonFx)
			Engine.DestroyEntity(cmp.dowSummonFx);
		delete cmp.dowSummonFx;
	}
};

{
	const initialise = Foundation.prototype.InitialiseConstruction;
	Foundation.prototype.InitialiseConstruction = function(template)
	{
		initialise.call(this, template);
		const data = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager).GetTemplate(template);
		const family = DowFx.Family(data?.Identity?.Civ || "");
		const classes = data?.Identity?.Classes?._string || "";
		if (classes.split(/\s+/).indexOf("DowSummoned") == -1)
		{
			// Imperium: o ritual segue os construtores (HandleBuildersChanged).
			if (family == "imperium")
			{
				this.dowFxFamily = family;
				this.UpdateDowFx();
			}
			return;
		}
		// Caos (e Legiões) e Dark Eldar: o vórtice próprio da facção
		// (tools/dow/ritual_fx.py); os outros, o brilho orbital genérico.
		const fx = DowFx.Spawn(family && family != "imperium" ? "special/dow/summon_fx_" + family : "special/dow/warp_in_fx", this.entity);
		if (fx != INVALID_ENTITY)
			this.dowSummonFx = fx;
	};

	Foundation.prototype.UpdateDowFx = function()
	{
		if (!this.dowFxFamily)
			return;
		if (this.GetNumBuilders() > 0 && !this.dowSummonFx)
		{
			const fx = DowFx.Spawn("special/dow/summon_fx_" + this.dowFxFamily, this.entity);
			if (fx != INVALID_ENTITY)
				this.dowSummonFx = fx;
		}
		else if (this.GetNumBuilders() == 0)
			DowFx.Destroy(this);
	};

	const buildersChanged = Foundation.prototype.HandleBuildersChanged;
	Foundation.prototype.HandleBuildersChanged = function()
	{
		buildersChanged.call(this);
		this.UpdateDowFx();
	};

	const ownershipChanged = Foundation.prototype.OnOwnershipChanged;
	Foundation.prototype.OnOwnershipChanged = function(msg)
	{
		if (msg.to == INVALID_PLAYER)
		{
			delete this.dowFxFamily;
			DowFx.Destroy(this);
		}
		ownershipChanged.call(this, msg);
	};
}

/**
 * Reparo de veículos do Imperium: o ritual menor fica sobre o veículo
 * enquanto houver construtores consertando; some quando o reparo termina
 * (os construtores saem), quando o veículo é destruído ou muda de dono.
 */
{
	Repairable.prototype.UpdateDowFx = function()
	{
		if (this.GetNumBuilders() == 0)
		{
			DowFx.Destroy(this);
			return;
		}
		if (this.dowSummonFx)
			return;
		const cmpIdentity = Engine.QueryInterface(this.entity, IID_Identity);
		if (!cmpIdentity || !cmpIdentity.HasClass("Vehicle") || DowFx.Family(cmpIdentity.GetCiv()) != "imperium")
			return;
		const fx = DowFx.Spawn("special/dow/repair_fx_imperium", this.entity);
		if (fx != INVALID_ENTITY)
			this.dowSummonFx = fx;
	};

	const addBuilder = Repairable.prototype.AddBuilder;
	Repairable.prototype.AddBuilder = function(builderEnt)
	{
		addBuilder.call(this, builderEnt);
		this.UpdateDowFx();
	};

	const removeBuilder = Repairable.prototype.RemoveBuilder;
	Repairable.prototype.RemoveBuilder = function(builderEnt)
	{
		removeBuilder.call(this, builderEnt);
		this.UpdateDowFx();
	};

	const repairableOwnership = Repairable.prototype.OnOwnershipChanged;
	Repairable.prototype.OnOwnershipChanged = function(msg)
	{
		if (repairableOwnership)
			repairableOwnership.call(this, msg);
		DowFx.Destroy(this);
	};

	// O Repairable do jogo base não escuta OwnershipChanged: registra de novo
	// para o novo manipulador receber a mensagem.
	Engine.ReRegisterComponentType(IID_Repairable, "Repairable", Repairable);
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
