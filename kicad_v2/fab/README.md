# Eeloo Pad v2 – fichiers de fabrication JLCPCB

Générés le 2026-12-21 depuis `kicad_v2/<carte>/<carte>.kicad_pcb` (0 erreur DRC, 0 liaison manquante sur les 6 cartes).

| Carte | Rôle | Taille (mm) | Faces à assembler | Pièces CMS | Pièces à souder à la main |
|---|---|---|---|---|---|
| `main` | carte mère | 100 × 100 | 2 | 132 | 18 |
| `top` | touches du haut | 300 × 55 | 2 | 59 | 19 |
| `key` | pavé de touches | 44 × 127 | 2 | 40 | 12 |
| `disp` | afficheurs | 232 × 63 | 1 (arrière) | 48 | 13 |
| `thr` | gaz | 20 × 91 | aucune | 0 | 2 |
| `io` | prises arrière | 50 × 25 | 1 (avant) | 4 | 3 |

Toutes les cartes : 2 couches, 1,6 mm. Pour chaque carte :

- `<carte>_gerbers.zip` : à déposer sur la page de commande ;
- `<carte>_BOM.csv` et `<carte>_CPL.csv` : assemblage des CMS uniquement ;
- `<carte>_soudure_main.csv` : pièces traversantes, non assemblées par JLCPCB (connecteurs, afficheurs, touches, slider, jack) ;
- `<carte>_pin1_F.png` / `_B.png` : position de la broche 1, en rouge. La face arrière est vue de dessous.

## À régler avant de commander

1. **HT16K33A-28SSOP (C5444738), 6 par carte `disp`** : stock 0 chez JLCPCB le 2026-12-21. Le précommander (19 pièces minimum, environ 9 $) et attendre son arrivée avant de commander l'assemblage de `disp`. Remplaçant : **VK16K33AA (Vinka), SSOP-28 150 mil**, sans stock chez JLCPCB non plus, donc à acheter ailleurs et à souder à la main (brochage 28 broches identique d'après la fiche VK16K33 ; vérifier celle du VK16K33AA). Les versions 20 et 24 broches ne conviennent pas : il faut 15 lignes de segments.
2. **Orientations** : contrôler chaque ligne des tableaux ci-dessous dans l'aperçu de placement JLCPCB, avant de payer.

## Contrôle des orientations

« Corrigé » : la correction de rotation est la même dans deux tables publiques. « À vérifier » : pas de correction fiable connue, l'angle KiCad est envoyé tel quel (converti pour la face arrière). Une pièce mal tournée dans l'aperçu se corrige directement là, puis se reporte dans `ROT` de `tools/kicad_v2/make_fab.py`.

La position de la broche 1 est donnée en regardant la face concernée, carte dans le sens de l'image. Pour les diodes, la broche 1 est la cathode (le trait).

### main

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| C121 | 100uF 35V | C2836437 | arrière | droite | 0 | corrigé |
| D7 | SS34 | C8678 | avant | droite | 180 | **à vérifier** |
| D10 | ESD5Z6.0 | C82323 | avant | haut | 270 | **à vérifier** |
| D11 | SS34 | C8678 | avant | haut | 270 | **à vérifier** |
| D13 | SS54 | C18199181 | avant | gauche | 0 | **à vérifier** |
| IC4 | ADS7830IPWR | C161747 | avant | bas gauche | 90 | **à vérifier** |
| IC5 | W25Q16JVUXIQ_TR | C2843335 | avant | haut droite | 270 | **à vérifier** |
| IC6 | TCA9617ADGKR | C400707 | avant | haut gauche | 0 | **à vérifier** |
| IC7 | SN74AHCT1G125DBVR | C7484 | avant | haut gauche | 0 | **à vérifier** |
| J13 | SC0914_13_ | C2040 | avant | haut gauche | 0 | **à vérifier** |
| LED8 | SK6812MINI-HS | C2922787 | arrière | bas droite | 180 | **à vérifier** |
| Q1 | AO3400A | C20917 | avant | bas gauche | 90 | **à vérifier** |
| U7 | AP63203WU | C780769 | avant | bas droite | 0 | corrigé |
| U8 | CH334F | C5187527 | avant | haut gauche | 0 | **à vérifier** |
| U9 | USBLC6-2SC6 | C7519 | arrière | haut droite | 270 | **à vérifier** |
| U11 | USBLC6-2SC6 | C7519 | avant | haut gauche | 0 | **à vérifier** |
| U12 | LMR33630ADDA | C841384 | avant | haut gauche | 0 | **à vérifier** |

### top

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| IC2 IC8 | PCA9535PW | C255606 | avant | bas gauche | 0 | corrigé |
| LED4 LED5 LED9 LED10 LED13 LED14 LED15 LED18 LED19 LED20 LED23 LED24 LED25 | SK6812MINI-EA | C5378731 | arrière | haut droite | 0 | **à vérifier** |

### key

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| IC3 | PCA9535PW | C255606 | avant | bas gauche | 0 | corrigé |
| LED1 LED2 LED3 LED6 LED7 LED11 LED12 LED16 LED17 LED21 LED22 | SK6812MINI-EA | C5378731 | arrière | haut droite | 0 | **à vérifier** |

### disp

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| D1 D2 D3 D4 D5 D6 | SD103AWS | C181207 | arrière | bas | 90 | **à vérifier** |
| U1 U2 U3 U4 U5 U6 | HT16K33A-28SSOP | C5444738 | arrière | bas gauche | 90 | **à vérifier** |

### io

| Repères | Pièce | LCSC | Face | Broche 1 | Rotation CPL | État |
|---|---|---|---|---|---|---|
| J27 | USB-C PC | C2997433 | avant | droite | 180 | **à vérifier** |
| U13 | USBLC6-2SC6 | C7519 | avant | bas gauche | 90 | **à vérifier** |

## Regénérer

```sh
for c in main top key disp thr io; do python3 tools/kicad_v2/make_fab.py kicad_v2 $c <dossier_de_sortie>; done
```
