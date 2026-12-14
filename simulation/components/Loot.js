function Loot() {}

Loot.prototype.Schema =
	"<a:help>Specifies the loot credited when this entity is killed.</a:help>" +
	"<a:example>" +
		"<xp>35</xp>" +
		"<metal>10</metal>" +
	"</a:example>" +
	Resources.BuildSchema("nonNegativeInteger", ["xp"]);

Loot.prototype.Serialize = null; // we have no dynamic state to save

Loot.prototype.GetXp = function()
{
	return Math.floor(ApplyValueModificationsToEntity("Loot/xp", +(this.template.xp || 0), this.entity));
};

Loot.prototype.GetResources = function()
{
	// Modern Wars: todo espólio vira Requisição. O que o template dá nos
	// recursos do jogo base (comida, madeira, pedra, metal: os templates de
	// onde as unidades herdam) é somado e entregue como Requisição.
	const ret = {};
	let requisition = 0;
	for (const res of Resources.GetCodes())
	{
		const amount = Math.floor(ApplyValueModificationsToEntity("Loot/" + res, +(this.template[res] || 0), this.entity));
		ret[res] = 0;
		if (res == "energy")
			ret[res] = amount;
		else
			requisition += amount;
	}
	ret.requisition = requisition;
	return ret;
};

Engine.RegisterComponentType(IID_Loot, "Loot", Loot);
