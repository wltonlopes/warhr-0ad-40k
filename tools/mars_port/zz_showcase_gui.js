/**
 * Vitrine (tools/mars_port/showcase.sh; não faz parte do jogo): a notificação
 * "showcase-camera" do gatilho zz_showcase.js leva a câmera ao ponto dado.
 */
g_NotificationsTypes["showcase-camera"] = function(notification, player)
{
	// Interface escondida (como Alt+G) para a foto mostrar só a cena.
	if (g_ShowGUI)
		toggleGUI();
	for (const name of ["powersBar", "dowPowersBar"])
	{
		const obj = Engine.TryGetGUIObjectByName(name);
		if (obj)
			obj.hidden = true;
	}
	Engine.CameraMoveTo(notification.x, notification.z);
};
