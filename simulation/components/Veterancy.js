/**
 * Veterania de unidades fora de esquadrão (veículos, heróis, andadores):
 * o XP de combate (helpers/Attack.js, GrantVeterancyXp) dá até 3 níveis,
 * cada um com mais precisão, cadência e um pouco de regeneração.
 * Os esquadrões usam os níveis de BattalionTactics.
 */
function Veterancy() {}

Veterancy.prototype.Schema =
	"<a:help>Combat experience levels for units outside squads.</a:help>" +
	"<optional><element name='RequiredXp' a:help='XP for the first level; later levels need 3x and 6x.'><data type='positiveInteger'/></element></optional>" +
	"<optional><element name='Bonus' a:help='Multiplier of the per-level effects.'><ref name='positiveDecimal'/></element></optional>";

Veterancy.prototype.LEVEL_THRESHOLDS = [1, 3, 6];
Veterancy.prototype.MODIFIER_ID = "veterancy";

Veterancy.prototype.Init = function()
{
	this.xp = 0;
	this.level = 0;
};

Veterancy.prototype.GetRequiredXp = function()
{
	return +((this.template || {}).RequiredXp || 600);
};

Veterancy.prototype.GetLevel = function()
{
	return this.level;
};

Veterancy.prototype.AddXp = function(amount)
{
	this.xp += +amount;
	let level = 0;
	while (level < this.LEVEL_THRESHOLDS.length && this.xp >= this.LEVEL_THRESHOLDS[level] * this.GetRequiredXp())
		++level;
	if (level == this.level)
		return;
	this.level = level;
	this.Apply();
	Engine.PostMessage(this.entity, MT_ExperienceChanged, {});
};

Veterancy.prototype.Apply = function()
{
	const cmpModifiersManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_ModifiersManager);
	cmpModifiersManager.RemoveAllModifiers(this.MODIFIER_ID, this.entity);
	if (!this.level)
		return;
	const k = this.level * +((this.template || {}).Bonus || 1);
	cmpModifiersManager.AddModifiers(this.MODIFIER_ID, {
		"Attack/Ranged/Projectile/Spread": [{ "multiply": Math.max(0.5, 1 - 0.08 * k), "affects": [] }],
		"Attack/Ranged/RepeatTime": [{ "multiply": Math.max(0.7, 1 - 0.05 * k), "affects": [] }],
		"Attack/Melee/RepeatTime": [{ "multiply": Math.max(0.7, 1 - 0.05 * k), "affects": [] }],
		"Health/RegenRate": [{ "add": 0.5 * k, "affects": [] }]
	}, this.entity);
};

Veterancy.prototype.GetStatus = function()
{
	const next = this.level < this.LEVEL_THRESHOLDS.length ? this.LEVEL_THRESHOLDS[this.level] * this.GetRequiredXp() : undefined;
	return { "level": this.level, "xp": Math.round(this.xp), "nextLevelXp": next };
};

Engine.RegisterComponentType(IID_Veterancy, "Veterancy", Veterancy);
