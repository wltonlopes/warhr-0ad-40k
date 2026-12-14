#!/bin/sh
# Teste do Modo FPS (não faz parte do jogo): abre o jogo em janela só com o
# warhr, vai do menu principal à tela do Modo FPS (gui/w40k/), cujo autoteste
# (fps.autotest.menu) confere raças, classes, inimigos e missões e inicia uma
# missão; na partida, fps.autotest anda, atira, joga granada e usa habilidade.
# Grava a janela a cada 3 s em <pasta> e mostra os erros e avisos do log.
#
# Uso (na pasta do mod):  sh tools/fps/fpstest.sh <pasta> [segundos] [escolha]
# escolha: "raça,classe,esquadrão,inimigo,missão,dificuldade[,spawnall|showcase|support]"
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
OUT=${1:?pasta}
WAIT=${2:-120}
CHOICE=${3:-}
RUN=$(date +%s)
mkdir -p "$OUT"
cat > "$MOD/gui/common/zz_fpstest.js" <<JS
// Temporário (tools/fps/fpstest.sh).
{
	const start = Date.now();
	let done = false;
	const tick = OverlayCounterManager.prototype.onTick;
	OverlayCounterManager.prototype.onTick = function()
	{
		tick.call(this);
		if (done || Date.now() - start < 2500)
			return;
		if (Engine.TryGetGUIObjectByName("mainMenuPage") && Engine.ConfigDB_GetValue("user", "fpstest.done") != "$RUN")
		{
			done = true;
			Engine.ConfigDB_CreateValue("user", "fpstest.done", "$RUN");
			// O primeiro botão do menu principal é o do Modo FPS (gui/pregame/MainMenuItems.js).
			Engine.GetGUIObjectByName("mainMenuButtons").children[0].onPress();
		}
	};
}
JS
CFG="$HOME/snap/0ad/$REV/.config/0ad/config/user.cfg"
trap 'rm -f "$MOD/gui/common/zz_fpstest.js"; sed -i "/fpstest/d" "$CFG"' EXIT
EXTRA=""
[ -n "$CHOICE" ] && EXTRA="-conf=fps.autotest.choice:$CHOICE"
(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-conf=windowed:true -conf=xres:1920 -conf=yres:1080 -conf=gui.scale:1.25 -conf=pauseonfocusloss:false \
	-conf=gui.splashscreen.enable:false -conf=fps.autotest.menu:true -conf=fps.autotest:true $EXTRA >/dev/null 2>&1) &
GAME=$!
i=0
while kill -0 "$GAME" 2>/dev/null; do
	sleep 3
	ID=$(xwininfo -name "0 A.D." 2>/dev/null | sed -n 's/^xwininfo: Window id: \(0x[0-9a-f]*\).*/\1/p')
	if [ -n "$ID" ]; then
		i=$((i + 1))
		import -silent -window "$ID" "$OUT/frame_$(printf %03d $i).png" 2>/dev/null
	fi
done
sed 's/<[^>]*>//g' "$LOG" | grep -E 'ERROR|WARNING' | sort | uniq -c | sort -rn | head -30
