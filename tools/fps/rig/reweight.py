#!/usr/bin/env python3
"""Refaz os pesos (e as juntas) de malhas bípedes prontas do mod, sem o arquivo
de origem: lê e regrava art/meshes/skeletal/<civ>/<nome>.dae.

rig_infantry.py copia os pesos do corpo do jogo pelo ponto mais próximo; em
modelos com asas, mochila, ombreiras e saiotes isso liga as peças ao osso errado
(a asa e os escapamentos da mochila iam com o braço e viravam pranchas). Aqui
cada vértice ganha uma região pela posição na pose T (REGIONS, primeira que
servir) e cada região um osso:
  rígida   a peça inteira com um osso só (asa, mochila, ombreira, capacete);
  macia    o peso se espalha para as regiões vizinhas (cotovelo, cintura, joelho);
  pano     do peito (em cima) ao quadril (embaixo), sem seguir as pernas.
Regiões de HARD que só se encostam são separadas: o triângulo que as emendava
fica inteiro com uma delas e o corte é tampado dos dois lados. JOINTS põe ombro, cotovelo, pulso, coxa, joelho e
tornozelo no lugar certo do modelo (o osso gira junto).

Coordenadas em frações da caixa do modelo: a = distância do meio (0 a 0,5),
y 0 = frente a 1 = costas, z 0 = pés a 1 = topo; s = +1 lado esquerdo, -1 direito.

"parts" dá a região de peças soltas inteiras (ombreira, mochila) pela caixa onde
cabem; "whole" trata toda peça solta como rígida, com a região do centro dela.

Depois rode tools/animation/retarget_actors.py com os actors da malha e, se ela
estiver em tools/fps/hidden_meshes.json, tools/fps/hidden_meshes.py. Rode
sempre na malha de rig_infantry.py (a do git antes desta ferramenta), não na já
refeita: as tampas se repetiriam. No fim, close_faces.py.
Uso (na pasta do mod):  python3 tools/fps/rig/reweight.py [malha ...]
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

MOD = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
NS = "http://www.collada.org/2005/11/COLLADASchema"
Q = "{%s}" % NS
PAD_ARM = 0.5       # quanto do giro do braço a ombreira acompanha
SMOOTH = 5          # passadas que espalham o peso das regiões macias

ARM = ("shoulder", "arm", "forearm", "hand", "finger")
LEG = ("thigh", "leg", "foot")
SIDED = set(ARM + LEG + ("pad",))
BONE = {"pad": "shoulder", "wing": "chest", "pack": "chest", "helm": "head", "fauld": "hip"}
RIGID = {"pad", "wing", "pack", "helm", "fauld", "robe"}
# Regiões que só se encostam (a perna esquerda com a direita também).
HARD = [({"wing", "pack", "robe"}, set(ARM)), ({"fauld", "robe"}, set(LEG)), ({"helm"}, {"pad", "pack", "arm"}), ({"pack"}, {"pad"}), ({"wing"}, {"helm"}),
	({"robe", "fauld"}, {"pad", "arm", "forearm", "hand"})]


def torso(a, y, z, s, hip, spine, spine1):
	return [("hip", z < hip), ("spine", z < spine), ("spine1", z < spine1), ("chest", z < 9)]


def nurgle(a, y, z, s):
	leg = (y > 0.27) & (y < 0.66) & (a > 0.07) & (a < np.where(z < 0.2, 0.3, 0.215))
	return [("wing", (a > 0.1) & (((y > 0.70) & (z > 0.6)) | ((z > 0.80) & (y > 0.40)) | (z > 0.88))),
		("pad", (s > 0) & (a > 0.075) & (a < 0.27) & (z > 0.675) & (y < 0.64)),
		("helm", ((a < 0.085) & (z > 0.785)) | ((y < 0.34) & (z > 0.68) & (a < 0.075)) | ((y < 0.1) & (z > 0.62) & (a < 0.05))),
		("finger", a > 0.445), ("hand", a > 0.39), ("forearm", a > 0.29), ("arm", (a > 0.16) & (z > 0.53)), ("shoulder", (a > 0.09) & (z > 0.68)),
		("foot", (z < 0.09) & (a > 0.08) & (y < 0.68)), ("leg", leg & (z < 0.235)), ("thigh", leg & (z < 0.40)), ("fauld", z < 0.36)] + torso(a, y, z, s, 0.5, 0.56, 0.62)


def daemon_prince(a, y, z, s):
	return [("wing", (y > 0.385) & (a > 0.05) & (z > 0.3)),
		("helm", ((a < 0.055) & (z > 0.73)) | ((a < 0.05) & (y < 0.2) & (z > 0.68)) | ((a < 0.085) & (z > 0.8))),
		("pad", (a > 0.085) & (a < 0.185) & (z > 0.665)),
		("finger", a > 0.31), ("hand", a > 0.265), ("forearm", a > 0.19), ("arm", (a > 0.1) & (z > 0.53)),
		("fauld", (a < 0.04) & (z < 0.46) & ((y < 0.1) | (y > 0.3))),
		("foot", z < 0.06), ("leg", z < 0.265), ("thigh", (z < 0.46) & (a > 0.02))] + torso(a, y, z, s, 0.52, 0.56, 0.6)


def plague_marine(a, y, z, s):
	pad = (a > 0.115) & (a < 0.275) & (z > 0.69 + (a - 0.12) * 0.75)
	return [("pack", (y > 0.69) & (z > 0.575) & ((a < 0.125) | ((z > 0.87) & (a < 0.15)))),
		("helm", ((a < 0.075) & (z > 0.74) & (y < 0.5)) | ((z > 0.8) & (a < 0.14) & (y < 0.24)) | ((z > 0.91) & (y < 0.5))),
		("pad", pad | ((a > 0.14) & (a < 0.2) & (z < 0.66) & (z > 0.62 - (a - 0.12) * 1.2))),
		("finger", a > 0.42), ("hand", a > 0.375), ("forearm", a > 0.262), ("arm", (a > 0.125) & (z > 0.6)),
		("fauld", ((a < 0.045) & (z < 0.5) & (z > 0.265)) | ((a > 0.125) & (z > 0.4) & (z < 0.6)) | ((y > 0.68) & (z > 0.38) & (z < 0.6))),
		("foot", (z < 0.06) | ((z < 0.1) & (y < 0.33))), ("leg", (z < 0.27) | ((z < 0.37) & (y < 0.36))), ("thigh", z < 0.47)] + torso(a, y, z, s, 0.56, 0.6, 0.64)


def blightlord(a, y, z, s):
	return [("pack", (y > 0.6) & (z > 0.6) & ((a < 0.115) | ((z > 0.87) & (a < 0.17)))),
		("helm", (a < 0.075) & (z > 0.84) & (y < 0.6)),
		("pad", (a > 0.105) & (a < 0.255) & (z > 0.72 + (a - 0.11) * 0.6)),
		("finger", a > 0.42), ("hand", a > 0.375), ("forearm", a > 0.255), ("arm", (a > 0.115) & (z > 0.65)),
		("fauld", ((a < 0.05) & (z < 0.52) & (z > 0.3) & ((y < 0.25) | (y > 0.5))) | ((a > 0.105) & (z > 0.45) & (z < 0.6)) | ((y > 0.58) & (z > 0.45) & (z < 0.6))),
		("foot", (z < 0.06) | ((z < 0.11) & (y < 0.3))), ("leg", (z < 0.29) | ((z < 0.37) & (y < 0.3))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.58, 0.62, 0.66)


def deathshroud(a, y, z, s):
	return [("pack", (y > 0.68) & (z > 0.66) & ((a < 0.11) | ((z > 0.9) & (a < 0.13)))),
		("helm", (z > 0.83) & (y < 0.66) & (a < 0.02 + (1 - z) * 0.7)),
		("pad", (a > 0.11) & (a < 0.25) & (z > 0.74 + (a - 0.115) * 0.6)),
		("finger", a > 0.42), ("hand", a > 0.375), ("forearm", a > 0.25), ("arm", (a > 0.13) & (z > 0.68)),
		("robe", ((a > 0.11) & (z < 0.74) & (z > 0.52)) | ((a > 0.17) & (z > 0.33)) | ((y > 0.67) & (z < 0.68)) | ((y > 0.6) & (z < 0.68) & (z > 0.3)) | ((a < 0.03) & (z < 0.5)) | ((a < 0.05) & (z < 0.5) & (z > 0.3))),
		("foot", (z < 0.06) | ((z < 0.12) & (y < 0.2))), ("leg", (z < 0.29) | ((z < 0.37) & (y < 0.25))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.58, 0.63, 0.68)


def chaos_marine(a, y, z, s):
	return [("helm", ((z > 0.835) & (a < 0.135) & (y < 0.56)) | ((a < 0.055) & (z > 0.78) & (y < 0.3))),
		("finger", a > 0.44), ("hand", a > 0.395), ("forearm", a > 0.25), ("arm", (a > 0.125) & (z > 0.62)),
		("fauld", ((a < 0.045) & (z < 0.52) & (z > 0.3)) | ((a < 0.07) & (y > 0.5) & (z < 0.52) & (z > 0.36))),
		("foot", (z < 0.055) | ((z < 0.115) & (y < 0.3))), ("leg", (z < 0.285) | ((z < 0.37) & (y < 0.25))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.53, 0.58, 0.63)


def chaos_terminator(a, y, z, s):
	pad = (a > 0.115) & (a < 0.285) & (z > 0.58) & ((z > 0.785) | (y < 0.47) | (y > 0.75))
	return [("helm", ((y < 0.31) & (z > 0.64) & (a < 0.17)) | ((y < 0.4) & (z > 0.74) & (a < 0.13)) | ((a < 0.085) & (z > 0.8) & (y < 0.47))), ("pad", pad),
		("finger", a > 0.43), ("hand", a > 0.385), ("forearm", a > 0.26), ("arm", (a > 0.125) & (z > 0.6)), ("pack", (a < 0.125) & (y > 0.47) & (z > 0.63)),
		("fauld", ((a < 0.055) & (z < 0.52)) | ((a > 0.125) & (z > 0.44) & (z < 0.6)) | ((a < 0.09) & (y > 0.79) & (z < 0.52))),
		("foot", (z < 0.06) | ((z < 0.12) & (y < 0.42))), ("leg", (z < 0.29) | ((z < 0.36) & (y < 0.5))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.56, 0.6, 0.64)


def cataphractii(a, y, z, s):
	# as lâminas penduradas em volta do braço vão com a ombreira
	pad = (a > 0.1) & ((z > 0.78) | ((z > 0.69) & ((y < 0.38) | (y > 0.62))) | ((z > 0.74) & (a > 0.27)))
	return [("helm", (a < 0.06) & (z > 0.86) & (y < 0.47)), ("pad", pad), ("finger", a > 0.445), ("hand", a > 0.4),
		("forearm", (a > 0.24) & (z < 0.74)), ("arm", (a > 0.14) & (z > 0.64)),
		("fauld", (a < 0.04) & (z < 0.56)), ("foot", z < 0.06), ("leg", z < 0.3), ("thigh", (z < 0.5) & (a > 0.03))] + torso(a, y, z, s, 0.57, 0.62, 0.66)


def marine(a, y, z, s):
	return [("helm", (a < 0.075) & (z > 0.87) & (y < 0.62)),
		("finger", a > 0.43), ("hand", a > 0.385), ("forearm", a > 0.25), ("arm", (a > 0.125) & (z > 0.68)),
		("fauld", ((a < 0.1) & (y > 0.62) & (z < 0.62)) | ((a < 0.03) & (z < 0.6) & (z > 0.3))),
		("foot", (z < 0.055) | ((z < 0.115) & (y < 0.3))), ("leg", (z < 0.29) | ((z < 0.37) & (y < 0.25))), ("thigh", z < 0.55)] + torso(a, y, z, s, 0.6, 0.65, 0.69)


def berzerker(a, y, z, s):
	return [("helm", ((z > 0.82) & (a < 0.135) & (y < 0.72)) | ((a < 0.06) & (z > 0.75) & (y < 0.45))), ("pack", (y > 0.7) & (a < 0.145) & (z > 0.52)),
		("hand", a > 0.395), ("forearm", a > 0.235), ("arm", (a > 0.125) & (z > 0.6)),
		("fauld", ((a < 0.05) & (z < 0.5) & (z > 0.34)) | ((a < 0.07) & (y > 0.55) & (z < 0.5) & (z > 0.34))),
		("foot", (z < 0.055) | ((z < 0.115) & (y < 0.35))), ("leg", (z < 0.27) | ((z < 0.34) & (y < 0.3))), ("thigh", z < 0.49)] + torso(a, y, z, s, 0.52, 0.57, 0.62)


def red_berzerker(a, y, z, s):
	pipes = ((y > 0.56) & (z > 0.6)) | ((z > 0.845) & (y > 0.25) & (a > 0.065)) | ((z > 0.84) & (y > 0.33))
	return [("pack", pipes), ("helm", ((a < 0.065) & (z > 0.74) & (y < 0.33)) | ((a < 0.08) & (z > 0.9) & (y < 0.33))),
		("finger", a > 0.44), ("hand", a > 0.4), ("forearm", a > 0.255), ("arm", (a > 0.12) & (z > 0.62)),
		("fauld", ((a < 0.045) & (z < 0.52) & (z > 0.32)) | ((a < 0.1) & (y > 0.5) & (z < 0.54) & (z > 0.32))),
		("foot", (z < 0.055) | ((z < 0.11) & (y < 0.22))), ("leg", (z < 0.28) | ((z < 0.35) & (y < 0.2))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.53, 0.58, 0.63)


def rubric(a, y, z, s):
	return [("helm", ((a < 0.115) & (z > 0.855)) | ((a < 0.075) & (z > 0.7) & (y < 0.56)) | ((a < 0.1) & (y > 0.53) & (y < 0.74) & (z > 0.8))),
		("pack", ((y > 0.64) & (z > 0.54) & (a < 0.13)) | ((z > 0.745) & (a > 0.1) & (y > 0.5))),
		("pad", (a > 0.105) & (a < 0.255) & (z > 0.735 - (a - 0.1) * 0.35)),
		("finger", a > 0.45), ("hand", a > 0.4), ("forearm", a > 0.245), ("arm", (a > 0.115) & (z > 0.55)),
		("fauld", ((a < 0.085) & (y < 0.18) & (z < 0.5)) | ((a < 0.06) & (z < 0.5) & (z > 0.35)) | ((a < 0.08) & (y > 0.6) & (z < 0.5) & (z > 0.37))),
		("foot", (z < 0.06) | ((z < 0.11) & (y < 0.35))), ("leg", (z < 0.27) | ((z < 0.35) & (y < 0.3))), ("thigh", z < 0.475)] + torso(a, y, z, s, 0.5, 0.55, 0.6)


def noise_marine(a, y, z, s):
	return [("helm", ((a < 0.05) & (z > 0.77) & (y < 0.42)) | ((a < 0.045) & (z > 0.89) & (y < 0.58))),
		("pack", ((y > 0.58) & (z > 0.46) & (a < 0.145)) | ((z > 0.785) & (y > 0.54))),
		("pad", (a > 0.1) & (a < 0.265) & (y < 0.6) & (z > 0.745 - (a - 0.1) * 0.25)),
		("finger", a > 0.455), ("hand", a > 0.41), ("forearm", a > 0.265), ("arm", (a > 0.12) & (z > 0.58)),
		("fauld", (a < 0.058) & (z < 0.5)),
		("foot", (z < 0.055) | ((z < 0.11) & (y < 0.25))), ("leg", (z < 0.28) | ((z < 0.35) & (y < 0.22))), ("thigh", z < 0.5)] + torso(a, y, z, s, 0.52, 0.58, 0.64)


# osso: (a, y, z) da cabeça do osso, dos dois lados
MESHES = {
	"chaos/dg_daemon_prince_t": dict(regions=nurgle, joints=dict(arm=(0.165, 0.48, 0.69), forearm=(0.29, 0.5, 0.625), hand=(0.385, 0.5, 0.605),
		thigh=(0.115, 0.46, 0.42), leg=(0.155, 0.46, 0.235), foot=(0.165, 0.55, 0.05))),
	"chaos/chaos_daemon_prince_t": dict(regions=daemon_prince, drop=0.05, joints=dict(arm=(0.115, 0.21, 0.655), forearm=(0.19, 0.19, 0.61), hand=(0.262, 0.16, 0.605),
		thigh=(0.07, 0.2, 0.47), leg=(0.095, 0.22, 0.26), foot=(0.105, 0.28, 0.05))),
	"chaos/dg_plague_marine_t": dict(regions=plague_marine, joints=dict(arm=(0.165, 0.49, 0.77), forearm=(0.262, 0.49, 0.75), hand=(0.375, 0.48, 0.71),
		thigh=(0.085, 0.45, 0.5), leg=(0.11, 0.45, 0.3), foot=(0.125, 0.55, 0.06))),
	"chaos/dg_blightlord_t": dict(regions=blightlord, joints=dict(arm=(0.17, 0.43, 0.80), forearm=(0.255, 0.41, 0.775), hand=(0.372, 0.39, 0.752),
		thigh=(0.085, 0.38, 0.52), leg=(0.11, 0.38, 0.31), foot=(0.125, 0.48, 0.06))),
	"chaos/dg_deathshroud_t": dict(regions=deathshroud, joints=dict(arm=(0.17, 0.5, 0.815), forearm=(0.25, 0.49, 0.785), hand=(0.375, 0.47, 0.765),
		thigh=(0.08, 0.44, 0.53), leg=(0.115, 0.42, 0.31), foot=(0.12, 0.5, 0.06))),
	"chaos/chaos_marine_t": dict(regions=chaos_marine, level=True, parts=[("pack", (0, 0.24, 0.5, 1, 0.53, 1)), ("pad", (0.06, 0.27, 0, 0.72, 0.63, 0.88)), ("fauld", (0.06, 0.19, 0.1, 0.6, 0.39, 0.56))],
		joints=dict(arm=(0.15, 0.36, 0.755), forearm=(0.25, 0.35, 0.735), hand=(0.395, 0.33, 0.725),
		thigh=(0.08, 0.36, 0.53), leg=(0.1, 0.36, 0.3), foot=(0.125, 0.45, 0.06))),
	"chaos/chaos_terminator_t": dict(regions=chaos_terminator, level=True, joints=dict(arm=(0.13, 0.6, 0.8), forearm=(0.265, 0.61, 0.735), hand=(0.385, 0.59, 0.7),
		thigh=(0.085, 0.6, 0.53), leg=(0.1, 0.6, 0.31), foot=(0.115, 0.68, 0.06))),
	"marines/cataphractii_terminator": dict(regions=cataphractii, level=True, pad_arm=0.3, whole=True, joints=dict(arm=(0.19, 0.5, 0.85), forearm=(0.265, 0.5, 0.735), hand=(0.4, 0.49, 0.61),
		thigh=(0.085, 0.48, 0.55), leg=(0.085, 0.5, 0.31), foot=(0.11, 0.62, 0.05))),
	"marines/marines_marine_t": dict(regions=marine, level=True, parts=[("pad", (0.06, 0.27, 0.15, 1, 0.7, 0.96)), ("fauld", (0, 0.16, 0, 0.75, 0.1, 0.66))],
		joints=dict(arm=(0.16, 0.5, 0.8), forearm=(0.245, 0.52, 0.752), hand=(0.385, 0.53, 0.748),
		thigh=(0.09, 0.42, 0.56), leg=(0.115, 0.42, 0.32), foot=(0.13, 0.55, 0.06))),
	"chaos/chaos_berzerker_t": dict(regions=berzerker, level=True, parts=[("pad", (0.06, 0.3, 0, 0.9, 0.59, 0.84))],
		joints=dict(arm=(0.15, 0.45, 0.72), forearm=(0.235, 0.43, 0.675), hand=(0.395, 0.42, 0.665),
		thigh=(0.085, 0.42, 0.5), leg=(0.11, 0.42, 0.28), foot=(0.135, 0.55, 0.055))),
	"chaos/we_berzerker_t": dict(regions=red_berzerker, level=True, joints=dict(arm=(0.125, 0.4, 0.765), forearm=(0.255, 0.42, 0.735), hand=(0.4, 0.42, 0.72),
		thigh=(0.065, 0.34, 0.51), leg=(0.085, 0.34, 0.29), foot=(0.1, 0.42, 0.055))),
	"chaos/ts_rubric2_t": dict(regions=rubric, level=True, pad_arm=0, joints=dict(arm=(0.155, 0.516, 0.65), forearm=(0.25, 0.516, 0.635), hand=(0.4, 0.516, 0.632),
		thigh=(0.08, 0.45, 0.49), leg=(0.105, 0.45, 0.28), foot=(0.13, 0.55, 0.055))),
	"chaos/ec_noise_marine2_t": dict(regions=noise_marine, level=True, pad_arm=0, joints=dict(arm=(0.16, 0.35, 0.67), forearm=(0.265, 0.33, 0.655), hand=(0.41, 0.31, 0.65),
		thigh=(0.085, 0.33, 0.52), leg=(0.115, 0.33, 0.29), foot=(0.13, 0.42, 0.055))),
}


def turn(a, b):
	"""Menor rotação que leva a direção a à direção b."""
	a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
	v, c = np.cross(a, b), float(a @ b)
	k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
	return np.eye(3) + k + k @ k / (1 + c)


def move_joints(root, skin, joints, lo, size, level=False):
	"""Leva as juntas dos braços e pernas aos pontos do modelo: cada osso gira o
	mínimo para apontar para a junta seguinte; os filhos vão junto. level: a
	clavícula não gira (com o braço mais baixo que no corpo do jogo ela erguia
	a ombreira até a cabeça)."""
	parent, world, node = {}, {}, {}

	def walk(n, up, name):
		m = np.array(n.find(Q + "matrix").text.split(), float).reshape(4, 4)
		sid = n.get("sid") or n.get("name")
		parent[sid], world[sid], node[sid] = name, up @ m, n
		for c in n.findall(Q + "node"):
			walk(c, world[sid], sid)
	top = next(n for n in root.iter(Q + "node") if n.get("id") == "Biped")
	walk(top, np.eye(4), None)
	new = {}
	for side, s in (("L", 1.0), ("R", -1.0)):
		at = {k: lo + size * np.array([0.5 + s * a, y, z]) for k, (a, y, z) in joints.items()}
		for chain in (("shoulder", "arm", "forearm", "hand"), ("thigh", "leg", "foot")):
			turned = np.eye(3)
			for i, k in enumerate(chain):
				old = world[k + "_" + side]
				m = old.copy()
				m[:3, 3] = at.get(k, old[:3, 3])
				if i + 1 < len(chain):
					tip = chain[i + 1]
					turned = turn(world[tip + "_" + side][:3, 3] - old[:3, 3], at[tip] - m[:3, 3])
				if k != "foot" and not (level and k == "shoulder"):  # a mão segue o antebraço; o pé continua plano
					m[:3, :3] = turned @ old[:3, :3]
				new[k + "_" + side] = m
	for k in world:  # pais antes dos filhos
		if k not in new:
			p = parent[k]
			new[k] = new[p] @ np.linalg.inv(world[p]) @ world[k] if p else world[k]
	for k, n in node.items():
		local = (np.linalg.inv(new[parent[k]]) if parent[k] else np.eye(4)) @ new[k]
		n.find(Q + "matrix").text = " ".join("%.7g" % v for v in local.ravel())
	names = next(skin.iter(Q + "Name_array")).text.split()
	arr = next(a for a in skin.iter(Q + "float_array") if "bind_poses" in a.get("id"))
	arr.text = " ".join("%.7g" % v for n in names for v in np.linalg.inv(new[n]).ravel())
	return names


def welded(pos, tris):
	"""Índice único dos vértices repetidos e as peças ligadas da malha."""
	size = (pos.max(0) - pos.min(0)).max()
	_, one = np.unique(np.round(pos / (size * 1e-4)).astype(int), axis=0, return_inverse=True)
	one = one.ravel()
	label = np.arange(one.max() + 1)
	t = one[tris]
	while True:
		low = label[t].min(1)
		before = label.copy()
		for i in range(3):
			np.minimum.at(label, t[:, i], low)
		if (label == before).all():
			return one, label[one]


def tidy(region, side, tris, one):
	"""Lascas: um pedaço pequeno de uma região, longe do resto dela, passa para
	a região que o cerca (senão fica flutuando quando as peças se afastam)."""
	t = one[tris]
	e = np.unique(np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0)
	tags = np.empty(one.max() + 1, dtype=object)
	for i, k in enumerate(one):
		tags[k] = (region[i], side[i])
	for _ in range(6):
		same = np.array([tags[a] == tags[b] for a, b in e])
		label = np.arange(len(tags))
		while True:
			before = label.copy()
			low = label[e[same]].min(1)
			for i in range(2):
				np.minimum.at(label, e[same][:, i], low)
			if (label == before).all():
				break
		n = np.bincount(label, minlength=len(tags))
		best = {}
		for k in np.unique(label):
			best[tags[k]] = max(best.get(tags[k], 0), n[k])
		around = {}
		for a, b in e[~same]:
			for i, j in ((a, b), (b, a)):
				if n[label[i]] < 0.34 * best[tags[i]] and n[label[i]] < 0.02 * len(tags):
					c = around.setdefault(label[i], {})
					c[tags[j]] = c.get(tags[j], 0) + 1
		if not around:
			break
		new = {k: max(c, key=c.get) for k, c in around.items()}
		for i in range(len(tags)):
			if label[i] in new:
				tags[i] = new[label[i]]
	for i, k in enumerate(one):
		region[i], side[i] = tags[k]


def hard(p, q):
	(ra, sa), (rb, sb) = p, q
	if sa and sb and sa != sb and ra in LEG and rb in LEG:
		return True
	return any((ra in x and rb in y) or (rb in x and ra in y) for x, y in HARD)


def dark_corner(root, tri, idx, name):
	"""(coluna, índice) da coordenada de textura de um ponto escuro do modelo:
	a cor das tampas, que mostram o interior da armadura."""
	from PIL import Image
	with Image.open(os.path.join(MOD, "art", "textures", "skins", "skeletal", name + ".png")) as picture:
		light = np.asarray(picture.convert("RGB"), float).max(2)  # cinza antes de cor escura
	inp = next(i for i in tri.findall(Q + "input") if i.get("semantic") == "TEXCOORD")
	src = next(x for x in root.iter(Q + "source") if x.get("id") == inp.get("source")[1:])
	col = int(inp.get("offset"))
	which = np.unique(idx[:, :, col])
	uv = np.array(src.find(Q + "float_array").text.split(), float).reshape(-1, int(src.find(".//" + Q + "accessor").get("stride")))[which] % 1
	h, l = light.shape
	value = light[((1 - uv[:, 1]) * (h - 1)).astype(int), (uv[:, 0] * (l - 1)).astype(int)]
	return col, which[np.argsort(value)[len(value) // 10]]


def caps(pos, w, idx, whole, dark):
	"""Tampa os cortes: onde dois triângulos vizinhos (whole: índices antes do
	corte) foram com ossos diferentes, cada lado ganha um leque até o meio do
	corte, com a cor escura do interior (dark). Sem isso se via o chão através da armadura quando
	a ombreira se afastava. Devolve os vértices, pesos e triângulos a mais."""
	one, _ = welded(pos, idx[:, :, 0])
	by = {}
	for t, tr in enumerate(whole):
		for i in range(3):
			a, b = one[tr[i]], one[tr[(i + 1) % 3]]
			by.setdefault((min(a, b), max(a, b)), []).append((t, i))

	def at(t, i, k):
		"""Linha do canto do triângulo t, aresta i, que cai no vértice soldado k."""
		for j in (i, (i + 1) % 3):
			if one[idx[t, j, 0]] == k:
				return idx[t, j]
	torn = []
	for (a, b), users in by.items():
		if a == b or len(users) < 2:
			continue
		for t, i in users:
			mine = at(t, i, a), at(t, i, b)
			if all(np.abs(w[at(u, j, a)[0]] - w[mine[0][0]]).sum() + np.abs(w[at(u, j, b)[0]] - w[mine[1][0]]).sum() > 1 for u, j in users if u != t):
				torn.append(mine)
	group = list(range(len(torn)))

	def top(i):
		while group[i] != i:
			i = group[i]
		return i
	ends = {}
	for i, e in enumerate(torn):
		for row in e:
			for j, v in ends.setdefault(one[row[0]], []):
				if np.abs(w[v] - w[row[0]]).sum() < 0.5:
					group[top(i)] = top(j)
			ends[one[row[0]]].append((i, row[0]))
	loops = {}
	for i, e in enumerate(torn):
		loops.setdefault(top(i), []).append(e)
	new_pos, new_w, new = [], [], []
	for loop in loops.values():
		if len(loop) < 3:
			continue
		v = np.array([row[0] for e in loop for row in e])
		mean = w[v].mean(0)
		mean[np.argsort(-mean)[4:]] = 0
		mid = len(pos) + len(new_pos)
		new_pos.append(pos[v].mean(0))
		new_w.append(mean / mean.sum())
		for a, b in loop:
			a, b, c = a.copy(), b.copy(), a.copy()
			c[0] = mid
			for row in (a, b, c):
				row[dark[0]] = dark[1]
			new += [(a, b, c), (b, a, c)]
	return new_pos, new_w, new


def rebuild(name, cfg):
	path = os.path.join(MOD, "art", "meshes", "skeletal", name + ".dae")
	ET.register_namespace("", NS)
	tree = ET.parse(path)
	root = tree.getroot()
	skin = next(root.iter(Q + "skin"))
	parr = next(a for a in root.iter(Q + "float_array") if "positions-array" in a.get("id"))
	pos = np.array(parr.text.split(), float).reshape(-1, 3)
	tri = next(root.iter(Q + "triangles"))
	width = 1 + max(int(i.get("offset")) for i in tri.findall(Q + "input"))
	idx = np.array(tri.find(Q + "p").text.split(), int).reshape(-1, 3, width)
	lo, size = pos.min(0), pos.max(0) - pos.min(0)

	# lascas soltas no ar (pontas de asa e de pano sem o que as ligava)
	dropped = 0
	if cfg.get("drop"):
		_, part = welded(pos, idx[:, :, 0])
		for p in np.unique(part):
			me = part == p
			if me.sum() > 30:
				continue
			gap = np.linalg.norm(pos[me][:, None] - pos[~me][None], axis=2).min()
			if gap > cfg["drop"] / 10 * size[2]:
				keep = ~me[idx[:, 0, 0]]
				dropped += (~keep).sum()
				idx = idx[keep]

	f = (pos - lo) / size
	a, y, z, s = np.abs(f[:, 0] - 0.5), f[:, 1], f[:, 2], np.sign(f[:, 0] - 0.5)
	region = np.full(len(pos), "", dtype=object)
	if cfg.get("whole") or cfg.get("parts"):
		_, part = welded(pos, idx[:, :, 0])
		for p in np.unique(part):
			me = part == p
			box = np.array([a[me].min(), a[me].max(), y[me].min(), y[me].max(), z[me].min(), z[me].max()])
			for r, b in cfg.get("parts", ()):  # peça solta inteira dentro da caixa
				if (box[::2] >= b[::2]).all() and (box[1::2] <= b[1::2]).all():
					region[me] = r
					break
			if cfg.get("whole"):  # cada peça solta inteira com a região do centro dela
				x = (f[me, 0].min() + f[me, 0].max()) / 2
				at = [np.array([v]) for v in (abs(x - 0.5), box[2:4].mean(), box[4:].mean(), np.sign(x - 0.5))]
				region[me] = next(r for r, mask in cfg["regions"](*at) if np.all(mask))
				s[me] = at[3]
	for r, mask in cfg["regions"](a, y, z, s):
		region[(region == "") & mask] = r
	side = np.array([("L" if v >= 0 else "R") if r in SIDED else "" for r, v in zip(region, s)], dtype=object)

	one, _ = welded(pos, idx[:, :, 0])
	tidy(region, side, idx[:, :, 0], one)
	names = move_joints(root, skin, cfg["joints"], lo, size, cfg.get("level"))
	col = {n: i for i, n in enumerate(names)}
	pad_arm = cfg.get("pad_arm", PAD_ARM)
	w = np.zeros((len(pos), len(names)))
	for i, (r, d) in enumerate(zip(region, side)):
		bone = BONE.get(r, r)
		w[i, col[bone + ("_" + d if d else "")] if r != "robe" else col["hip"]] = 1
		if r == "pad":  # a ombreira acompanha parte do giro do braço
			w[i, col["shoulder_" + d]], w[i, col["arm_" + d]] = 1 - pad_arm, pad_arm
	robe = region == "robe"
	up = np.clip((z[robe] - 0.5) / 0.22, 0, 1)
	w[robe] = 0
	w[np.ix_(robe, [col["chest"], col["hip"]])] = np.c_[up, 1 - up]

	# espalha o peso nas regiões macias, sem atravessar as separações
	tag = list(zip(region, side))
	t = idx[:, :, 0]
	edges = {(min(p, q), max(p, q)) for tr in t for p, q in ((tr[0], tr[1]), (tr[1], tr[2]), (tr[2], tr[0]))}
	edges = np.array([e for e in edges if not hard(tag[e[0]], tag[e[1]])])
	lock = np.array([r in RIGID for r in region])
	n1 = one.max() + 1
	count = np.bincount(one, minlength=n1)[:, None]
	for _ in range(SMOOTH):
		acc = np.zeros((n1, w.shape[1]))
		np.add.at(acc, one, w)
		acc /= count
		total, deg = acc * 1.0, np.ones((n1, 1))
		for p, q in ((0, 1), (1, 0)):
			np.add.at(total, one[edges[:, p]], acc[one[edges[:, q]]])
			np.add.at(deg, one[edges[:, p]], 1.0)
		w = np.where(lock[:, None], w, (total / deg)[one])
	order = np.argsort(-w, axis=1)[:, 4:]  # o motor usa 4 ossos por vértice
	np.put_along_axis(w, order, 0, axis=1)
	w[w < 0.02] = 0
	w /= w.sum(1, keepdims=True)

	# separa as regiões que só se encostam: o triângulo fica com a maioria
	extra_pos, extra_w, made, split = [], [], {}, 0
	whole = idx[:, :, 0].copy()
	for tr in idx:
		tags = [tag[v] for v in tr[:, 0]]
		if not any(hard(tags[i], tags[j]) for i, j in ((0, 1), (1, 2), (2, 0))):
			continue
		split += 1
		best = max(range(3), key=lambda i: (sum(t2 == tags[i] for t2 in tags), tags[i][0] in RIGID))
		src = tr[best, 0]
		for i in range(3):
			if hard(tags[i], tags[best]):
				key = (tr[i, 0], src)
				if key not in made:
					made[key] = len(pos) + len(extra_pos)
					extra_pos.append(pos[tr[i, 0]])
					extra_w.append(w[src])
				tr[i, 0] = made[key]
	if extra_pos:
		pos, w = np.vstack([pos, extra_pos]), np.vstack([w, extra_w])
		more_pos, more_w, more = caps(pos, w, idx, whole, dark_corner(root, tri, idx, name))
		if more:
			pos, w, idx = np.vstack([pos, more_pos]), np.vstack([w, more_w]), np.vstack([idx, np.array(more)])

	def count_of(arr, n, stride):
		arr.set("count", str(n * stride))
	parr.text = " ".join("%.7g" % v for v in pos.ravel())
	count_of(parr, len(pos), 3)
	next(x for x in root.iter(Q + "accessor") if x.get("source") == "#" + parr.get("id")).set("count", str(len(pos)))
	tri.set("count", str(len(idx)))
	tri.find(Q + "p").text = " ".join(map(str, idx.ravel()))
	warr = next(x for x in skin.iter(Q + "float_array") if "skin-weights" in x.get("id"))
	v, b = np.nonzero(w)
	warr.text = " ".join("%.5g" % x for x in w[v, b])
	count_of(warr, len(v), 1)
	next(x for x in skin.iter(Q + "accessor") if x.get("source") == "#" + warr.get("id")).set("count", str(len(v)))
	vw = skin.find(Q + "vertex_weights")
	vw.set("count", str(len(pos)))
	vw.find(Q + "vcount").text = " ".join(map(str, np.bincount(v, minlength=len(pos))))
	vw.find(Q + "v").text = " ".join("%d %d" % (j, i) for i, j in enumerate(b))
	# o caminho da textura de quem exportou não interessa ao jogo
	text = '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"
	with open(path, "w", encoding="utf-8") as g:
		g.write(text)
	print("%s: %d vértices, %d triângulos, %d separados, %d soltos apagados" % (name, len(pos), len(idx), split, dropped))
	return region


if __name__ == "__main__":
	for mesh, config in MESHES.items():
		if len(sys.argv) < 2 or mesh.split("/")[1] in sys.argv[1:]:
			rebuild(mesh, config)
