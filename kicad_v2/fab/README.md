# Eeloo Pad v2 – fichiers de fabrication JLCPCB

Générés le 2026-12-24 (`thr`, `io`) et le 2026-12-26 (`main`, `top`, `key`, `disp`) depuis `kicad_v2/<carte>/<carte>.kicad_pcb` (0 erreur DRC, 0 liaison manquante sur les 6 cartes).

| Carte | Rôle | Taille (mm) | Faces à assembler | Pièces CMS | Pièces à souder à la main |
|---|---|---|---|---|---|
| `main` | carte mère | 100 × 100 | 2 | 131 | 18 |
| `top` | touches du haut | 300 × 55 | 2 | 59 | 19 |
| `key` | pavé de touches | 44 × 127 | 2 | 40 | 12 |
| `disp` | afficheurs | 232 × 63 | 1 (arrière) | 48 | 13 |
| `thr` | gaz | 20 × 91 | aucune | 0 | 2 |
| `io` | prises arrière | 50 × 25 | 1 (avant) | 4 | 3 |

Toutes les cartes : 2 couches, 1,6 mm. Pour chaque carte :

- `<carte>_gerbers.zip` : à déposer sur la page de commande ;
- `<carte>_BOM.csv` et `<carte>_CPL.csv` : assemblage des CMS uniquement ;
- `main_AP63200_BOM.csv` et `main_AP63200_CPL.csv` : à utiliser **ensemble** à la place des deux fichiers normaux de `main` si l'AP63203 manque (voir « Seconde source de U7 ») ;
- `<carte>_soudure_main.csv` : pièces traversantes, non assemblées par JLCPCB (connecteurs, afficheurs, touches, slider, jack) ;
- `<carte>_pin1_F.png` / `_B.png` : position de la broche 1, en rouge. La face arrière est vue de dessous.

Après l'audit du 2026-12-21, `main` (v2.4) et `top` (v2.2) ont été corrigées et leurs fichiers régénérés : vias sortis des pastilles, 5 V renforcé, C34 rapproché d'IC7, C114 décalé (`tools/kicad_v2/main_v24_audit.py` et `top_v22_vias.py`).

Le 2026-12-24 (`main` v2.5, `top` v2.3, les autres v2.1), sans changement de cuivre :

- nom et version de la carte, et rôle de chaque connecteur, écrits sur les 6 cartes (`board_labels.py`) ;
- `main` : D12 passe à la référence C78414 (même pièce, C19077576 était presque épuisée) ; C83 et C84 ne sont plus montés, car le CH334F a déjà les condensateurs de son quartz (`main_v25.py`).

Le 2026-12-24 également, `main` passe en **v2.6** : l'écran est le modèle Waveshare **4C** (SKU 31522, 126 mm), qui se fixe en M4.

- H1 à H4 passent de 3,2 à 4,3 mm (pastille de 7 mm), et deux liaisons sont décalées près de H1 ; BOM et CPL inchangés.
- Visserie de l'écran, 4 de chaque : vis M4 × 14 à tête cylindrique de 7 mm, sans rondelle côté tête ; entretoise lisse M4 de 8 mm, 8 mm de diamètre maximum ; rondelle M4 de 0,5 mm entre l'entretoise et la carte.

Puis `main` passe en **v2.7** (`main_v27_m3.py`) : 4 trous M3 non métallisés (H5 à H8, 3,2 mm), à 3 mm des bords, pour visser la carte au boîtier. Pistes, BOM et CPL inchangés. Fixation : 4 vis autotaraudeuses M3 × 8, tête de 6 mm au plus.

Le 2026-12-26 : `main` **v2.8**, `top` **v2.4**, `key` **v2.2**, `disp` **v2.2**. Composants, BOM et CPL inchangés ; seuls les gerbers changent. `thr` et `io` restent en v2.1.

- Les angles droits des pistes sont coupés à 45° (`chamfer_corners.py`, contrôle : `check_corners.py`).
- `main`, après un audit du routage (`main_v28_vias.py`) : masse du RP2040 et du convertisseur U7 reliée par plusieurs vias, 5 V de l'écran, des afficheurs et du moteur sur 3 vias au lieu d'un, et grille de vias de masse tous les 5 mm comme sur les autres cartes (`gnd_stitch.py`). Contrôle des trous sur les pastilles : `check_via_in_pad.py`.

Puis `main` passe en **v2.9** (`main_v29_ap63200.py`) : seconde source pour le régulateur 3,3 V (U7). Trois emplacements ajoutés (R154, R155, C131) ; C59, C60, C62 et C63 légèrement décalés. Gerbers, BOM et CPL changent.

Puis `top` passe en **v2.5** (`top_v25_leds.py`) : une LED sous chacune des touches `GEAR` (LED38), `BRAKE` (LED39) et `LIGHT` (LED40), avec un condensateur de 100 nF chacune (C154, C155, C156). Gerbers, BOM et CPL changent.

- Les trois touches reculent de 1,22 mm vers la gauche : `BRAKE` et `LIGHT` sont alignées avec `CTRL0` et `CTRL1`. Les trois trous de la façade du boîtier doivent suivre.
- Ordre de la chaîne : 16 LED sur `top` (RCS, SAS, AG10 … AG1, CIBLE/ORB, GEAR, BRAKE, LIGHT), puis les 11 de `key`, puis LED8 sur `main`.

### Seconde source de U7 (`main`)

L'AP63203 et l'AP63200 ont le même brochage. Le premier est fixé à 3,3 V, le second se règle par deux résistances. Les gerbers sont les mêmes ; on choisit au moment de la commande :

| | AP63203 (par défaut) | AP63200 (secours) |
|---|---|---|
| Fichiers | `main_BOM.csv` + `main_CPL.csv` | `main_AP63200_BOM.csv` + `main_AP63200_CPL.csv` |
| U7 | AP63203WU-7 (C780769) | AP63200WU-7 (C2071868) |
| L1 | 3,6 µH (C142483) | 6,8 µH (C83425), même empreinte, environ 1 A en continu |
| R154 | 0 Ω (C21189) | 75 kΩ (C23242) |
| R155 | non montée | 24 kΩ (C23352) |
| C131 | non monté | 220 pF (C1603) |

- **Ne pas mélanger les fichiers** : JLCPCB ne définit pas l'angle zéro de la même façon pour les deux puces (rotation CPL 90 pour l'AP63203, 0 pour l'AP63200).
- **Ne jamais monter un AP63200 avec R154 = 0 Ω** : il sortirait 0,8 V au lieu de 3,3 V.
- Le montage AP63200 suit la fiche du fabricant (DS41326, tableau 1), mais n'a pas encore été essayé.
- Fichiers de secours : `python3 tools/kicad_v2/main_ap63200_fab.py kicad_v2 kicad_v2/fab`.

## À régler avant de commander

1. **HT16K33A-28SSOP (C5444738), 6 par carte `disp`** : stock 0 chez JLCPCB le 2026-12-24. Le précommander (19 pièces minimum, environ 9 $ : assez pour 3 cartes montées, il en faut 30 pour 5) et attendre son arrivée avant de commander l'assemblage de `disp`. Remplaçant : **VK16K33AA (Vinka), SSOP-28 150 mil**, sans stock chez JLCPCB non plus, donc à acheter ailleurs et à souder à la main (brochage 28 broches identique d'après la fiche VK16K33 ; vérifier celle du VK16K33AA). Les versions 20 et 24 broches ne conviennent pas : il faut 15 lignes de segments.
2. **AP63203WU-7 (C780769), 1 par carte `main`** : de retour en stock chez JLCPCB le 2026-12-26 (852 commandables), après une rupture le 24. Vérifier le stock au moment du devis ; s'il manque, utiliser les fichiers AP63200.
3. **`top` et `key`** : composants sur les deux faces et moins de 70 mm de large. JLCPCB ajoute lui-même des bords détachables (vu au devis le 2026-12-24 : `top` passe à 299,5 × 70,5 mm et `key` à 71,35 × 127,05 mm). Ils se cassent à la main, ou l'option « Depaneling » les retire.
4. **Quantités** : 5 circuits imprimés au minimum, mais « PCBA Qty » permet de n'en faire monter que 2. `disp` (une seule face) passe en assemblage Economic ; `main`, `top` et `key` (deux faces) demandent l'assemblage Standard.
5. **Orientations** : contrôler chaque ligne des tableaux ci-dessous dans l'aperçu de placement JLCPCB, avant de payer.

## Contrôle des orientations

« Corrigé » : la correction de rotation est la même dans deux tables publiques (elles se sont trompées pour C121 et U7 : contrôler aussi ces lignes). « À vérifier » : pas de correction fiable connue, l'angle KiCad est envoyé tel quel (converti pour la face arrière). Une pièce mal tournée dans l'aperçu se corrige directement là, puis se reporte dans `ROT` de `tools/kicad_v2/make_fab.py`.

« Vérifié » : contrôlé dans l'aperçu de placement JLCPCB, avec le CPL de ce dossier. Pour `io`, deux corrections ont été nécessaires : U13 tournée d'un quart de tour (`ROT_LCSC`), et J27 déplacée de 1,26 mm, car JLCPCB la place par le centre de ses pastilles (`CENTRE`). Attention, JLCPCB **décoche J27** à chaque chargement de la BOM (pièce avec supplément) : la recocher avant de continuer.

Pour `main`, dix pièces ont été corrigées (`ROT_LCSC`) : C121, IC4, IC5, IC6, IC7, Q1, U7, U8, U9 et U11. Sans cela, C121 aurait été montée à l'envers. U7 n'était pas en stock le 24 et n'apparaissait donc pas dans l'aperçu : sa correction vient de l'empreinte montrée sur sa fiche (jlcpcb.com/partdetail/C780769, onglet « PCB Footprint/Symbol »), qui donne l'angle zéro de JLCPCB. Elle a été vue juste dans l'aperçu le 2026-12-26. La même lecture redonne bien les corrections de C7519 et C7484, vues justes dans l'aperçu. Pour l'AP63200 (C2071868), la fiche montre un angle zéro différent : correction de 180 au lieu de 270.

Pour `top` et `key`, les LED SK6812MINI-EA (C5378731) ont été tournées d'un demi-tour (`ROT_LCSC`). Sans cela, le 5 V et la masse étaient inversés sur toutes ces LED. Sur `top`, LED38, LED39 et LED40 sont posées à l'envers des autres (demi-tour), donc avec une rotation CPL de 0 au lieu de 180.

Pour `disp`, les six HT16K33A ont été tournés d'un quart de tour, d'après leur fiche (jlcpcb.com/partdetail/C5444738), comme pour U7 : ils ne sont pas en stock.

La position de la broche 1 est donnée en regardant la face concernée, carte dans le sens de l'image. Pour les diodes, la broche 1 est la cathode (le trait).

**Note LED** : sur les deux modèles, la broche 1 du fabricant est GND, alors que notre pastille 1 est VDD. Le câblage est bon dans les deux cas.

- SK6812MINI-EA (`top`, `key`) : la fiche du fabricant (OPSCO) donne 1 GND, 2 DIN, 3 VDD, 4 DOUT. Notre empreinte numérote autrement (1 VDD, 2 DOUT, 3 GND, 4 DIN), mais chaque signal est sur la bonne pastille. Le repère rose de l'aperçu JLCPCB et la patte coupée sont du côté **GND**, dans le coin opposé à notre pastille 1 (VDD), qui est le repère rouge des images `_pin1_B.png`. Si JLCPCB demande : « cut corner = GND ».
- SK6812MINI-HS (LED8, `main`) : 1 GND, 2 DIN, 3 VDD, 4 DOUT, à l'inverse de notre empreinte. La broche 1 de JLCPCB est donc **GND** ; sur `main_pin1_B.png`, le repère rouge est notre pastille 1 (VDD), dans le coin opposé.

### main

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| C121 | 100uF 35V | C2836437 | arrière | droite | 180 | **vérifié** le 2026-12-24 |
| D7 | SS34 | C8678 | avant | droite | 180 | **vérifié** le 2026-12-24 |
| D10 | ESD5Z6.0 | C82323 | avant | haut | 270 | **vérifié** le 2026-12-24 |
| D11 | SS34 | C8678 | avant | haut | 270 | **vérifié** le 2026-12-24 |
| D13 | SS54 | C18199181 | avant | gauche | 0 | **vérifié** le 2026-12-24 |
| IC4 | ADS7830IPWR | C161747 | avant | bas gauche | 0 | **vérifié** le 2026-12-24 |
| IC5 | W25Q16JVUXIQ_TR | C2843335 | avant | haut droite | 180 | **vérifié** le 2026-12-24 |
| IC6 | TCA9617ADGKR | C400707 | avant | haut gauche | 270 | **vérifié** le 2026-12-24 |
| IC7 | SN74AHCT1G125DBVR | C7484 | avant | haut gauche | 180 | **vérifié** le 2026-12-24 |
| J13 | SC0914_13_ | C2040 | avant | haut gauche | 0 | **vérifié** le 2026-12-24 |
| LED8 | SK6812MINI-HS | C2922787 | arrière | GND : haut gauche (voir note LED) | 180 | **vérifié** le 2026-12-24 |
| Q1 | AO3400A | C20917 | avant | bas gauche | 270 | **vérifié** le 2026-12-24 |
| U7 | AP63203WU | C780769 | avant | bas droite | 90 | **vérifié** le 2026-12-26 |
| U7 (secours) | AP63200WU | C2071868 | avant | bas droite | 0 | corrigé d'après la fiche JLCPCB, **à confirmer** dans l'aperçu |
| U8 | CH334F | C5187527 | avant | haut gauche | 270 | **vérifié** le 2026-12-24 |
| U9 | USBLC6-2SC6 | C7519 | arrière | haut droite | 180 | **vérifié** le 2026-12-24 |
| U11 | USBLC6-2SC6 | C7519 | avant | haut gauche | 270 | **vérifié** le 2026-12-24 |
| U12 | LMR33630ADDA | C841384 | avant | haut gauche | 0 | **vérifié** le 2026-12-24 |

### top

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| IC2 IC8 | PCA9535PW | C255606 | avant | bas gauche | 0 | **vérifié** le 2026-12-24 |
| LED4 LED5 LED9 LED10 LED13 LED14 LED15 LED18 LED19 LED20 LED23 LED24 LED25 | SK6812MINI-EA | C5378731 | arrière | GND : bas gauche (voir note LED) | 180 | **vérifié** le 2026-12-24 |
| LED38 LED39 LED40 | SK6812MINI-EA | C5378731 | arrière | GND : haut droite (voir note LED) | 0 | **vérifié** le 2026-12-26 (vu sur LED39 et LED40 ; LED38 a le même angle) |

### key

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| IC3 | PCA9535PW | C255606 | avant | bas gauche | 0 | **vérifié** le 2026-12-24 |
| LED1 LED2 LED3 LED6 LED7 LED11 LED12 LED16 LED17 LED21 LED22 | SK6812MINI-EA | C5378731 | arrière | GND : bas gauche (voir note LED) | 180 | **vérifié** le 2026-12-24 |

### disp

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| D1 D2 D3 D4 D5 D6 | SD103AWS | C181207 | arrière | bas | 90 | **vérifié** le 2026-12-24 |
| U1 U2 U3 U4 U5 U6 | HT16K33A-28SSOP | C5444738 | arrière | bas gauche | 0 | corrigé d'après la fiche JLCPCB, **à confirmer** dans l'aperçu (stock 0) |

### io

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| J27 | USB-C PC | C2997433 | avant | droite | 180 | **vérifié** le 2026-12-24 |
| U13 | USBLC6-2SC6 | C7519 | avant | bas gauche | 0 | **vérifié** le 2026-12-24 |

## Regénérer

```sh
for c in main top key disp thr io; do python3 tools/kicad_v2/make_fab.py kicad_v2 $c <dossier_de_sortie>; done
```
