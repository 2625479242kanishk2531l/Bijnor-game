# v93 - ghaas (grass.glb se)

## Kya jodha
- Naya `GrassSystem.kt`: ghaas ke tuft (grass.glb ka "Reeds" model, 168 vertex / 150 triangle) - ek hi instanced draw call, hawa se hilte hain.
- Assets: `models/grass/reeds.bin` + `reeds.png` (tools/make_grass.py se bane), manifest sync ho chuka.
- GameRenderer: shader me uMode 9 (ghaas) + uTreeOn 2 (ghaas ka hilna), draw trees ke baad.

## Kahan lagti hai / kahan nahi
- JHUND (patch) me - map ka ~37 % hissa, baaki khali mitti (Free Fire jaisa). Patch ~45 m bade, andar 14 m ke chhote khali gaddhe.
- Nahi: sadak ke 2.5 m ke andar, ghar ke 6 m ke andar, shehar (BijnorLabels ke andar), paani / samundar kinaara, spawn ke 8 m, jahaz / parachute me udte waqt.
- Ghaas me collider nahi - bas chalte ho.

## Size (GrassSystem.kt ke upar, companion object)
H_MIN / H_MAX = 0.55 / 1.05 m (ghutne se kamar). Ghaas badi chahiye to H_MAX badhao.
PATCH_START (0.56): badhao = kam / chhote jhund. PATCH_SIZE (45): jhund ka size. GAP_SIZE (14): jhund ke andar khali jagah.
Dikhne ki doori: low 28 m / mid 40 m / high 55 m (GameRenderer me `gr.draw(...)`).

## Test nahi hua
Kotlin compile / phone test nahi hua (yahan Android SDK nahi). GitHub Actions se build karke dekhna:
1. Khule maidan me jhund dikhe, beech me khali jagah, sadak / ghar ke paas na ho.
2. FPS: bhaari jagah par kam ho to range kam karo ya MAXI / N ghatao.
3. Ghaas ka rang: bahut peela / kaala lage to `tools/make_grass.py` me `col` (dark/light) badlo, phir script chalao.

## LICENCE - zaroori
grass.glb = Sketchfab "Standard" licence (Georgeous, sketchfab.com/3d-models/grass-674d42354f6348a7a85fc06a7f004db5), CC nahi.
Play Store par dalne se pehle licence padho / model khareedo ya ghaas ka apna model banao. ASSET_LICENSES.md me UNVERIFIED likha hai.

## v93b - jaanch ke baad sudhar
- Ghaas ab cliff / na-chalne-layak jagah (terrainBlocked) par nahi lagti.
- Camera ke bilkul paas ke tuft chhote ho jaate hain (0.35x), taaki ghaas poori screen na dhake.
