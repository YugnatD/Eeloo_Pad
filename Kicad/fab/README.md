# Fichiers de fabrication – Eeloo Pad (JLCPCB)

Générés le 2026-11-21 depuis `Kicad/Eeloo_Pad.kicad_pcb` (zones remplies par KiCad, DRC + parité OK).

| Fichier | Usage |
|---|---|
| `Eeloo_Pad_gerbers_JLCPCB.zip` | À uploader pour la fabrication (9 couches Gerber + perçages PTH/NPTH Excellon) |
| `Eeloo_Pad_BOM_JLCPCB.csv` | Nomenclature assemblage (Comment, Designator, Footprint, LCSC Part #) |
| `Eeloo_Pad_CPL_JLCPCB.csv` | Placement (Designator, Mid X, Mid Y, Layer, Rotation) |
| `gerber/` | Fichiers individuels + cartes de perçage (contrôle) |

## Options de commande
- PCB 2 couches, 1,6 mm, **352 × 228 mm** → à l'unité (trop grand pour un panneau JLC).
- Vias tentés (« tented »). Option recommandée : vias bouchés/« via in pad » si disponible (quelques vias restent dans des pads : U12 pins 2/3/7, IC7.1, LED16.4, ~12 condos).
- Découpes internes : 25 × LED 3,7 × 3,3 mm (r 0,5), 2 × joystick Ø41, 1 × Ø22,5 (bouton STAGE) – toutes dans `Edge_Cuts`.
- Assemblage **Standard** (double face : composants sur F et B).

## Avant de valider l'assemblage
- Vérifier dans l'aperçu JLC la **rotation des pièces côté B**, surtout les LED SK6812MINI-E (montage inversé : corps dans la découpe). Leur assemblage par JLC n'est pas garanti → prévoir de les souder à la main (MSL 5a : étuver avant).
- Pièces sans LCSC, à souder soi-même : switches DUROCK (29), slider RV1 (ALPS RS60112A6A0C fourni, ou Bourns PTA6043-2015DPB103 = C17555413).
- Composants traversants (connecteurs JST, jack, header U10) : JLC peut les monter (option THT) ou à souder à la main.
- DNP exclus : R9, R13–R15, R18–R20, R23–R25, R27, R29, R129, Q2, R132, R133, J11.
