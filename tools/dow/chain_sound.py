"""Som de motosserra: decide se o golpe corpo a corpo de uma unidade usa (ou
mostra na mão) uma arma de corrente. Usado por gen_dow.py e
tools/fps/gen_content.py; o som vem de tools/fps/make_sounds.py (chainsword).

Rodado direto, põe o grupo nos templates que já existem, sem regerar nada:
    python3 tools/dow/chain_sound.py
"""
import glob
import os
import re

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
GROUP = "attack/weapon/w40k/chainsword.xml"
# Pelo nome do ataque: espada-serra, machado-serra, garras-serra, serras...
NAME = re.compile(r"\bserras?\b|eviscerador", re.I)
# Pelo actor: a arma na mão direita, ou a que ele saca no corpo a corpo
# (biped/attack_melee_chainsword*.xml).
ACTOR = re.compile(r'attack_melee_chainsword|actor="props/units/weapons/[^"]*(?:chainsword|chainaxe|eviscerator)[^"]*"')


def is_chain(name, actor):
	if NAME.search(name or ""):
		return True
	path = os.path.join(MOD, "art/actors", actor or "")
	if not os.path.isfile(path):
		return False
	return bool(ACTOR.search(re.sub(r"<!--.*?-->", "", open(path, encoding="utf-8").read(), flags=re.S)))


def main():
	done = 0
	for path in sorted(glob.glob(os.path.join(MOD, "simulation/templates/units/**/*.xml"), recursive=True)):
		text = open(path, encoding="utf-8", newline="").read()
		melee = re.search(r"<Melee>\s*<AttackName[^>]*>([^<]*)<", text)
		actor = re.search(r"<Actor>([^<]+)</Actor>", text)
		if not melee or not actor or "</SoundGroups>" not in text or not is_chain(melee[1], actor[1]):
			continue
		new = re.sub(r"[ \t]*<attack_melee>[^<]*</attack_melee>\n", "", text)
		new = re.sub(r"([ \t]*)</SoundGroups>", lambda m: "%s  <attack_melee>%s</attack_melee>\n%s</SoundGroups>" % (m[1], GROUP, m[1]), new, count=1)
		if new != text:
			open(path, "w", encoding="utf-8", newline="").write(new)
			done += 1
	print("templates com som de motosserra alterados:", done)


if __name__ == "__main__":
	main()
