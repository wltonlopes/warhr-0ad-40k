#!/bin/sh
# Teste de animação (não faz parte do jogo): abre o jogo em janela num mundo do
# 40K, põe as unidades pedidas em fila diante da câmera (jogador 1), mostra-as
# paradas, manda-as andar e depois põe inimigos (jogador 2) à frente para que
# ataquem. Grava a janela a cada 2 s em <pasta> e mostra os erros do jogo.
#
# Uso (na pasta do mod):
#   sh tools/dow/animtest.sh <civ> <pasta> "<template> <template> ..." [segundos] [civ inimiga]
# ANIM_FOE=<template> troca os inimigos (padrão: o construtor da civ inimiga).
# Ex.: sh tools/dow/animtest.sh necron /tmp/anim "units/necron/warrior units/necron/skorpekh"
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
CIV=${1:?civ}
OUT=${2:?pasta}
UNITS=${3:?templates}
WAIT=${4:-75}
ENEMY=${5:-imperial}
mkdir -p "$OUT"
LIST=$(for u in $UNITS; do printf '"%s",' "$u"; done)

cat > "$MOD/maps/scripts/zz_animtest.js" <<JS
// Temporário (tools/dow/animtest.sh).
const ANIM_UNITS = [$LIST];
Trigger.prototype.AnimSay = function(text) { warn("[animtest] " + text); };
Trigger.prototype.AnimCamera = function(x, z)
{
	// A câmera segue a unidade do meio da fila (x, z: só para o log).
	const ent = this.units && this.units[Math.floor(this.units.length / 2)] || INVALID_ENTITY;
	Engine.QueryInterface(SYSTEM_ENTITY, IID_GuiInterface).PushNotification({ "type": "animtest-camera", "players": [1], "x": x, "z": z, "entity": ent });
};
Trigger.prototype.AnimSpawn = function(template, owner, x, z, angle)
{
	const ent = Engine.AddEntity(template);
	if (ent == INVALID_ENTITY)
	{
		this.AnimSay("não existe: " + template);
		return ent;
	}
	const cmpPosition = Engine.QueryInterface(ent, IID_Position);
	cmpPosition.JumpTo(x, z);
	cmpPosition.SetYRotation(angle);
	Engine.QueryInterface(ent, IID_Ownership).SetOwner(owner);
	return ent;
};
Trigger.prototype.AnimStart = function()
{
	const cmpRangeManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_RangeManager);
	const cmpTerrain = Engine.QueryInterface(SYSTEM_ENTITY, IID_Terrain);
	// A câmera começa olhando o QG do jogador 1: o teste fica no lugar dele.
	const cmpTemplateManager = Engine.QueryInterface(SYSTEM_ENTITY, IID_TemplateManager);
	const hq = cmpRangeManager.GetEntitiesByPlayer(1).find(ent => /\/hq$/.test(cmpTemplateManager.GetCurrentTemplateName(ent)));
	const at = hq ? Engine.QueryInterface(hq, IID_Position).GetPosition2D() : { "x": cmpTerrain.GetMapSize() / 2, "y": cmpTerrain.GetMapSize() / 2 };
	const half = at.x, halfZ = at.y;
	this.c = { "x": at.x, "z": at.y };
	// Limpa o meio do mapa e tira tudo dos jogadores (só o teste fica).
	for (const owner of [0, 1, 2])
		for (const ent of cmpRangeManager.GetEntitiesByPlayer(owner))
		{
			const pos = Engine.QueryInterface(ent, IID_Position);
			if (owner || pos && pos.IsInWorld() && Math.euclidDistance2D(pos.GetPosition2D().x, pos.GetPosition2D().y, half, halfZ) < 90)
				Engine.DestroyEntity(ent);
		}
	this.units = [];
	ANIM_UNITS.forEach((t, i) => {
		const ent = this.AnimSpawn(t, 1, half - (ANIM_UNITS.length - 1) * ${ANIM_GAP:-8} / 2 + i * ${ANIM_GAP:-8}, halfZ + 6, Math.PI);
		if (ent != INVALID_ENTITY)
			this.units.push(ent);
	});
	this.AnimSay("parados: " + this.units.length);
	this.AnimCamera(half, halfZ + 6);
	this.DoAfterDelay(14000, "AnimWalk", {});
};
Trigger.prototype.AnimWalk = function()
{
	this.AnimSay("andando");
	ProcessCommand(1, { "type": "walk", "entities": this.units, "x": this.c.x, "z": this.c.z - 4, "queued": false, "formation": "special/formations/null" });
	this.AnimCamera(this.c.x, this.c.z + 2);
	this.DoAfterDelay(14000, "AnimFight", {});
};
Trigger.prototype.AnimFight = function()
{
	this.AnimSay("atacando");
	const foes = [];
	for (let i = 0; i < Math.max(4, this.units.length); ++i)
		foes.push(this.AnimSpawn("${ANIM_FOE:-units/$ENEMY/builder}", 2, this.c.x - 12 + (i % 6) * 5, this.c.z - 16 - Math.floor(i / 6) * 5, 0));
	ProcessCommand(1, { "type": "attack", "entities": this.units, "target": foes[0], "queued": false, "allowCapture": false });
	for (const ent of this.units)
		Engine.QueryInterface(ent, IID_UnitAI)?.SetStance("aggressive");
	this.AnimCamera(this.c.x, this.c.z - 8);
};
Engine.QueryInterface(SYSTEM_ENTITY, IID_Trigger).DoAfterDelay(2500, "AnimStart", {});
JS
cat > "$MOD/gui/session/zz_animtest_gui.js" <<'JS'
// Temporário (tools/dow/animtest.sh).
g_NotificationsTypes["animtest-camera"] = function(notification, player)
{
	warn("[animtest] câmera em " + notification.entity);
	if (notification.entity)
		Engine.CameraFollow(notification.entity);
	else
		Engine.CameraMoveTo(notification.x, notification.z);
};
JS
cat > "$MOD/maps/random/zz_animtest.json" <<'JSON'
{
	"settings": {
		"Name": "Teste de animação",
		"Script": "w40k/ash_plains.js",
		"Description": "Arquivo temporário de tools/dow/animtest.sh.",
		"Keywords": ["zz_test"],
		"CircularMap": true,
		"TriggerScripts": ["scripts/TriggerHelper.js", "scripts/zz_animtest.js"]
	}
}
JSON
trap 'rm -f "$MOD/maps/scripts/zz_animtest.js" "$MOD/gui/session/zz_animtest_gui.js" "$MOD/maps/random/zz_animtest.json"' EXIT

(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-autostart="random/zz_animtest" -autostart-size=192 -autostart-players=2 -autostart-seed=7 \
	-autostart-civ=1:"$CIV" -autostart-civ=2:"$ENEMY" \
	-conf=windowed:true -conf=xres:1280 -conf=yres:720 -conf=pauseonfocusloss:false \
	-conf=view.zoom.default:${ANIM_ZOOM:-24} -conf=view.zoom.min:10 -conf=view.scroll.speed:0 -conf=view.drag.speed:0 >/dev/null 2>&1) &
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
sed 's/<[^>]*>//g' "$LOG" | grep -E 'animtest|ERROR|WARNING' | sed 's/^WARNING: \[animtest\] /  /' | sort | uniq -c | sort -rn | cut -c1-400 | head -30
