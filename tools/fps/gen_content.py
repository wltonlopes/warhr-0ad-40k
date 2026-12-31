#!/usr/bin/env python3
"""Gera o conteúdo do 40K FPS a partir das tabelas de tools/w40k_data.py:

- actors das unidades (copiados dos actors de origem do warhr / 40k_wars, com
  textura, arma ou torre trocadas) e dos avatares do jogador (com a variante
  "fps_hidden", que esconde o modelo na primeira pessoa);
- templates das unidades, dos avatares, das estruturas de cada raça e das ruínas;
- civilizações (w40k_<raça>) e jogadores;
- simulation/data/w40k/game.json: armas, habilidades, dificuldades e raças
  (papéis, classes, esquadrões, estruturas) — lido pela simulação e pela interface;
- tools/hidden_meshes.json e tools/portraits.json (para hidden_meshes.py e render_fps_art.py);
- grupos de som das armas de energia.

Uso, na pasta do mod:  python3 tools/gen_content.py
"""
import json
import math, os, re, shutil, sys
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w40k_data as D
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dow"))
import chain_sound  # noqa: E402
from meshbox import mesh_box

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # warhr/tools/fps -> warhr
HEAD = '<?xml version="1.0" encoding="utf-8"?>\n<!-- Gerado por tools/gen_content.py (tabelas em tools/w40k_data.py): não edite à mão. -->\n'
CIV = lambda race: "w40k_" + race


def write(rel, text):
    p = os.path.join(MOD, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def read(rel):
    with open(os.path.join(MOD, rel), encoding="utf-8") as f:
        return f.read()


def exists(rel):
    return os.path.isfile(os.path.join(MOD, rel))


# Conteúdo antigo (Guerras da Unificação) e gerado anteriormente: sai tudo.
for old in ["art/actors/units/unification", "simulation/templates/units/unification", "simulation/templates/structures/unification",
            "simulation/templates/special/unification", "art/actors/units/w40k", "simulation/templates/units/w40k",
            "simulation/templates/structures/w40k", "simulation/templates/special/w40k", "simulation/data/unification"]:
    shutil.rmtree(os.path.join(MOD, old), ignore_errors=True)
for f in ["simulation/data/civs/thunder.json", "simulation/data/civs/ursh.json",
          "simulation/templates/special/players/thunder.xml", "simulation/templates/special/players/ursh.xml"]:
    if exists(f):
        os.remove(os.path.join(MOD, f))

# ---------------------------------------------------------------- actors ----
HIDDEN_MESHES = set()


def attachpoints(actor_text):
    """Pontos de fixação usados pelo actor e pelos arquivos de variante que ele inclui."""
    pts = set(re.findall(r'attachpoint="([^"]+)"', actor_text))
    for f in re.findall(r'<variant[^>]*file="([^"]+)"', actor_text):
        if exists("art/variants/" + f):
            pts |= set(re.findall(r'attachpoint="([^"]+)"', read("art/variants/" + f)))
    pts.discard("root")
    return sorted(pts | {"weapon_R"})


def hidden_mesh(mesh):
    return "skeletal/fps_hidden/" + mesh.replace("skeletal/", "").replace("/", "_").replace(".dae", "_hidden.dae")


import zipfile
PUBLIC_FILES = set(zipfile.ZipFile((next(d for d in [(next(d for d in ["/snap/0ad/current"] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip")))] + sorted(__import__("glob").glob("/snap/0ad/[0-9]*"), key=lambda p: int(p.rsplit("/", 1)[1]), reverse=True) if __import__("os").path.isfile(d + "/binaries/data/mods/public/public.zip"))) + "/binaries/data/mods/public/public.zip").namelist())


def derive_actor(src, desc, tex=None, weapon=None, turret=None, hidden=False):
    s = read("art/actors/" + src)
    s = re.sub(r"^<\?xml[^>]*>\s*", "", s)
    s = re.sub(r"<!--.*?-->\s*", "", s, flags=re.S)
    if tex:
        s = re.sub(r'(<texture[^>]*file=")[^"]*("[^>]*name="baseTex")', r"\g<1>" + tex + r"\g<2>", s)
        s = re.sub(r'(<texture[^>]*name="baseTex"[^>]*file=")[^"]*(")', r"\g<1>" + tex + r"\g<2>", s)
    if weapon is not None:
        if 'attachpoint="weapon_R"' in s:
            s = re.sub(r'<prop actor="[^"]*" attachpoint="weapon_R"\s*/>', f'<prop actor="{weapon}" attachpoint="weapon_R"/>', s, count=1)
        elif weapon:
            s = s.replace("</mesh>", f'</mesh>\n\t\t\t<props>\n\t\t\t\t<prop actor="{weapon}" attachpoint="weapon_R"/>\n\t\t\t</props>', 1)
    if turret:
        if re.search(r"<props>", s):
            s = s.replace("<props>", f'<props>\n\t\t\t\t<prop actor="{turret}" attachpoint="root"/>', 1)
        else:
            s = s.replace("</mesh>", f'</mesh>\n\t\t\t<props>\n\t\t\t\t<prop actor="{turret}" attachpoint="root"/>\n\t\t\t</props>', 1)
    # Agachar (FpsMission: SetVariant("fpscrouch", ...)): só esqueletos com animações de fuzil agachado.
    m = re.search(r'<variant file="biped/((?:[a-z_]+/)?)assault_rifle/(?:relax|crouched|ready)_\d\.xml"', s)
    if m:
        crouch = f"biped/{m.group(1)}assault_rifle/crouched_1.xml"
        if exists("art/variants/" + crouch) or "art/variants/" + crouch in PUBLIC_FILES:
            group = f'''\t<group>
\t\t<variant frequency="1" name="fps_stand"/>
\t\t<variant frequency="0" file="{crouch}" name="fps_crouch"/>
\t</group>
'''
            s = s.replace("\t<material>", group + "\t<material>", 1) if "\t<material>" in s else s.replace("</actor>", group + "</actor>")
    if hidden:
        mesh = re.search(r"<mesh>([^<]+)</mesh>", s).group(1).strip()
        HIDDEN_MESHES.add(mesh)
        props = "".join(f'\t\t\t\t<prop actor="" attachpoint="{p}"/>\n' for p in attachpoints(s))
        group = f'''\t<group>
\t\t<variant frequency="1" name="fps_visible"/>
\t\t<variant frequency="0" name="fps_hidden">
\t\t\t<mesh>{hidden_mesh(mesh)}</mesh>
\t\t\t<props>
{props}\t\t\t</props>
\t\t</variant>
\t</group>
'''
        if "<material>" in s:
            s = s.replace("\t<material>", group + "\t<material>", 1) if "\t<material>" in s else s.replace("<material>", group + "<material>", 1)
        else:
            s = s.replace("</actor>", group + "</actor>")
    return HEAD + f"<!-- {escape(desc)} (de {src}) -->\n" + s


# ------------------------------------------------------------- templates ----
def damage_xml(d, ind="        "):
    return "".join(f"{ind}<{k}>{v}</{k}>\n" for k, v in d.items())


def ranged_xml(r):
    impact = r.get("impact")
    s = f'''    <Ranged>
      <AttackName>{escape(r["name"])}</AttackName>
      <Damage>
{damage_xml(r["damage"])}      </Damage>
      <MaxRange>{r["range"]}</MaxRange>
      <MinRange>{r.get("min", 0)}</MinRange>
      <PrepareTime>{r.get("prepare", 300)}</PrepareTime>
      <RepeatTime>{r["repeat"]}</RepeatTime>
      <Projectile>
        <ActorName>{r["projectile"]}</ActorName>
''' + (f"        <ImpactActorName>{impact}</ImpactActorName>\n        <ImpactAnimationLifetime>0.8</ImpactAnimationLifetime>\n" if impact else "") + f'''        <Speed>{r.get("speed", 200)}</Speed>
        <Spread>{r.get("spread", 1.5)}</Spread>
        <Gravity>{r.get("gravity", 9.81)}</Gravity>
        <FriendlyFire>false</FriendlyFire>
        <LaunchPoint y="{r.get("launch", 2.5)}"/>
      </Projectile>
'''
    if "splash" in r:
        sp = r["splash"]
        s += f'''      <Splash>
        <Shape>{sp.get("shape", "Circular")}</Shape>
        <Range>{sp["range"]}</Range>
        <FriendlyFire>false</FriendlyFire>
        <Damage>
{damage_xml(sp["damage"], "          ")}        </Damage>
      </Splash>
'''
    return s + f'''      <PreferredClasses datatype="tokens">{r.get("prefer", "Human")}</PreferredClasses>
    </Ranged>
'''


def melee_xml(m):
    s = f'''    <Melee>
      <AttackName>{escape(m["name"])}</AttackName>
      <Damage>
{damage_xml(m["damage"])}      </Damage>
      <MaxRange>{m.get("range", 4)}</MaxRange>
      <PrepareTime>{m.get("prepare", 500)}</PrepareTime>
      <RepeatTime>{m["repeat"]}</RepeatTime>
'''
    if "splash" in m:
        sp = m["splash"]
        s += f'''      <Splash>
        <Shape>Circular</Shape>
        <Range>{sp["range"]}</Range>
        <FriendlyFire>false</FriendlyFire>
        <Damage>
{damage_xml(sp["damage"], "          ")}        </Damage>
      </Splash>
'''
    return s + "    </Melee>\n"


def parent_of(u):
    p = u["parent"]
    if p == "hero":
        return "template_unit_hero_infantry_archer" if u["ranged"] else "template_unit_hero_infantry_swordsman"
    if p == "swordsman" or not u["ranged"]:
        return "template_unit_champion_infantry_swordsman"
    return "template_unit_champion_infantry_archer"


def charge_xml(u):
    """Atira correndo até o corpo a corpo (simulation/components/ChargeFire.js)."""
    if not u.get("charge"):
        return ""
    repeat, minr = u["charge"]
    return f"  <ChargeFire>\n    <RepeatTime>{repeat}</RepeatTime>\n    <MinRange>{minr}</MinRange>\n  </ChargeFire>\n"


def unit_template(race, uid, u, actor):
    attack = (ranged_xml(u["ranged"]) if u["ranged"] else "") + (melee_xml(u["melee"]) if u["melee"] else "")
    sounds = {}
    if u["sound"]:
        sounds["attack_ranged"] = u["sound"]
    sounds["attack_impact_ranged"] = "attack/impact/arrow_impact.xml"
    sounds.update(u["sounds_extra"])
    if u["melee"] and chain_sound.is_chain(u["melee"]["name"], actor):
        sounds["attack_melee"] = chain_sound.GROUP
    snd = "".join(f"      <{k}>{v}</{k}>\n" for k, v in sounds.items())
    passability = "    <PassabilityClass>large</PassabilityClass>\n" if u["size"] == "large" else ""
    anchor = "  <Position>\n    <Anchor>roll</Anchor>\n  </Position>\n" if u["kind"] == "vehicle" else ""
    light = D.is_light(u)
    classes = " ".join(x for x in [race.title().replace("_", ""), u["classes"], "Mechanical" if u["kind"] in ("walker", "vehicle") else "",
                                   "FpsLight" if light else ""] if x)
    speed = round(u["speed"] * (D.LIGHT_SPEED if light else 1), 2)
    run = D.LIGHT_RUN if light else 1.6
    return HEAD + f'''<!-- {escape(u["name"])}: {escape(u["desc"])} -->
<Entity parent="{parent_of(u)}">
  <Attack replace="">
{attack}  </Attack>
  <Auras disable=""/>
  <Cost>
    <Population>1</Population>
    <BuildTime>10</BuildTime>
    <Resources replace=""/>
  </Cost>
  <Health>
    <Max>{u["hp"]}</Max>
  </Health>
  <Identity>
    <Civ>{CIV(race)}</Civ>
    <GenericName>{escape(u["name"])}</GenericName>
    <SpecificName>{escape(D.RACES[race]["name"])}</SpecificName>
    <Tooltip>{escape(u["desc"])}</Tooltip>
    <Classes datatype="tokens">{classes}</Classes>
    <Icon>fps/emblems/{race}.png</Icon>
    <Requirements disable=""/>
  </Identity>
  <Loot replace="">
    <xp>{u["xp"]}</xp>
  </Loot>
  <Promotion disable=""/>
  <Resistance>
    <Entity>
      <Damage replace="">
{damage_xml(u["armor"])}      </Damage>
    </Entity>
  </Resistance>
  <Sound>
    <SoundGroups>
{snd}    </SoundGroups>
  </Sound>
  <UnitMotion>
    <WalkSpeed>{speed}</WalkSpeed>
    <RunMultiplier>{run}</RunMultiplier>
{passability}  </UnitMotion>
{anchor}{charge_xml(u)}  <Vision>
    <Range>90</Range>
  </Vision>
  <VisualActor>
    <Actor>{actor}</Actor>
  </VisualActor>
</Entity>
'''


def player_template(race, cid, c):
    return HEAD + f'''<!-- Avatar do jogador: {escape(c["name"])} ({escape(D.RACES[race]["name"])}).
     Controle em primeira pessoa: simulation/components/FpsMission.js e gui/session/zz_fps_hud.js. -->
<Entity parent="units/w40k/{race}/{c["unit"]}">
  <FpsAvatar>
    <Class>{cid}</Class>
  </FpsAvatar>
  <Health>
    <Max>{c["hp"]}</Max>
    <RegenRate>0</RegenRate>
  </Health>
  <Identity>
    <GenericName>{escape(c["name"])}</GenericName>
    <Classes datatype="tokens">Hero FpsAvatar</Classes>
  </Identity>
  <UnitAI>
    <DefaultStance>passive</DefaultStance>
  </UnitAI>
  <Position>
    <TurnRate>20</TurnRate>
  </Position>
  <UnitMotion>
    <InstantTurnAngle>3.2</InstantTurnAngle>
    <Acceleration>120</Acceleration>
  </UnitMotion>
  <Vision>
    <Range>120</Range>
  </Vision>
  <VisualActor>
    <Actor>units/w40k/player/{race}_{cid}.xml</Actor>
  </VisualActor>
</Entity>
'''


def structure_template(race, label, actor, hp, classes, attack, ruin=False):
    box = None
    try:
        m = re.search(r"<mesh>([^<]+)</mesh>", read("art/actors/" + actor))
        box = mesh_box(m.group(1).strip()) if m else None
    except Exception:
        box = None
    w, d, h = box if box and box[0] > 1 else (15.0, 15.0, 10.0)
    w, d = max(4.0, w + 1), max(4.0, d + 1)
    structure_template.radius = int(math.ceil(math.hypot(w, d) / 2 / 4) * 4 + 4)  # chão plano no mapa
    att = f'''  <Attack>
{ranged_xml(attack)}  </Attack>
  <BuildingAI>
    <DefaultArrowCount>1</DefaultArrowCount>
    <GarrisonArrowMultiplier>0</GarrisonArrowMultiplier>
    <GarrisonArrowClasses>Infantry</GarrisonArrowClasses>
  </BuildingAI>
  <Vision>
    <Range>90</Range>
  </Vision>
''' if attack else ""
    life = '''  <Health disable=""/>
  <Resistance disable=""/>
  <Loot disable=""/>
  <StatusBars disable=""/>
''' if ruin else f'''  <Health>
    <Max>{hp}</Max>
    <SpawnEntityOnDeath>decay|rubble/rubble_stone_6x6</SpawnEntityOnDeath>
  </Health>
  <Resistance>
    <Entity>
      <Damage replace="">
        <Hack>40</Hack>
        <Pierce>50</Pierce>
        <Crush>10</Crush>
        <Fire>30</Fire>
      </Damage>
    </Entity>
  </Resistance>
'''
    return HEAD + f'''<!-- {escape(label)} -->
<Entity parent="template_structure">
{att}{life}  <Capturable disable=""/>
  <Decay disable=""/>
  <Footprint>
    <Square width="{w:.1f}" depth="{d:.1f}"/>
    <Height>{h:.1f}</Height>
  </Footprint>
  <Identity>
    <Civ>{CIV(race)}</Civ>
    <GenericName>{escape(label)}</GenericName>
    <Classes datatype="tokens">{classes}</Classes>
    <Icon>fps/emblems/{race}.png</Icon>
  </Identity>
  <Obstruction>
    <Static width="{w - 1:.1f}" depth="{d - 1:.1f}"/>
  </Obstruction>
  <Repairable disable=""/>
  <VisualActor>
    <Actor>{actor}</Actor>
  </VisualActor>
</Entity>
'''


# --------------------------------------------------------------- geração ----
game = {"Weapons": D.WEAPONS, "Melee": D.MELEE, "Abilities": D.ABILITIES, "Grenade": D.GRENADE, "Difficulties": D.DIFFICULTIES,
        "LightMoves": D.LIGHT_MOVES, "Cover": D.COVER, "Support": D.SUPPORT_POWERS, "SupportScore": D.SUPPORT_SCORE, "Races": {}}
portraits = []
n_units = n_players = n_structs = 0

for race, R in D.RACES.items():
    units = {}
    for uid, u in R["units"].items():
        actor = f"units/w40k/{race}/{uid}.xml"
        write("art/actors/" + actor, derive_actor(u["src"], u["name"], u["tex"], u["weapon"], u["turret"]))
        write(f"simulation/templates/units/w40k/{race}/{uid}.xml", unit_template(race, uid, u, actor))
        units[uid] = {"name": u["name"], "template": f"units/w40k/{race}/{uid}"}
        n_units += 1
    classes = {}
    for cid, c in R["classes"].items():
        u = R["units"][c["unit"]]
        write(f"art/actors/units/w40k/player/{race}_{cid}.xml", derive_actor(u["src"], "Avatar: " + c["name"], u["tex"], u["weapon"], u["turret"], hidden=True))
        write(f"simulation/templates/units/w40k/player/{race}_{cid}.xml", player_template(race, cid, c))
        cc = {k: v for k, v in c.items() if k != "unit"}
        cc["template"] = f"units/w40k/player/{race}_{cid}"
        cc["light"] = D.is_light(u)
        if cc["light"]:
            cc["speed"] = round(c["speed"] * D.LIGHT_SPEED, 2)
        cc["portrait"] = f"fps/portraits/{race}_{cid}.png"
        classes[cid] = cc
        src = read("art/actors/" + u["src"])
        mesh = re.search(r"<mesh>([^<]+)</mesh>", src).group(1).strip()
        tex = u["tex"] or re.search(r'<texture[^>]*file="([^"]+)"[^>]*name="baseTex"', src).group(1)
        weapon = u["weapon"] if u["weapon"] is not None else (re.search(r'<prop actor="([^"]+)" attachpoint="weapon_R"', src) or [None, None])[1]
        portraits.append({"id": f"{race}_{cid}", "mesh": mesh, "texture": tex, "weapon": weapon})
        n_players += 1
    structures = {}
    structure_names = {}
    structure_radius = {}
    style = R["structures"]
    names = D.STRUCTURE_NAMES.get(race) or D.STRUCTURE_NAMES.get(style, D.STRUCTURE_NAMES["imperial"])
    for t, base in D.STRUCTURE_ACTORS.items():
        # A peça do próprio estilo da raça; se faltar, outra do mesmo estilo; só então a imperial.
        own = [f"structures/dow/{race}/{role}.xml" for role in D.DOW_ROLE[t]]
        for actor in own + [f"structures/{style}/{c}.xml" for c in (base, D.STRUCTURE_FALLBACK.get(t, base), "outpost", "barracks")]:
            if exists("art/actors/" + actor):
                break
        else:
            actor = f"structures/imperial/{base}.xml"
        hp, cls, attack = D.STRUCTURE_STATS[t]
        label = names[t] + ("" if style != "imperial" or race in ("imperial", "marines") or race in D.STRUCTURE_NAMES else " " + R["adj"])
        write(f"simulation/templates/structures/w40k/{race}/{t}.xml", structure_template(race, label, actor, hp, cls, attack))
        structures[t] = f"structures/w40k/{race}/{t}"
        structure_names[t] = names[t]
        structure_radius[t] = structure_template.radius
        n_structs += 1
    game["Races"][race] = {
        "name": R["name"], "short": R["short"], "adj": R["adj"], "desc": R["desc"], "leader": R["leader"],
        "emblem": f"fps/emblems/{race}.png", "playable": R.get("playable", True), "arrival": R["arrival"],
        "units": units,
        "roles": {role: [units[u]["template"] for u in lst] for role, lst in R["roles"].items()},
        "classes": classes,
        "squads": {sid: {"name": s["name"], "desc": s["desc"], "units": [[units[u]["template"], n] for u, n in s["units"]]}
                   for sid, s in R["squads"].items()},
        "structures": structures,
        "structureNames": structure_names,
        "structureRadius": structure_radius,
        "roleNames": {role: R["units"][lst[0]]["name"] for role, lst in R["roles"].items()},
        "cry": D.CRIES[race],
        "support": dict(zip(["recon", "strafe", "bombard"], D.SUPPORT_NAMES[race])),
    }
    # emblema da raça (do 40k_wars)
    src_emblem = os.path.join(os.path.dirname(MOD), "40k_wars/art/textures/ui/wh40k/emblems", R["emblem"])
    os.makedirs(os.path.join(MOD, "art/textures/ui/fps/emblems"), exist_ok=True)
    if os.path.isfile(src_emblem):
        shutil.copyfile(src_emblem, os.path.join(MOD, "art/textures/ui/fps/emblems", race + ".png"))
        # ícone das unidades/estruturas (a interface procura em session/portraits/)
        os.makedirs(os.path.join(MOD, "art/textures/ui/session/portraits/fps/emblems"), exist_ok=True)
        shutil.copyfile(src_emblem, os.path.join(MOD, "art/textures/ui/session/portraits/fps/emblems", race + ".png"))
    # civilização
    write(f"simulation/data/civs/{CIV(race)}.json", json.dumps({
        "Code": CIV(race), "Culture": CIV(race), "Name": R["name"], "Emblem": f"fps/emblems/{race}.png", "History": R["desc"],
        "Music": D.music_for(race), "CivBonuses": [], "WallSets": [], "StartEntities": [],
        "AINames": [R["leader"]], "SkirmishReplacements": {}, "SelectableInGameSetup": False}, ensure_ascii=False, indent="\t") + "\n")
    write(f"simulation/templates/special/players/{CIV(race)}.xml", HEAD + f'''<Entity parent="template_player">
  <Identity>
    <Civ>{CIV(race)}</Civ>
    <GenericName>{escape(R["name"])}</GenericName>
    <History>{escape(R["desc"])}</History>
    <Icon>fps/emblems/{race}.png</Icon>
  </Identity>
</Entity>
''')

for t, (actor, label) in D.RUINS.items():
    write(f"simulation/templates/structures/w40k/ruins/{t}.xml", structure_template("imperial", label, actor, 0, "Ruin", None, ruin=True))
    n_structs += 1

# Efeitos: explosão de granada, cápsula de desembarque, teleporte.
# (Depois de gerar, rode tools/dow/anchor_fx.py: sem malha, a granada não aparece.)
FX_ACTORS = {
    "grenade_blast": ("Explosão de granada", '''				<prop actor="particle/cannon_impact_fire.xml" attachpoint="root"/>
				<prop actor="particle/cannon_impact_smoke.xml" attachpoint="root"/>
''', None),
    "drop_pod": ("Cápsula de desembarque pousada", '''				<prop actor="particle/drop_pod_landed_smoke.xml" attachpoint="root"/>
				<prop actor="particle/drop_pod_landed_heat.xml" attachpoint="root"/>
''', ("props/imperial/drop_pod.dae", "props/imperial/drop_pod.png")),
}
for name, (desc, props, mesh) in FX_ACTORS.items():
    m = f"\t\t\t<mesh>{mesh[0]}</mesh>\n" if mesh else ""
    t = f"\t\t\t<textures>\n\t\t\t\t<texture file=\"{mesh[1]}\" name=\"baseTex\"/>\n\t\t\t</textures>\n" if mesh else ""
    write(f"art/actors/units/w40k/fx/{name}.xml", HEAD + f'''<!-- {desc} (efeito, entidade temporária). -->
<actor version="1">
	<castshadow/>
	<group>
		<variant frequency="1" name="Base">
{m}			<props>
{props}			</props>
{t}		</variant>
	</group>
	<material>{"player_trans.xml" if mesh else "basic_trans.xml"}</material>
</actor>
''')
write("simulation/templates/special/w40k/fx_grenade.xml", HEAD + '''<!-- Explosão de granada: só visual, some sozinha (FpsMission a apaga). -->
<Entity>
  <Ownership/>
  <Position>
    <Altitude>0</Altitude>
    <Anchor>upright</Anchor>
    <Floating>false</Floating>
    <FloatDepth>0.0</FloatDepth>
    <TurnRate>6.0</TurnRate>
  </Position>
  <VisualActor>
    <Actor>units/w40k/fx/grenade_blast.xml</Actor>
    <SilhouetteDisplay>false</SilhouetteDisplay>
    <SilhouetteOccluder>false</SilhouetteOccluder>
    <VisibleInAtlasOnly>false</VisibleInAtlasOnly>
  </VisualActor>
</Entity>
''')
write("simulation/templates/special/w40k/fx_droppod.xml", HEAD + '''<!-- Cápsula de desembarque pousada: cenário temporário (FpsMission a apaga). -->
<Entity parent="special/w40k/fx_grenade">
  <VisualActor>
    <Actor>units/w40k/fx/drop_pod.xml</Actor>
  </VisualActor>
</Entity>
''')

write("simulation/templates/special/w40k/fx_aircraft.xml", HEAD + '''<!-- Aeronave do apoio aéreo: só visual, cruza o céu (FpsMission a move e apaga). -->
<Entity parent="special/w40k/fx_grenade">
  <Position>
    <TurnRate>100.0</TurnRate>
  </Position>
  <VisualActor>
    <Actor>vehicle/imperial/valkyrie.xml</Actor>
  </VisualActor>
</Entity>
''')

# Grupos de som das armas de energia (unidades da IA).
for snd in ["lasgun", "pulse", "gauss", "railgun", "splinter", "multilaser", "claws"]:
    write(f"audio/attack/weapon/w40k/{snd}.xml", f'''<?xml version="1.0" encoding="utf-8" standalone="no" ?>
<SoundGroup>
	<Gain>0.8</Gain>
	<Priority>50</Priority>
	<ConeGain>1</ConeGain>
	<Looping>0</Looping>
	<RandOrder>1</RandOrder>
	<RandGain>1</RandGain>
	<RandPitch>1</RandPitch>
	<Threshold>1</Threshold>
	<Path>audio/attack/weapon/w40k/</Path>
	<Sound>{snd}.ogg</Sound>
</SoundGroup>
''')

# Motosserra: quatro variações sorteadas (tools/dow/chain_sound.py diz quem usa).
write("audio/attack/weapon/w40k/chainsword.xml", '''<?xml version="1.0" encoding="utf-8" standalone="no" ?>
<SoundGroup>
	<Gain>0.6</Gain>
	<Priority>75</Priority>
	<ConeGain>1</ConeGain>
	<Looping>0</Looping>
	<RandOrder>1</RandOrder>
	<RandGain>1</RandGain>
	<GainUpper>0.65</GainUpper>
	<GainLower>0.5</GainLower>
	<RandPitch>1</RandPitch>
	<PitchUpper>1.1</PitchUpper>
	<PitchLower>0.92</PitchLower>
	<Threshold>1</Threshold>
	<Path>audio/attack/weapon/w40k/</Path>
	<Sound>chainsword_1.ogg</Sound>
	<Sound>chainsword_2.ogg</Sound>
	<Sound>chainsword_3.ogg</Sound>
	<Sound>chainsword_4.ogg</Sound>
</SoundGroup>
''')

write("simulation/data/w40k/game.json", json.dumps(game, ensure_ascii=False, indent="\t") + "\n")
write("tools/fps/hidden_meshes.json", json.dumps(sorted(HIDDEN_MESHES), indent=1) + "\n")
write("tools/fps/portraits.json", json.dumps(portraits, ensure_ascii=False, indent=1) + "\n")
print(f"ok: {len(D.RACES)} raças, {n_units} unidades, {n_players} avatares, {n_structs} estruturas, {len(HIDDEN_MESHES)} malhas ocultas")

# Texturas idênticas de peças do mesmo kit viram um arquivo só (tools/dedup_textures.py).
import subprocess, sys  # noqa: E401,E402
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dedup_textures.py"), "--apply"], check=True)
