/**
 * Atira correndo (Berserker de Khorne: pistola bolt na mão esquerda).
 *
 * A unidade tem tiro (Attack/Ranged) e corpo a corpo, mas sempre ataca com o
 * corpo a corpo (Attack.GetBestAttackAgainst): vai para cima do inimigo.
 * Enquanto anda até ele com a ordem de ataque, este componente dispara a arma
 * de tiro (o mesmo projétil, dano e som do Attack/Ranged), sem parar, a cada
 * RepeatTime e só entre MinRange e o alcance do tiro. Chegando, só o machado.
 */
function ChargeFire() {}

ChargeFire.prototype.Schema =
	"<a:help>Fires the Ranged attack while moving to a melee attack target.</a:help>" +
	"<element name='RepeatTime' a:help='Time between shots while charging, in milliseconds.'>" +
		"<ref name='positiveDecimal'/>" +
	"</element>" +
	"<element name='MinRange' a:help='No shots closer than this (the melee weapon takes over).'>" +
		"<ref name='nonNegativeDecimal'/>" +
	"</element>";

ChargeFire.prototype.Init = function()
{
	this.timer = undefined;
};

ChargeFire.prototype.OnOwnershipChanged = function(msg)
{
	const cmpTimer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer);
	if (msg.to == INVALID_PLAYER)
	{
		if (this.timer)
			cmpTimer.CancelTimer(this.timer);
		this.timer = undefined;
		return;
	}
	if (!this.timer)
	{
		const repeat = +this.template.RepeatTime;
		this.timer = cmpTimer.SetInterval(this.entity, IID_ChargeFire, "Tick", randIntInclusive(0, repeat), repeat, null);
	}
};

/** Alvo da ordem de ataque atual, se a unidade está indo até ele. */
ChargeFire.prototype.ChargeTarget = function()
{
	const cmpUnitAI = Engine.QueryInterface(this.entity, IID_UnitAI);
	const order = cmpUnitAI && cmpUnitAI.order;
	if (!order || order.type != "Attack" || !order.data || !order.data.target)
		return INVALID_ENTITY;
	if (order.data.attackType && order.data.attackType != "Melee")
		return INVALID_ENTITY;
	return order.data.target;
};

ChargeFire.prototype.Tick = function()
{
	const target = this.ChargeTarget();
	if (target == INVALID_ENTITY)
		return;
	const cmpAttack = Engine.QueryInterface(this.entity, IID_Attack);
	if (!cmpAttack || !cmpAttack.IsMoving() || !cmpAttack.CanAttack(target, ["Ranged"]))
		return;
	const cmpHealth = Engine.QueryInterface(target, IID_Health);
	if (cmpHealth && cmpHealth.GetHitpoints() <= 0)
		return;
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	const cmpTargetPosition = Engine.QueryInterface(target, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld() || !cmpTargetPosition || !cmpTargetPosition.IsInWorld())
		return;
	const distance = PositionHelper.DistanceBetweenEntities(this.entity, target);
	if (distance < +this.template.MinRange || distance > cmpAttack.GetRange("Ranged").max)
		return;
	// O alvo precisa estar visível para o dono (sem atirar no escuro).
	const cmpOwnership = Engine.QueryInterface(this.entity, IID_Ownership);
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	if (cmpOwnership && cmpRangeManager &&
		cmpRangeManager.GetLosVisibility(target, cmpOwnership.GetOwner()) != "visible")
		return;

	cmpAttack.chargeShot = true;
	try
	{
		cmpAttack.PerformAttack("Ranged", target);
	}
	finally
	{
		cmpAttack.chargeShot = false;
	}
	PlaySound("attack_ranged", this.entity);
};

Engine.RegisterComponentType(IID_ChargeFire, "ChargeFire", ChargeFire);
