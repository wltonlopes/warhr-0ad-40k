#!/bin/sh
# Fotos da interface (não faz parte do jogo): abre o jogo em janela, vai direto
# à configuração da partida e, conforme o modo, abre o seletor de facções
# (civs) ou de mapas (maps); grava a janela a cada 2 s em <pasta>.
# Uso (na pasta do mod):  sh tools/dow/uishot.sh setup|civs|maps <pasta> [segundos]
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
MODE=${1:?modo}
RUN=$(date +%s)
OUT=${2:?pasta}
WAIT=${3:-45}
mkdir -p "$OUT"
cat > "$MOD/gui/common/zz_dowshot.js" <<JS
// Temporário (tools/dow/uishot.sh).
{
	const start = Date.now();
	let done = false;
	const tick = OverlayCounterManager.prototype.onTick;
	OverlayCounterManager.prototype.onTick = function()
	{
		tick.call(this);
		if (done || Date.now() - start < 2500)
			return;
		if (Engine.TryGetGUIObjectByName("mainMenuPage") && Engine.ConfigDB_GetValue("user", "dowshot.done") != "$RUN")
		{
			done = true;
			Engine.ConfigDB_CreateValue("user", "dowshot.done", "$RUN");
			Engine.OpenChildPage("page_gamesetup.xml", {});
		}
		else if (Engine.TryGetGUIObjectByName("setupWindow") && Date.now() - start > 5000)
		{
			done = true;
			if ("$MODE" != "setup")
				Engine.OpenChildPage("$MODE" == "civs" ? "page_dow_civs.xml" : "page_dow_maps.xml",
					"$MODE" == "civs" ? { "civ": "chaos", "player": "Comandante" } : { "map": "maps/random/w40k_hive_ruins" });
		}
	};
}
JS
CFG="$HOME/snap/0ad/$REV/.config/0ad/config/user.cfg"
trap 'rm -f "$MOD/gui/common/zz_dowshot.js"; sed -i "/dowshot/d" "$CFG"' EXIT
(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-conf=windowed:true -conf=xres:1920 -conf=yres:1080 -conf=gui.scale:1.25 -conf=pauseonfocusloss:false -conf=gui.splashscreen.enable:false >/dev/null 2>&1) &
GAME=$!
i=0
while kill -0 "$GAME" 2>/dev/null; do
	sleep 2
	ID=$(xwininfo -name "0 A.D." 2>/dev/null | sed -n 's/^xwininfo: Window id: \(0x[0-9a-f]*\).*/\1/p')
	if [ -n "$ID" ]; then
		i=$((i + 1))
		import -silent -window "$ID" "$OUT/frame_$(printf %03d $i).png" 2>/dev/null
	fi
done
sed 's/<[^>]*>//g' "$LOG" | grep -E 'ERROR|WARNING' | sort | uniq -c | sort -rn | head -20
