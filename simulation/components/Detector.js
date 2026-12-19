/**
 * Detecção: revela unidades infiltradas (Camouflage com <Infiltration/>)
 * de jogadores inimigos dentro do alcance. Heróis, batedores, drones,
 * torres e postos de escuta têm detectores (tools/dow/mechanics.py).
 */
function Detector() {}

Detector.prototype.Schema =
	"<a:help>Reveals enemy infiltrated units within range.</a:help>" +
	"<element name='Range' a:help='Detection range, in metres.'><ref name='positiveDecimal'/></element>";

/** Maior alcance de detecção considerado (Camouflage.js consulta até aqui). */
Detector.prototype.MAX_RANGE = 120;

Detector.prototype.GetRange = function()
{
	return Math.min(this.MAX_RANGE, ApplyValueModificationsToEntity("Detector/Range", +this.template.Range, this.entity));
};

Engine.RegisterComponentType(IID_Detector, "Detector", Detector);
