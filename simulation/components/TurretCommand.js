/**
 * Casco de um tanque com torre (TankTurret). O casco tem o ataque no template:
 * é ele que recebe as ordens, persegue e para no alcance. Mas quem mira e
 * atira é a torre: em vez de disparar, o casco passa o alvo a ela, e não
 * precisa virar para o inimigo (Attack.js e UnitAI.js).
 */
function TurretCommand() {}

TurretCommand.prototype.Schema =
	"<a:help>Hull of a tank: passes its attack target to the TankTurret mounted on it.</a:help><empty/>";

TurretCommand.prototype.Init = function()
{
};

/** @return {number|undefined} A torre montada neste casco. */
TurretCommand.prototype.GetTurret = function()
{
	return Engine.QueryInterface(this.entity, IID_TurretHolder)?.GetEntities().find(ent =>
		Engine.QueryInterface(ent, IID_TankTurret));
};

/** Manda a torre atacar o alvo do casco. */
TurretCommand.prototype.Engage = function(target)
{
	const turret = this.GetTurret();
	if (!turret || Engine.QueryInterface(turret, IID_Attack)?.target == target)
		return;
	const cmpUnitAI = Engine.QueryInterface(turret, IID_UnitAI);
	if (cmpUnitAI?.CanAttack(target))
		cmpUnitAI.Attack(target, false);
};

Engine.RegisterComponentType(IID_TurretCommand, "TurretCommand", TurretCommand);
