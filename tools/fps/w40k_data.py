"""Tabelas do 40K FPS: armas do jogador, habilidades, raças (unidades, papéis,
classes jogáveis, esquadrões, estruturas).  Lidas por tools/gen_content.py,
que gera actors, templates e simulation/data/w40k/game.json.

Papéis (as missões pedem papéis, cada raça os preenche com as suas unidades):
  line   tropa de linha          melee   corpo a corpo / enxame
  heavy  arma pesada / especial  elite   veteranos
  monster  criatura ou unidade enorme   walker  andador
  heavy_walker  andador pesado    vehicle  veículo        boss  líder inimigo
"""

# ------------------------------------------------------------ projéteis ----
AMMO = "props/units/weapons/ammo/"
TR_RIFLE, TR_HEAVY, TR_CANNON = AMMO + "tracer_rifle.xml", AMMO + "tracer_heavy.xml", AMMO + "tracer_cannon.xml"
LAS, PULSE, GAUSS = AMMO + "las_bolt.xml", AMMO + "pulse_bolt.xml", AMMO + "gauss_bolt.xml"
IMP_BULLET, IMP_HEAVY, IMP_CANNON = AMMO + "bullet_impact.xml", AMMO + "heavy_impact.xml", AMMO + "cannon_impact.xml"
W = "audio/attack/weapon/"
S_BOLT, S_PISTOL, S_FLAME, S_CANNON = W + "machine_gun.ogg", W + "rifle_real_var1.ogg", W + "flamethrower_01.ogg", W + "cannon_heavy_01.ogg"
S_LAS, S_LASP, S_PULSE, S_RAIL = W + "w40k/lasgun.ogg", W + "w40k/laspistol.ogg", W + "w40k/pulse.ogg", W + "w40k/railgun.ogg"
S_GAUSS, S_SPLINTER, S_MULTI, S_CLAWS = W + "w40k/gauss.ogg", W + "w40k/splinter.ogg", W + "w40k/multilaser.ogg", W + "w40k/claws.ogg"
S_SWORD = "audio/attack/weapon/swordhit_12a.ogg"
S_CHAIN = "audio/attack/weapon/w40k/chainsword_1.ogg"


def gun(name, dmg, rof, mag, reserve, reload, spread, rng, proj, impact, sound, vm, recoil=1.0, speed=300, auto=True,
        splash=None, move=None, gravity=1):
    w = {"name": name, "type": "projectile", "auto": auto, "damage": dmg, "rof": rof, "mag": mag, "reserve": reserve,
         "reload": reload, "spread": spread, "moveSpread": move or spread * 1.9, "speed": speed, "gravity": gravity,
         "range": rng, "projectile": proj, "sound": sound, "recoil": recoil, "viewmodel": vm}
    if impact:
        w["impact"] = impact
    if splash:
        w["splash"] = splash
    return w


def flamer(name, dmg, rng, vm="flamer", sound=S_FLAME):
    return {"name": name, "type": "flame", "auto": True, "damage": dmg, "rof": 120, "mag": 100, "reserve": 300, "reload": 2600,
            "range": rng, "arc": 22, "spread": 4, "speed": 45, "gravity": 2, "projectile": TR_CANNON, "sound": sound,
            "recoil": 0.2, "viewmodel": vm}


def blade(name, dmg, rof, rng, arc, vm, sound=S_SWORD):
    return {"name": name, "type": "melee", "auto": True, "damage": dmg, "rof": rof, "mag": -1, "range": rng, "arc": arc,
            "sound": sound, "recoil": 0, "viewmodel": vm}


# ------------------------------------------------------ armas do jogador ----
WEAPONS = {
    # Imperium (Astartes e Caos usam as mesmas armas bolt)
    "bolter": gun("Bolter", {"Pierce": 26, "Crush": 8}, 140, 30, 240, 2200, 1.4, 110, TR_HEAVY, IMP_BULLET, S_BOLT, "bolter", 0.9,
                  splash={"radius": 1.5, "damage": {"Crush": 6}}),
    "storm_bolter": gun("Bolter de Assalto", {"Pierce": 30, "Crush": 10}, 110, 60, 360, 3000, 1.8, 115, TR_HEAVY, IMP_HEAVY, S_BOLT, "bolter", 1.2,
                        splash={"radius": 2, "damage": {"Crush": 10}}),
    "bolt_pistol": gun("Pistola Bolt", {"Pierce": 30, "Crush": 6}, 260, 10, -1, 1500, 1.0, 80, TR_RIFLE, IMP_BULLET, S_PISTOL, "pistol", 1.2, auto=False, speed=280),
    "heavy_flamer": flamer("Lança-chamas Pesado", {"Fire": 16}, 24),
    "chainsword": blade("Espada-serra", {"Hack": 70, "Pierce": 12}, 520, 5.5, 75, "chainsword", S_CHAIN),
    "chainaxe": blade("Machado-serra", {"Hack": 95, "Pierce": 10}, 650, 5.5, 80, "chainsword", S_CHAIN),
    # Astra Militarum
    "lasgun": gun("Fuzil Laser", {"Pierce": 14}, 170, 40, 400, 1800, 1.2, 100, LAS, None, S_LAS, "lasgun", 0.5, speed=340),
    "hellgun": gun("Fuzil Infernal", {"Pierce": 20, "Fire": 4}, 160, 30, 300, 2000, 1.2, 105, LAS, None, S_LAS, "lasgun", 0.6, speed=360),
    "laspistol": gun("Pistola Laser", {"Pierce": 16}, 220, 15, -1, 1300, 1.0, 70, LAS, None, S_LASP, "pistol", 0.5, auto=False, speed=330),
    "multilaser": gun("Multilaser", {"Pierce": 30, "Crush": 8}, 120, 80, 480, 3200, 1.8, 120, LAS, IMP_HEAVY, S_MULTI, "multilaser", 0.4, speed=360,
                      splash={"radius": 2, "damage": {"Crush": 10}}),
    # T'au
    "pulse_rifle": gun("Fuzil de Pulso", {"Pierce": 30, "Fire": 4}, 200, 30, 300, 2000, 0.9, 130, PULSE, IMP_BULLET, S_PULSE, "pulse", 0.6, speed=380),
    "pulse_pistol": gun("Pistola de Pulso", {"Pierce": 26}, 240, 12, -1, 1300, 1.0, 80, PULSE, None, S_PULSE, "pistol", 0.6, auto=False, speed=360),
    "rail_rifle": gun("Fuzil de Trilho", {"Pierce": 180, "Crush": 20}, 1100, 6, 48, 2600, 0.15, 220, PULSE, IMP_HEAVY, S_RAIL, "rail", 2.2,
                      auto=False, speed=700, move=1.2),
    "burst_cannon": gun("Canhão de Rajada", {"Pierce": 28, "Fire": 4}, 90, 90, 540, 3000, 1.9, 120, PULSE, IMP_BULLET, S_PULSE, "multilaser", 0.4, speed=380),
    "plasma_flamer": flamer("Lança-chamas de Traje", {"Fire": 18}, 22),
    # Necrons
    "gauss_flayer": gun("Esfolador Gauss", {"Pierce": 24, "Hack": 8}, 260, 25, 400, 1900, 1.0, 110, GAUSS, IMP_BULLET, S_GAUSS, "gauss", 0.7, speed=320),
    "gauss_blaster": gun("Desintegrador Gauss", {"Pierce": 40, "Hack": 14}, 330, 20, 320, 2200, 1.0, 120, GAUSS, IMP_HEAVY, S_GAUSS, "gauss", 1.1, speed=340,
                         splash={"radius": 1.5, "damage": {"Hack": 8}}),
    "staff_of_light": gun("Cajado de Luz", {"Pierce": 36, "Fire": 10}, 300, 20, -1, 1800, 0.8, 110, GAUSS, IMP_HEAVY, S_GAUSS, "staff", 0.8, speed=360,
                          splash={"radius": 2.5, "damage": {"Fire": 10}}),
    "warscythe": blade("Gadanha de Guerra", {"Hack": 110, "Pierce": 30}, 700, 6, 90, "staff", S_CLAWS),
    "flayer_claws": blade("Garras Esfoladoras", {"Hack": 55, "Pierce": 10}, 380, 4.5, 80, "claws", S_CLAWS),
    # Drukhari
    "splinter_rifle": gun("Fuzil de Estilhaços", {"Pierce": 18, "Poison": 6}, 130, 36, 360, 1700, 1.1, 100, TR_RIFLE, None, S_SPLINTER, "splinter", 0.4, speed=360),
    "splinter_pistol": gun("Pistola de Estilhaços", {"Pierce": 20, "Poison": 6}, 200, 14, -1, 1200, 1.0, 70, TR_RIFLE, None, S_SPLINTER, "pistol", 0.4, auto=False),
    "blast_pistol": gun("Pistola de Explosão", {"Pierce": 120, "Fire": 20}, 900, 4, -1, 2000, 0.6, 60, PULSE, IMP_HEAVY, S_RAIL, "pistol", 1.8, auto=False, speed=500),
    "klaive": blade("Klaive", {"Hack": 100, "Pierce": 20}, 600, 6, 90, "klaive"),
    "hekatarii_blade": blade("Lâmina Hekatarii", {"Hack": 55, "Pierce": 10}, 300, 5, 75, "klaive"),
    # Eldar
    "shuriken_catapult": gun("Catapulta Shuriken", {"Pierce": 22, "Hack": 4}, 110, 40, 400, 1600, 1.0, 95, TR_RIFLE, None, S_SPLINTER, "splinter", 0.4, speed=380),
    "avenger_catapult": gun("Catapulta Shuriken Vingadora", {"Pierce": 26, "Hack": 6}, 95, 50, 450, 1700, 0.9, 105, TR_RIFLE, None, S_SPLINTER, "splinter", 0.4, speed=400),
    "shuriken_pistol": gun("Pistola Shuriken", {"Pierce": 22, "Hack": 4}, 180, 16, -1, 1100, 1.0, 65, TR_RIFLE, None, S_SPLINTER, "pistol", 0.4, auto=False),
    "fusion_gun": gun("Arma de Fusão", {"Pierce": 260, "Fire": 60}, 1200, 4, 40, 2400, 0.4, 45, PULSE, IMP_HEAVY, S_RAIL, "rail", 2.4,
                      auto=False, speed=600, move=1.0),
    "power_sword": blade("Espada de Energia", {"Hack": 85, "Pierce": 25}, 450, 5.5, 85, "klaive"),
    # Caos
    "daemon_claws": blade("Garras Demoníacas", {"Hack": 120, "Crush": 30}, 650, 6.5, 100, "claws", S_CLAWS),
    # Orks: muito barulho, pouca pontaria e lâminas enormes
    "shoota": gun("Shoota", {"Pierce": 22, "Crush": 4}, 120, 30, 300, 2300, 2.6, 90, TR_RIFLE, IMP_BULLET, S_BOLT, "bolter", 1.0, speed=260),
    "slugga": gun("Slugga", {"Pierce": 28, "Crush": 4}, 240, 12, -1, 1500, 1.8, 60, TR_RIFLE, IMP_BULLET, S_PISTOL, "pistol", 1.2, auto=False, speed=260),
    "big_shoota": gun("Big Shoota", {"Pierce": 26, "Crush": 8}, 95, 80, 480, 3400, 2.8, 105, TR_HEAVY, IMP_HEAVY, S_BOLT, "multilaser", 0.9, speed=270,
                      splash={"radius": 1.5, "damage": {"Crush": 6}}),
    "burna": flamer("Burna", {"Fire": 17}, 23),
    "choppa": blade("Choppa", {"Hack": 80, "Crush": 10}, 560, 5.5, 85, "chainsword"),
    "big_choppa": blade("Big Choppa", {"Hack": 120, "Crush": 30}, 780, 6, 95, "chainsword"),
    "power_klaw": blade("Garra de Força", {"Crush": 170, "Hack": 30}, 1100, 5.5, 75, "claws", S_CLAWS),
}

MELEE = {
    "chainsword": {"name": "Golpe de Espada-serra", "damage": {"Hack": 60, "Pierce": 10}, "cooldown": 650, "range": 5.5, "arc": 75, "sound": S_CHAIN, "viewmodel": "chainsword"},
    "fist": {"name": "Punho de Combate", "damage": {"Crush": 160}, "cooldown": 1400, "range": 5, "arc": 60, "sound": "audio/attack/weapon/swordhit_17a.ogg", "knock": True, "viewmodel": "chainsword"},
    "bayonet": {"name": "Baioneta", "damage": {"Hack": 40, "Pierce": 10}, "cooldown": 800, "range": 4, "arc": 60, "sound": "audio/attack/weapon/swordhit_14a.ogg", "viewmodel": "lasgun"},
    "bash": {"name": "Coronhada", "damage": {"Hack": 45, "Crush": 30}, "cooldown": 900, "range": 4.5, "arc": 70, "sound": "audio/attack/weapon/swordhit_14a.ogg"},
    "stomp": {"name": "Pisotear", "damage": {"Crush": 140}, "cooldown": 1600, "range": 7, "arc": 120, "sound": S_CANNON, "knock": True},
    "blade": {"name": "Golpe de Lâmina", "damage": {"Hack": 70, "Pierce": 15}, "cooldown": 600, "range": 5.5, "arc": 80, "sound": S_SWORD, "viewmodel": "klaive"},
    "claws": {"name": "Garras", "damage": {"Hack": 80, "Pierce": 10}, "cooldown": 650, "range": 5.5, "arc": 90, "sound": S_CLAWS, "viewmodel": "claws"},
}

ABILITIES = {
    "fury": {"name": "Fúria de Batalha", "key": "Q", "cooldown": 45000, "duration": 10000,
             "desc": "+50% de dano, -40% de dano recebido, recupera 25% da vida e corre mais rápido."},
    "charge": {"name": "Investida", "key": "Q", "cooldown": 14000, "duration": 1600,
               "desc": "Dispara para a frente; quem estiver no caminho leva um golpe brutal e é derrubado."},
    "warcry": {"name": "Grito de Guerra", "key": "Q", "cooldown": 50000, "duration": 15000,
               "desc": "Você e os aliados próximos ganham +40% de dano e recuperam 30% da vida."},
    "inferno": {"name": "Inferno", "key": "Q", "cooldown": 30000, "duration": 0,
                "desc": "Anel de fogo ao seu redor: queima tudo num raio de 12 m."},
}

GRENADE = {"name": "Granada de Fragmentação", "range": 45, "speed": 32, "gravity": 30, "radius": 8, "damage": {"Crush": 90, "Pierce": 40},
           "projectile": "props/units/weapons/frag_grenade.xml", "sound": "audio/attack/weapon/cannon_heavy_01.ogg", "cooldown": 900}

DIFFICULTIES = {
    "recruit": {"name": "Recruta", "damageTaken": 0.45, "waveScale": 0.7, "lives": 6, "regenDelay": 4000},
    "veteran": {"name": "Veterano", "damageTaken": 0.75, "waveScale": 1.0, "lives": 4, "regenDelay": 5000},
    "heroic": {"name": "Heroico", "damageTaken": 1.0, "waveScale": 1.3, "lives": 3, "regenDelay": 6000},
    "legend": {"name": "Lendário", "damageTaken": 1.4, "waveScale": 1.6, "lives": 1, "regenDelay": 8000},
}

# ------------------------------------------------- ataques das unidades IA ----
def ranged(name, dmg, rng, repeat, proj=TR_RIFLE, speed=240, spread=1.8, launch=2.5, impact=None, splash=None, minr=0, gravity=9.81,
           prepare=250, prefer="Human"):
    r = {"name": name, "damage": dmg, "range": rng, "repeat": repeat, "projectile": proj, "speed": speed, "spread": spread,
         "launch": launch, "prepare": prepare, "gravity": gravity, "prefer": prefer}
    if impact: r["impact"] = impact
    if splash: r["splash"] = splash
    if minr: r["min"] = minr
    return r


def melee(name, dmg, repeat, rng=4.0, splash=None):
    m = {"name": name, "damage": dmg, "repeat": repeat, "range": rng}
    if splash: m["splash"] = splash
    return m


R_BOLTER = ranged("Bolter", {"Pierce": 22, "Crush": 6}, 75, 650, TR_HEAVY, 260, 1.2, 3.2, IMP_BULLET)
R_STORM = ranged("Bolter de Assalto", {"Pierce": 30, "Crush": 10}, 75, 500, TR_HEAVY, 260, 1.5, 3.4, IMP_BULLET)
R_HFLAMER = ranged("Lança-chamas Pesado", {"Fire": 20}, 26, 500, TR_CANNON, 60, 2.5, 2.8, splash={"range": 6, "damage": {"Fire": 14}}, gravity=4, prepare=100)
R_LASGUN = ranged("Fuzil Laser", {"Pierce": 8}, 65, 1300, LAS, 260, 2.0, 2.2)
R_HELLGUN = ranged("Fuzil Infernal", {"Pierce": 12}, 70, 1300, LAS, 280, 1.8, 2.2)
R_GL = ranged("Lança-granadas", {"Crush": 18}, 50, 3500, "props/units/weapons/frag_grenade.xml", 50, 3, 2.2, IMP_CANNON,
              {"range": 5, "damage": {"Crush": 14, "Pierce": 6}}, 8, 30, 600)
R_MULTILASER = ranged("Multilaser", {"Pierce": 12}, 75, 300, LAS, 300, 2.2, 7)
R_BATTLECANNON = ranged("Canhão de Batalha", {"Pierce": 40, "Crush": 80}, 100, 4500, TR_CANNON, 220, 1.5, 6, IMP_CANNON,
                        {"range": 7, "damage": {"Crush": 45, "Pierce": 12}}, 12, prepare=400, prefer="Human Structure")
R_ASSAULT_CANNON = ranged("Canhão de Assalto", {"Pierce": 14, "Crush": 4}, 75, 220, TR_HEAVY, 280, 2.4, 6, IMP_BULLET)
R_KNIGHT = ranged("Canhão Rotativo", {"Pierce": 22, "Crush": 10}, 85, 380, TR_HEAVY, 280, 2.4, 9, IMP_HEAVY, {"range": 3, "damage": {"Crush": 10}})
R_PULSE = ranged("Fuzil de Pulso", {"Pierce": 16}, 85, 1100, PULSE, 320, 1.4, 2.2)
R_RAIL = ranged("Fuzil de Trilho", {"Pierce": 70}, 120, 3500, PULSE, 600, 0.6, 2.2, IMP_HEAVY, prepare=600)
R_DRONE = ranged("Carabina de Pulso", {"Pierce": 10}, 60, 700, PULSE, 320, 2.0, 1.5)
R_BURST = ranged("Canhão de Rajada", {"Pierce": 12}, 75, 250, PULSE, 320, 2.2, 5)
R_RAILGUN = ranged("Canhão de Trilho Pesado", {"Pierce": 120, "Crush": 60}, 120, 4500, PULSE, 600, 0.8, 6, IMP_CANNON,
                   {"range": 5, "damage": {"Crush": 40}}, 10, prepare=700, prefer="Human Structure")
R_GAUSS = ranged("Esfolador Gauss", {"Pierce": 14, "Hack": 4}, 70, 1200, GAUSS, 280, 1.5, 3)
R_GBLASTER = ranged("Desintegrador Gauss", {"Pierce": 24, "Hack": 8}, 80, 1300, GAUSS, 300, 1.3, 3)
R_STAFF = ranged("Cajado de Luz", {"Pierce": 26, "Fire": 8}, 80, 900, GAUSS, 300, 1.3, 4, IMP_HEAVY, {"range": 3, "damage": {"Fire": 8}})
R_DEATHRAY = ranged("Raio Mortal", {"Pierce": 40, "Fire": 40}, 100, 3000, GAUSS, 400, 1.0, 10, IMP_CANNON,
                    {"range": 6, "damage": {"Fire": 30}}, prefer="Human Structure")
R_PARTICLE = ranged("Projetor de Partículas", {"Pierce": 20, "Fire": 12}, 70, 900, GAUSS, 300, 1.8, 3, IMP_HEAVY, {"range": 3, "damage": {"Fire": 8}})
R_SPLINTER = ranged("Fuzil de Estilhaços", {"Pierce": 9, "Poison": 3}, 65, 900, TR_RIFLE, 300, 1.8, 2.2)
R_SPISTOL = ranged("Pistola de Estilhaços", {"Pierce": 8}, 40, 1000, TR_RIFLE, 300, 2.0, 2.2)
R_SNIPER = ranged("Fuzil de Precisão", {"Pierce": 34}, 95, 2400, TR_RIFLE, 400, 0.6, 2.2, prepare=500)
R_SHURIKEN = ranged("Catapulta Shuriken", {"Pierce": 11, "Hack": 2}, 65, 800, TR_RIFLE, 320, 1.6, 2.2)
R_SHPISTOL = ranged("Pistola Shuriken", {"Pierce": 12, "Hack": 3}, 45, 700, TR_RIFLE, 320, 1.6, 2.2)
R_LASBLASTER = ranged("Lasblaster", {"Pierce": 10}, 60, 500, TR_RIFLE, 340, 1.6, 2.2)
R_SPINNER = ranged("Fiandeiro da Morte", {"Pierce": 14, "Hack": 8}, 50, 900, TR_RIFLE, 320, 2.0, 2.2)
R_AVENGER = ranged("Catapulta Vingadora", {"Pierce": 13, "Hack": 3}, 70, 750, TR_RIFLE, 320, 1.5, 2.2)
R_FUSION = ranged("Arma de Fusão", {"Pierce": 90, "Fire": 30}, 35, 2500, PULSE, 400, 0.8, 2.2, IMP_HEAVY, prepare=400)
R_REAPER = ranged("Lançador Ceifador", {"Pierce": 30, "Crush": 20}, 110, 2200, TR_CANNON, 260, 1.0, 3, IMP_CANNON, {"range": 3, "damage": {"Crush": 15}})
R_BRIGHTLANCE = ranged("Lança Brilhante", {"Pierce": 110, "Fire": 20}, 110, 3000, PULSE, 500, 0.8, 6, IMP_HEAVY)
R_SHOOTA = ranged("Shoota", {"Pierce": 7}, 55, 600, TR_RIFLE, 240, 3.2, 2.2)
R_GROT = ranged("Blasta de Grot", {"Pierce": 6}, 50, 900, TR_RIFLE, 240, 3.4, 1.6)
R_KROOT = ranged("Fuzil Kroot", {"Pierce": 12}, 60, 1200, TR_RIFLE, 260, 2.0, 2.2)
R_RIPPER = ranged("Arma Ripper", {"Pierce": 12, "Crush": 4}, 45, 700, TR_HEAVY, 240, 3.0, 3.0, IMP_BULLET)
R_NEUTRON = ranged("Blaster de Nêutrons", {"Pierce": 18, "Crush": 4}, 55, 1000, PULSE, 320, 1.6, 2.2)
R_BURNA = ranged("Burna", {"Fire": 14}, 22, 600, TR_CANNON, 50, 3.0, 2.2, splash={"range": 5, "damage": {"Fire": 10}}, gravity=4, prepare=100)
R_KANNON = ranged("Kannon", {"Pierce": 25, "Crush": 50}, 90, 4500, TR_CANNON, 200, 3.0, 5, IMP_CANNON, {"range": 6, "damage": {"Crush": 35}}, 10, prepare=500)
R_BIG_SHOOTA = ranged("Big Shoota", {"Pierce": 10}, 65, 260, TR_HEAVY, 260, 3.5, 6, IMP_BULLET)
R_HELLFIRE = ranged("Fogo Infernal", {"Fire": 30, "Crush": 20}, 80, 2500, TR_CANNON, 160, 2.5, 7, IMP_CANNON, {"range": 6, "damage": {"Fire": 25}}, 8)

# Pistola bolt do Berserker (atira correndo: ChargeFire).
R_BPISTOL = ranged("Pistola Bolt", {"Pierce": 16, "Crush": 4}, 40, 1000, TR_HEAVY, 260, 2.2, 3.0, IMP_BULLET)
# Bibliotecário: raio psíquico (projétil azul de pulso, explode em fogo da disformidade).
R_SMITE = ranged("Raio Psíquico", {"Fire": 30, "Crush": 15}, 60, 1800, PULSE, 300, 1.0, 3.2, IMP_HEAVY, {"range": 4, "damage": {"Fire": 12}})
M_CHAIN = melee("Espada-serra", {"Hack": 46, "Pierce": 8}, 900, 4.5)
M_BASH = melee("Coronhada", {"Hack": 20, "Crush": 10}, 1000)
M_BAYONET = melee("Baioneta", {"Hack": 8}, 1000)
M_FIST = melee("Punho de Combate", {"Crush": 60}, 1400)
M_CLAWS = melee("Garras", {"Hack": 9}, 800, 3)
M_KROOT = melee("Lâminas do Fuzil Kroot", {"Hack": 18}, 850, 3.5)
M_OGRYN = melee("Coronhada de Ogryn", {"Crush": 40, "Hack": 10}, 1200, 4.5)
M_CHOPPA = melee("Choppa", {"Hack": 16}, 900, 3.5)
M_POWER_SWORD = melee("Espada de Energia", {"Hack": 34, "Pierce": 10}, 650, 4.5)
M_SCORPION = melee("Espada-serra Escorpião", {"Hack": 40, "Pierce": 6}, 800, 4.5)
M_POWER_CLAW = melee("Garra de Força", {"Hack": 60, "Crush": 50}, 1400, 5.5, {"range": 3, "damage": {"Crush": 20}})
M_KLAIVE = melee("Klaive", {"Hack": 60, "Pierce": 10}, 1000, 5)
M_HARLEQUIN = melee("Beijo do Arlequim", {"Hack": 30, "Pierce": 12}, 600, 4)
M_WYCH = melee("Lâmina Hekatarii", {"Hack": 20, "Pierce": 4}, 600, 4)
M_FLAYER = melee("Garras Esfoladoras", {"Hack": 22, "Pierce": 4}, 700, 3.5)
M_SCYTHE = melee("Gadanha de Guerra", {"Hack": 80, "Pierce": 20}, 1300, 5.5, {"range": 3, "damage": {"Hack": 30}})
M_DAEMON = melee("Esmagar", {"Hack": 40, "Crush": 30}, 1600, 5.5, {"range": 4, "damage": {"Crush": 25}})
M_STOMP = melee("Pisotear", {"Crush": 70}, 1800, 6, {"range": 5, "damage": {"Crush": 40}})

SND_BOLT, SND_RIFLE, SND_CANNON, SND_FLAME = "attack/weapon/machine_gun.xml", "attack/weapon/rifle_real.xml", "attack/weapon/cannon_heavy.xml", "attack/weapon/flamethrower.xml"
SND_LAS, SND_PULSE, SND_GAUSS, SND_RAIL = "attack/weapon/w40k/lasgun.xml", "attack/weapon/w40k/pulse.xml", "attack/weapon/w40k/gauss.xml", "attack/weapon/w40k/railgun.xml"
SND_SPLINTER, SND_MULTI = "attack/weapon/w40k/splinter.xml", "attack/weapon/w40k/multilaser.xml"
WALKER_SOUNDS = {"walk": "actor/tripod/step.xml", "run": "actor/tripod/step.xml", "death": "attack/weapon/fuel_tank_burst.xml"}
TANK_SOUNDS = {"walk": "actor/vehicle/engine_tracked.xml", "run": "actor/vehicle/engine_tracked.xml", "death": "attack/weapon/fuel_tank_burst.xml"}
ZOMBIE_SOUNDS = {"attack_melee": "actor/zombie/attack.xml", "death": "actor/zombie/death.xml"}

A_MARINE = {"Hack": 12, "Pierce": 14, "Crush": 8}
A_TERM = {"Hack": 20, "Pierce": 22, "Crush": 14}
A_GUARD = {"Hack": 2, "Pierce": 3, "Crush": 1}
A_LIGHT = {"Hack": 3, "Pierce": 4, "Crush": 2}
A_MEDIUM = {"Hack": 6, "Pierce": 8, "Crush": 4}
A_NECRON = {"Hack": 8, "Pierce": 10, "Crush": 6}
A_WALKER = {"Hack": 18, "Pierce": 20, "Crush": 8}
A_HEAVY = {"Hack": 24, "Pierce": 26, "Crush": 12}
A_TANK = {"Hack": 30, "Pierce": 30, "Crush": 14}
A_MONSTER = {"Hack": 10, "Pierce": 12, "Crush": 6}

ANIM_UNITS = "art/actors/units/"


def U(name, src, hp, speed, armor, desc, tex=None, weapon=None, rng=None, mel=None, sound=None, extra=None, xp=100, cls="",
      size=None, kind="infantry", turret=None, eye=None, parent=None, charge=None):
    """Unidade: src = actor de origem (copiado dos mods); tex/weapon trocam textura/arma.
    charge: (intervalo em ms, distância mínima) para atirar correndo até o corpo a
    corpo (ChargeFire; rng é a arma desse tiro)."""
    return dict(name=name, src=src, hp=hp, speed=speed, armor=armor, desc=desc, tex=tex, weapon=weapon, ranged=rng, melee=mel,
                sound=sound, sounds_extra=extra or {}, xp=xp, classes=cls, size=size, kind=kind, turret=turret, eye=eye, parent=parent,
                charge=charge)


WPN = "props/units/weapons/"
T40 = "skeletal/w40k/"

RACES = {
    # ===================================================================== #
    "marines": dict(
        name="Adeptus Astartes", short="Astartes", adj="dos Astartes", emblem="ultramarines.png", arrival="pod",
        desc="Os Anjos da Morte do Imperador: super-soldados em armadura energizada, poucos e devastadores.",
        leader="Capitão", structures="imperial",
        units={
            "tactical": U("Fuzileiro Tático", "units/tripo/marines/marine.xml", 420, 11.5, A_MARINE, "Bolter, disciplina e fé.",
                          rng=R_BOLTER, mel=M_BASH, sound=SND_BOLT),
            "assault": U("Fuzileiro de Assalto", "units/tripo/marines/marine_assault.xml", 460, 13.5, A_MARINE, "Espada-serra e retrorreatores.",
                         mel=M_CHAIN, parent="swordsman"),
            "flamer": U("Fuzileiro com Lança-chamas", "units/tripo/marines/marine_flamer.xml", 440, 10.5, dict(A_MARINE, Fire=20),
                        "Purifica o inimigo com promethium.", rng=R_HFLAMER, sound=SND_FLAME),
            "terminator": U("Exterminador", "units/marines/cataphractii_terminator.xml", 900, 9.0, A_TERM,
                            "Armadura tática dreadnought: quase indestrutível.", rng=R_STORM, mel=M_FIST, sound=SND_BOLT, xp=300),
            "dreadnought": U("Dreadnought", "units/tripo/marines/dreadnought.xml", 2000, 7.5, A_WALKER, "Um herói caído, sepultado num sarcófago de guerra.",
                             rng=R_ASSAULT_CANNON, mel=M_STOMP, sound=SND_BOLT, extra=WALKER_SOUNDS, xp=500, size="large", kind="walker"),
            "chaplain": U("Capelão", "units/tripo/marines/chaplain.xml", 900, 11.0, A_MARINE, "Guardião espiritual do Capítulo: o crozius esmaga hereges.",
                          rng=R_BPISTOL, mel=melee("Crozius Arcanum", {"Crush": 55, "Hack": 20}, 1000, 4.5), sound=SND_BOLT, xp=200,
                          parent="swordsman", charge=(1000, 8)),
            "librarian": U("Bibliotecário", "units/tripo/marines/librarian.xml", 850, 10.5, A_MARINE, "Psíquico do Capítulo: espada de força e o poder da mente.",
                           rng=R_SMITE, mel=M_POWER_SWORD, sound=SND_PULSE, xp=200),
            "scout": U("Escoteiro", "units/tripo/marines/scout.xml", 160, 12.0, A_LIGHT, "Neófito do Capítulo, ainda sem a armadura energizada: fuzil de precisão.",
                       weapon=WPN + "tripo_imperial_longlas.xml", rng=R_SNIPER, mel=M_BAYONET, sound=SND_LAS, xp=30),
            "sister": U("Irmã de Batalha", "units/tripo/marines/sister.xml", 200, 10.0, A_MEDIUM, "Adepta Sororitas: bolter e fé inabalável.",
                        rng=R_BOLTER, mel=M_BASH, sound=SND_BOLT, xp=40),
            "seraphim": U("Serafim", "units/tripo/marines/seraphim.xml", 220, 14.0, A_MEDIUM, "Irmã com mochila de salto e duas pistolas bolt.",
                          rng=dict(R_BPISTOL, repeat=700), mel=melee("Coronhada", {"Hack": 14, "Crush": 8}, 900, 4), sound=SND_BOLT, xp=60,
                          parent="swordsman", charge=(700, 6)),
            "predator": U("Predador", "vehicle/imperial/leman_russ.xml", 2600, 7.5, A_TANK, "Tanque de apoio dos Capítulos.",
                          rng=R_BATTLECANNON, sound=SND_CANNON, extra=TANK_SOUNDS, xp=700, size="large", kind="vehicle", turret="vehicle/imperial/leman_russ_turret.xml"),
            "captain": U("Capitão dos Astartes", "units/marines/cataphractii_terminator.xml", 6000, 8.0, dict(A_TERM, Hack=28, Pierce=30),
                         "Mestre de companhia em armadura de exterminador dourada.", tex=T40 + "marine_captain.png",
                         rng=dict(R_STORM, repeat=350), mel=dict(M_FIST, damage={"Crush": 120}), sound=SND_BOLT, xp=3000, cls="Boss", parent="hero"),
        },
        roles={"line": ["tactical"], "melee": ["assault"], "heavy": ["flamer"], "elite": ["terminator"], "monster": ["terminator"],
               "walker": ["dreadnought"], "heavy_walker": ["dreadnought"], "vehicle": ["predator"], "boss": ["captain"]},
        classes={
            "tactical": dict(unit="tactical", name="Fuzileiro Tático", desc="Equilibrado: bolter, pistola bolt, espada-serra e granadas.",
                             weapons=["bolter", "bolt_pistol", "chainsword"], melee="chainsword", grenades=4, ability="fury",
                             abilityName="Fúria Justa", speed=11.5, sprint=1.65, eye=3.1, hp=700),
            "assault": dict(unit="assault", name="Fuzileiro de Assalto", desc="Corpo a corpo: espada-serra, pistola bolt e investida com retrorreatores.",
                            weapons=["chainsword", "bolt_pistol"], melee="chainsword", grenades=3, ability="charge",
                            abilityName="Salto de Retrorreator", speed=13.5, sprint=1.6, eye=3.1, hp=760),
            "flamer": dict(unit="flamer", name="Salamandra", desc="Lança-chamas pesado: limpa trincheiras e enxames.",
                           weapons=["heavy_flamer", "bolt_pistol", "chainsword"], melee="chainsword", grenades=3, ability="inferno",
                           abilityName="Fogo de Prometeu", speed=10.5, sprint=1.6, eye=3.1, hp=720),
            "terminator": dict(unit="terminator", name="Exterminador", desc="Lento e quase indestrutível: bolter de assalto e punho de combate.",
                               weapons=["storm_bolter", "chainsword"], melee="fist", grenades=0, ability="warcry",
                               abilityName="Juramento do Momento", speed=9.0, sprint=1.4, eye=3.6, hp=1300),
        },
        squads={
            "tactical": dict(name="Esquadra Tática", desc="Cinco fuzileiros táticos e um lança-chamas.", units=[["tactical", 5], ["flamer", 1]]),
            "assault": dict(name="Esquadra de Assalto", desc="Quatro fuzileiros de assalto e dois táticos.", units=[["assault", 4], ["tactical", 2]]),
            "veteran": dict(name="Primeira Companhia", desc="Três exterminadores e um Dreadnought.", units=[["terminator", 3], ["dreadnought", 1]]),
        }),
    # ===================================================================== #
    "imperial": dict(
        name="Astra Militarum", short="Guarda Imperial", adj="da Guarda Imperial", emblem="krieg.png", arrival="none",
        desc="Os incontáveis regimentos da Guarda Imperial: fuzis laser, tanques e coragem para morrer.",
        leader="Cavaleiro Imperial", structures="imperial",
        units={
            # Guarda e Granadeiro: modelo Krieg do usuário (Tripo, pose T, textura original).
            "guardsman": U("Guarda", "units/imperial/krieg_dkk.xml", 120, 9.5, A_GUARD, "Soldado do Corpo da Morte de Krieg.",
                           rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=20),
            "grenadier": U("Granadeiro de Krieg", "units/imperial/krieg_dkk.xml", 150, 9.0, A_LIGHT, "Fuzil infernal e granadas.",
                           rng=R_GL, mel=M_BAYONET, sound=SND_CANNON, xp=35),
            # Guarda de Cádia (homem ou mulher, sorteado) e Ogryn: modelos do usuário (Tripo, pose T, textura original).
            "cadian": U("Guarda de Cádia", "units/imperial/cadian.xml", 120, 9.5, A_GUARD, "Soldado do regimento de Cádia, a fortaleza que nunca caiu.",
                        rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=20),
            "ogryn": U("Ogryn", "units/imperial/ogryn.xml", 750, 10.0, dict(A_MEDIUM, Crush=10), "Ab-humano enorme e leal: arma ripper e coronhadas que derrubam.",
                       rng=R_RIPPER, mel=M_OGRYN, sound=SND_BOLT, xp=120),
            # Comissário e Tecnossacerdote: modelos do usuário (Tripo, pose T, textura original).
            "kasrkin": U("Kasrkin", "units/tripo/imperial/kasrkin.xml", 240, 10.0, A_MEDIUM, "Tropa de elite de Cádia: carapaça completa e fuzil infernal.",
                         rng=R_HELLGUN, mel=M_BAYONET, sound=SND_LAS, xp=60),
            "commissar": U("Comissário", "units/tripo/imperial/commissar.xml", 320, 10.0, A_MEDIUM, "Mantém a disciplina com a espada de energia.",
                           mel=dict(M_CHAIN, name="Espada de Energia"), xp=60, parent="swordsman"),
            "techpriest": U("Tecnossacerdote", "units/tripo/imperial/techpriest.xml", 220, 9.0, A_MEDIUM, "Sacerdote do Deus-Máquina: ergue e repara as obras da Guarda.",
                            rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=30),
            # Sentinela: modelo do usuário (Tripo, textura original).
            "sentinel": U("Sentinela", "units/imperial/sentinel.xml", 1100, 9.0, A_WALKER, "Andador de reconhecimento com multilaser.",
                          rng=R_MULTILASER, sound=SND_MULTI, extra=WALKER_SOUNDS, xp=300, size="large", kind="walker"),
            "knight": U("Cavaleiro Imperial", "units/imperial/imperial_heavy_mech.xml", 6000, 7.0, A_HEAVY, "Máquina de guerra de uma casa nobre.",
                        rng=R_KNIGHT, sound=SND_BOLT, extra=WALKER_SOUNDS, xp=3000, size="large", kind="walker", cls="Boss", parent="hero"),
            "heavy_knight": U("Armadura Pesada", "units/imperial/imperial_heavy_mech.xml", 2200, 7.0, A_HEAVY, "Andador pesado com canhão.",
                              rng=dict(R_BATTLECANNON, launch=9), sound=SND_CANNON, extra=WALKER_SOUNDS, xp=600, size="large", kind="walker"),
            "leman_russ": U("Leman Russ", "vehicle/imperial/leman_russ.xml", 2600, 7.5, A_TANK, "O tanque de batalha da Guarda.",
                            rng=R_BATTLECANNON, sound=SND_CANNON, extra=TANK_SOUNDS, xp=700, size="large", kind="vehicle", turret="vehicle/imperial/leman_russ_turret.xml"),
        },
        roles={"line": ["guardsman", "cadian", "cadian"], "melee": ["ogryn", "commissar", "guardsman"], "heavy": ["grenadier"], "elite": ["commissar", "ogryn"], "monster": ["sentinel"],
               "walker": ["sentinel"], "heavy_walker": ["heavy_knight"], "vehicle": ["leman_russ"], "boss": ["knight"]},
        classes={
            "guardsman": dict(unit="guardsman", name="Guarda de Krieg", desc="Fuzil laser de longo alcance, pistola laser, baioneta e muitas granadas.",
                              weapons=["lasgun", "laspistol"], melee="bayonet", grenades=6, ability="fury", abilityName="Estimulantes de Combate",
                              speed=10.0, sprint=1.7, eye=2.5, hp=420),
            "grenadier": dict(unit="grenadier", name="Granadeiro", desc="Tropa de choque: fuzil infernal, armadura de carapaça e granadas.",
                              weapons=["hellgun", "laspistol"], melee="bayonet", grenades=8, ability="inferno", abilityName="Carga de Demolição",
                              speed=9.5, sprint=1.6, eye=2.5, hp=520),
            "commissar": dict(unit="commissar", name="Comissário", desc="Pistola laser e espada de energia; inspira os guardas à sua volta.",
                              weapons=["laspistol", "chainsword"], melee="chainsword", grenades=3, ability="warcry", abilityName="Disciplina do Comissariado",
                              speed=10.5, sprint=1.6, eye=2.5, hp=560),
            "sentinel": dict(unit="sentinel", name="Piloto de Sentinela", desc="Um andador de seis metros: multilaser e pisões.",
                             weapons=["multilaser"], melee="stomp", grenades=0, ability="charge", abilityName="Investida do Andador",
                             speed=9.0, sprint=1.4, eye=6.5, hp=1500),
        },
        squads={
            "infantry": dict(name="Pelotão de Infantaria", desc="Oito guardas de Krieg.", units=[["guardsman", 8]]),
            "grenadiers": dict(name="Granadeiros de Krieg", desc="Cinco granadeiros, dois Ogryns e um comissário.", units=[["grenadier", 5], ["ogryn", 2], ["commissar", 1]]),
            "armoured": dict(name="Apoio Blindado", desc="Quatro guardas de Cádia, uma Sentinela e um Leman Russ.", units=[["cadian", 4], ["sentinel", 1], ["leman_russ", 1]]),
        }),
    # ===================================================================== #
    "tau": dict(
        name="Império T'au", short="T'au", adj="dos T'au", emblem="tau.png", arrival="none",
        desc="Pelo Bem Maior: armas de pulso de longo alcance, drones e trajes de batalha.",
        leader="Shas'O", structures="tau",
        units={
            # Guerreiro do Fogo e Kroot: modelos do usuário (Tripo, pose T, textura original).
            "fire_warrior": U("Guerreiro do Fogo", "units/tau/fire_warrior_t.xml", 140, 10.0, A_LIGHT, "Fuzil de pulso: o melhor alcance da galáxia.",
                              rng=R_PULSE, mel=M_BAYONET, sound=SND_PULSE, xp=25),
            "pathfinder": U("Desbravador", "units/tau/pathfinder_t.xml", 120, 10.5, A_LIGHT, "Fuzil de trilho e marcadores.",
                            rng=R_RAIL, mel=M_BAYONET, sound=SND_RAIL, xp=40),
            "breacher": U("Rompedor Blindado", "units/tau/tau_armored_trooper.xml", 300, 9.0, A_MEDIUM, "Infantaria pesada de abordagem.",
                          rng=dict(R_PULSE, name="Rifle de Pulso Pesado", damage={"Pierce": 22}, repeat=900, range=60), mel=M_BASH, sound=SND_PULSE, xp=60),
            # Modelo Vespid do usuário (Tripo, pose T, textura original).
            "vespid": U("Vespid Stingwing", "units/tau/vespid.xml", 150, 13.5, A_LIGHT, "Auxiliar alado da colmeia Vespid: blaster de nêutrons que atravessa armaduras.",
                        weapon=WPN + "tripo_tau_neutron_blaster.xml", rng=R_NEUTRON, mel=M_CLAWS, sound=SND_PULSE, xp=35),
            "kroot": U("Kroot", "units/tau/kroot.xml", 170, 12.5, A_LIGHT, "Mercenário kroot: caçador rápido, fuzil kroot e lâminas para o corpo a corpo.",
                       rng=R_KROOT, mel=M_KROOT, sound=SND_RIFLE, xp=20),
            "drone": U("Drone de Combate", "units/tau/tau_gun_drone.xml", 90, 14.0, A_LIGHT, "Drone com carabinas de pulso.",
                       rng=R_DRONE, sound=SND_PULSE, xp=15, cls="Mechanical"),
            "commander": U("Shas'el", "units/tau/hero_shasel.xml", 900, 10.5, A_MEDIUM, "Oficial veterano da Casta do Fogo.",
                           rng=dict(R_PULSE, repeat=600), mel=M_BASH, sound=SND_PULSE, xp=300),
            "crisis": U("Traje Crisis XV8", "units/tau/crisis_t.xml", 1200, 10.0, A_WALKER, "Traje de batalha com canhão de rajada.",
                        rng=R_BURST, sound=SND_PULSE, extra=WALKER_SOUNDS, xp=300, size="large", kind="walker"),
            "battlesuit": U("Traje de Batalha Pesado", "units/tau/tau_battlesuit.xml", 2200, 8.0, A_HEAVY, "Traje Broadside com canhão de trilho.",
                            rng=R_RAILGUN, sound=SND_RAIL, extra=WALKER_SOUNDS, xp=600, size="large", kind="walker"),
            "shaso": U("Shas'O", "units/tau/tau_battlesuit.xml", 6000, 8.5, dict(A_HEAVY, Pierce=32), "Comandante supremo da Casta do Fogo.",
                       tex=T40 + "tau_shaso.png", rng=dict(R_BURST, repeat=180, damage={"Pierce": 16, "Fire": 4}), sound=SND_PULSE, extra=WALKER_SOUNDS,
                       xp=3000, size="large", kind="walker", cls="Boss", parent="hero"),
        },
        roles={"line": ["fire_warrior", "fire_warrior", "vespid"], "melee": ["kroot", "kroot", "vespid"], "heavy": ["pathfinder"], "elite": ["breacher", "commander"], "monster": ["battlesuit"],
               "walker": ["crisis"], "heavy_walker": ["battlesuit"], "vehicle": ["crisis"], "boss": ["shaso"]},
        classes={
            "fire_warrior": dict(unit="fire_warrior", name="Guerreiro do Fogo", desc="Fuzil de pulso preciso e poderoso, pistola de pulso e granadas de fótons.",
                                 weapons=["pulse_rifle", "pulse_pistol"], melee="bash", grenades=4, ability="fury", abilityName="Marcador de Alvo",
                                 speed=10.5, sprint=1.7, eye=2.5, hp=440),
            "pathfinder": dict(unit="pathfinder", name="Desbravador", desc="Atirador: fuzil de trilho de um tiro só que atravessa armaduras.",
                               weapons=["rail_rifle", "pulse_pistol"], melee="bash", grenades=3, ability="charge", abilityName="Reposicionar",
                               speed=11.0, sprint=1.7, eye=2.5, hp=380),
            "commander": dict(unit="commander", name="Shas'el", desc="Oficial: fuzil de pulso, pistola e comando do quadro.",
                              weapons=["pulse_rifle", "pulse_pistol"], melee="bash", grenades=3, ability="warcry", abilityName="Pelo Bem Maior",
                              speed=10.5, sprint=1.65, eye=2.7, hp=560),
            "battlesuit": dict(unit="battlesuit", name="Traje de Batalha", desc="Piloto de traje: canhão de rajada, lança-chamas e saltos de retrorreator.",
                               weapons=["burst_cannon", "plasma_flamer"], melee="stomp", grenades=0, ability="charge", abilityName="Salto de Retrorreator",
                               speed=10.0, sprint=1.5, eye=5.0, hp=1400),
        },
        squads={
            "fire_team": dict(name="Equipe de Fogo", desc="Cinco Guerreiros do Fogo, dois Vespid Stingwing e um drone.", units=[["fire_warrior", 5], ["vespid", 2], ["drone", 1]]),
            "pathfinders": dict(name="Desbravadores e Kroot", desc="Três desbravadores, dois Guerreiros do Fogo e três caçadores kroot.", units=[["pathfinder", 3], ["fire_warrior", 2], ["kroot", 3]]),
            "battlesuits": dict(name="Quadro de Trajes", desc="Três rompedores blindados e um traje Crisis.", units=[["breacher", 3], ["crisis", 1]]),
        }),
    # ===================================================================== #
    "necron": dict(
        name="Dinastias Necron", short="Necrons", adj="dos Necrons", emblem="necrons.png", arrival="teleport",
        desc="Legiões de metal vivo que despertam dos túmulos para reclamar a galáxia.",
        leader="Senhor Supremo", structures="necron",
        units={
            # Guerreiro, Senhor e Senhor Supremo, Skorpekh: modelos do usuário (Tripo, pose T, textura original).
            "warrior": U("Guerreiro Necron", "units/tripo/necron/warrior.xml", 260, 8.5, A_NECRON, "Corpo de necrodermes que se reconstrói.",
                         rng=R_GAUSS, mel=M_BASH, sound=SND_GAUSS, xp=30),
            "immortal": U("Imortal", "units/necron/infantry_immortal.xml", 380, 8.5, dict(A_NECRON, Pierce=14), "Guarda de elite com desintegrador gauss.",
                          rng=R_GBLASTER, mel=M_BASH, sound=SND_GAUSS, xp=50),
            "flayed": U("Esfolado", "units/necron/infantry_warrior.xml", 220, 12.0, A_NECRON, "Necron enlouquecido pela maldição da carne.",
                        tex=T40 + "necron_flayed.png", mel=M_FLAYER, xp=25, parent="swordsman"),
            "lord": U("Senhor Necron", "units/tripo/necron/overlord.xml", 1200, 8.5, dict(A_NECRON, Pierce=16), "Nobre necron com a gadanha de guerra.",
                      weapon=WPN + "tripo_necron_warscythe.xml", rng=R_STAFF, mel=M_SCYTHE, sound=SND_GAUSS, xp=300),
            "tomb_spyder": U("Aranha Canóptica", "vehicle/necron/tomb_spyder.xml", 1600, 9.0, A_WALKER, "Construto que repara e protege os túmulos.",
                             rng=R_PARTICLE, mel=M_STOMP, sound=SND_GAUSS, extra=WALKER_SOUNDS, xp=400, size="large", kind="vehicle"),
            "monolith": U("Monólito", "vehicle/necron/monolith.xml", 4000, 5.0, A_TANK, "Fortaleza voadora com o raio mortal.",
                          rng=R_DEATHRAY, sound=SND_GAUSS, xp=900, size="large", kind="vehicle"),
            "skorpekh": U("Destruidor Skorpekh", "units/tripo/necron/skorpekh.xml", 650, 11.0, dict(A_NECRON, Hack=12),
                          "Necron destruidor sobre pernas de aranha, com lâminas hiperfásicas no lugar das mãos.",
                          mel=dict(M_SCYTHE, name="Lâminas Hiperfásicas"), xp=120, parent="swordsman"),
            "overlord": U("Senhor Supremo Necron", "units/tripo/necron/overlord.xml", 6000, 8.0, dict(A_NECRON, Hack=24, Pierce=28),
                          "Soberano de uma dinastia inteira.", rng=dict(R_STAFF, repeat=600), mel=M_SCYTHE,
                          sound=SND_GAUSS, xp=3000, cls="Boss", parent="hero"),
        },
        roles={"line": ["warrior"], "melee": ["flayed", "skorpekh"], "heavy": ["immortal"], "elite": ["immortal", "lord", "skorpekh"], "monster": ["tomb_spyder"],
               "walker": ["tomb_spyder"], "heavy_walker": ["monolith"], "vehicle": ["monolith"], "boss": ["overlord"]},
        classes={
            "warrior": dict(unit="warrior", name="Guerreiro Necron", desc="Esfolador gauss e um corpo que se reconstrói: o mais resistente da linha.",
                            weapons=["gauss_flayer"], melee="bash", grenades=0, ability="fury", abilityName="Protocolos de Reanimação",
                            speed=9.0, sprint=1.5, eye=3.3, hp=900),
            "immortal": dict(unit="immortal", name="Imortal", desc="Desintegrador gauss pesado e armadura reforçada.",
                             weapons=["gauss_blaster"], melee="bash", grenades=0, ability="warcry", abilityName="Comando da Dinastia",
                             speed=9.0, sprint=1.45, eye=3.3, hp=1050),
            "flayed": dict(unit="flayed", name="Esfolado", desc="Garras e velocidade: caça o inimigo de perto.",
                           weapons=["flayer_claws"], melee="claws", grenades=0, ability="charge", abilityName="Salto da Matança",
                           speed=12.5, sprint=1.6, eye=3.3, hp=800),
            "lord": dict(unit="lord", name="Senhor Necron", desc="Cajado de luz e gadanha de guerra.",
                         weapons=["staff_of_light", "warscythe"], melee="claws", grenades=0, ability="inferno", abilityName="Tempestade de Luz",
                         speed=9.5, sprint=1.5, eye=3.8, hp=1300),
        },
        squads={
            "phalanx": dict(name="Falange", desc="Oito guerreiros necron.", units=[["warrior", 8]]),
            "immortals": dict(name="Imortais", desc="Quatro imortais e dois guerreiros.", units=[["immortal", 4], ["warrior", 2]]),
            "constructs": dict(name="Construtos", desc="Quatro guerreiros e uma Aranha Canóptica.", units=[["warrior", 4], ["tomb_spyder", 1]]),
        }),
    # ===================================================================== #
    "dark_eldar": dict(
        name="Drukhari", short="Drukhari", adj="dos Drukhari", emblem="drukhari.png", arrival="teleport",
        desc="Os piratas de Commorragh: rápidos, cruéis, armas de estilhaços envenenados.",
        leader="Arconte", structures="dark_eldar",
        units={
            "kabalite": U("Guerreiro Kabalita", "units/tripo/dark_eldar/warrior.xml", 110, 12.0, A_LIGHT, "Fuzil de estilhaços envenenados.",
                          rng=R_SPLINTER, mel=M_BAYONET, sound=SND_SPLINTER, xp=25),
            "wych": U("Bruxa", "units/tripo/dark_eldar/wych.xml", 130, 14.0, A_LIGHT, "Gladiadora das arenas.",
                      mel=M_WYCH, xp=25, parent="swordsman"),
            "incubus": U("Íncubo", "units/dark_eldar/dark_eldar_incubus.xml", 320, 11.5, A_MEDIUM, "Mercenário de klaive.",
                         mel=M_KLAIVE, xp=70, parent="swordsman"),
            "archon": U("Arconte", "units/tripo/dark_eldar/archon.xml", 5000, 12.0, dict(A_MEDIUM, Hack=18, Pierce=20), "Senhor de uma Cabala.",
                        mel=dict(M_KLAIVE, damage={"Hack": 120, "Pierce": 20}, repeat=700), rng=R_SPISTOL, sound=SND_SPLINTER, xp=3000, cls="Boss", parent="hero"),
            # Lote Dark Eldar (modelos Tripo do usuário, rig_infantry.py dark_eldar_*_t).
            "slave": U("Escravo", "units/tripo/dark_eldar/slave.xml", 90, 11.0, A_GUARD, "Escravo capturado em ataques: carrega e constrói para a Cabala.",
                       rng=R_SPISTOL, mel=M_BAYONET, sound=SND_SPLINTER, xp=10),
            "haemonculus": U("Hemónculo", "units/tripo/dark_eldar/haemonculus.xml", 900, 10.0, A_MEDIUM, "Mestre-torturador do Coven: refaz a carne dos aliados.",
                             mel=M_WYCH, xp=400),
            "scourge": U("Flagelador", "units/tripo/dark_eldar/scourge.xml", 160, 15.0, A_LIGHT, "Caçador alado de Commorragh: plana sobre o campo atirando estilhaços.",
                         rng=R_SPLINTER, mel=M_BAYONET, sound=SND_SPLINTER, xp=55),
        },
        roles={"line": ["kabalite"], "melee": ["wych"], "heavy": ["kabalite"], "elite": ["incubus"], "monster": ["incubus"],
               "walker": ["incubus"], "heavy_walker": ["incubus"], "vehicle": ["incubus"], "boss": ["archon"]},
        classes={
            "kabalite": dict(unit="kabalite", name="Guerreiro Kabalita", desc="Fuzil de estilhaços de cadência alta e pistola.",
                             weapons=["splinter_rifle", "splinter_pistol"], melee="blade", grenades=3, ability="fury", abilityName="Dor e Êxtase",
                             speed=12.0, sprint=1.75, eye=2.6, hp=400),
            "wych": dict(unit="wych", name="Bruxa", desc="A mais rápida: lâmina hekatarii, pistola de estilhaços e saltos.",
                         weapons=["hekatarii_blade", "splinter_pistol"], melee="blade", grenades=3, ability="charge", abilityName="Dança Mortal",
                         speed=14.0, sprint=1.7, eye=2.5, hp=420),
            "incubus": dict(unit="incubus", name="Íncubo", desc="Klaive pesada: golpes que partem armaduras.",
                            weapons=["klaive", "splinter_pistol"], melee="blade", grenades=2, ability="fury", abilityName="Fúria do Templo",
                            speed=12.0, sprint=1.6, eye=2.7, hp=620),
            "archon": dict(unit="archon", name="Arconte", desc="Klaive, pistola de explosão e o comando da Cabala.",
                           weapons=["blast_pistol", "klaive"], melee="blade", grenades=3, ability="warcry", abilityName="Vontade do Arconte",
                           speed=12.5, sprint=1.65, eye=2.7, hp=650),
        },
        squads={
            "kabal": dict(name="Guerreiros da Cabala", desc="Seis kabalitas e duas bruxas.", units=[["kabalite", 6], ["wych", 2]]),
            "cult": dict(name="Culto das Bruxas", desc="Sete bruxas.", units=[["wych", 7]]),
            "incubi": dict(name="Templo dos Íncubos", desc="Três íncubos e dois kabalitas.", units=[["incubus", 3], ["kabalite", 2]]),
        }),
    # ===================================================================== #
    "chaos": dict(
        name="Legiões do Caos", short="Caos", adj="do Caos", emblem="chaos.png", arrival="teleport",
        desc="Traidores do Imperador e servos dos Deuses Sombrios: fuzileiros corrompidos, cultistas e demônios.",
        leader="Príncipe-Demônio", structures="chaos",
        units={
            # Cultista e Fuzileiro do Caos: modelos do usuário (Tripo, pose T, textura original).
            "cultist": U("Cultista", "units/tripo/chaos/cultist.xml", 90, 9.5, A_GUARD, "Fanático armado com fuzis laser roubados.",
                         rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=15),
            "chaos_marine": U("Fuzileiro do Caos", "units/tripo/chaos/chaos_marine.xml", 420, 11.0, A_MARINE, "Traidor de dez mil anos.",
                              rng=R_BOLTER, mel=M_BASH, sound=SND_BOLT, xp=90),
            # Berserker de Khorne: modelo do usuário (chao_spacemarine_berzeker.zip) com o machado-serra.
            "berserker": U("Berserker de Khorne", "units/tripo/chaos/berserker.xml", 480, 13.5, A_MARINE, "Sangue para o Deus do Sangue!",
                           rng=R_BPISTOL, mel=dict(M_CHAIN, damage={"Hack": 55, "Pierce": 8}), sound=SND_BOLT, xp=100, parent="swordsman",
                           charge=(1000, 8)),
            # Exterminador da Legião Negra: modelo do usuário (chaos_terminator(somente BlackLegion).zip).
            "chaos_terminator": U("Exterminador do Caos", "units/tripo/chaos/terminator.xml", 950, 9.0, A_TERM, "Veterano da Longa Guerra.",
                                  rng=R_STORM, mel=M_FIST, sound=SND_BOLT, xp=300),
            # Humanos do Caos (lote 2026-12-17): Herege trabalhador e Miliciano Caótico.
            "heretic": U("Herege", "units/tripo/chaos/heretic.xml", 80, 9.5, A_GUARD, "Escravo trabalhador dos cultos, com uma pistola laser.",
                         rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=10),
            "militia": U("Miliciano Caótico", "units/tripo/chaos/militia.xml", 110, 9.5, A_GUARD, "Rebelde de um mundo caído, com o fuzil laser da Guarda.",
                         rng=R_LASGUN, mel=M_BAYONET, sound=SND_LAS, xp=15),
            # Novos modelos Tripo do usuário (lote do Caos): rig_infantry.py chaos_*_t.
            "havoc": U("Havoc", "units/tripo/chaos/havoc.xml", 430, 10.0, A_MARINE, "Fuzileiro do Caos com o lança-mísseis.",
                       rng=R_KANNON, mel=M_BASH, sound=SND_CANNON, xp=110),
            "possessed": U("Possuído", "units/tripo/chaos/possessed.xml", 620, 13.0, A_MARINE, "Fuzileiro do Caos tomado por um demônio: garras e tentáculos.",
                           mel=melee("Garras Mutantes", {"Hack": 50, "Pierce": 10}, 850, 4.5), extra=ZOMBIE_SOUNDS, xp=160, parent="swordsman"),
            "sorcerer": U("Feiticeiro do Caos", "units/tripo/chaos/sorcerer.xml", 900, 10.5, A_MARINE, "Sacerdote sombrio: raios da disformidade e o cajado de força.",
                          rng=R_SMITE, mel=melee("Cajado de Força", {"Hack": 40, "Crush": 15}, 900, 4.5), sound=SND_RAIL, xp=400),
            "horror": U("Horror Rosa", "units/tripo/chaos/horror.xml", 220, 10.0, A_LIGHT, "Demônio de Tzeentch que cospe o fogo da disformidade.",
                        rng=dict(R_HFLAMER, name="Fogo da Disformidade"), mel=M_CLAWS, sound=SND_FLAME, extra=ZOMBIE_SOUNDS, xp=40, parent="swordsman"),
            "obliterator": U("Obliterador", "units/tripo/chaos/obliterator.xml", 1100, 8.0, A_TERM, "Fuzileiro fundido ao vírus tecnológico: o braço é um canhão.",
                             rng=dict(R_ASSAULT_CANNON, name="Canhão-Braço"), mel=M_POWER_CLAW, sound=SND_BOLT, xp=350),
            "lord": U("Senhor do Caos", "units/tripo/chaos/lord.xml", 1500, 10.0, A_TERM, "Campeão dos Deuses Sombrios: machado demoníaco e pistola bolt.",
                      rng=R_BPISTOL, mel=dict(M_CHAIN, name="Machado Demoníaco", damage={"Hack": 70, "Crush": 20}), sound=SND_BOLT, xp=600,
                      parent="swordsman", charge=(1000, 8)),
            "chaos_predator": U("Predator do Caos", "vehicle/chaos/chaos_predator.xml", 2600, 7.5, A_TANK, "Tanque de apoio das Legiões Traidoras.",
                                rng=R_BATTLECANNON, sound=SND_CANNON, extra=TANK_SOUNDS, xp=700, size="large", kind="vehicle"),
            "chaos_rhino": U("Rhino do Caos", "vehicle/chaos/chaos_rhino.xml", 1800, 10.0, A_TANK, "Transporte blindado com bolter combinado.",
                             rng=R_STORM, sound=SND_BOLT, extra=TANK_SOUNDS, xp=400, size="large", kind="vehicle"),
            "zombie": U("Zumbi da Peste", "units/chaos/chaos_zombie.xml", 70, 11.0, {"Hack": 1, "Pierce": 1, "Crush": 0}, "Carne podre de Nurgle.",
                        mel=M_CLAWS, extra=ZOMBIE_SOUNDS, xp=8, parent="swordsman"),
            # Demônio Maior: o Devorador de Sangue (bloodthrister_daemon.zip) com o machado de sangue.
            "daemon": U("Devorador de Sangue", "units/tripo/chaos/bloodthirster.xml", 1600, 10.0, A_MONSTER, "Demônio maior de Khorne.",
                        mel=M_DAEMON, extra=ZOMBIE_SOUNDS, xp=400, parent="swordsman"),
            "helbrute": U("Brutamontes Infernal", "units/marines/dreadnought.xml", 2000, 7.5, A_WALKER, "Dreadnought enlouquecido.",
                          tex=T40 + "chaos_helbrute.png", rng=R_ASSAULT_CANNON, mel=M_STOMP, sound=SND_BOLT, extra=WALKER_SOUNDS, xp=500, size="large", kind="walker"),
            # Profanador (defiler.zip): esqueleto próprio de quatro patas (rig_creature.py chaos_defiler).
            "defiler": U("Profanador", "units/tripo/chaos/defiler.xml", 2400, 7.0, A_HEAVY, "Máquina-demônio de pernas de aço.",
                         rng=R_HELLFIRE, sound=SND_CANNON, extra=WALKER_SOUNDS, xp=600, size="large", kind="walker"),
            # Príncipe-Demônio alado (demon_prince.zip) com a espada demoníaca.
            "daemon_prince": U("Príncipe-Demônio", "units/tripo/chaos/daemon_prince.xml", 6000, 9.5, dict(A_MONSTER, Hack=22, Pierce=24),
                               "Campeão ascendido à imortalidade demoníaca.",
                               mel=dict(M_DAEMON, damage={"Hack": 70, "Crush": 50}, repeat=1200), extra=ZOMBIE_SOUNDS, xp=3000, cls="Boss", parent="hero"),
        },
        roles={"line": ["cultist", "chaos_marine"], "melee": ["zombie", "berserker", "possessed", "horror"], "heavy": ["havoc"],
               "elite": ["obliterator", "chaos_terminator", "sorcerer"], "monster": ["daemon"], "walker": ["helbrute"], "heavy_walker": ["defiler"],
               "vehicle": ["defiler", "chaos_predator", "chaos_rhino"], "boss": ["daemon_prince"]},
        classes={
            "chaos_marine": dict(unit="chaos_marine", name="Fuzileiro do Caos", desc="Bolter, pistola bolt, espada-serra e granadas.",
                                 weapons=["bolter", "bolt_pistol", "chainsword"], melee="chainsword", grenades=4, ability="fury", abilityName="Bênção dos Deuses",
                                 speed=11.0, sprint=1.65, eye=3.1, hp=700),
            "berserker": dict(unit="berserker", name="Berserker de Khorne", desc="Machado-serra e fúria sem fim.",
                              weapons=["chainaxe", "bolt_pistol"], melee="chainsword", grenades=2, ability="charge", abilityName="Sede de Sangue",
                              speed=13.5, sprint=1.6, eye=3.1, hp=780),
            "chaos_terminator": dict(unit="chaos_terminator", name="Exterminador do Caos", desc="Bolter de assalto e punho de combate.",
                                     weapons=["storm_bolter", "chainsword"], melee="fist", grenades=0, ability="warcry", abilityName="Juramento Profano",
                                     speed=9.0, sprint=1.4, eye=3.6, hp=1300),
            "daemon": dict(unit="daemon", name="Demônio", desc="Garras da Disformidade: só corpo a corpo, mas com força terrível.",
                           weapons=["daemon_claws"], melee="claws", grenades=0, ability="inferno", abilityName="Fogo da Disformidade",
                           speed=11.5, sprint=1.5, eye=3.6, hp=1800),
        },
        squads={
            "warband": dict(name="Bando de Guerra", desc="Quatro fuzileiros do Caos e quatro cultistas.", units=[["chaos_marine", 4], ["cultist", 4]]),
            "berserkers": dict(name="Berserkers", desc="Cinco berserkers de Khorne.", units=[["berserker", 5]]),
            "daemonic": dict(name="Hoste Demoníaca", desc="Um demônio maior e seis zumbis da peste.", units=[["daemon", 1], ["zombie", 6]]),
        }),
    # ===================================================================== #
    "eldar": dict(
        name="Aeldari", short="Eldar", adj="dos Eldar", emblem="eldar.png", arrival="teleport",
        desc="Os Asuryani dos Mundos-Nave: guerreiros de Aspecto velozes e precisos, armas shuriken e a Teia.",
        leader="Autarca", structures="eldar",
        units={
            # Modelos Eldar do usuário (Tripo). Vingador, Banshee e Escorpião têm modelo
            # próprio (pose T, textura original); os outros usam o guerreiro de
            # Aspecto com a cor do seu Templo.
            "guardian": U("Guardião", "units/eldar/aspect_warrior.xml", 130, 12.5, A_LIGHT, "Cidadão-soldado com catapulta shuriken.",
                          tex=T40 + "eldar_guardian.png", rng=R_SHURIKEN, mel=M_BAYONET, sound=SND_SPLINTER, xp=20),
            "dire_avenger": U("Vingador Implacável", "units/eldar/dire_avenger.xml", 190, 12.5, A_MEDIUM, "Aspecto do Khaine guerreiro: tiro shuriken disciplinado.",
                              weapon=WPN + "tripo_eldar_shuriken_catapult.xml", rng=R_AVENGER, mel=M_BAYONET, sound=SND_SPLINTER, xp=35),
            "fire_dragon": U("Dragão de Fogo", "units/tripo/eldar/fire_dragon.xml", 210, 11.5, A_MEDIUM, "Armas de fusão: derrete blindados de perto.",
                             rng=R_FUSION, mel=M_BAYONET, sound=SND_RAIL, xp=50),
            "farseer": U("Vidente", "units/tripo/eldar/farseer.xml", 900, 12.5, A_LIGHT, "Lê os fios do destino: raio psíquico e espada de energia.",
                         weapon=WPN + "tripo_eldar_witchblade.xml", rng=R_SMITE, mel=M_POWER_SWORD, sound=SND_RAIL, xp=600, parent="hero"),
            "avatar": U("Avatar de Khaine", "units/tripo/eldar/avatar.xml", 6000, 11.0, dict(A_MEDIUM, Hack=20, Pierce=20, Fire=30), "O deus da guerra encarnado em ferro em brasa, com Suin Daellae.",
                        weapon=WPN + "tripo_eldar_avatar_sword.xml", mel=dict(M_POWER_SWORD, damage={"Hack": 140, "Fire": 40}, repeat=1200), xp=4000,
                        size="large", cls="Boss", parent="hero"),
            "harlequin": U("Arlequim", "units/tripo/eldar/harlequin.xml", 240, 15.5, A_LIGHT, "Dançarino da guerra do Deus Risonho: acrobacias, pistola shuriken e o beijo do arlequim.",
                           rng=R_SHPISTOL, mel=M_HARLEQUIN, sound=SND_SPLINTER, xp=60),
            "warp_spider": U("Aranha da Disformidade", "units/tripo/eldar/warp_spider.xml", 230, 13.5, A_MEDIUM, "Salta pela Disformidade e tece a rede monofilamento do fiandeiro da morte.",
                             rng=R_SPINNER, mel=M_BAYONET, sound=SND_SPLINTER, xp=55),
            "swooping_hawk": U("Gavião Planador", "units/tripo/eldar/swooping_hawk.xml", 200, 15.0, A_LIGHT, "Guerreiro alado do Aspecto do Gavião: plana sobre o campo atirando com o lasblaster.",
                               rng=R_LASBLASTER, mel=M_BAYONET, sound=SND_SPLINTER, xp=55),
            "banshee": U("Banshee Uivante", "units/eldar/banshee.xml", 180, 14.5, A_MEDIUM, "Espadas de energia e o grito que paralisa.",
                         weapon=WPN + "tripo_eldar_power_sword.xml", mel=M_POWER_SWORD, xp=40, parent="swordsman"),
            "scorpion": U("Escorpião Assaltante", "units/eldar/scorpion.xml", 240, 12.0, A_MEDIUM, "Caçador silencioso de espada-serra.",
                          weapon=WPN + "tripo_eldar_scorpion_chainsword.xml", mel=M_SCORPION, xp=45, parent="swordsman"),
            "reaper": U("Ceifador Sombrio", "units/eldar/aspect_warrior.xml", 210, 10.5, A_MEDIUM, "Lançador de mísseis de longo alcance.",
                        tex=T40 + "eldar_reaper.png", rng=R_REAPER, mel=M_BAYONET, sound=SND_CANNON, xp=60),
            "wraithlord": U("Senhor Espectral", "units/tripo/eldar/wraithlord.xml", 1600, 8.0, A_WALKER, "Constructo de osso-espectral guiado por um espírito.",
                            rng=R_BRIGHTLANCE, mel=M_STOMP, sound=SND_RAIL, extra=WALKER_SOUNDS, xp=400, size="large", kind="walker"),
            "bonesinger": U("Cantor dos Ossos", "units/tripo/eldar/bonesinger.xml", 200, 12.0, A_LIGHT, "Canta as estruturas de osso-espectral através da Teia.",
                            weapon=WPN + "tripo_eldar_bonesinger_staff.xml", rng=R_SMITE, mel=M_BASH, sound=SND_SPLINTER, xp=30),
            "autarch": U("Autarca", "units/eldar/aspect_warrior.xml", 5200, 13.0, dict(A_MEDIUM, Hack=16, Pierce=18), "Mestre de todos os Aspectos.",
                         tex=T40 + "eldar_autarch.png", weapon=WPN + "tripo_eldar_fusion_gun.xml", rng=dict(R_FUSION, range=50), mel=dict(M_POWER_SWORD, damage={"Hack": 110, "Pierce": 30}, repeat=650),
                         sound=SND_RAIL, xp=3000, cls="Boss", parent="hero"),
        },
        roles={"line": ["guardian"], "melee": ["banshee"], "heavy": ["dire_avenger"], "elite": ["fire_dragon", "scorpion"], "monster": ["scorpion"],
               "walker": ["wraithlord"], "heavy_walker": ["wraithlord"], "vehicle": ["wraithlord"], "boss": ["autarch"]},
        classes={
            "guardian": dict(unit="guardian", name="Guardião", desc="Catapulta shuriken de cadência alta, pistola e granadas de plasma.",
                             weapons=["shuriken_catapult", "shuriken_pistol", "power_sword"], melee="blade", grenades=4, ability="fury", abilityName="Foco do Vidente",
                             speed=12.5, sprint=1.75, eye=2.7, hp=440),
            "dire_avenger": dict(unit="dire_avenger", name="Vingador Implacável", desc="Catapulta vingadora: mais pente e mais dano.",
                                 weapons=["avenger_catapult", "shuriken_pistol", "power_sword"], melee="blade", grenades=3, ability="warcry", abilityName="Tempestade de Lâminas",
                                 speed=12.5, sprint=1.7, eye=2.7, hp=520),
            "fire_dragon": dict(unit="fire_dragon", name="Dragão de Fogo", desc="Arma de fusão: derrete tanques e andadores de perto.",
                                weapons=["fusion_gun", "shuriken_pistol", "power_sword"], melee="blade", grenades=3, ability="inferno", abilityName="Sopro do Dragão",
                                speed=11.8, sprint=1.65, eye=2.7, hp=560),
            "banshee": dict(unit="banshee", name="Banshee Uivante", desc="A mais veloz: espada de energia, pistola shuriken e o grito.",
                            weapons=["power_sword", "shuriken_pistol"], melee="blade", grenades=2, ability="charge", abilityName="Grito da Banshee",
                            speed=14.5, sprint=1.7, eye=2.6, hp=500),
        },
        squads={
            "guardians": dict(name="Hoste de Guardiões", desc="Seis guardiões e dois vingadores.", units=[["guardian", 6], ["dire_avenger", 2]]),
            "aspects": dict(name="Templos de Aspecto", desc="Vingadores, dragões de fogo e banshees.", units=[["dire_avenger", 3], ["fire_dragon", 2], ["banshee", 2]]),
            "wraith": dict(name="Hoste Espectral", desc="Um Senhor Espectral e três ceifadores sombrios.", units=[["wraithlord", 1], ["reaper", 3]]),
        }),
    # ===================================================================== #
    "orks": dict(
        name="Orks", short="Orks", adj="dos Orks", emblem="orks.png", arrival="none",
        desc="WAAAGH! Hordas verdes, armas barulhentas e sucata com rodas.",
        leader="Chefão de Guerra", structures="imperial",
        units={
            # Modelos Ork do usuário (Tripo): garotos (ork_boy_t, pose T, textura
            # original) e os grandes em mega-armadura (ork_mega).
            "boy": U("Garoto Ork", "units/orks/ork_boy_choppa.xml", 160, 11.5, A_MEDIUM, "Choppa, garra e entusiasmo.", mel=M_CHOPPA, extra=ZOMBIE_SOUNDS, xp=15, parent="swordsman"),
            "shoota": U("Garoto com Shoota", "units/orks/ork_boy_shoota.xml", 150, 10.0, A_MEDIUM, "Mais barulho que pontaria.", weapon=WPN + "tripo_orks_shoota.xml", rng=R_SHOOTA, mel=M_CHOPPA, sound=SND_RIFLE, xp=18),
            "burna": U("Garoto Burna", "units/orks/ork_boy_shoota.xml", 160, 10.0, A_MEDIUM, "Lança-chamas improvisado.", weapon=WPN + "marines_heavy_flamer.xml", rng=R_BURNA, mel=M_CHOPPA, sound=SND_FLAME, xp=22),
            # Gretchin e Nob (Tripo, pose T, textura original).
            "grot": U("Gretchin", "units/orks/ork_grot.xml", 60, 13.0, A_LIGHT, "Pequeno, covarde e armado com uma blasta de grot.",
                      weapon=WPN + "tripo_orks_slugga.xml", rng=R_GROT, mel=M_CLAWS, sound=SND_RIFLE, xp=5),
            "ork_nob": U("Nob Ork", "units/orks/ork_nob.xml", 600, 11.0, dict(A_MEDIUM, Hack=10, Pierce=12), "O maior da turba: armadura de sucata, troféus e big choppa.",
                         weapon=WPN + "tripo_orks_big_choppa.xml", mel=melee("Big Choppa", {"Hack": 45, "Crush": 15}, 1100, 4.5), extra=ZOMBIE_SOUNDS, xp=80, parent="swordsman"),
            "nob": U("Meganob", "units/tripo/orks/meganob.xml", 1100, 9.0, A_TERM, "Nob dos Goffs em mega-armadura: garra de força e kombi-shoota.",
                     rng=R_BIG_SHOOTA, mel=M_POWER_CLAW, sound=SND_BOLT, extra=ZOMBIE_SOUNDS, xp=250),
            "mad_doc": U("Doutor Maluco", "units/tripo/orks/mad_doc.xml", 1400, 11.0, A_MEDIUM, "Painboy: serra, agulhas enormes e 'cirurgias' que às vezes funcionam.",
                         mel=melee("Choppa", {"Hack": 26}, 900, 4), extra=ZOMBIE_SOUNDS, xp=200, parent="swordsman"),
            "killa_kan": U("Killa Kan", "units/tripo/orks/killa_kan.xml", 900, 9.0, A_WALKER, "Lata andante pilotada por um gretchin: garra e big shoota.",
                           rng=R_BIG_SHOOTA, mel=M_STOMP, sound=SND_BOLT, extra=WALKER_SOUNDS, xp=200, size="large", kind="walker"),
            "looted_wagon": U("Vagão Saqueado", "vehicle/orks/looted_wagon.xml", 2200, 8.5, A_TANK, "Tanque roubado e 'melhorado'.",
                              rng=R_KANNON, sound=SND_CANNON, extra=TANK_SOUNDS, xp=600, size="large", kind="vehicle", turret="vehicle/orks/looted_wagon_turret.xml"),
            "warboss": U("Chefão de Guerra Ork", "units/tripo/orks/warboss.xml", 7000, 9.5, dict(A_TERM, Hack=24, Pierce=26), "O maior e mais forte da WAAAGH!, em mega-armadura dos Evil Sunz.",
                         rng=R_BIG_SHOOTA, mel=dict(M_POWER_CLAW, damage={"Hack": 80, "Crush": 70}, repeat=1300),
                         sound=SND_BOLT, extra=ZOMBIE_SOUNDS, xp=3000, cls="Boss", parent="hero"),
        },
        roles={"line": ["shoota", "shoota", "grot"], "melee": ["boy", "boy", "ork_nob"], "heavy": ["burna"], "elite": ["nob", "ork_nob"], "monster": ["nob"],
               "walker": ["killa_kan"], "heavy_walker": ["killa_kan"], "vehicle": ["looted_wagon"], "boss": ["warboss"]},
        classes={
            "boy": dict(unit="boy", name="Garoto Ork", desc="Choppa, slugga e a investida da WAAAGH!: vive no corpo a corpo.",
                        weapons=["choppa", "slugga"], melee="blade", grenades=3, ability="charge", abilityName="WAAAGH!",
                        speed=11.5, sprint=1.7, eye=2.9, hp=620),
            "shoota": dict(unit="shoota", name="Garoto com Shoota", desc="Shoota de pente grande, slugga e choppa: dakka sem pontaria.",
                           weapons=["shoota", "slugga", "choppa"], melee="blade", grenades=4, ability="fury", abilityName="Mais Dakka!",
                           speed=10.5, sprint=1.65, eye=2.9, hp=600),
            "ork_nob": dict(unit="ork_nob", name="Nob Ork", desc="O maior da turba: big choppa que parte armaduras e slugga.",
                            weapons=["big_choppa", "slugga"], melee="blade", grenades=2, ability="warcry", abilityName="Grito do Nob",
                            speed=11.0, sprint=1.6, eye=3.4, hp=900),
            "nob": dict(unit="nob", name="Meganob", desc="Mega-armadura, big shoota e garra de força: lento e quase indestrutível.",
                        weapons=["big_shoota", "power_klaw"], melee="fist", grenades=0, ability="inferno", abilityName="Kombi-Skorcha",
                        speed=9.0, sprint=1.4, eye=3.6, hp=1350),
        },
        squads={
            "mob": dict(name="Turba de Garotos", desc="Seis garotos de choppa e dois com shoota.", units=[["boy", 6], ["shoota", 2]]),
            "dakka": dict(name="Bando da Dakka", desc="Quatro garotos com shoota, dois burnas e três gretchins.", units=[["shoota", 4], ["burna", 2], ["grot", 3]]),
            "nobz": dict(name="Nobz", desc="Dois nobs, um meganob e três garotos.", units=[["ork_nob", 2], ["nob", 1], ["boy", 3]]),
        }),
}

# Estruturas: tipo da missão -> actor (por estilo de facção) e nome por raça.
STRUCTURE_ACTORS = {
    "bunker": "defense_tower", "gun_nest": "at_position", "sentry": "sentry_tower", "comms": "comms_centre",
    "forge": "forge", "fortress": "fortress", "reactor": "reactor",
}
STRUCTURE_FALLBACK = {"fortress": "civil_centre", "reactor": "arsenal"}
# Prédios próprios de cada facção (tools/dow/gen_dow.py grava o actor
# structures/dow/<raça>/<papel>.xml): tipo da missão -> papel do modo DoW.
# Os kits antigos (structures/<estilo>/...) só entram se a raça não tiver o papel.
DOW_ROLE = {"bunker": ["turret", "banner"], "gun_nest": ["at_turret", "turret", "armory"], "sentry": ["listening_post", "turret"],
    "comms": ["armory", "listening_post"], "forge": ["stable", "barracks"], "fortress": ["hq"], "reactor": ["generator"]}
STRUCTURE_STATS = {   # vida, classes, ataque
    "bunker": (2200, "Defensive Tower", ranged("Metralhadora", {"Pierce": 9}, 70, 400, TR_HEAVY, 260, 2.5, 5)),
    "gun_nest": (1500, "Defensive Tower", ranged("Canhão", {"Pierce": 25, "Crush": 40}, 90, 4000, TR_CANNON, 200, 2, 4, IMP_CANNON,
                                                 {"range": 5, "damage": {"Crush": 30}}, 10, prepare=500)),
    "sentry": (1200, "Defensive Tower", ranged("Fuzis", {"Pierce": 7}, 65, 900, LAS, 220, 2.0, 6)),
    "comms": (3000, "Objective", None),
    "forge": (4000, "Objective", None),
    "fortress": (9000, "Fortress Objective", None),
    "reactor": (2500, "Objective", None),
}
STRUCTURE_NAMES = {
    "imperial": {"bunker": "Casamata", "gun_nest": "Ninho de Canhão", "sentry": "Posto de Vigia", "comms": "Torre de Vox",
                 "forge": "Forja", "fortress": "Cidadela", "reactor": "Gerador"},
    "tau": {"bunker": "Torre de Defesa", "gun_nest": "Bateria de Trilho", "sentry": "Posto de Drones", "comms": "Torre de Comunicação",
            "forge": "Fábrica da Casta da Terra", "fortress": "Centro de Comando", "reactor": "Gerador de Plasma"},
    "necron": {"bunker": "Pilar Gauss", "gun_nest": "Obelisco de Defesa", "sentry": "Sentinela Tumular", "comms": "Farol Dimensional",
               "forge": "Forja Canóptica", "fortress": "Câmara Tumular", "reactor": "Núcleo de Energia"},
    "dark_eldar": {"bunker": "Torre de Lâminas", "gun_nest": "Bateria Sombria", "sentry": "Posto de Vigia", "comms": "Portal da Teia",
                   "forge": "Oficina Hemúncula", "fortress": "Fortaleza da Cabala", "reactor": "Gerador Sombrio"},
    "eldar": {"bunker": "Torre de Defesa", "gun_nest": "Plataforma de Armas", "sentry": "Posto de Vigia", "comms": "Portal da Teia",
              "forge": "Forja de Osso-Espectral", "fortress": "Santuário do Mundo-Nave", "reactor": "Núcleo de Infinito"},
    "orks": {"bunker": "Torre de Sucata", "gun_nest": "Ninho de Big Gunz", "sentry": "Posto de Vigia", "comms": "Torre do Mek",
             "forge": "Oficina do Mek", "fortress": "Forte do Chefão", "reactor": "Gerador Barulhento"},
    "chaos": {"bunker": "Bastião Profano", "gun_nest": "Bateria Infernal", "sentry": "Torre de Vigia", "comms": "Altar da Disformidade",
              "forge": "Forja Demoníaca", "fortress": "Fortaleza Negra", "reactor": "Reator Corrompido"},
}
# Ruínas (cenário neutro): mundo imperial devastado.
RUINS = {   # os prédios da Guarda Imperial (tools/models/tripo_structures.py)
    "ruin_barracks": ("structures/dow/imperial/barracks.xml", "Ruína de Quartel"),
    "ruin_storehouse": ("structures/dow/imperial/armory.xml", "Ruína de Armazém"),
    "ruin_hall": ("structures/dow/imperial/hq.xml", "Ruína de Arcologia"),
    "monument": ("structures/imperial/helmet_monument.xml", "Monumento Imperial"),
}

# Grito de guerra de cada raça (textos das missões: {cry}).
CRIES = {"marines": "Pelo Imperador!", "imperial": "Pelo Imperador e pela Guarda!", "tau": "Pelo Bem Maior!",
         "necron": "Pela Dinastia eterna!", "dark_eldar": "Que corra o sangue!", "chaos": "Morte ao Falso Imperador!",
         "orks": "WAAAGH!", "eldar": "Por Asuryan!"}

# Trilha (Kevin MacLeod, CC-BY 4.0: audio/music/w40k/CREDITS.txt). Tema da raça
# do jogador ao explorar, batalha comum, vitória e derrota.
_BATTLE = ["Five_Armies", "Black_Vortex", "Volatile_Reaction", "Clash_Defiant"]
MUSIC_THEMES = {
    "marines": ["Heroic_Age", "Crusade_Heavy_Industry", "Gregorian_Chant"],
    "imperial": ["Crusade_Heavy_Industry", "Mechanolith", "Dark_Times"],
    "tau": ["Gathering_Darkness", "Lightless_Dawn"],
    "necron": ["Crypto", "Dark_Times"],
    "dark_eldar": ["Darkest_Child", "Lightless_Dawn"],
    "eldar": ["Lightless_Dawn", "Gathering_Darkness"],
    "chaos": ["Unholy_Knight", "Darkest_Child"],
    "orks": ["Rites", "Dark_Times"],
}
def music_for(race):
    m = [{"File": "w40k/%s.ogg" % t, "Type": "peace"} for t in MUSIC_THEMES.get(race, ["Dark_Times"])]
    m += [{"File": "w40k/%s.ogg" % t, "Type": "battle"} for t in _BATTLE]
    m += [{"File": "w40k/Heroic_Age.ogg", "Type": "victory"}, {"File": "w40k/Death_of_Kings.ogg", "Type": "defeat"}]
    return m

# ------------------------------------------------------- unidades leves ----
# Infantaria leve (pouca armadura): anda e corre mais rápido; como classe do
# jogador, ainda pode pular (Espaço) e dar arrancadas contra o inimigo (T).
LIGHT_HP = 350
LIGHT_SPEED = 1.2      # velocidade de caminhada
LIGHT_RUN = 1.9        # multiplicador de corrida (o normal é 1.6)


def is_light(u):
    return u["kind"] == "infantry" and u["hp"] <= LIGHT_HP and "Boss" not in u["classes"]


LIGHT_MOVES = {
    "jump": {"key": "Espaço", "cooldown": 1100, "duration": 750, "height": 2.2, "speed": 1.6, "damageTaken": 0.6},
    "dash": {"key": "T", "cooldown": 6000, "duration": 1800, "range": 35, "cone": 35, "speed": 2.8,
             "damage": 1.6, "knock": 4, "damageTaken": 0.5},
}

# ------------------------------------------------- cobertura (estruturas) ----
# Estruturas, ruínas, destroços e rochas entre o atirador e o alvo, com o alvo
# encostado nelas, cortam o dano à distância (corpo a corpo ignora cobertura).
COVER = {"reach": 3.5, "player": 0.4, "npc": 0.55, "minAttackerDist": 8}

# ------------------------------------------------------ apoio aéreo ----
# Pontos de apoio vêm do desempenho (abates, séries sem morrer, estruturas);
# cada poder ainda exige um tempo mínimo de missão e tem recarga.
SUPPORT_POWERS = {
    "recon": {"key": "4", "cost": 3, "unlock": 20000, "cooldown": 40000, "duration": 20000, "radius": 80, "bonus": 1.25,
              "desc": "Marca todos os inimigos num raio de 80 m do ponto mirado por 20 s; eles levam +25% de dano."},
    "strafe": {"key": "5", "cost": 6, "unlock": 60000, "cooldown": 60000, "length": 44, "hits": 11, "radius": 5,
               "interval": 220, "damage": {"Pierce": 160, "Crush": 60},
               "desc": "Uma aeronave metralha uma faixa de 44 m na direção da mira."},
    "bombard": {"key": "6", "cost": 12, "unlock": 150000, "cooldown": 120000, "delay": 3000, "blasts": 6, "spread": 12,
                "radius": 10, "damage": {"Crush": 520, "Fire": 220},
                "desc": "Após 3 s de aviso, um bombardeio pesado arrasa o ponto mirado."},
}
SUPPORT_SCORE = {"kill": 1, "elite": 3, "boss": 6, "structure": 4, "streak": 5, "streakBonus": 3, "max": 30}
SUPPORT_NAMES = {
    "marines": ["Auspex Orbital", "Rajada do Thunderhawk", "Bombardeio Orbital"],
    "imperial": ["Reconhecimento da Valkyrie", "Rajada da Vulture", "Barragem de Basilisks"],
    "tau": ["Drones Batedores", "Ataque do Barracuda", "Bombardeio do Manta"],
    "necron": ["Varredura da Foice Noturna", "Rajada da Foice Noturna", "Lança Celestial da Arca"],
    "dark_eldar": ["Olhos do Corsário", "Rajada do Razorwing", "Bombardeio do Voidraven"],
    "chaos": ["Olhos da Disformidade", "Rajada do Heldrake", "Bombardeio do Cruzador Profano"],
    "eldar": ["Visão do Vidente", "Rajada do Caçador Carmesim", "Fogo da Lança Celestial"],
    "orks": ["Olho do Dakkajet", "Rajada do Dakkajet", "Bombardeio do Burna-bommer"],
}
