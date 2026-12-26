# Eeloo Pad v2 – boîtier, révision v7 (SolidCraft)

## Révision v7 (2026-12-26) : touches GEAR, BRAKE et LIGHT

Seules `FrontL` et la carte `top` (v2.5) changent. Les révisions v6 et v5, juste en dessous, sont toujours valables.

* `top` v2.5 a une LED sous GEAR, BRAKE et LIGHT. Ces trois touches ont reculé de 1.22 mm vers la gauche : BRAKE et LIGHT sont alignées avec la rangée du haut.
* Leurs trous (14 × 14) et leurs lamages (15.6 × 15.6) suivent : centres à x = 67.361 (GEAR), 86.411 (BRAKE) et 105.461 (LIGHT), y = 60.808.
* **Ne pas utiliser une façade v6 avec `top` v2.5** : les trois switchs ne tomberaient pas en face des trous.
* Nouveau contrôle `tools/check_top_front.py` : hauteur libre au-dessus des composants de la face avant de TOP et KEY.
* Commandes : `tools/gen_v7.py` → `build/v7_changes.json`. Version précédente : `backup/v6/`.

## Révision v6 (2026-12-24) : carte mère vissée par ses propres trous

Seules `FrontL` et la carte mère (`main` v2.7) changent. Le reste de la révision v5, juste en dessous, est toujours valable.

* `main` v2.7 a 4 trous M3 (H5 à H8), à 3 mm des bords. Jusqu'à la v5, la carte était seulement pincée par le bord.
* Les 4 colonnes sont sous les coins de la carte (`post_in` = 3 mm) et la portent à Z = −20.8.
* Fixation : 4 **vis autotaraudeuses M3 × 8**, tête Ø 6 au plus, sans rondelle ni insert (avant-trou Ø 2.5 × 10, `main_pilot_l`).
* Pas d'insert ni de trou plus loin du bord : l'écran (Ø 126) descend entre les colonnes au montage, donc elles sont entaillées à `scr_pocket`/2 sur toute leur hauteur. Il reste 1.42 mm de paroi autour de l'avant-trou ; un insert n'en laisserait que 0.67.
* Commandes : `tools/gen_v6.py` → `build/v6_changes.json`. Version précédente : `backup/v5/`.

## Révision v5 (2026-12-24) : écran 4C et corrections de montage

L'écran est un **Waveshare ESP32-P4-WIFI6-Touch-LCD-4C** (SKU 31522, Ø 126, 720 × 720), pas le 3.4C (Ø 115) utilisé jusqu'à la v3. Taille extérieure inchangée. **Ne pas imprimer la v3** : ses vis de carte mère tombaient sur les coins du PCB.

Rien n'a encore été imprimé : toutes les vérifications sont faites sur le modèle 3D.

**Écran**

* Ouverture Ø 103 (zone visible Ø 102.12), logement Ø 127.6 (`scr_case` 126 + 2 × `scr_clr` 0.8), creux dans la paroi du bas (`scr_wclr` = 1 mm, il reste 2.4 mm de paroi).
* Fixation en **M4** sur `main` (H1 à H4), 4 de chaque : vis M4 × 14 à tête cylindrique Ø 7 sans rondelle côté tête, entretoise lisse M4 de 8 mm (Ø 8 au plus), rondelle DIN 433 M4 (Ø 8 × 0.5) entre l'entretoise et la carte.
* Jeux : 0.8 mm autour du module, 0.98 mm avec les afficheurs, 0.85 mm entre la prise USB-A du module et D12/D13 (0.38 au pire). Broches du header 2x20 engagées d'environ 4.3 mm.
* Les vis laissent environ 0.5 mm de mouvement : centrer l'écran dans l'ouverture avant de serrer.

**Coque**

* Joint de façade : x 229.3 du haut jusqu'à la fenêtre d'afficheurs en bas à droite, puis x = 247 (`seam_b`) de cette fenêtre jusqu'en bas. Il ne traverse plus le logement de l'écran.
* Les 8 pions sont tous orientés selon x, sinon les deux coques ne s'emboîtent pas (défaut des v2 à v4). Pions de façade : (229.3, 83), (247, 120), (247, 150), (247, 218). Parois épaissies autour des pions (`pin_pad`).
* Bossage 4 du couvercle déplacé à y 223.6 (`bb4_dy`) pour l'accès à la vis H12.
* Supports à 45° sous les bossages du couvercle et les pads d'éclisse, imprimables sans support.
* Fente du slider : 69 mm.

**Ordre de montage**

1. Poser les inserts, assembler les deux coques (pions, éclisses).
2. Clipser les MX, poser TOP (inclinée jusqu'à 50° sous les équerres de la carte arrière) et KEY (décalée de 7 mm vers x −), souder les MX.
3. THR (décalée de 4 mm vers x +), joysticks, XB2, puis IO avec ses deux câbles.
4. Visser l'écran sur la carte mère, sur l'établi.
5. **Carte mère + écran avant DISP** : la tenir décalée de 8.5 mm vers les afficheurs, descendre jusqu'à 24 mm de sa place, revenir de 8.5 mm, finir tout droit. Visser les 4 vis M3 (H5 à H8).
6. DISP tout droit, puis les nappes et les câbles, puis les couvercles. Pour ressortir l'écran, démonter d'abord DISP.

**À mesurer avant d'imprimer** : profondeur du XB2 derrière la façade (45 mm supposés) et son encoche ; levier du slider (6.6 mm supposés dans le sens de la course) ; prise USB-C (8.94 × 3.26 supposés). Imprimer d'abord un essai avec une colonne et la prise USB.

**Contrôles** : `tools/slice_parts.py` (à lancer avec `freecad.cmd`) coupe les pièces de `export/`, puis `tools/check_*.py` vérifient trous, ouvertures, accès au tournevis, insertion et STL. Commandes SolidCraft : `tools/gen_v4.py` et `gen_v5.py` → `build/v4_changes.json` et `v5_changes.json`.

**Pas à jour** : `boards/main.step` (montre l'ancien écran, non utilisé) et les captures 02 à 06 (v2 et v3).

---

## Révision v3 (2026-12-21) : carte arrière

Cette partie remplace tout ce qui est dit plus bas sur la rallonge USB-C, l'embase jack M12 et la carte mère J1 en USB-C (hypothèses 9 et 10, paramètres `usb_*`, `dc_*`, `port_z`, devenus inutiles).

* La carte `kicad_v2/io` (USB-C J27, jack 12 V J28) est vissée sur **2 équerres** de la paroi arrière de `FrontL`, face composants à `z_io` = −43. Dessous en pente à 45°, imprimable sans support.
* 4 avant-trous Ø 2.5 × 8 : vis autotaraudeuses M3 × 8.
* Ouverture du jack 9.8 × 11.6 (jack au ras de la paroi) ; ouverture USB-C 9.6 × 3.9 au fond d'un creux de 13.5 × 8, profond de 2.2 mm, pour le plastique de la fiche.
* Montage : brancher les 2 câbles, poser la carte par l'arrière, la glisser vers la paroi, visser.
* Câbles 1:1 : J29 → J1 (JST EH 4) et J30 → J45 (JST VH 2), environ 25 cm chacun (estimation).
* Vérifié : 251 corps, aucune nouvelle interférence avec une pièce. Jeu mini dans la paroi : 0.33 mm (USB-C), 0.34 mm (jack). Changer `z_io` déplace la carte, les équerres et les ouvertures (essai à −41 : 0 interférence).
* Sans modèle 3D, donc hauteurs supposées : J27, J30, et J1 de la carte mère.
* Pièces modifiées : `FrontL` et `FrontR`. Commandes : `tools/gen_v3.py` → `build/v3_io.json`. Version précédente : `backup/v2/`.

---


Premier jet du boîtier imprimable pour le découpage en cartes v2 (`kicad_v2/`).
Modélisé dans **SolidCraft via son serveur MCP**. Toutes les cotes du boîtier sont des paramètres nommés.
Les cartes sont importées en STEP (export `kicad-cli`) pour vérifier l'ajustement.

## Fichiers

| Fichier | Contenu |
|---|---|
| `Eeloo_Pad_enclosure.sc` | Design SolidCraft complet (14 Mo) : paramètres, historique, boîtier, 5 cartes importées, gabarits de pièces |
| `export/FrontL.step`, `FrontR.step`, `BackL.step`, `BackR.step`, `Splice_Top.step`, `Splice_Bottom.step` | Les 6 pièces à imprimer (STEP, positionnées dans le repère d'assemblage) |
| `export/*.stl` | Les mêmes pièces en STL, déjà couchées sur leur face d'impression (face avant / face extérieure du couvercle à Z = 0) |
| `export/case_only_assembled.step` | Les 6 pièces du boîtier assemblées |
| `export/assembly_fitcheck.step` | Assemblage complet : boîtier, cartes, gabarits et zones réservées (25 Mo, contre 195 Mo en v1 : voir « Module écran simplifié ») |
| `screenshots/*.png` | Façade, iso, dessous avec couvercle transparent (zones réservées en orange, jack et VH en rouge), dessous (pieds + ouïes) |
| `boards/*.step` | STEP des 5 cartes v2, exportés avec `kicad-cli pcb export step --user-origin=0x0mm` |
| `boards/src/` | Copies **non modifiées** des `.kicad_pcb` v2, avec un lien `STEP -> kicad_v2/lib/STEP` : c'est le seul moyen de faire trouver à kicad-cli les modèles `${KIPRJMOD}/STEP/...` sans toucher à `kicad_v2/` |
| `tools/gen_case.py`, `tools/gen_v2.py` | Génèrent les lots de commandes SolidCraft (`build/stage*.json` v1, `build/v2_*.json` v2) |
| `boards/main_noscreen.step` | Carte mère exportée sans U10 (module Waveshare + son header), utilisée dans l'assemblage |
| `build/full_timeline_script.json` | Historique complet, exporté par `timeline.export_script`, rejouable avec `solidcraft-cli run` (les couleurs et les faces d'impression n'y sont pas) |

## Repère

* **X = x KiCad**, **Y = −y KiCad**. Toutes les cartes v2 et la v1 partagent le même repère de façade.
* **Z = 0 sur la face avant de la façade**. L'intérieur du boîtier est en −Z, le dos à Z = −56.
* Une carte importée a sa face composants « F » tournée vers la façade (+Z).

## Architecture

* **Coque avant** : façade et parois venues d'une seule pièce. Elle est coupée en 2 (`FrontL` et `FrontR`) par une ligne qui passe par x = 229.3 (entre SW14 et SW15) jusqu'à la fenêtre d'afficheurs en bas à droite, puis par x = 247 jusqu'en bas (v5).
* **Couvercle arrière** de 3 mm, coupé en 2 (`BackL` et `BackR`) à x = 190. Ce joint est **décalé** par rapport à ceux de la coque, donc les couvercles servent d'éclisses. Ils sont vissés en M3 dans 14 bossages (Ø 8, 12 mm de haut) solidaires des parois, avec inserts M3 dans des trous Ø 4 × 6 et vis à tête fraisée plate (lamage Ø 6.5 × 1.8).
* **Jonction de la coque (v2)** : joint décalé entre le haut et le bas, plus :
  * 2 **éclisses vissées** imprimées (`Splice_Top`, `Splice_Bottom`, 32 × 3 × 14, 2 trous Ø 3.4) sur des **pads** de 14 × 6 × 14 (Z −37…−23) venus de chaque côté du joint sur les parois haut (joint x 229.3) et bas (joint x 247), chacun avec un insert M3 (trou Ø 4 × 5) ;
  * 8 **trous de pions** Ø 1.9 à cheval sur le joint, pour des pions en filament 1.75 mm : 4 dans les parois du haut et du bas et 4 dans la façade, tous selon x (positions dans la révision v5) ;
  * collage optionnel.
* **Nervures (v2)** : 1.8 × 7 mm au dos de la façade (Z −11…−4), entre les rangées de MX et autour des fenêtres d'afficheurs et de l'écran, là où rien ne gêne (13 nervures). Aucune derrière TOP, KEY et DISP : il n'y a que 2.5 mm entre la façade et ces PCB.
* **Couvercle (v2)** : lèvre de centrage (12 segments droits, 2 × 3 mm, jeu 0.3, interrompus à ±5 mm des bossages), 4 logements de pieds caoutchouc Ø 12 × 1, 6 ouïes 2.5 × 21 au-dessus de la zone du buck 12 V → 5 V (U12/L2).
* **Taille des pièces** : `FrontL` 234.5 × 228.6 × 53, `FrontR` 141.7 × 228.6 × 53, `BackL` 177.5 × 228.6 × 6 (avec le berceau du vibreur), `BackR` 181 × 228.6 × 6. Toutes tiennent sur un plateau de 256 × 256. Les coques s'impriment face avant sur le plateau, donc sans support pour les découpes de la façade.
* **Encombrement extérieur** : 358.5 × 228.6 × 56 mm, coins arrondis R6, arête avant R2.

## Paramètres principaux (dans le `.sc`)

| Paramètre | Valeur | Rôle |
|---|---|---|
| `T` | 4 mm | épaisseur nominale de la façade |
| `wall` / `Tb` | 3 / 3 mm | parois / couvercle arrière |
| `D` | 53 mm | profondeur de la coque (+ `Tb` = 56 hors tout) |
| `ix0, ix1, iy0, iy1` | 15.5, 368, 17, 239.6 | intérieur de la cavité (coord. KiCad), ≈ 1 mm de jeu autour des cartes |
| `Tclip` | 1.5 mm | épaisseur de façade au clip des MX |
| `mx_hole` / `mx_pocket` | 14 / 15.6 mm | trou de plaque MX / lamage arrière jusqu'à `Tclip` |
| `mx_pcb` | 5 mm | face avant → dessus du PCB des touches (standard MX plate-mount) |
| `key_panel` (→ `relief = T − key_panel`) | 2.5 mm | façade amincie au-dessus des cartes TOP et KEY, pour dégager les CMS côté F (C1206 de 1.6 mm, pattes de l'IDC 1.3 mm, TSSOP 1.2 mm) |
| `disp_h`, `disp_gap`, `win_lip` | 7.9, 0.2, 1 mm | hauteur d'un module 14 segments (STEP), jeu sous la façade, rebord de fenêtre (fenêtre = groupe de 4 modules − 2 × 1 mm) |
| `scr_open`, `scr_pocket`, `scr_panel` | Ø 103, Ø 127.6, 2 mm | ouverture de l'écran (zone visible Ø 102.12, zone active Ø 101.52), lamage arrière du boîtier rond Ø 126, façade réduite à 2 mm autour de l'écran |
| `scr_gap`, `scr_bezel`, `scr_off` | 0.3, 3.63, 14.87 mm | jeu sous la façade, face avant du module (STEP 4C), carte mère ↔ origine du modèle (entretoise 8 + rondelle 0.5 + plot) |
| `main_dx`, `main_dy` | 31.36, 26.17 mm | décalage appliqué à la carte mère v2 (voir le point 1 des problèmes) |
| `sl_body`, `sl_gap`, `slot_w`, `slot_l` | 7.5, 0.5, 3, 69 mm | slider RS60112 : hauteur de corps, jeu, fente 3 × 69 (course 60 + levier 6.6 + tolérance) |
| `js_hole`, `js_pocket`, `js_panel`, `js_screw` | Ø 41, 44², 1.6, Ø 2.4 | joystick R400B : trou de façade (Edge.Cuts v1), lamage carré, façade ramenée à 1.6 mm (comme le PCB v1), 4 × M2 sur un carré de 32.5 |
| `xb2_d` | Ø 22.5 | perçage du XB2 |
| `boss_d`, `ins_d`, `ins_l` | 7, 4, 6 mm | bossages des cartes et inserts M3 à chaud |
| `pilot_d`, `pilot_l` | 2.5, 4 mm | TOP et KEY : trop peu de hauteur pour un insert (2.5 mm), donc avant-trou pour vis autotaraudeuse M3 |
| `post_in`, `main_pilot_l` | 3, 10 mm | carte mère : distance des vis aux bords du PCB, profondeur des avant-trous (même Ø `pilot_d`) |
| `post_d` | 8 mm | 4 colonnes sous les coins de la carte mère, entaillées côté écran |
| `usb_*`, `dc_d`, `port_z` | 13 × 7 + 2 trous M3 à 28 mm, Ø 12.2, Z = −35 | passe-cloison USB-C et jack DC sur la paroi du haut |
| `usb_x`, `dc_x` | 195, 258 mm | position X de la découpe USB-C (déplacée de 205 → 195 en v2, pour libérer les pads d'éclisse) et du jack panneau |
| `vh_h`, `vh_ko`, `eh_h` | 16.5, 14, 8.1 mm | hauteurs JST des connecteurs VH et EH branchés, sous la carte (fiches JST) ; zone libre au-delà (vers le couvercle) |
| `rib_t`, `rib_h` | 1.8, 7 mm | nervures de façade |
| `lip_w`, `lip_h`, `lip_clr` | 2, 3, 0.3 mm | lèvre de centrage du couvercle |
| `foot_d`, `foot_dp` | 12, 1 mm | logements de pieds |
| `pad_t`, `pad_h`, `splice_t`, `pin_d` | 6, 14, 3, 1.9 mm | pads d'éclisse, éclisses, pions |

Hauteurs de bossages (calculées) : TOP/KEY 2.5 mm (PCB à Z = −5), DISP 8.1 mm (PCB à −12.1), THR 8 mm (PCB à −12), colonnes de la carte mère : appui à 16.8 mm (PCB à −20.8).

## Vérifications faites (nombres, pas captures) – v2, pour mémoire (v5 et v6 : voir en haut)

| Vérification | Résultat |
|---|---|
| `inspect.interference` complet (240 corps, `skip_within: component`) | **0 interférence non déclarée** (329 paires candidates, 54 intersectées, 0 non vérifiée). Déclarés : enveloppe STEP du slider ↔ FrontL (1920 mm³, comme en v1) ; gabarit du header 2x20 ↔ PCB carte mère (342 mm³ : le gabarit inclut les pattes traversantes) |
| Nervures, pads, éclisses, lèvre, jack, rallonge USB, zones réservées câble DC / USB / VH | 0 collision avec les cartes et composants |
| L1 SWPA4020S (modèle 2.0 mm) → plaque PMMA du module | **0.90 mm** (dessus L1 Z −18.31, plaque Z −17.40) |
| L2 MWSA0624S → plaque PMMA | **0.70 mm** avec le modèle STEP (2.2 mm de haut) ; **0.5 mm** avec la hauteur max de la fiche technique (2.4 mm) |
| Autres sous l'écran | D_SMA 0.69 mm ; D_SMB ↔ gabarit USB-A du module 0.36 mm (le plus faible) |
| Header VH J45 (bas à Z −33.4) → face intérieure du couvercle (Z −53) | 19.6 mm (≥ 15 demandés ; zone réservée de 15 mm modélisée) |
| Dimensions des pièces | FrontL 229.5, FrontR 198, BackL 177.5, BackR 181 (× 228.6) ; éclisses 32 × 3 × 14 : ≤ 256 ✔ |
| Reconstruction paramétrique (`D` 53→60, `wall` 3→2.5, `rib_h` 7→6, essai à blanc) | 0 erreur, mêmes nombres de faces |
| v1 (pour mémoire) | 1402 corps, 0 interférence ; trous XB2, joystick, M2, inserts, jack vérifiés par `body_topology` |

### Module écran simplifié (taille du fichier)

Le STEP complet de la carte mère embarque le modèle Waveshare (≈ 1150 corps, 52 Mo de `.sc`, 195 Mo d'assemblage).
En v2, la carte est réexportée **sans U10** (`kicad-cli pcb export step --component-filter <toutes les références sauf U10>` → `boards/main_noscreen.step`, 2.2 Mo).
Le module est remplacé par 3 volumes simples (`ScreenModule_simpl`) : boîtier rond Ø 126 × 6 avec 4 plots (v5), plaque arrière 85.5 × 65 × 7.6 (bas = plaque PMMA, Z −17.4), prise USB-A 12.2 × 13.1 × 7. Le header J8 est un bloc `J8_2x20_header_proxy` de 50.8 × 5.08.
Ces cotes viennent du STEP Waveshare mesuré en v1. Résultat : 240 corps, `.sc` 21 Mo, assemblage 23 Mo.

## Hypothèses

1. **Impression 3D** en PLA ou PETG, inserts M3 à chaud, vis M3. La façade sert de **plaque de switchs** : trous de 14 mm, 1.5 mm au clip grâce à un lamage arrière de 15.6 mm. Les cartes TOP et KEY sont surtout tenues par les switchs clipsés, comme sur un clavier plate-mount. Les vis dans H5, H6, H12, H20 et H21 ne font que reprendre les efforts.
2. **Carte mère** placée pour que le centre de l'écran soit à sa **position v1 (181.36, 176.17)**, comme dans `split_proposal.drawio`. Voir le point 1 des problèmes.
3. Affleurement des afficheurs : face des modules à 0.2 mm sous la façade, fenêtre par groupe de 4 modules avec rebord de 1 mm qui cache le bord des modules. Un filtre teinté (acrylique fumé ou film) peut se coller derrière.
4. Écran : face du module à 2.3 mm sous la face avant (façade de 2 mm + 0.3), ouverture Ø 103.
5. **Slider RS60112** : le STEP fourni est un simple bloc 9 × 75 × 22.5 qui englobe aussi le levier. J'ai supposé un corps de 7.5 mm de haut et un levier de section ≤ 3 mm. Le recouvrement bloc / façade est déclaré, pas résolu.
6. **XB2-BS542** : corps arrière supposé 30 × 40 × 45 mm sous la façade (empreinte B.Fab 30 × 40). La profondeur `D` = 53 laisse 4 mm sous un corps de 45 mm.
7. **Joystick R400B** : gabarit fait à partir du `.wrl` (collerette Ø 49.6 posée sur la façade, corps 40.4² jusqu'à −27.1, potentiomètres latéraux).
8. **Vibreur** : moteur pastille Ø 10 supposé, collé dans un berceau Ø 10.4 sur la face intérieure de `BackL` (KiCad x 110, y 205).
9. **USB-C** : J1 (côté B) inchangé → **rallonge USB-C mâle → femelle à visser sur panneau** (30 cm), découpe 13 × 7 + 2 vis M3 à 28 mm sur la paroi du haut, **x = 195** (Z −35). Passage du câble réservé (`KO_USB_cable`, 13 × 9 mm).
10. **12 V (v2)** : J45 est un **JST VH 2 points vertical, côté B** (broche 1 à (192.5, 172) en coordonnées carte). Câble VHR-2N + 2 fils AWG20 vers une **embase jack 5.5 × 2.1 filetée M12 à visser sur panneau**, type générique « DC-099 / DC-022B 5.5 × 2.1 » (filetage M12 × 0.75, collerette Ø 15, écrou de 17 sur plat, corps ≈ Ø 11 × 15 derrière la paroi) : **perçage Ø 12.2** sur la paroi du haut à x = 258, Z −35. Le gabarit `DC_panel_jack_M12` est modélisé. Le chemin des fils est réservé (`KO_DC_wire`, 8 mm de section, Z −48…−40, sous la carte TOP puis le long de la paroi du haut).
    * La hauteur du header VH + boîtier VHR (11.5 mm) est une **hypothèse** (pas de modèle 3D).
11. **Inclinaison** : **non implémentée**. Proposition : 2 cales imprimées de 8° sous l'arrière (pièces séparées, collées dans les logements de pieds), ou pieds arrière plus hauts. Un paramètre `tilt_deg` n'est pas utile tant que le boîtier reste plat.
12. **Ouïes** : utilité limitée. U12 et L2 sont côté F, sous le module écran, donc la chaleur ne sort pas directement par le couvercle. Elles assurent seulement une circulation d'air dans la cavité.

## Problèmes d'ajustement restants

1. **Carte mère** : toujours placée avec le décalage (+31.36, +26.17) dans le modèle. Le `main.kicad_pcb` v2 réécrit est toujours dessiné autour de (150, 150). → Confirmer le décalage, ou déplacer la carte dans KiCad.
2. **Pas de modèle 3D** pour J1, J45, U12, F2, Y3, J13 et LED8 sur MAIN : ils sont non vérifiés, ou remplacés par des gabarits (J45).
3. **Jeux faibles sous l'écran** : résolus en v5 par les rondelles de 0.5 mm (D_SMB 0.85 mm, 0.38 au pire).
4. Bossages H12 et H21 (KEY) légèrement entamés par les lamages de SW32 et SW33. Ce n'est pas bloquant.
5. Résolus en v2 : jack J45 tourné vers l'intérieur (remplacé par VH + embase panneau) ; L1 qui touchait la plaque PMMA (SWPA4020S → 0.9 mm).

## Questions ouvertes

* Valider le décalage de la carte mère (problème 1).
* Hauteur réelle du VH + VHR-2N et du jack panneau choisi (perçage Ø 12.2 pour M12 ; à adapter si c'est un modèle M8 ou à écrou de 11 mm).
* Inclinaison : cales 8° à ajouter ?
* Section du levier RS60112 et capuchon choisi (largeur de fente) ; encoche anti-rotation du XB2 ; modèle exact du passe-cloison USB-C.
* Vis TOP et KEY : autotaraudeuses ou inserts courts M3 × 3 ?

## Limites rencontrées avec SolidCraft (MCP)

* Les STEP KiCad s'importent bien (`file.insert_step`, `flatten`, matrice de placement avec expressions). La première carte importée est *grounded* et ne suivait pas son paramètre de hauteur : corrigé par `occurrence.move` avec `move_grounded`.
* Les modèles VRML ne passent pas dans les STEP KiCad, donc MX, SK6812 et joysticks sont remplacés par des gabarits.
* `keep_name_at` d'un `split_body` est un point fixe, il casse quand `D` change. Je l'ai retiré, puis j'ai inversé les noms BackL et BackR.
* Les réponses de `measure` ou `inspect` sur ~1400 corps sont énormes : il faut filtrer avec `body`, `within` ou des listes explicites. D'où le module écran simplifié en v2.
* Une découpe en anneau suivie d'un `split_body` par plan a échoué pour la lèvre (« plane does not cut ») : remplacée par 12 segments droits.
