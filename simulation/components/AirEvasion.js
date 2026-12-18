/**
 * Resistência das aeronaves de apoio aéreo (Modern Wars): quantos acertos a
 * aeronave aguenta e os despistadores (flares) contra mísseis.
 *
 * Quando um interceptador da defesa aérea ou um míssil de caça a atinge
 * (AirSupportManager.ResolveInterception):
 *  1. se ainda tem flares, solta uma salva e, com chance FlareChance, o míssil
 *     segue o flare e erra (cada salva gasta um flare, acerte ou não);
 *  2. senão, ou se o flare falhou, o acerto conta: com Hits > 1 ela continua,
 *     avariada (fumaça), e só cai no último.
 * Sem este componente a aeronave cai no primeiro acerto (drones, mísseis).
 *
 * warhr: aeronaves que são unidades comuns (Hell Talon, Nightwing,
 * Fighta-Bommer) também soltam flares contra ataques à distância
 * (helpers/Attack.js chama TryDeflect): a salva desvia o tiro com chance
 * FlareChance e os flares voltam um a um a cada Recharge ms.
 */
function AirEvasion() {}

AirEvasion.prototype.Schema =
	"<a:help>Hits an air support aircraft takes before going down, and its anti-missile flares.</a:help>" +
	"<element name='Hits' a:help='Hits needed to shoot it down.'><data type='positiveInteger'/></element>" +
	"<optional>" +
		"<element name='Flares' a:help='Flare salvos carried.'><data type='nonNegativeInteger'/></element>" +
	"</optional>" +
	"<optional>" +
		"<element name='FlareChance' a:help='Chance (0-1) that a flare salvo decoys the missile.'><ref name='nonNegativeDecimal'/></element>" +
	"</optional>" +
	"<optional>" +
		"<element name='Recharge' a:help='Milliseconds to reload one flare salvo (units only).'><data type='positiveInteger'/></element>" +
	"</optional>" +
	"<optional>" +
		"<element name='Cooldown' a:help='Milliseconds between two salvos (units only). Default: 1500.'><data type='nonNegativeInteger'/></element>" +
	"</optional>";

AirEvasion.prototype.FLARE_ACTOR = "props/units/weapons/flares.xml";
AirEvasion.prototype.DAMAGE_ACTOR = "particle/destruction_smoke_small.xml";

AirEvasion.prototype.Init = function()
{
	this.hitsLeft = +this.template.Hits;
	this.flaresLeft = +(this.template.Flares || 0);
	this.lastSalvo = -Infinity;
	if (this.template.Recharge)
		this.timer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetInterval(
			this.entity, IID_AirEvasion, "Reload", +this.template.Recharge, +this.template.Recharge, null);
};

AirEvasion.prototype.Reload = function()
{
	this.flaresLeft = Math.min(+(this.template.Flares || 0), this.flaresLeft + 1);
};

AirEvasion.prototype.OnDestroy = function()
{
	if (this.timer)
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).CancelTimer(this.timer);
};

/**
 * Unidade aérea atingida por um ataque à distância: solta uma salva (se tem
 * flares e já passou o intervalo) e diz se o tiro foi desviado.
 */
AirEvasion.prototype.TryDeflect = function()
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld() || cmpPosition.GetHeightOffset() < 4)
		return false;
	const now = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
	if (!this.HasFlares() || now - this.lastSalvo < +(this.template.Cooldown || 1500))
		return false;
	this.lastSalvo = now;
	const fx = Engine.AddLocalEntity("actor|" + this.FLARE_ACTOR);
	const cmpFx = Engine.QueryInterface(fx, IID_Position);
	if (cmpFx)
	{
		const pos = cmpPosition.GetPosition();
		cmpFx.JumpTo(pos.x, pos.z);
		cmpFx.SetHeightOffset(cmpPosition.GetHeightOffset());
	}
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(this.entity, IID_AirEvasion, "RemoveFx", 3000, fx);
	return this.TryFlares();
};

AirEvasion.prototype.RemoveFx = function(fx)
{
	Engine.DestroyEntity(fx);
};

/** @return {boolean} Se uma salva de flares despistou o míssil (gasta um flare). */
AirEvasion.prototype.TryFlares = function()
{
	if (this.flaresLeft <= 0)
		return false;
	--this.flaresLeft;
	return randFloat(0, 1) < +(this.template.FlareChance || 0);
};

AirEvasion.prototype.HasFlares = function()
{
	return this.flaresLeft > 0;
};

/** @return {boolean} Se a aeronave ainda voa depois do acerto. */
AirEvasion.prototype.TakeHit = function()
{
	--this.hitsLeft;
	return this.hitsLeft > 0;
};

AirEvasion.prototype.GetHitsLeft = function()
{
	return this.hitsLeft;
};

Engine.RegisterComponentType(IID_AirEvasion, "AirEvasion", AirEvasion);
