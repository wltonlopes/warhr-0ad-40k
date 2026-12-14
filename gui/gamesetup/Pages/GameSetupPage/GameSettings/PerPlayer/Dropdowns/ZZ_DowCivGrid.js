/**
 * warhr: a facção de cada jogador é escolhida no seletor visual
 * (gui/page_dow_civs.xml), aberto pelo botão com o emblema e o nome da
 * facção. A lista do jogo base fica sempre oculta.
 */
{
	const proto = PlayerSettingControls.PlayerCiv.prototype;

	const setControl = proto.setControl;
	proto.setControl = function()
	{
		setControl.call(this);
		this.gridButton = Engine.TryGetGUIObjectByName("playerCivGrid[" + this.playerIndex + "]");
		this.gridEmblem = Engine.TryGetGUIObjectByName("playerCivEmblem[" + this.playerIndex + "]");
		this.gridName = Engine.TryGetGUIObjectByName("playerCivName[" + this.playerIndex + "]");
		if (this.gridButton)
			this.gridButton.onPress = this.openGrid.bind(this);
	};

	// Sem lista nem rótulo: só o botão.
	proto.setControlHidden = function()
	{
		this.dropdown.hidden = true;
		if (this.label)
			this.label.hidden = true;
	};

	const updateVisibility = proto.updateVisibility;
	proto.updateVisibility = function()
	{
		updateVisibility.call(this);
		if (this.label)
			this.label.hidden = true;
		this.dropdown.hidden = true;
	};

	const render = proto.render;
	proto.render = function()
	{
		render.call(this);
		if (!this.gridButton)
			return;
		const civ = g_GameSettings.playerCiv.values[this.playerIndex];
		const known = civ && civ != "random" && g_CivData[civ];
		const locked = g_GameSettings.playerCiv.locked[this.playerIndex] || this.isSavedGame;
		this.gridButton.enabled = !locked && g_IsController;
		this.gridButton.tooltip = known ? g_CivData[civ].History : "Facção sorteada no início da partida.";
		this.gridEmblem.sprite = "stretched:dow/emblems/" + (known ? civ : "random") + ".png";
		this.gridName.caption = (known ? g_CivData[civ].Name : "Aleatória").toUpperCase();
	};

	proto.openGrid = function()
	{
		const index = this.playerIndex;
		Engine.OpenChildPage("page_dow_civs.xml", {
			"civ": g_GameSettings.playerCiv.values[index],
			"player": g_GameSettings.playerName.values[index] || ""
		}).then(civ => {
			if (!civ)
				return;
			g_GameSettings.playerCiv.setValue(index, civ);
			this.gameSettingsController.setNetworkInitAttributes();
		});
	};
}
