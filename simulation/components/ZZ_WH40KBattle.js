/**
 * 40k Wars: estado da batalha 3D da campanha para a interface
 * (gui/session/z_wh40k_battle.js): plano de batalha, batalhões (líder,
 * retrato, frases) e barras de apoio do jogador. Vem do trigger
 * maps/scripts/WH40KBattle.js; fora dessa batalha devolve null.
 */
GuiInterface.prototype.exposedFunctions.GetWH40KBattleState = 1;
GuiInterface.prototype.GetWH40KBattleState = function(player)
{
	const cmpTrigger = Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger);
	if (!cmpTrigger || typeof cmpTrigger.WH40KGuiState != "function")
		return null;
	return cmpTrigger.WH40KGuiState(player);
};
