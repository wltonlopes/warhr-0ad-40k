# Warhammer 40.000 — FPS — mod para 0 A.D. 0.29

Tiro em primeira (e terceira) pessoa no 41º milênio.

## Como jogar
1. Ative o mod em **Configurações → Mods** (`30000k_fps`, depende só do `public`).
2. No menu principal escolha **Warhammer 40.000 FPS**.
3. Escolha **raça**, **classe de guerreiro**, **esquadrão**, **inimigo**, **missão** e **dificuldade** e clique em **INICIAR MISSÃO**.

Controles: W A S D andar · Shift correr · Ctrl agachar/levantar (agachado fica parado e só gira a mira: mais precisão, menos dano de tiro) · mouse gira a visão, com a mira fixa no centro (empurrar na borda continua girando) ·
botão direito arrastado gira · botão esquerdo atira · R recarrega · 1/2/3/roda troca arma ·
F golpe corpo a corpo · G granada · Q habilidade · Z/X/E ordens ao esquadrão · Espaço pular e T arrancada (só unidades leves) · 4/5/6 apoio aéreo no ponto mirado · C 3ª pessoa ·
V mira livre com cursor (só na 3ª pessoa) · F1 ajuda · Tab objetivos · F10 menu.

## Conteúdo
- 8 raças jogáveis, com 4 classes e 3 esquadrões cada:
  - Adeptus Astartes: Fuzileiro Tático, Fuzileiro de Assalto, Salamandra (lança-chamas), Exterminador
  - Astra Militarum: Guarda de Krieg, Granadeiro, Comissário, Piloto de Sentinela
  - T'au: Guerreiro do Fogo, Desbravador, Shas'el, Traje de Batalha
  - Necrons: Guerreiro Necron, Imortal, Esfolado, Senhor Necron
  - Drukhari: Guerreiro Kabalita, Bruxa, Íncubo, Arconte
  - Caos: Fuzileiro do Caos, Berserker de Khorne, Exterminador do Caos, Demônio
  - Aeldari (Eldar): Guardião, Vingador Implacável, Dragão de Fogo, Banshee Uivante
  - Orks: Garoto Ork, Garoto com Shoota, Nob Ork, Meganob (esquadrões: Turba de Garotos, Bando da Dakka com burnas e gretchins, Nobz)
- 8 raças inimigas (as mesmas; os Orks inimigos trazem Gretchin, Garotos, Nob, Meganob e Chefão). Os T'au contam com os auxiliares Vespid Stingwing e Kroot. A Guarda Imperial traz Guardas de Cádia, Ogryns e a Sentinela. Cada uma preenche os papéis da missão (linha, corpo a corpo, pesado,
  andador, veículo, monstro, chefe) com as suas próprias unidades e usa as suas próprias estruturas.
- 4 missões (Cabeça de Ponte, Sabotagem, Decapitação, Última Resistência), com textos adaptados às raças escolhidas.
- Reforços chegam conforme a raça: cápsula de desembarque, teleporte ou a pé pela retaguarda.
- Soldados de tiro perto do jogador se agacham para atirar e se levantam para andar.
- **Cobertura:** estruturas, ruínas, destroços, rochas e árvores grandes entre o atirador e um alvo encostado nelas
  (até 3,5 m) cortam o dano à distância: 60% para o jogador, 45% para as outras unidades. Corpo a corpo e tiros a
  menos de 8 m ignoram a cobertura. O HUD mostra EM COBERTURA / COBERTURA!.
- **Unidades leves** (infantaria com até 350 de vida: Guarda, Tau, Eldar, Drukhari, Garotos Ork…): andam 20% e correm
  ~20% mais rápido. Como classe do jogador, pulam (Espaço: desvia de 40% do dano) e dão arrancadas (T) contra o
  inimigo mais perto da mira, com golpe forte que derruba. Inimigos leves de corpo a corpo disparam em corrida a 30 m.
- **Apoio aéreo** (4, 5, 6), com nomes de cada raça: reconhecimento (marca inimigos, +25% de dano neles), rajada de
  aeronave (faixa de 44 m) e bombardeio pesado (aviso de 3 s). Os pontos vêm do desempenho — abate 1, elite 3, chefe 6,
  estrutura 4, +3 a cada 5 abates sem cair; cair corta os pontos pela metade — e cada poder só libera depois de um
  tempo de missão (20 s, 60 s, 150 s) e tem recarga.
- Música épica livre: faixas de Kevin MacLeod (incompetech.com), licença CC-BY 4.0, separadas em menu, paz, batalha,
  vitória e derrota (créditos em `audio/music/w40k/CREDITS.txt`).

## Como funciona (para quem for modificar)
- Simulação: `simulation/components/FpsMission.js` (missão, avatar, armas, ondas, papéis → unidades),
  `simulation/components/FpsTactics.js` (cobertura, pulo/arrancada, apoio aéreo; números em `tools/w40k_data.py`),
  comandos em `simulation/helpers/ZZ_FpsCommands.js`, ganchos em `simulation/components/ZZ_FpsHooks.js`.
- Menu: `gui/w40k/` (`gui/page_w40k.xml`). Interface/câmera da partida: `gui/session/zz_fps_hud.js`.
- Mapa: `maps/random/w40k/ascension_fps.js` (a planta da Praça da Ascensão, `urban.js`). As posições das missões são
  células dessa planta.
- Dados: `tools/w40k_data.py` (raças, unidades, classes, esquadrões, armas) → `tools/gen_content.py` gera
  actors, templates, `simulation/data/w40k/game.json` e civs. As missões ficam em `simulation/data/w40k/missions.json`
  (unidades como `@enemy:<papel>`).
- Outras ferramentas (rode na pasta do mod): `tools/collect_assets.py` (copia modelos/texturas dos mods warhr,
  40k_wars e outros), `tools/hidden_meshes.py`, `tools/recolor.py`, `tools/make_sounds.py`,
  `tools/render_fps_art.py` (Blender: armas em 1ª pessoa e retratos), `tools/pot_textures.py`.
- Modelos ork e eldar: gerados a partir dos modelos que vieram nos zips da pasta do mod, com `tools/rig/rig_infantry.py`
  (Blender: reduz polígonos, junta a textura, posa o esqueleto biped do 0 A.D. e transfere os pesos):
  `blender -b --python tools/rig/rig_infantry.py -- <pasta com dl_ork/ e dl_eldar/> ork_warboss ork_boy eldar_aspect_warrior`.
  Modelos em pose T (Vingador Implacável, Banshee Uivante, Escorpião Assaltante e Garoto Ork) entram sem redução de
  polígonos e com a textura original (`keep_texture`); as armas vão como props em `weapon_R`:
  `blender -b --python tools/rig/rig_infantry.py -- <pasta com dl_eldarw/ dl_54f14cfc/ dl_5e8a655c/ dl_00d15242/> eldar_dire_avenger eldar_banshee eldar_scorpion ork_boy_t`;
  e `... -- <pasta com dl_5a5f8862/ dl_orcw/ dl_vespid/> ork_grot ork_nob tau_vespid` (Gretchin, Nob e Vespid);
  e `... -- <pasta com dl_krieg/ dl_firew/ dl_kroot/> imperial_krieg tau_fire_warrior_t tau_kroot` (Guarda de Krieg, que
  substitui o modelo antigo no Guarda e no Granadeiro; Guerreiro do Fogo; Kroot);
  e `... -- <pasta com dl_cadm/ dl_cadf/ dl_ogryn/ dl_sentinel/> imperial_cadian_m imperial_cadian_f imperial_ogryn imperial_sentinel`
  (Guardas de Cádia, homem e mulher sorteados no mesmo actor; Ogryn no esqueleto do Exterminador; Sentinela no do mech,
  com a cabine presa ao quadril e cada perna inteira na coxa; a peanha da miniatura sai antes, num .obj limpo). Gretchin e Nob usam
  animações em escala: `python3 tools/rig/scale_anims.py grot 0.7 <variantes>` e `... terminator 1.4 <variantes>`.
- Testes automáticos: `-conf=fps.autotest:true` (anda e atira sozinho), `-conf=fps.autotest.menu:true` (o menu confere
  todas as raças, classes, inimigos e missões e inicia sozinho) e
  `-conf=fps.autotest.choice:raça,classe,esquadrão,inimigo,missão,dificuldade[,spawnall|showcase|support]` (showcase: todas as unidades inimigas
  em volta do jogador, em pé e agachadas; support: pontos de apoio no máximo e poderes liberados).

Obra de fã sem fins comerciais, sem ligação com a Games Workshop. Modelos e sons vêm dos mods citados; a música é de Kevin MacLeod (CC-BY 4.0).
