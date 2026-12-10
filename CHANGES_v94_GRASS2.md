# v94 - doosri ghaas (grass__1_.glb, hare patte wali)

## Kya jodha
- `grass__1_.glb` (Sketchfab "Grass" by Cosmic_dust, CC-BY-4.0) se hare blade-wala tuft: 4 layer ke blades me se ~52 blades chune, har blade 28 se 8 triangle kiya
  -> ek tuft = 416 triangle (tools/make_grass2.py -> models/grass/blades.bin + blades.png, 4 blade photo ek atlas me).
- GrassSystem ab 2 kisam ki ghaas rakhta hai: 0 = reeds (lambi, sukhi-hari), 1 = blades (chhoti, hari). Alag-alag ~70 m ke ilakon me:
  kahin sirf reeds, kahin sirf blades, beech me mix (KIND_A / KIND_B).
- Shader: uMode 10 (blades). Wahi jhund / khali jagah / sadak-ghar-paani se doori ke niyam.

## Size (GrassSystem.kt companion)
Blades: BH_MIN / BH_MAX = 0.45 / 0.85 m. Reeds: H_MIN / H_MAX = 0.55 / 1.05 m.
Zyada blades chahiye to KIND_A / KIND_B ko neeche karo (0.2 / 0.45); kam chahiye to upar (0.55 / 0.8).

## Credit (CC-BY-4.0 - zaroori)
"Grass" by Cosmic_dust, https://sketchfab.com/3d-models/grass-f2f2bddb2728483a9105c5f5114eb15e, CC-BY-4.0.
Changes: sirf kuch blades chune, triangle kam kiye, texture ek atlas me joda. credits.txt / CREDITS.md me jodna hai (neeche jod diya).

## Test nahi hua
Kotlin compile / phone test nahi hua. GitHub Actions se build karke dekhna: ghaas ka rang, FPS (tuft ab 150 ya 416 triangle).
(credit credits.txt / CREDITS.md / ASSET_LICENSES.md me jod diya gaya hai. Play Store listing ke "full description" me bhi credit block me yeh line jodna: PLAY_STORE/store_listing.md.)
