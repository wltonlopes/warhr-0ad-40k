"""Vozes das unidades das oito facções (respostas a seleção e ordens).

Sintetiza cada fala com a libespeak-ng do sistema (via ctypes: não precisa do
programa espeak) e passa o áudio por uma cadeia de efeitos do ffmpeg que dá o
caráter de cada voz:
  - Guarda Imperial: rádio de campanha (vozes masculinas e femininas: o
    jogo sorteia o fenótipo de cada soldado), Krieg abafado pela máscara,
    ogryn lento e grosso, comissário com frases em alto gótico (latim);
  - Astartes: vox do capacete, grave; Terminators e Dreadnought ainda mais;
  - Caos: voz dobrada uma oitava abaixo (o demônio fala junto), berserkers
    rosnando, cultistas sussurrando;
  - Orks: roucos, rápidos, saturados (WAAAGH!, dakka); grots finos;
  - Necrons: robóticos (modulação em anel, bits reduzidos, eco metálico);
  - Eldar: etéreos (coro e eco longo), Dark Eldar: sussurro cruel;
  - Tau: calmos e limpos, com o vox do capacete; kroot e vespídeos estranhos.
O "baixo gótico" (a língua comum do Imperium) é falado em inglês, como nos
jogos da série; o alto gótico, em latim (prefixo "la:" na fala).

Grava audio/voice/w40k/<voz>/<grupo>_<n>.ogg e o grupo de sons
audio/voice/w40k/<voz>/<grupo>.xml (grupos: select, walk, attack, build).
Os templates das unidades apontam para eles (tools/dow/gen_dow.py, tabela
VOICES em tools/dow/factions.py).

Uso (na pasta do mod):
  python3 tools/audio/gen_voices.py [voz ...]
"""
import array
import ctypes
import glob
import os
import random
import subprocess
import sys
import tempfile
import wave

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(MOD, "audio", "voice", "w40k")

# ------------------------------------------------------------------ efeitos
RADIO = "highpass=f=300,lowpass=f=3400,acrusher=bits=10:mix=0.25,aecho=0.8:0.25:18:0.2"
MASK = "highpass=f=200,lowpass=f=2100,aecho=0.8:0.5:7|13:0.4|0.25,acrusher=bits=11:mix=0.2"
VOX = "highpass=f=110,lowpass=f=5200,aecho=0.8:0.45:11|23:0.35|0.2,acrusher=bits=12:mix=0.15"
HALL = "aecho=0.8:0.6:70|140:0.3|0.18"


def pitch(p, tempo=1.0):
	return "rubberband=pitch=%s:tempo=%s" % (p, tempo)


def double(hi, lo, mix=0.75):
	"""Voz dobrada: a original (tom hi) com uma cópia bem mais grave (lo)."""
	return "asplit[a][b];[a]%s[x];[b]%s,volume=%s[y];[x][y]amix=inputs=2:normalize=0" % (pitch(hi), pitch(lo), mix)


def ring(hz, dry=0.0):
	"""Modulação em anel (voz de robô); dry mistura um pouco da voz limpa."""
	return "aeval='val(0)*(%s+%s*sin(2*PI*%s*t))':c=same" % (dry, 1 - dry, hz)


CHORUS = "chorus=0.6:0.9:50|60:0.4|0.32:0.25|0.4:2|1.3"
ETHER = CHORUS + ",aecho=0.8:0.7:90|180:0.35|0.2,highpass=f=150"

# --------------------------------------------------------------------- falas
L = {}
L["guard"] = dict(
	select=["Sir!", "Awaiting orders, sir.", "Guardsman ready.", "The Emperor protects.", "What are your orders?", "Lasgun charged, sir."],
	walk=["Moving out!", "On the double!", "Yes, sir!", "Advancing, sir.", "Right away!", "Understood, moving."],
	attack=["Open fire!", "For the Emperor!", "Fix bayonets!", "Cadia stands!", "Lasguns, fire at will!", "Hold the line!"],
	build=["Building, sir.", "Fortifications going up.", "On it, sir.", "Digging in.", "Praise the Machine God."])
L["krieg"] = dict(
	select=["Krieg awaits.", "Our lives are the Emperor's.", "Orders?", "Ready to die, sir."],
	walk=["Advancing.", "As ordered.", "Forward.", "Into the gas."],
	attack=["Death is our duty!", "For the atonement of Krieg!", "Charge!", "No step back!"])
L["ogryn"] = dict(
	select=["Ogryn ready!", "Wot we smashin'?", "Me here, sir!", "Bone'ead says hello."],
	walk=["Goin', goin'!", "Me follow!", "Big walk!", "Okay, sir!"],
	attack=["Smash 'em!", "Ogryns, charge!", "For da Emprah!", "Crush 'em good!"])
L["commissar"] = dict(
	select=["Speak.", "The Commissariat is listening.", "la:Ave Imperator.", "Cowardice will not be tolerated."],
	walk=["Forward, guardsmen!", "No retreat!", "We advance.", "la:Pro Imperatore!"],
	attack=["la:Pro Imperatore!", "Purge them!", "Show no fear!", "Any man who retreats will be shot!"])
L["guard_crew"] = dict(
	select=["Tank ready.", "Engines hot, sir.", "Crew standing by.", "Machine spirit is willing."],
	walk=["Rolling out!", "Moving up.", "Full throttle!", "Repositioning."],
	attack=["Main gun loaded!", "Fire!", "Target acquired!", "Bring the guns about!"])
L["knight"] = dict(
	select=["The Knight stands ready.", "My household serves.", "Speak, and I shall stride."],
	walk=["Striding forth.", "The ground trembles.", "For the Throne."],
	attack=["For honour and the Throne!", "Kneel before the Knight!", "Crush them underfoot!"])
L["marine"] = dict(
	select=["Brother, I stand ready.", "Command me.", "In His name.", "Courage and honour.", "The Emperor's will."],
	walk=["Moving to position.", "Acknowledged.", "As the Emperor wills.", "Advancing, brothers."],
	attack=["For the Emperor!", "Purge the unclean!", "Suffer not the alien to live!", "Know no fear!", "Burn the heretic!"],
	build=["The machine spirit is willing.", "Rites of construction begun.", "By the Omnissiah.", "Constructing."])
L["marine_elite"] = dict(
	select=["We are the Emperor's fist.", "Terminators, ready.", "Brothers, with me.", "Glory to the Chapter."],
	walk=["Teleport homer locked.", "We advance.", "Forward, brothers."],
	attack=["None shall stand!", "For the Chapter!", "In the Emperor's name, die!", "Purge them all!"])
L["dreadnought"] = dict(
	select=["I have awoken.", "Even in death, I still serve.", "Speak, brother."],
	walk=["I march once more.", "Onward.", "The ancient one moves."],
	attack=["Death to the enemies of Mankind!", "I am the Emperor's wrath!", "Feel my fury!"])
L["marine_crew"] = dict(
	select=["Machine spirit roused.", "Predator ready.", "Crew standing by."],
	walk=["Predator advancing.", "Moving out.", "Engines roaring."],
	attack=["Targets acquired.", "Lascannons firing!", "For the Emperor!"])
L["chaplain"] = dict(
	select=["The Emperor's light guides us.", "Speak, brother.", "Faith is our shield.", "la:Ave Imperator."],
	walk=["Onward, in His name!", "We march with faith.", "Follow me, brothers!"],
	attack=["Purge the unclean!", "Burn the heretic! Kill the mutant!", "Feel the Emperor's wrath!", "No pity! No remorse! No fear!"])
L["librarian"] = dict(
	select=["The warp is restless.", "I see your intent.", "My mind is ready.", "The Emperor's will be done."],
	walk=["I walk the path.", "The currents guide me.", "As foreseen."],
	attack=["Witness the power of the Emperor!", "Your mind is mine!", "Burn in the light of the warp!", "Smite them!"])
L["sister"] = dict(
	select=["The Emperor protects.", "Sister, ready.", "In His holy name.", "Command us."],
	walk=["We march in faith.", "As the Emperor wills.", "Onward, sisters!", "Moving out."],
	attack=["Purge the heretic!", "By the Emperor's light!", "Faith and fury!", "Burn them, sisters!"])
L["kasrkin"] = dict(
	select=["Kasrkin, ready.", "Awaiting orders.", "Hellguns charged.", "Elite of Cadia."],
	walk=["Moving.", "On it.", "Advancing on target.", "Understood."],
	attack=["Cadia stands!", "Engage!", "Hellguns, fire!", "Take them down!"])
L["chaos"] = dict(
	select=["The gods are watching.", "Speak, mortal.", "We hunger.", "Death to the False Emperor."],
	walk=["As the Warmaster commands.", "We march.", "Into the fray.", "The warp guides us."],
	attack=["Death to the False Emperor!", "For the Dark Gods!", "Kill! Maim! Burn!", "Your soul is ours!"])
L["berserker"] = dict(
	select=["Blood!", "Skulls!", "Khorne hungers!", "Who do I kill?"],
	walk=["Kill!", "Faster!", "Blood calls!", "Charge!"],
	attack=["Blood for the Blood God!", "Skulls for the Skull Throne!", "Khorne!", "Kill! Kill! Kill!"])
L["cultist"] = dict(
	select=["The gods speak.", "Yes, master.", "We obey.", "What is your will?"],
	walk=["Praise the Dark Gods.", "We go.", "As you command, lord."],
	attack=["Die, slave of the corpse god!", "Chaos rises!", "For the Four!", "Blood and souls!"],
	build=["We build for the gods.", "The shrine rises.", "Yes, master, we toil."])
L["daemon"] = dict(
	select=["I am eternal.", "Kneel before me.", "Mortals amuse me.", "What do you offer?"],
	walk=["The warp parts for me.", "I come.", "Reality bends."],
	attack=["Your souls are mine!", "Despair!", "Burn in the warp!", "Suffer!"])
L["ork"] = dict(
	select=["Wot?", "Oi, boss!", "Ready ta krump!", "We'z ready!", "Wot now?"],
	walk=["Movin' out, ladz!", "Get a move on, ya gitz!", "Right, ladz, dis way!", "We'z goin'!"],
	attack=["Waaagh!", "More dakka!", "Dakka dakka dakka!", "Krump 'em!", "Get stuck in, ladz!", "Smash 'em!"])
L["ork_boss"] = dict(
	select=["Wot you want?", "I'z da boss!", "Speak up, ya grot!", "Who wants a krumpin'?"],
	walk=["Follow me, ya gitz!", "'Ere we go!", "Outta me way!"],
	attack=["Waaagh! 'Ere we go!", "I'll krump ya all!", "Bigga is betta!", "Waaagh! Gork and Mork!"])
L["painboy"] = dict(
	select=["Wot's broke?", "Doc's 'ere!", "Need a new 'ead, do ya?", "Hold still, dis won't 'urt... much."],
	walk=["Comin' wiv me saw!", "Where's me patient?", "Doc on da way!"],
	attack=["Time fer surgery!", "I'll fix ya... permanent!", "Waaagh! Saw 'em up!", "Nurse! More bitz!"])
L["grot"] = dict(
	select=["Yes, boss!", "Don't 'it me!", "Wot, boss?", "I'z workin'!"],
	walk=["Runnin', boss!", "Goin', goin'!", "Not me, boss!"],
	attack=["Shoot da gitz!", "Eek! Shoot 'em!", "Run away! No, shoot!"],
	build=["Buildin', boss!", "Hammer, hammer!", "Is it done yet?", "Bolt 'ere, bolt dere!"])
L["ork_machine"] = dict(
	select=["Stompy ready!", "Wot we stompin'?", "Fuel's full of zoggin' fumes!"],
	walk=["Stompin' time!", "Vroom vroom!", "Make way!"],
	attack=["Dakka dakka!", "Waaagh! Run 'em over!", "Shoot it! Shoot it all!"])
L["eldar"] = dict(
	select=["Swift as the wind.", "Speak, and we obey.", "The path is clear.", "We are the children of Isha."],
	walk=["We move as one.", "Swiftly.", "The craftworld guides us.", "Like shadows."],
	attack=["For the craftworld!", "Strike swiftly!", "Death to the mon-keigh!", "Asuryan guide our aim!"],
	build=["The wraithbone sings.", "Shaping the song.", "It grows.", "Through the webway."])
L["banshee"] = dict(
	select=["Our scream is death.", "Morai-Heg watches.", "The Banshees are ready."],
	walk=["Silent as the grave.", "We hunt.", "Swiftly, sisters."],
	attack=["Hear our scream!", "For Jain Zar!", "Die, mon-keigh!"])
L["wraith"] = dict(
	select=["I wake from the infinity circuit.", "The dead serve the living.", "Why have you woken me?"],
	walk=["I walk once more.", "The circuit guides me.", "Onward."],
	attack=["None shall pass.", "Feel the anger of the dead!", "For the craftworld!"])
L["dark_eldar"] = dict(
	select=["What delights await?", "Speak, quickly.", "Pain is delicious.", "Commorragh hungers."],
	walk=["We hunt.", "Into the shadows.", "As you desire, lord."],
	attack=["Let them suffer!", "Flay them!", "Take them alive!", "Feast on their pain!"])
L["wych"] = dict(
	select=["Into the arena!", "Dance with me.", "Who bleeds first?"],
	walk=["Swift and deadly.", "Twirl, and strike.", "To the fight!"],
	attack=["Dance with me!", "Bleed for my delight!", "Let the games begin!"])
L["slave"] = dict(
	select=["Yes, master.", "Please, no more.", "What do you want?"],
	walk=["We go, we go.", "Yes, master.", "Don't hurt us."],
	attack=["We fight, we fight!", "For our lives!"],
	build=["We build, master.", "We work, we work.", "Please, it is almost done."])
L["necron"] = dict(
	select=["Awaiting directive.", "Command acknowledged.", "We are the Necrontyr.", "Online."],
	walk=["Relocating.", "Phase shift initiated.", "Obeying.", "Advancing."],
	attack=["Exterminate the living.", "The flesh is weak.", "Purge.", "Reap the living."],
	build=["Construct.", "Assembling.", "Matter reconstructed.", "Building."])
L["necron_lord"] = dict(
	select=["Kneel before your eternal master.", "The dynasty awakens.", "Speak, servant."],
	walk=["Rise, my legions.", "We reclaim what is ours.", "March."],
	attack=["Destroy them!", "The living will be erased.", "None escape the Necrontyr!"])
L["flayed"] = dict(
	select=["Flesh.", "We need flesh.", "Skin."],
	walk=["Hunting.", "Flesh, near.", "Follow the blood."],
	attack=["Flesh!", "Skin them!", "Their skin is ours!"])
L["ctan"] = dict(
	select=["I am the Void Dragon.", "Insects.", "Your stars will burn."],
	walk=["I move between stars.", "The galaxy is mine."],
	attack=["Burn.", "Your gods are nothing.", "Feed me."])
L["tau"] = dict(
	select=["For the Greater Good.", "Fire Caste ready.", "Shas'la reporting.", "Tau'va."],
	walk=["Repositioning.", "Kauyon. Patience.", "Moving to grid.", "Understood."],
	attack=["Mont'ka! Strike now!", "Fire at will!", "For the Greater Good!", "Engage!"])
L["tau_suit"] = dict(
	select=["Battlesuit online.", "Weapon systems ready.", "Shas'vre awaiting orders.", "For the Greater Good."],
	walk=["Jet pack engaged.", "Deploying.", "Moving to engagement zone."],
	attack=["Mont'ka!", "Firing all weapons!", "Target locked.", "Railgun charged!"])
L["drone"] = dict(
	select=["Drone online.", "Awaiting input.", "Ready."],
	walk=["Relocating.", "Following.", "Vector set."],
	attack=["Engaging.", "Target locked.", "Firing."],
	build=["Building module.", "Construction subroutine engaged.", "Assembling."])
L["kroot"] = dict(
	select=["Kroot hunt.", "Fresh meat?", "We follow the scent."],
	walk=["The hunt moves.", "Through the trees.", "We track."],
	attack=["Kroot hunt!", "Feast!", "Tear them!"])
L["vespid"] = dict(
	select=["We are the hive.", "Stingwing obeys.", "Speak, Tau."],
	walk=["We fly.", "The hive moves.", "Wings, ready."],
	attack=["Strike from the sky!", "Sting them!", "For the hive!"])

# --------------------------------------------------------------- vozes
# (o filtro vibrato do ffmpeg solta NaN em algumas falas e emudece o arquivo: não usar.)
# id: (falas, vozes do espeak, velocidade, tom, variação, efeitos, ganho)
# As vozes do espeak se alternam entre as falas (homens diferentes no mesmo
# pelotão). O tom e a variação vão de 0 a 100.
VOICES = {
	"guard_male": ("guard", ["en+m3", "en+m7", "en+m1", "en+Mr serious"], 175, 42, 60, RADIO, 1.0),
	"guard_female": ("guard", ["en+f2", "en+f4", "en+f1", "en+f5"], 175, 58, 60, RADIO, 1.0),
	"krieg": ("krieg", ["en+m2", "en+m6", "en+m4"], 150, 30, 20, MASK, 1.1),
	"ogryn": ("ogryn", ["en+m4", "en+m1"], 135, 20, 70, pitch(0.72, 0.95) + ",lowpass=f=4200", 1.0),
	"commissar": ("commissar", ["en+m7", "en+Mr serious"], 155, 32, 55, pitch(0.92) + "," + HALL, 1.0),
	"guard_crew": ("guard_crew", ["en+m3", "en+m1", "en+m6"], 180, 40, 55, RADIO + ",acrusher=bits=9:mix=0.2", 1.0),
	"knight": ("knight", ["en+m7"], 140, 25, 40, pitch(0.8) + "," + VOX + "," + HALL, 1.0),
	"marine": ("marine", ["en+m1", "en+m7", "en+m3", "en+Mr serious"], 150, 30, 40, pitch(0.85) + "," + VOX, 1.0),
	"marine_elite": ("marine_elite", ["en+m7", "en+m1"], 140, 25, 35, pitch(0.75) + "," + VOX + "," + HALL, 1.0),
	"dreadnought": ("dreadnought", ["en+m7"], 125, 20, 30, pitch(0.66) + "," + ring(38, 0.55) + "," + VOX + "," + HALL, 1.0),
	"marine_crew": ("marine_crew", ["en+m3", "en+m1"], 165, 35, 45, pitch(0.9) + "," + VOX + "," + RADIO, 1.0),
	"chaplain": ("chaplain", ["en+m7", "en+Mr serious"], 150, 28, 70, pitch(0.85) + "," + VOX + "," + HALL, 1.0),
	"librarian": ("librarian", ["en+m6", "en+m2"], 135, 35, 35, pitch(0.85) + "," + VOX + "," + CHORUS + ",aecho=0.8:0.6:110|220:0.3|0.18", 1.0),
	"sister": ("sister", ["en+f2", "en+f4", "en+f5", "en+f1"], 160, 55, 55, "highpass=f=180," + CHORUS + "," + HALL, 1.0),
	"kasrkin": ("kasrkin", ["en+m3", "en+m7", "en+f4", "en+m1"], 170, 36, 45, "highpass=f=250,lowpass=f=3800,acrusher=bits=10:mix=0.25,aecho=0.8:0.4:9|19:0.35|0.2", 1.0),
	"chaos": ("chaos", ["en+m7", "en+m2", "en+m1"], 145, 28, 40, double(0.85, 0.5) + "," + VOX + ",acrusher=bits=9:mix=0.3", 1.0),
	"berserker": ("berserker", ["en+croak", "en+m4"], 170, 25, 90, double(0.82, 0.55, 0.6) + ",acrusher=bits=7:mix=0.45,lowpass=f=5000", 1.0),
	"cultist": ("cultist", ["en+m5", "en+m6", "en+f3"], 150, 40, 70, "flanger=delay=3:depth=4:speed=0.4,aecho=0.8:0.4:30:0.25", 1.0),
	"daemon": ("daemon", ["en+m7", "en+Demonic"], 120, 15, 50, double(0.7, 0.42, 0.9) + "," + HALL + ",flanger=delay=5:depth=6:speed=0.2", 1.0),
	"ork": ("ork", ["en+croak", "en+m4", "en+m2"], 180, 22, 95, pitch(0.82) + ",acrusher=bits=8:mix=0.3,lowpass=f=5200", 1.15),
	"painboy": ("painboy", ["en+croak", "en+m3"], 175, 18, 90, pitch(0.74, 1.05) + ",acrusher=bits=8:mix=0.25,lowpass=f=5200," + HALL, 1.1),
	"ork_boss": ("ork_boss", ["en+croak", "en+m4"], 160, 12, 95, pitch(0.66, 0.95) + ",acrusher=bits=7:mix=0.35,lowpass=f=4800," + HALL, 1.15),
	"grot": ("grot", ["en+Tweaky", "en+m5", "en+croak"], 205, 75, 90, pitch(1.35) + ",acrusher=bits=9:mix=0.2", 1.0),
	"ork_machine": ("ork_machine", ["en+croak"], 170, 15, 95, pitch(0.7) + ",acrusher=bits=6:mix=0.4," + ring(30, 0.6) + ",lowpass=f=4500", 1.1),
	"eldar_male": ("eldar", ["en+m2", "en+m6", "en+m3"], 140, 52, 45, pitch(1.05) + "," + ETHER, 1.0),
	"eldar_female": ("eldar", ["en+f2", "en+f5", "en+f1"], 140, 62, 45, ETHER, 1.0),
	"banshee": ("banshee", ["en+f4", "en+f2"], 160, 70, 70, ETHER + ",flanger=delay=2:depth=3:speed=0.6", 1.0),
	"wraith": ("wraith", ["en+m6"], 115, 40, 20, pitch(0.72) + ",flanger=delay=6:depth=5:speed=0.15," + ETHER, 1.0),
	"dark_eldar_male": ("dark_eldar", ["en+m6", "en+m2", "en+m5"], 135, 55, 60, "flanger=delay=2:depth=3:speed=0.5,aecho=0.8:0.5:45:0.3,acrusher=bits=11:mix=0.2", 1.0),
	"dark_eldar_female": ("dark_eldar", ["en+f3", "en+f5", "en+f1"], 135, 62, 60, "flanger=delay=2:depth=3:speed=0.5,aecho=0.8:0.5:45:0.3,acrusher=bits=11:mix=0.2", 1.0),
	"wych": ("wych", ["en+f4", "en+f2"], 170, 68, 80, "flanger=delay=2:depth=3:speed=0.7,aecho=0.8:0.4:35:0.25", 1.0),
	"slave": ("slave", ["en+m5", "en+f3", "en+m2"], 120, 45, 60, "tremolo=f=6:d=0.3,lowpass=f=4500", 1.0),
	"necron": ("necron", ["en+robosoft", "en+klatt3", "en+robosoft4"], 135, 25, 0, ring(52) + ",acrusher=bits=6:mix=0.45,aecho=0.6:0.5:12|25:0.5|0.3,highpass=f=150", 1.2),
	"necron_lord": ("necron_lord", ["en+klatt3", "en+robosoft"], 120, 15, 10, pitch(0.75) + "," + ring(40, 0.35) + ",acrusher=bits=7:mix=0.35," + HALL, 1.15),
	"flayed": ("flayed", ["en+whisper", "en+whisperf"], 120, 30, 30, ring(70, 0.5) + ",acrusher=bits=6:mix=0.5,aecho=0.6:0.5:20:0.4", 1.4),
	"scarab": ("necron", ["en+robosoft2", "en+klatt4"], 190, 85, 0, pitch(1.4) + "," + ring(90) + ",acrusher=bits=5:mix=0.5", 1.0),
	"ctan": ("ctan", ["en+m7", "en+Demonic"], 105, 10, 30, double(0.6, 0.35, 1.0) + "," + ring(25, 0.6) + ",aecho=0.8:0.7:120|240:0.4|0.25", 1.0),
	"tau_male": ("tau", ["en-us+m2", "en-us+m3", "en-us+m1"], 155, 48, 35, "highpass=f=220,lowpass=f=6500,aecho=0.8:0.3:9:0.25", 1.0),
	"tau_female": ("tau", ["en-us+f2", "en-us+f1", "en-us+f4"], 155, 58, 35, "highpass=f=220,lowpass=f=6500,aecho=0.8:0.3:9:0.25", 1.0),
	"tau_suit": ("tau_suit", ["en-us+m2", "en-us+m7"], 150, 40, 30, pitch(0.9) + ",highpass=f=200,lowpass=f=5500,aecho=0.8:0.4:10|21:0.35|0.2,acrusher=bits=11:mix=0.2", 1.0),
	"drone": ("drone", ["en-us+robosoft3", "en-us+robosoft5"], 175, 80, 0, pitch(1.25) + "," + ring(120, 0.4) + ",acrusher=bits=7:mix=0.35", 1.0),
	"kroot": ("kroot", ["en+croak", "en+m4"], 150, 50, 95, pitch(0.95) + ",afreqshift=shift=-120,aecho=0.8:0.4:25:0.3", 1.2),
	"vespid": ("vespid", ["en+m5", "en+robosoft"], 120, 60, 40, pitch(1.2) + ",tremolo=f=38:d=0.6,flanger=delay=1:depth=2:speed=8,highpass=f=300", 1.2),
}

# Grupo de sons: os mesmos parâmetros das vozes do jogo base.
GROUP = '''<?xml version="1.0" encoding="utf-8" standalone="no" ?>
<!-- Gerado por tools/audio/gen_voices.py -->
<SoundGroup>
	<Gain>%s</Gain>
	<Priority>100</Priority>
	<ConeGain>1</ConeGain>
	<Looping>0</Looping>
	<RandOrder>1</RandOrder>
	<Distanceless>1</Distanceless>
	<RandGain>1</RandGain>
	<RandPitch>0</RandPitch>
	<Threshold>1</Threshold>
	<Path>audio/voice/w40k/%s</Path>
%s</SoundGroup>
'''


class Speaker:
	"""libespeak-ng em modo síncrono: devolve as amostras de cada fala."""

	def __init__(self):
		self.lib = ctypes.CDLL("libespeak-ng.so.1")
		self.buf = array.array("h")
		proto = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
		self.callback = proto(self.collect)
		self.rate = self.lib.espeak_Initialize(2, 0, None, 0)
		if self.rate <= 0:
			sys.exit("libespeak-ng não iniciou")
		self.lib.espeak_SetSynthCallback(self.callback)

	def collect(self, wav, n, events):
		if wav and n > 0:
			self.buf.extend(wav[:n])
		return 0

	def say(self, voice, text, speed, tone, spread, path):
		if text.startswith("la:"):
			# Alto gótico: a mesma variante de voz com a pronúncia latina.
			voice, text = "la+" + voice.split("+", 1)[1], text[3:]
		del self.buf[:]
		if self.lib.espeak_SetVoiceByName(voice.encode()) != 0:
			sys.exit("voz do espeak não encontrada: " + voice)
		for param, value in ((1, speed), (3, tone), (4, spread)):
			self.lib.espeak_SetParameter(param, value, 0)
		data = text.encode("utf-8")
		self.lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None)
		self.lib.espeak_Synchronize()
		with wave.open(path, "wb") as w:
			w.setnchannels(1)
			w.setsampwidth(2)
			w.setframerate(self.rate)
			w.writeframes(self.buf.tobytes())


def render(src, fx, gain, dst):
	# Silêncio no fim para o eco não cortar; volume igualado entre as vozes.
	chain = "apad=pad_dur=0.35,%s,loudnorm=I=-15:TP=-1.5:LRA=7,volume=%s,alimiter=limit=0.9:level=disabled,silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-55dB,aresample=44100" % (fx, gain)
	subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-af", chain, "-ac", "1",
		"-c:a", "libvorbis", "-q:a", "4", dst], check=True)


def main():
	only = sys.argv[1:] or list(VOICES)
	speaker = Speaker()
	total = 0
	with tempfile.TemporaryDirectory() as tmp:
		for vid in only:
			lines, voices, speed, tone, spread, fx, gain = VOICES[vid]
			folder = os.path.join(OUT, vid)
			os.makedirs(folder, exist_ok=True)
			for old in glob.glob(os.path.join(folder, "*.ogg")) + glob.glob(os.path.join(folder, "*.xml")):
				os.remove(old)
			rnd = random.Random(vid)
			k = 0
			for group, texts in L[lines].items():
				names = []
				for i, text in enumerate(texts, 1):
					voice = voices[k % len(voices)]
					k += 1
					raw = os.path.join(tmp, "raw.wav")
					# Pequena variação de velocidade e tom entre as falas.
					speaker.say(voice, text, speed + rnd.randint(-8, 8), max(0, min(100, tone + rnd.randint(-5, 5))), spread, raw)
					name = "%s_%d.ogg" % (group, i)
					render(raw, fx, gain, os.path.join(folder, name))
					names.append(name)
				with open(os.path.join(folder, group + ".xml"), "w", encoding="utf-8") as f:
					f.write(GROUP % (1, vid, "".join("\t<Sound>%s</Sound>\n" % n for n in names)))
				total += len(names)
			print(vid, k)
	print("falas gravadas:", total)


if __name__ == "__main__":
	main()
