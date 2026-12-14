/**
 * Vitrine (tools/mars_port/showcase.sh; não faz parte do jogo): a notificação
 * "showcase-camera" do gatilho zz_showcase.js leva a câmera ao ponto dado.
 */
g_NotificationsTypes["showcase-camera"] = function(notification, player)
{
	Engine.CameraMoveTo(notification.x, notification.z);
};
