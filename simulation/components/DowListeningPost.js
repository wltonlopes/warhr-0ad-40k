/**
 * Posto de Escuta (warhr): quando é destruído, o ponto estratégico volta ao
 * mesmo lugar, neutro, para ser capturado de novo.
 */
function DowListeningPost() {}

DowListeningPost.prototype.Schema =
	"<a:help>Ponto estratégico promovido: devolve o ponto neutro ao ser destruído.</a:help>" +
	"<element name='Point' a:help='Template do ponto estratégico neutro.'><text/></element>";

DowListeningPost.prototype.Init = function()
{
};

DowListeningPost.prototype.OnOwnershipChanged = function(msg)
{
	if (msg.to != INVALID_PLAYER)
		return;
	// ChangeEntityTemplate (promoção) também tira o dono; só volta o ponto
	// se o posto foi destruído de verdade (sem vida).
	const cmpHealth = Engine.QueryInterface(this.entity, IID_Health);
	if (cmpHealth && cmpHealth.GetHitpoints() > 0)
		return;
	const cmpPosition = Engine.QueryInterface(this.entity, IID_Position);
	if (!cmpPosition || !cmpPosition.IsInWorld())
		return;
	const pos = cmpPosition.GetPosition2D();
	const point = Engine.AddEntity(this.template.Point);
	if (point == INVALID_ENTITY)
		return;
	Engine.QueryInterface(point, IID_Position)?.JumpTo(pos.x, pos.y);
	Engine.QueryInterface(point, IID_Ownership)?.SetOwner(0);
};

Engine.RegisterComponentType(IID_DowListeningPost, "DowListeningPost", DowListeningPost);
