/**
 * warhr (Modo FPS): trilha épica do 40K no menu (Kevin MacLeod, CC-BY 4.0 —
 * audio/music/w40k/CREDITS.txt). Nas partidas, cada raça traz a sua lista
 * (Music em simulation/data/civs/w40k_*.json: exploração, batalha, vitória, derrota).
 */
if (typeof Music != "undefined")
{
	Music.prototype.DEFAULT_MENU_TRACKS = ["w40k/Crusade.ogg"].concat(shuffleArray([
		"w40k/Gregorian_Chant.ogg", "w40k/Death_of_Kings.ogg", "w40k/Heroic_Age.ogg"]));
	Music.prototype.DEFAULT_PEACE_TRACKS = ["w40k/Dark_Times.ogg", "w40k/Crusade_Heavy_Industry.ogg"];
	Music.prototype.DEFAULT_BATTLE_TRACKS = ["w40k/Five_Armies.ogg", "w40k/Black_Vortex.ogg",
		"w40k/Volatile_Reaction.ogg", "w40k/Clash_Defiant.ogg"];
	Music.prototype.DEFAULT_VICTORY_TRACKS = ["w40k/Heroic_Age.ogg"];
	Music.prototype.DEFAULT_DEFEAT_TRACKS = ["w40k/Death_of_Kings.ogg"];
}
