# Warhammer 40.000 (warhr)

Mod do 0 A.D. (0.29) com nove facções do Warhammer 40.000 e regras de RTS de
esquadrões (pontos estratégicos, níveis de tecnologia, esquadrões que crescem
com reforços), sobre as mecânicas do Mars Wars trazidas para dentro do mod.
Roda sozinho sobre o jogo base: ative só `warhr`. Arte, ícones, efeitos,
partículas e sons vieram dos mods `30000k_fps` (modelos Tripo3D), `40k_wars`
(retratos, emblemas, músicas) e `mars_wars`; tudo o que o jogo usa já está
dentro do warhr.

## Instalação

Precisa do 0 A.D. 0.29 ("Release 29").

1. Baixe o mod: botão **Code → Download ZIP** no GitHub (ou
   `git clone https://github.com/wltonlopes/warhr-0ad-40k.git`).
2. Coloque a pasta na pasta de mods do jogo com o nome **`warhr`** (o jogo usa
   o nome da pasta como identificador do mod; renomeie `warhr-0ad-40k` ou
   `warhr-0ad-40k-main` para `warhr`):
   - Linux: `~/.local/share/0ad/mods/warhr`
   - Linux (snap): `~/snap/0ad/current/.local/share/0ad/mods/warhr`
   - Windows: `Documentos\My Games\0ad\mods\warhr`
   - macOS: `~/Library/Application Support/0ad/mods/warhr`
3. No jogo: **Configurações → Seleção de mods**, ative `warhr` (sozinho, sobre o
   `public`) e clique em **Salvar e reiniciar**.

Os pacotes de origem dos modelos (`refs/`) não vão no repositório: o jogo não
precisa deles, só as ferramentas de reexportação em `tools/`.

As animações geradas pelas ferramentas (`art/animation/**/*.dae.cached.psa`)
vão no repositório de propósito: o jogo as lê direto, e sem elas as unidades
ficam sem animação e a partida não carrega.

## Modo FPS

Modo de jogo em primeira (e terceira) pessoa, que era o mod `30000k_fps` e
agora faz parte do warhr. No menu principal, **Warhammer 40.000 — Modo FPS**:
escolha raça, classe de guerreiro, esquadrão, inimigo, missão e dificuldade.
8 raças com 4 classes e 3 esquadrões cada, 4 missões (Cabeça de Ponte,
Sabotagem, Decapitação, Última Resistência), cobertura, apoio aéreo e
reforços. Controles e detalhes: `tools/fps/README_fps.md`.

- Simulação: `simulation/components/FpsMission.js`, `FpsTactics.js`,
  `FpsAvatar.js`, `ZZ_FpsHooks.js` e `simulation/helpers/ZZ_FpsCommands.js`
  (só agem com o modo ativo). Menu: `gui/w40k/` (`gui/page_w40k.xml`); HUD:
  `gui/session/zz_fps_hud.js` e `session_objects/fps_hud.xml`; câmera:
  `gui/common/zz_fps_config.js`.
- Mapa `maps/random/w40k_ascension_fps` (a Praça da Ascensão sem bases nem
  pontos; palavra-chave `w40k_fps`: não aparece na escolha de mapas comum) e condição de vitória `w40k_fps` (oculta na
  configuração comum por `ZZ_W40kFpsHidden.js`). Civs `w40k_*` do modo, fora
  da escolha de facções.
- Dados e ferramentas em `tools/fps/` (rode na pasta do warhr):
  `python3 tools/fps/gen_content.py` gera actors, templates,
  `simulation/data/w40k/game.json` e as civs a partir de `tools/fps/w40k_data.py`;
  o rig dos modelos Tripo3D é `tools/fps/rig/rig_infantry.py` (os .zip de origem
  ficam em `refs/fps/`).
- Armas do usuário (`refs/fps/armas.zip`, uma folha Tripo3D com todas as
  armas): `tools/fps/rig/split_weapons.py` separa a folha em grupos
  (`tools/fps/rig/armas_clusters.json`) e `tools/fps/rig/tripo_weapons.py`
  exporta cada arma como prop (`art/meshes/props/tripo/`, atores
  `props/units/weapons/tripo_<nome>.xml`, textura única
  `props/tripo/armas.png`). Têm prioridade sobre as armas antigas: só os Eldar
  Negros e o lança-chamas ainda usam props antigos, porque a folha não tem
  equivalentes. Depois de mudar armas: `gen_content.py`, `render_fps_art.py`
  (`-- vm`) e `python3 tools/fps/pot_textures.py`.
- Teste: `sh tools/fps/fpstest.sh <pasta> [segundos] [escolha]` abre o jogo só
  com o warhr, entra no Modo FPS, roda os autotestes do menu e da partida e
  fotografa a janela.

Só as civs do 40k aparecem na escolha da partida, e só os mundos do 40k na
escolha de mapas (os mapas do jogo base ficam ocultos). Nada de listas: a
facção de cada jogador é um botão (emblema e nome) que abre o seletor de
facções (arte grande da facção, cartões, ficha, bônus e forças), e a prévia do
mapa abre o seletor de campos de batalha (varredura auspex e cartões).

Mundos (mapas aleatórios `maps/random/w40k_*`, de 2 a 8 jogadores): Planícies
de Cinza, Colmeia em Ruínas, Mundo-Forja, Mundo Gelado, Mundo Mortal,
Mundo-Tumba, Fenda Disforme, Cidade Colmeia e **Praça da Ascensão** (Distrito
Imperial): combate urbano de 2 a 4 jogadores, feito para 2 contra 2, em três
níveis ligados por escadarias. **Manufatora Kheled-IX** (setor industrial de um
mundo-forja): 2 a 4 jogadores, corredores, poços de refinaria e passarelas em
quatro níveis, de -6 a +12 m.

| Grupo | Civ | Obras |
|---|---|---|
| Imperium | Guarda Imperial (`imperial`), Space Marines (`marines`) | construídas |
| Xenos | Orks (`orks`), Tau (`tau`) | construídas |
| Xenos | Necrons (`necron`) | construídas, mais depressa |
| Xenos | Tirânidas (`tyranids`) | construídas (brotam sozinhas, devagar) |
| Xenos | Eldar (`eldar`), Eldar Sombrios (`dark_eldar`) | invocadas |
| Caos | Caos (`chaos`) | invocadas |

## Campanha (Cruzadas do 41º Milênio)

A campanha de grande estratégia veio do mod **40k_wars** e abre pelo botão
**Campanha — Cruzadas do 41º Milênio** do menu principal (Iniciar, Continuar
e Carregar Cruzada, Batalha Avulsa e Códex). São dez campanhas (Armageddon,
Damocles, Cadia, o Grande Jogo dos Deuses, Thaurus, Badab, Vraks, Baal, a
Guerra da Praga, Sautekh) com 22 facções: frotas, províncias, construções,
generais, rituais, eventos, batalhas espaciais e batalhas 2D.

- **Batalha 3D** (mapa `maps/random/wh40k_battle`, gatilho
  `maps/scripts/WH40KBattle.js`): cada batalhão da campanha vira o
  **esquadrão** do mod (líder, membros, moral, táticas, melhorias e reforços),
  do tamanho da força que tem na campanha; veículos, monstros e heróis vêm
  soltos. Cada facção joga com a nossa civ (legiões do Caos e capítulos com a
  sua cor; Custódios com os Imperial Fists, Lamenters com os Blood Angels). Os
  Tiranídeos ainda não têm modelos e usam horrores, possuídos e demônios.
- **Mapeamento**: `python3 tools/campaign/build_units3d.py` gera
  `campaigns/wh40k/data/units3d.json` a partir da tabela original
  (`tools/campaign/units3d_40kwars.json`) e acha o esquadrão de cada soldado.
  Rode de novo depois de mudar unidades ou esquadrões.
- **Arquivos**: `campaigns/wh40k/` (dados e idiomas), `gui/campaigns/wh40k/`
  (interface), `gui/session/z_wh40k_battle.js` (painel da batalha 3D),
  `art/textures/ui/campaigns/`, `art/textures/ui/wh40k/` (retratos e
  emblemas) e `audio/interface/wh40k/`. As músicas são as de
  `audio/music/w40k/`.
- **Testes**: `sh tools/campaign/test/gui_sim.sh [facção] [json]` percorre a
  interface sem o jogo; `SAVE_3D=<json> sh tools/campaign/test/gui_sim.sh orks`
  grava a configuração de uma batalha 3D, e
  `WH_SETTINGS=<json> WH_CIV1=orks WH_CIV2=imperial sh tools/campaign/test/battletest3d.sh 300`
  roda essa batalha no jogo sem janela.

O menu sorteia três fundos: a batalha gótica, Armageddon e a vidente eldar.

## Regras

- **Construtor**: um por facção no começo (limite 4, categoria Worker).
  Toda estrutura se constrói sozinha depois de posta (`AutoBuildable` do
  jogo base); o construtor só acelera. As invocadas (Eldar, Eldar Sombrios,
  Caos: classe `DowSummoned`) se formam bem mais depressa e com o efeito de
  disformidade (`simulation/components/ZZ_DowSummon.js`).
- **Estruturas** (as mesmas dez funções em todas as facções, nomes próprios de
  cada uma): QG, quartel, gerador (Energia; limite 4, +2 por QG),
  termogerador (Nível 2, limite 2), armaria (melhorias; libera o Nível 2),
  estábulo/garagem (veículos), arsenal (libera o Nível 3), torre, torre
  antitanque (Nível 2) e fortaleza (Nível 3, unidade suprema, limite 1).
- **Arma secundária corpo a corpo**: quem tem tiro e corpo a corpo troca
  sozinho (`Attack.ChooseRangedOrMelee` em `simulation/components/Attack.js`).
  Usa o corpo a corpo com o inimigo encostado (alcance + 3 m; só volta ao tiro
  além de + 7 m). Contra quem só luta corpo a corpo, veículos e prédios,
  investe de até + 10 m se a arma corpo a corpo render mais que o tiro (dano
  por segundo contra a armadura do alvo). A escolha é refeita a cada disparo
  ou golpe e, na perseguição, a cada segundo (`UnitAI.SwitchAttackType`). Os
  batalhões com munição (`Ammo`) seguem a regra própria deles.
- **Projéteis no chão**: o tiro que erra some 0,5 s depois de cair
  (`Projectile/GroundLifetime`, padrão 0,5; o motor deixaria 30 s), também nos
  bombardeios, na defesa aérea, no drone e no Modo FPS
  (`DelayedDamage.ScheduleRemoval`).
- **Cavalaria**: `kind="cavalry"` em `tools/dow/factions.py` (modelo
  `template_unit_champion_cavalry_*`). Guarda: Cavaleiros da Morte de Krieg
  (esquadrão de 3 a 6, Comando Mecanizado). O cavalo é o do jogo base
  (`art/actors/units/imperial/krieg_cavalry.xml`); o cavaleiro é o modelo de
  Krieg do usuário com as animações de cavaleiro e a espada de energia do
  usuário. Um esquadrão com `at=` diferente de hq/barracks é treinado no
  próprio prédio indicado.
- **Níveis**: `phase_town_generic` e `phase_city_generic` viram Nível 2 e 3,
  pesquisados no QG.
- **Pontos estratégicos**: nos mapas sem pontos de controle, a partida
  espalha pontos neutros (dois perto de cada base e um anel no meio,
  `simulation/components/DowStrategicPoints.js`). A infantaria captura, e o
  estandarte da facção sobe do pedestal conforme a captura avança
  (`CaptureBanner.js`; panos de `tools/dow/point_banners.py`, malhas de
  `tools/models/point_banner.py`). O modelo antigo ficou como cenário:
  `gaia/w40k/scenery/control_point_old`. O
  ponto rende Requisição e vira **posto de escuta** (Upgrade: mais
  Requisição, +5 de população, território e uma arma). Posto destruído
  devolve o ponto neutro.
- **Esquadrões**: o esquadrão sai pequeno (`start` em factions.py) e cresce
  com reforços comprados nele mesmo, em qualquer lugar (`ReinforceAnywhere`
  em BattalionLeader.js); vagas de arma especial custam o dobro. A
  população do esquadrão é a do tamanho máximo.
- **Armadura direcional**: veículos levam 75% do dano pela frente, 100% pelo
  lado e 140% por trás; andadores 85/100/125% (`simulation/helpers/Cover.js`,
  chamado por `AttackHelper.HandleAttackEffects`). O lado é medido entre a
  frente do veículo e o atacante (ou o centro da explosão).
- **Cobertura**: infantaria atingida de longe (8 m ou mais) por tiros ou
  estilhaços perde menos vida com algo entre ela e o atirador: trincheira,
  cratera ou crista no terreno (45%), prédio, muro ou destroço alto encostado
  nela (50%), barricada, sacos de areia ou entulho (70%). A postura
  "cobertura" do esquadrão reforça (×0,85). Corpo a corpo ignora a cobertura.
- **Trincheira da Guarda** (`structures/imperial/trench`): vala com sacos de
  areia que o construtor cava depois da pesquisa *Trenches and Defence Lines*.
  Não bloqueia a passagem; a infantaria dentro dela tem cobertura de trincheira
  (45%) de qualquer direção, e encostada por fora, cobertura leve. Malha:
  `tools/dow/trench_mesh.py`.
- **Aviso "em cobertura"**: um escudo sobre cada soldado, mesmo sem
  selecionar: verde dentro de trincheira ou cratera, âmbar encostado em
  parede, barricada ou crista (`CoverTracker.js`, `ZZ_CoverStatusBar.js`).
- **IA**: Petra + `ZZ_AIStrategistDirector.js`, que conduz as nove facções:
  ordem de obras por nível, captura e upgrade dos pontos, reforço automático
  dos esquadrões e ataques em ondas.

## Pipeline novo (facções)

```sh
python3 tools/dow/sync_art.py    # arte/sons/partículas citados, de 30000k_fps, 40k_wars e mars_wars
python3 tools/dow/gen_dow.py     # templates, actors, civs, emblemas, seletor, níveis
script -q -c "blender -b --python tools/dow/render_keyart.py" /dev/null   # arte das facções (tools/dow/keyart/)
python3 tools/dow/gen_ui.py      # arte da interface e elenco do seletor (depois de gen_dow.py)
python3 tools/dow/gen_session_ui.py   # interface da partida grimdark (atlas refs/ui/layout_gameplay.png)
python3 tools/dow/techs.py            # tecnologias das facções (ícones dos atlas refs/techs/<facção>.png, recortados por tech_icons.py)
python3 tools/dow/gen_maps.py    # mundos: mapas, biomas, ruínas de gaia, prévias
sh tools/dow/maptest.sh          # gera cada mundo numa partida sem interface e mostra os erros
sh tools/dow/uishot.sh civs|maps|setup <pasta>   # fotos da interface (abre uma janela)
```

- Interface: `gui/dow_civs/` e `gui/dow_maps/` (páginas filhas, abertas com
  `Engine.OpenChildPage`), sprites em `gui/dow_ui/sprites.xml`, ligações na
  configuração da partida nos arquivos `ZZ_*` de `gui/gamesetup/` e em
  `gui/maps/zz_w40k_filters.js`. As texturas precisam ter lados em potência de 2.
- Mundos: o gerador comum é `maps/random/w40k/world.js`; cada mapa só passa
  um tema (tabela `MAPS` em gen_maps.py).
- Praça da Ascensão: a planta (áreas, escadarias, bases, pontos, cobertura) está
  em `tools/dow/gen_ascension.py`, numa grade de 64 x 64 células; desenhe só o
  quarto sudoeste, o resto é espelhado. O gerador é
  `maps/random/w40k/urban.js` (comum aos mapas de planta fixa). Os níveis ficam a 6 m um do outro: abaixo de
  4 m por tile o pathfinder deixa subir o barranco sem escada. As peças vêm dos
  GLB do usuário (em `refs/ascension/` ou na raiz) por
  `tools/dow/ascension_models.py`, sem Blender (precisa de `numpy pillow scipy
  DracoPy xatlas fast-simplification`).
- Manufatora Kheled-IX: a planta está em `tools/dow/gen_manufactorum.py`; desenhe
  só a metade sudoeste, a outra é a mesma girada 180 graus. As peças saem das
  pranchas GLB (em `refs/manufactorum/` ou na raiz) por
  `tools/dow/manufactorum_models.py`, uma textura por prancha. Janelas, fornalhas
  e lâmpadas brilham pelo material `warhr_glow_norm_spec.xml` (alfa do `_spec`).

- `tools/dow/factions.py`: tudo de cada facção (unidades, armas,
  esquadrões, veículos, heróis, relíquia, poderes, nomes e modelos dos
  prédios). **Trocar uma unidade por um modelo Tripo3D novo**: ponha o actor
  em `art/actors/units/w40k/<raça>/<unidade>.xml` (ou rode sync_art.py se ele
  já está no 30000k_fps) e aponte o campo `model` da unidade em `units` (segundo argumento de `U()`);
  depois rode gen_dow.py. O retrato vem do campo `portrait`.
- `gen_dow.py` apaga e regrava só os arquivos com a sua marca (ou a do
  gen_civs.py); `tools/civs/gen_civs.py` agora serve só de biblioteca
  (bases, veículos com torre, saídas dos poderes) e não deve ser rodado
  sozinho.
- `sync_art.py` não sobrescreve sem guardar: a versão antiga vai para
  `tools/dow/replaced/`; o relatório fica em `tools/dow/sync_report.json`.

## Pipeline dos modelos

Os modelos vêm dos pacotes de `refs/` (não são alterados). Tudo o que está em
`art/` e `simulation/` das civs é gerado pelos scripts abaixo; mude as
tabelas e rode de novo, na pasta do mod:

```sh
python3 tools/models/extract_refs.py <trabalho>                         # abre os .zip/.rar de refs/ (e converte o Poser)
blender -b --python tools/models/export_models.py -- <trabalho>          # veículos, prédios, lasgun, cápsula
blender -b --python tools/models/rig_infantry.py -- <trabalho>           # infantaria com o esqueleto bípede
python3 tools/animation/scale_anims.py <grupo> <escala> <variantes...>   # animações para os maiores (ver abaixo)
blender -b --python tools/models/render_icons.py                         # retratos 256x256
python3 tools/civs/gen_civs.py                                           # actors, templates, civs, emblemas
python3 tools/mars_port/sync_assets.py                                   # arte/áudio citados, do mars_wars
python3 tools/gui/make_menu_textures.py <imagem.png>                     # fundo e tema do menu principal
```

- `tools/models/models_imperial.py`, `models_necron.py`, `models_tau.py`,
  `models_marines.py`, `models_eldar.py`, `models_chaos.py`: o que exportar
  de cada pacote (escala, orientação, torre, texturas). Os kits do Dawn of
  War trazem vários prédios por arquivo; `drop` escolhe um.
- Chão das estruturas (`export_models.py`, `solid_ground()`): z = 0 é a base
  mais baixa das peças soltas que cobrem ao menos 5% da planta. Barras,
  placas e restos finos que o modelo original deixa embaixo ficam enterrados
  em vez de levantar o prédio (`"ground"` na config força outra altura).
- `tools/models/rig_infantry.py`: põe o personagem na altura do corpo do jogo
  (`tools/models/ref/biped_reference.dae`), gira os braços do esqueleto até a
  pose dele, copia os pesos dos ossos e grava a pose como pose de ligação: o
  soldado usa as animações bípedes do jogo.
- Pesos dos ossos (rig_infantry.py), além da cópia do corpo do jogo: o
  braço e o antebraço do esqueleto crescem até o cotovelo e o pulso medidos
  (`stretch_arms`); a linha do meio da pélvis passa aos poucos para o quadril
  (`hip_blend`); peças soltas pequenas (placas, lâminas, ombreiras) vão
  inteiras com um osso só (`rigid_parts`); triângulos que emendam as duas
  pernas, ou mão e perna, saem (`split_legs`). Ajustes por personagem:
  `rigid`, `drop_materials` (cartões de cabelo), `drop_boxes` (peças soltas
  fora do lugar), `recolor` (cores chapadas numa textura).
- Animações por arma (STYLES em gen_civs.py): fuzil (assault_rifle, do
  mars_wars), `sword_2h` (klaive, espada-serra: espada de duas mãos do jogo
  base) e `brute` (garras e mãos nuas: andar agressivo de cidadão, golpes de
  faca). As armas de corpo a corpo saem com a lâmina para cima (`melee` em
  export_models.py), como as espadas do jogo.
- Personagens maiores que o corpo do jogo (Astartes 1,25, Exterminador e
  demônio 1,4, Dreadnought 2, mechs 2,4 e 2,6): as animações (.psa) guardam a
  posição absoluta de cada osso, então numa malha maior a mão fica longe da
  arma. `anim_scale` em rig_infantry.py cresce o esqueleto junto com o
  personagem, e `tools/animation/scale_anims.py` grava cópias das animações
  na mesma escala (`art/animation/biped/<grupo>/*.dae.cached.psa` e
  `art/variants/biped/<grupo>/`), a partir dos .dae do mod e dos .psa do
  jogo base. Grupos usados:

  ```sh
  V="biped/assault_rifle/relax_1.xml biped/assault_rifle/ready_1.xml biped/assault_rifle/attack_melee_rifleman.xml
     biped/attack_capture.xml biped/build.xml biped/death_infantry.xml biped/jump_infantry.xml biped/assault_rifle/crouched_1.xml"
  for g in "astartes 1.25" "terminator 1.4" "dreadnought 2.0" "mech_heavy 2.4" "mech 2.6"; do
    python3 tools/animation/scale_anims.py $g $V; done
  python3 tools/animation/scale_anims.py astartes 1.25 biped/sword_2h/relax.xml biped/sword_2h/ready.xml
  python3 tools/animation/scale_anims.py terminator 1.4 biped/brute/relax.xml biped/brute/ready.xml
  ```
  (depois de gen_civs.py, que grava as variantes sword_2h e brute)
- `tools/models/poser_to_obj.py`: os pacotes Tau e Eldar Sombrios são do
  Poser (.pp2/.cr2); o extrator os converte em .obj + .mtl.
- O Blender do snap não roda sem terminal: em segundo plano, use
  `script -q -c "blender -b ..." /dev/null`.
- Prédios da Guarda: `concrete` (export_models.py) clareia o atlas e puxa a
  pintura para cinza de concreto.
- Terreno sob os prédios: o motor não aplaina o relevo durante a partida.
  Cada prédio ganha uma base (`plinth` em gen_civs.py) que desce para dentro
  do chão, e `simulation/components/ZZ_BuildSlope.js` recusa obras onde o
  desnível sob a planta passa de 2 + 20% do tamanho (de 3 a 10), a mesma
  fórmula da profundidade da base.
- `tools/civs/civ_imperial.py`, `civ_necron.py`, `civ_tau.py`: unidades, estruturas,
  custos, ataques e poderes de cada civ.

### Tirânidas

Modelos do usuário feitos no Tripo3D, guardados em `refs/` (fora do git):

- Prédios: `refs/structures/tyranids/TYRANID_01.glb` e `TYRANID_02.glb`
  (cinco em cada, empilhados), separados por `tools/models/glb_split.py` e
  importados por `tools/models/tripo_structures.py` (entradas `tyranids`).
- Unidades: `refs/vehicles/tyranids/TYRANID_BASIC UNITS.glb` (Termagante,
  Hormagante, Guerreiro, Ravener e Genestealer numa malha só, sem UV nem
  textura). `tools/models/tyranid_units.py` separa, cria os UVs e pinta a
  textura como na folha `TYRANID_UNITS.png` (pele de osso, carapaça roxa em
  placas, cor do jogador no brilho das placas); `tools/fps/rig/rig_creature.py`
  (`tyranid_*`) faz o esqueleto e as animações (andar digitígrado, golpe das
  foices, tiro, obra do Operário, morte; o Ravener serpenteia). O Gaunt
  Operário e o Primo Tirânida são o Hormagante e o Guerreiro em outra escala.
- Bioformas novas: `refs/vehicles/tyranids/tyranid_unit_02.glb` (Mina de
  Esporos e Ripper) e `tyranid_untis_03.glb` (Senhor do Enxame, Carnifex e
  Lictor), já texturizados pelo Tripo e empilhados na altura;
  `tools/models/tyranid_split.py` separa cada criatura com os UVs e a textura
  do GLB, e `rig_creature.py` faz o esqueleto e as animações (o Lictor e o
  Senhor do Enxame têm dois pares de braços; os pesados rolam o corpo ao
  andar; o Ripper anda com seis patas; a Mina flutua). Na facção: Enxame de
  Rippers (Agulha da Colmeia), Minas de Esporos (Colmeia de Ninhada; estouram
  no primeiro golpe com dano em área, `simulation/components/ZZ_SporeMine.js`),
  Lictor infiltrado (Câmara de Bioformas, Nível 2), Carnifex (Câmara de
  Bioformas, Nível 3) e o herói Senhor do Enxame (Toca do Trygon, Nível 3).
- Arte do seletor: `tools/models/tyranid_keyart.py` (Blender 2.80).

```sh
python3 tools/models/glb_split.py refs/structures/tyranids/TYRANID_01.glb refs/structures/tyranids \
  trygon_warren carnifex_chamber brood_womb brood_spire gaunt_hive
python3 tools/models/glb_split.py refs/structures/tyranids/TYRANID_02.glb refs/structures/tyranids \
  capillary_tower magma_vent reclamation_pool spore_chimney hive_spire
blender -b --python tools/models/tripo_structures.py -- refs/structures/tyranids hive_spire gaunt_hive ...
python3 tools/models/tyranid_units.py "refs/vehicles/tyranids/TYRANID_BASIC UNITS.glb" refs/vehicles/tyranids
blender -b --python tools/fps/rig/rig_creature.py -- refs/vehicles tyranid_hormagaunt   # e os outros tyranid_*
RIG_DUMP=<pasta> blender -b --python tools/fps/rig/rig_creature.py -- refs/vehicles tyranid_warrior  # poses em .obj para conferir
python3 tools/models/tyranid_split.py refs/vehicles/tyranids/tyranid_unit_02.glb refs/vehicles/tyranids spore_mine ripper
python3 tools/models/tyranid_split.py refs/vehicles/tyranids/tyranid_untis_03.glb refs/vehicles/tyranids swarmlord carnifex lictor
blender -b --python tools/fps/rig/rig_creature.py -- refs/vehicles tyranid_lictor tyranid_carnifex tyranid_swarmlord tyranid_ripper tyranid_spore_mine
blender -b --python tools/models/render_icons.py -- tyranid_lictor tyranid_carnifex tyranid_swarmlord tyranid_ripper tyranid_spore_mine
```

## Testes

```sh
S=/snap/0ad/current; LD_LIBRARY_PATH=$S/binaries/system:$S/usr/lib/x86_64-linux-gnu \
  python3 tools/animation/check_dae.py pmd art/meshes/skeletal/*/*.dae   # conversor do próprio jogo
python3 tools/animation/pose_test.py <malha.dae> <animação.dae> <saída> 0 # pele numa animação (.obj)
python3 tools/animation/psa_pose.py <malha.dae> <animação> 0.5 <saída.obj> --tex <png> --prop <arma.dae> <png>
                                             # como o jogo monta: .pmd + .psa (também os do jogo base) + arma
python3 tools/animation/stretch_check.py <malha.dae> <animação> ...     # triângulos que esticam, onde e em quais ossos
AITEST_CIV1=orks AITEST_CIV2=eldar sh tools/mars_port/aitest.sh 240  # partida sem interface, IA contra IA, censo a cada 2 min
sh tools/mars_port/showcase.sh necron <pasta> # abre o jogo em janela e fotografa todos os modelos
sh tools/fps/fpstest.sh <pasta> 120          # Modo FPS: autoteste do menu e da partida, com fotos
sh tools/dow/animtest.sh necron <pasta> "units/necron/warrior units/necron/skorpekh"  # unidades paradas, andando e atacando, com fotos
python3 tools/animation/psa_pose.py <malha.dae> <animação> 0.4 <saída.obj> --tex <png> --prop <arma.dae> <png>  # uma pose exata, sem abrir o jogo
```

## Pendências

- Os modelos de `refs/` são de terceiros (Sketchfab e outros): confira a
  licença de cada um antes de distribuir o mod.
- Guerreiro e Imortal Necron usam o modelo do Lorde (é o único Necron de
  infantaria em `refs/`).
- Veículos e prédios não têm áreas na cor do jogador (como no modern_wars).
- Tirânidas: ainda sem tecnologias próprias no Útero de Xenótipos; o
  Zoantropo, o Venom Brood e a Guarda do Tirano da folha de referência ainda
  não têm modelo. Na campanha, as bioformas sem modelo usam a mais parecida.
- Tau: o Técnico (trabalhador) usa o corpo do Guerreiro do Fogo; a XV8 é
  malha parada (desliza, como o Monólito).
- Equilíbrio: nas partidas de teste sobra Energia (milhares no fim) e a
  Requisição é o gargalo; os custos em `factions.py` / `COSTS` de gen_dow.py
  ainda pedem ajuste.
- Arte pronta e ainda não usada pelas facções novas (só actors, para o Atlas;
  tabelas ART_* em gen_civs.py):
  - Space Marines (`art/actors/units/marines/`): Salamander com bolter (e
    com lança-chamas), MK7 com bolter e de assalto, Exterminador
    Cataphractii, Dreadnought; armas bolter, lança-chamas pesado, pistola
    bolter e espada-serra.
  - Eldar Sombrios (`units/dark_eldar/`): Guerreiro (rifle estilhaçador),
    Íncubo, Wych e Yvraine (klaive); prédios dos kits Eldar e Eldar Sombrios
    (`structures/{eldar,dark_eldar}/<papel>.xml`).
  - Caos: demônio e zumbi (`units/chaos/`), os 16 prédios do kit
    (`structures/chaos/`) e a carruagem assombrada (`vehicle/chaos/`).
  - Guarda: dois mechs bípedes (`units/imperial/imperial_*mech.xml`),
    canhão de campanha, catedral e catedral colossal, quartel comprido,
    capacete-monumento, cápsula Lucisus, lasguns Kantrael e Alsace.
- O Dreadnought e o mech pesado usam as pernas do esqueleto bípede e o
  resto inteiro (preso ao quadril / ao peito); a carruagem desliza.
- A lança-chamas ainda não tem partícula de chama.
- Eldar Sombrios: o cabelo da Wych e da Yvraine (cartões para
  transparência) ficou de fora; restam esticões menores nas placas laterais
  do quadril do Guerreiro e do Íncubo nas corridas.
- Corrompidos nos .rar de origem (ficam de fora): Warrior Incubus M3.cr2 e
  os dois .cr2 da Yvraine (a geometria dela vem dos .obj).
- m4a1-01-fbx.zip está vazio (download incompleto: .part).

## Aviso legal e créditos

Projeto de fã, sem fins lucrativos e sem ligação com a Games Workshop.
Warhammer 40.000 e os nomes, facções e marcas ligados a ele pertencem à Games
Workshop Limited. O código do mod segue a GPL v3 (`LICENSE`), como o 0 A.D.;
partes da arte, das mecânicas e dos sons vêm dos mods Mars Wars, 40k_wars e
30000k_fps e mantêm os créditos e as licenças originais. Os modelos de
unidades e armas feitos no Tripo3D são do autor do mod.
