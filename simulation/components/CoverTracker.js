/**
 * Aviso "em cobertura" (warhr): de tempos em tempos mede a cobertura de cada
 * soldado de infantaria (GetCoverState, simulation/helpers/Cover.js) e guarda
 * em StatusBars.coverState; ZZ_CoverStatusBar.js desenha um escudo sobre ele:
 * verde dentro de trincheira ou cratera, âmbar encostado em parede, barricada
 * ou crista. Faz poucos soldados por vez (rodízio) para não pesar.
 * O estado é só visual: não é salvo e se refaz sozinho depois de carregar.
 */
function CoverTracker() {}

CoverTracker.prototype.Schema = "<a:component type='system'/><empty/>";

CoverTracker.prototype.Interval = 500;
CoverTracker.prototype.PerTick = 60;

CoverTracker.prototype.Init = function()
{
	this.queue = [];
	this.timer = undefined;
};

// só o timer (o próprio cmpTimer o guarda); a fila se refaz
CoverTracker.prototype.Serialize = function()
{
	return { "timer": this.timer };
};

CoverTracker.prototype.Deserialize = function(data)
{
	this.Init();
	this.timer = data.timer;
};

CoverTracker.prototype.OnInitGame = function()
{
	this.Start();
};

CoverTracker.prototype.Start = function()
{
	if (this.timer !== undefined || typeof GetCoverState == "undefined")
		return;
	const cmpTimer = Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer);
	this.timer = cmpTimer.SetInterval(this.entity, IID_CoverTracker, "Tick", this.Interval, this.Interval, null);
};

CoverTracker.prototype.FillQueue = function()
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const players = Engine.QueryInterface(SYSTEM_ENTITY, IID_PlayerManager).GetAllPlayers();
	for (const player of players)
		if (player != 0)
			for (const ent of cmpRangeManager.GetEntitiesByPlayer(player))
			{
				const cmpIdentity = Engine.QueryInterface(ent, IID_Identity);
				if (cmpIdentity && cmpIdentity.HasClass("Infantry") && Engine.QueryInterface(ent, IID_StatusBars))
					this.queue.push(ent);
			}
};

CoverTracker.prototype.Tick = function()
{
	if (!this.queue.length)
		this.FillQueue();
	for (let n = 0; n < this.PerTick && this.queue.length; ++n)
	{
		const ent = this.queue.pop();
		const cmpStatusBars = Engine.QueryInterface(ent, IID_StatusBars);
		if (!cmpStatusBars)
			continue;
		let state = "";
		try
		{
			state = GetCoverState(ent);
		}
		catch (e)
		{
			error("CoverTracker: " + e);
			Engine.QueryInterface(SYSTEM_ENTITY, IID_Timer).CancelTimer(this.timer);
			return;
		}
		if ((cmpStatusBars.coverState || "") != state)
		{
			cmpStatusBars.coverState = state;
			cmpStatusBars.RegenerateSprites();
		}
	}
};

Engine.RegisterSystemComponentType(IID_CoverTracker, "CoverTracker", CoverTracker);
