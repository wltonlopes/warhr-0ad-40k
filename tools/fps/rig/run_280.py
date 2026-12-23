"""Roda tools/fps/rig/rig_infantry.py (escrito para o Blender 4) no Blender 2.80
do snap: troca as duas chamadas que mudaram de nome e o resto é igual.

  - bpy.ops.wm.obj_import -> bpy.ops.import_scene.obj (mesmos eixos: -Z
    frente, Y em cima; sem separar objetos);
  - bpy.ops.object.shade_smooth_by_angle -> faces suaves com auto smooth.

Uso (na pasta do mod; usado nas Legiões do Caos em 2026-12-22):
  env -u PYTHONPATH blender -b --python tools/fps/rig/run_280.py -- <trabalho> [modelo ...]
  RUN_280_SCRIPT=tripo_weapons.py ... (as folhas de armas, mesmas chamadas)
"""
import math
import os
import runpy

import bpy


def obj_import(filepath, forward_axis="NEGATIVE_Z", up_axis="Y"):
	forward = {"NEGATIVE_Z": "-Z", "Z": "Z", "Y": "Y", "NEGATIVE_Y": "-Y"}[forward_axis]
	return bpy.ops.import_scene.obj(filepath=filepath, axis_forward=forward, axis_up=up_axis, split_mode="OFF")


def shade_smooth_by_angle(angle=math.radians(30), **_):
	for o in bpy.context.selected_objects:
		if o.type == "MESH":
			for p in o.data.polygons:
				p.use_smooth = True
			o.data.use_auto_smooth = True
			o.data.auto_smooth_angle = angle
	return {"FINISHED"}


class _Module:
	"""Um submódulo de bpy.ops com operadores a mais."""
	def __init__(self, real, extra):
		self._real, self._extra = real, extra

	def __getattr__(self, name):
		return self._extra[name] if name in self._extra else getattr(self._real, name)


class _Ops:
	def __init__(self, real):
		self._real = real
		self._subs = {"wm": _Module(real.wm, {"obj_import": obj_import}),
			"object": _Module(real.object, {"shade_smooth_by_angle": shade_smooth_by_angle})}

	def __getattr__(self, name):
		return self._subs[name] if name in self._subs else getattr(self._real, name)


if bpy.app.version < (3, 2, 0):
	bpy.ops = _Ops(bpy.ops)
# RUN_280_SCRIPT: outro script da pasta com as mesmas chamadas (tripo_weapons.py).
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.environ.get("RUN_280_SCRIPT", "rig_infantry.py")),
	run_name="__main__")
