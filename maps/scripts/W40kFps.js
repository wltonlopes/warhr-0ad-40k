/**
 * warhr (Modo FPS): liga o modo em primeira pessoa (simulation/components/FpsMission.js).
 * Carregado pela condição de vitória "Warhammer 40.000 FPS" e pelo mapa Praça da Ascensão — Modo FPS.
 */
/** 0.28: { triggerData: { enabled } }; 0.29+: { enabled, callback }. */
function fpsTriggerEnabled(trigger)
{
	return !!(trigger && (trigger.triggerData ? trigger.triggerData.enabled : trigger.enabled));
}

Trigger.prototype.W40kFpsInitGame = function()
{
	// As condições clássicas derrotariam quem fica só com o avatar.
	for (const event in this.triggers)
		for (const name in this.triggers[event])
			if (name != "W40kFpsInitGame" && /Conquest|Regicide|Wonder|Relic/.test(name) && fpsTriggerEnabled(this.triggers[event][name]))
				this.DisableTrigger(event, name);
	Engine.QueryInterface(SYSTEM_ENTITY, IID_FpsMission).Start();
};

{
	const cmpTrigger = Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger);
	if (typeof TriggerCallback != "undefined")
		cmpTrigger.RegisterTrigger("OnInitGame", new TriggerCallback("W40kFpsInitGame"), true);
	else
		cmpTrigger.RegisterTrigger("OnInitGame", "W40kFpsInitGame", { "enabled": true });
}
