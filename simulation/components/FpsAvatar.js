/**
 * Marca o avatar do jogador (classe escolhida, em primeira pessoa).
 * O estado das armas fica em FpsMission; aqui só a classe do template.
 */
function FpsAvatar() {}

FpsAvatar.prototype.Schema =
	"<a:help>Avatar controlado em primeira pessoa (Modo FPS do warhr).</a:help>" +
	"<element name='Class' a:help='Classe do jogador (Races.raca.classes em simulation/data/w40k/game.json)'>" +
		"<text/>" +
	"</element>";

FpsAvatar.prototype.Init = function() {};

FpsAvatar.prototype.GetClass = function()
{
	return this.template.Class;
};

Engine.RegisterComponentType(IID_FpsAvatar, "FpsAvatar", FpsAvatar);
