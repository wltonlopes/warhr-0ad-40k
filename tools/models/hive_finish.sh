#!/bin/sh
# Acabamento de todas as peças da Cidade Colmeia (tools/models/tripo_kits.py):
# um Blender por peça (o Cycles cai ao assar o AO de várias no mesmo processo).
# Uso (na pasta do mod): sh tools/models/hive_finish.sh <pasta de trabalho> [kit ...]
# (a pasta com uma subpasta por kit, os zips de refs/props/hive/ extraídos)
WORK=${1:?pasta de trabalho}
shift
KITS=${*:-$(python3 -c "import ast,sys;src=open('tools/models/tripo_kits.py').read();t=ast.parse(src)
for n in t.body:
  if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='KITS': print(' '.join(k.value for k in n.value.keys))")}
for kit in $KITS; do
	for piece in $(python3 -c "import ast;src=open('tools/models/tripo_kits.py').read();t=ast.parse(src)
for n in t.body:
  if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='KITS':
    for k,v in zip(n.value.keys,n.value.values):
      if k.value=='$kit': print(' '.join(e.elts[0].value for e in v.elts))"); do
		blender -b --python tools/models/tripo_kits.py -- "$WORK" "$kit" --piece="$piece" 2>&1 | grep -E "^  $piece|rror" || echo "FALHOU: $piece"
	done
done
python3 tools/dow/gen_hive.py
