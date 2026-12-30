/**
 * Estandarte do ponto estratégico (warhr), como no Dawn of War: o estandarte
 * da facção que captura sobe de dentro do pedestal conforme a captura avança
 * e fica inteiro à vista quando o ponto é dela. Num ponto de outro jogador, o
 * estandarte dele desce primeiro e só depois sobe o do novo dono.
 *
 * O estandarte é uma entidade à parte (special/dow/banners/<civ>, gerada por
 * tools/dow/point_banners.py), do jogador que a hasteia (cor do pomo), que
 * começa enterrada: só muda a altura dela (SetHeightOffset).
 */
function CaptureBanner() {}

CaptureBanner.prototype.Schema =
	"<a:help>Hasteia o estandarte da facção que captura esta entidade.</a:help>" +
	"<element name='Depth' a:help='Metros que o estandarte desce para sumir no pedestal.'><ref name='positiveDecimal'/></element>" +
	"<element name='Speed' a:help='Velocidade máxima da subida e da descida, em metros por segundo.'><ref name='positiveDecimal'/></element>" +
	"<element name='Angle' a:help='Direção para onde o pano olha, em radianos.'><data type='decimal'/></element>";

CaptureBanner.prototype.INTERVAL = 200;
CaptureBanner.prototype.TEMPLATES = "special/dow/banners/";
/** Civ sem estandarte próprio (as do modo FPS e das campanhas). */
CaptureBanner.prototype.FALLBACK = "imperial";

CaptureBanner.prototype.Init = function()
{
	this.banner = INVALID_ENTITY;
	// Jogador do estandarte à vista e a fração já hasteada (0 a 1).
	this.player = 0;
	this.raised = 0;
};

/** Quem deve estar hasteado e quanto: a vantagem de quem lidera sobre o segundo jogador. */
CaptureBanner.prototype.GetGoal = function()
{
	const cmpCapturable = Engine.QueryInterface(this.entity, IID_Capturable);
	const points = cmpCapturable && cmpCapturable.GetCapturePoints();
	if (!points || !points.length)
		return { "player": 0, "share": 0 };
	let best = 0;
	let second = 0;
	// Gaia (0) não tem estandarte: num ponto neutro conta só o avanço de quem captura.
	for (let i = 1; i < points.length; ++i)
		if (points[i] > (best ? points[best] : 0))
		{
			second = best ? points[best] : 0;
			best = i;
		}
		else
			second = Math.max(second, points[i]);
	const share = best ? (points[best] - second) / cmpCapturable.GetMaxCapturePoints() : 0;
	return { "player": best, "share": Math.max(0, Math.min(1, share)) };
};

CaptureBanner.prototype.GetTemplate = function(player)
{
	const civ = QueryPlayerIDInterface(player, IID_Identity)?.GetCiv() || "";
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	for (const name of [civ, civ.replace(/^w40k_/, ""), this.FALLBACK])
		if (name && cmpTemplateManager.TemplateExists(this.TEMPLATES + name))
			return this.TEMPLATES + name;
	return "";
};

CaptureBanner.prototype.Remove = function()
{
	if (this.banner != INVALID_ENTITY)
		Engine.DestroyEntity(this.banner);
	this.banner = INVALID_ENTITY;
	this.raised = 0;
	this.player = 0;
};

CaptureBanner.prototype.Create = function(player)
{
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	const template = this.GetTemplate(player);
	if (!template || !cmpPosition || !cmpPosition.IsInWorld())
		return false;
	this.banner = Engine.AddEntity(template);
	if (this.banner == INVALID_ENTITY)
		return false;
	this.player = player;
	this.raised = 0;
	const pos = cmpPosition.GetPosition2D();
	const cmpBannerPosition = Engine.QueryInterface(this.banner, IID_Position);
	cmpBannerPosition.SetHeightOffset(-this.template.Depth);
	cmpBannerPosition.SetYRotation(+this.template.Angle);
	cmpBannerPosition.JumpTo(pos.x, pos.y);
	Engine.QueryInterface(this.banner, IID_Ownership)?.SetOwner(player);
	return true;
};

/** Um passo na direção do alvo; devolve false quando não há mais o que mover. */
CaptureBanner.prototype.Step = function()
{
	const goal = this.GetGoal();
	if (this.banner == INVALID_ENTITY && (!goal.share || !this.Create(goal.player)))
		return false;
	const target = goal.player == this.player ? goal.share : 0;
	const limit = this.template.Speed / this.template.Depth * this.INTERVAL / 1000;
	this.raised += Math.max(-limit, Math.min(limit, target - this.raised));
	if (this.raised <= 0)
	{
		this.Remove();
		// Desceu tudo: se outro jogador lidera, o próximo passo sobe o dele.
		return goal.share > 0;
	}
	Engine.QueryInterface(this.banner, IID_Position).SetHeightOffset(-this.template.Depth * (1 - this.raised));
	return this.raised != target;
};

CaptureBanner.prototype.Tick = function()
{
	if (this.Step())
		return;
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).CancelTimer(this.timer);
	delete this.timer;
};

CaptureBanner.prototype.Update = function()
{
	if (!this.timer)
		this.timer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetInterval(
			this.entity, IID_CaptureBanner, "Tick", 0, this.INTERVAL, null);
};

CaptureBanner.prototype.OnCapturePointsChanged = function()
{
	this.Update();
};

CaptureBanner.prototype.OnOwnershipChanged = function(msg)
{
	if (msg.to != INVALID_PLAYER)
		this.Update();
};

CaptureBanner.prototype.OnDestroy = function()
{
	if (this.timer)
		Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).CancelTimer(this.timer);
	delete this.timer;
	this.Remove();
};

Engine.RegisterComponentType(IID_CaptureBanner, "CaptureBanner", CaptureBanner);
