/**
 * Eventos de clima (entidade do sistema), vindos do Mars Wars.
 *
 * De tempos em tempos sorteia um evento: redemoinhos de poeira (DustDevil)
 * ou uma tempestade (Sandstorm) que atravessa o mapa: de poeira com raios,
 * de cinzas (mundos vulcânicos e colmeias) ou disforme (a Disformidade
 * vaza para o espaço real: raios profanos mais fortes). Todos os jogadores
 * são avisados. Também cria entidades temporárias (ex.: os raios) e remove
 * depois de um tempo.
 *
 * Desligado pela opção "Eventos de clima" da configuração da partida
 * (InitAttributes.settings.Weather == false) e no Modo FPS.
 * Os eventos também podem ser chamados pelos cheats "clima redemoinho",
 * "clima tempestade", "clima cinzas" e "clima disforme" (com cheats ativados).
 */
function WeatherManager() {}

WeatherManager.prototype.Schema =
	"<a:component type='system'/><empty/>";

/** Liga/desliga os eventos automáticos (os cheats funcionam sempre). */
WeatherManager.prototype.ENABLED = true;

/** Primeiro evento, e intervalo entre eventos, em segundos de jogo. */
WeatherManager.prototype.FIRST_EVENT = [300, 420];
WeatherManager.prototype.EVENT_INTERVAL = [240, 420];

/** Chance de cada evento ser sorteado (somam 1). */
WeatherManager.prototype.EVENT_WEIGHTS = {
	"dust_devil": 0.4,
	"sandstorm": 0.25,
	"ash_storm": 0.2,
	"warp_storm": 0.15
};

/** Quantos redemoinhos se formam juntos. */
WeatherManager.prototype.DUST_DEVIL_COUNT = [1, 3];

WeatherManager.prototype.TEMPLATES = {
	"dust_devil": "special/weather/dust_devil",
	"sandstorm": "special/weather/sandstorm",
	"ash_storm": "special/weather/ash_storm",
	"warp_storm": "special/weather/warp_storm"
};

WeatherManager.prototype.MESSAGES = {
	"dust_devil": "Redemoinhos de poeira se formam na plan\u00edcie.",
	"sandstorm": "Uma tempestade de poeira com raios atravessa o campo de batalha: %(time)s.",
	"ash_storm": "Uma tempestade de cinzas escurece o c\u00e9u e atravessa o campo de batalha: %(time)s.",
	"warp_storm": "A Disformidade vaza para o espa\u00e7o real! Uma tempestade disforme atravessa o campo de batalha: %(time)s."
};

WeatherManager.prototype.Init = function()
{
	this.nextEvent = randFloat(this.FIRST_EVENT[0], this.FIRST_EVENT[1]) * 1000;
};

/** Eventos automáticos: ligados, salvo pela opção da partida ou no Modo FPS. */
WeatherManager.prototype.IsEnabled = function()
{
	if (!this.ENABLED)
		return false;
	if (typeof InitAttributes == "undefined" || !InitAttributes.settings)
		return true;
	return InitAttributes.settings.Weather !== false && !InitAttributes.settings.W40k;
};

WeatherManager.prototype.OnUpdate = function()
{
	if (!this.IsEnabled())
		return;

	const time = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).GetTime();
	if (time < this.nextEvent)
		return;

	this.nextEvent = time + randFloat(this.EVENT_INTERVAL[0], this.EVENT_INTERVAL[1]) * 1000;
	this.StartEvent(this.PickEvent());
};

WeatherManager.prototype.PickEvent = function()
{
	let roll = randFloat(0, 1);
	for (const type in this.EVENT_WEIGHTS)
	{
		roll -= this.EVENT_WEIGHTS[type];
		if (roll <= 0)
			return type;
	}
	return "dust_devil";
};

/**
 * @param {string} type - "dust_devil" ou uma tempestade ("sandstorm", "ash_storm", "warp_storm").
 * @param {Object} [position] - {x, z} perto de onde o evento começa (senão, aleatório).
 * @return {number[]} Entidades criadas.
 */
WeatherManager.prototype.StartEvent = function(type, position)
{
	const template = this.TEMPLATES[type];
	if (!template)
		return [];

	const created = [];
	let duration = 8000;
	if (type == "dust_devil")
	{
		const center = position || WeatherHelper.RandomLandPoint(40);
		const count = randIntInclusive(this.DUST_DEVIL_COUNT[0], this.DUST_DEVIL_COUNT[1]);
		for (let i = 0; i < count; ++i)
		{
			const ent = Engine.AddEntity(template);
			const point = i ? { "x": center.x + randFloat(-40, 40), "z": center.z + randFloat(-40, 40) } : center;
			Engine.QueryInterface(ent, IID_Position).JumpTo(point.x, point.z);
			created.push(ent);
		}
	}
	else
	{
		// Atravessa o mapa passando por `position` (ou por um ponto aleatório).
		const target = position || WeatherHelper.RandomLandPoint(60);
		const angle = randFloat(0, 2 * Math.PI);
		const path = AirSupport.CreateFlightPath(target, { "x": Math.sin(angle), "z": Math.cos(angle) }, 10);
		// Começa já com metade da tempestade dentro do mapa.
		const ent = Engine.AddEntity(template);
		duration = Engine.QueryInterface(ent, IID_Sandstorm).Start(path);
		created.push(ent);
	}

	Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).AddTimeNotification({
		"message": this.MESSAGES[type]
	}, duration);

	return created;
};

/**
 * Cria a entidade `data.template` em `data.position` ({x, z}) e a remove
 * depois de `data.lifetime` segundos.
 */
WeatherManager.prototype.SpawnTemplate = function(data)
{
	const ent = Engine.AddEntity(data.template);
	const cmpPosition = ent != INVALID_ENTITY && Engine.QueryInterface(ent, IID_Position);
	if (!cmpPosition)
		return;

	cmpPosition.JumpTo(data.position.x, data.position.z);
	cmpPosition.SetYRotation(randFloat(0, 2 * Math.PI));
	Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).SetTimeout(
		SYSTEM_ENTITY, IID_WeatherManager, "RemoveEntity", data.lifetime * 1000, ent);
};

WeatherManager.prototype.RemoveEntity = function(ent)
{
	Engine.DestroyEntity(ent);
};

Engine.RegisterSystemComponentType(IID_WeatherManager, "WeatherManager", WeatherManager);
