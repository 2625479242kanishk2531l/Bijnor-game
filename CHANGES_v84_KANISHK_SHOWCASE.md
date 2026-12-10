# v84 - Kanishk: rifle animation in lobby + store, Survivor's clothes, same height

## What is new
- **KnShowcase.kt (new)**: draws the 18-bone Kanishk (kn_native.*) with the rifle animation (KnPose.kt), the finger-curl shader of the HTML (fingers close around the grips) and the textured M4A1 (kn_gun.png).
- **LobbyAvatarView.kt**: Kanishk is drawn by KnShowcase.
  - LOBBY: he stands for 10 s, plays the rifle clip once (3.7 s), stands 10 s after it ended, plays it again, and so on. While the clip runs he turns to face the camera.
  - STORE preview (usePreview): the rifle clip runs in a loop. Drag still turns him.
  - If the 18-bone model cannot be loaded the old 11-bone model is drawn (no crash).
- **Same height as the Survivor**: Kanishk (2.045) is scaled by KN_K = 1.046 (Survivor 2.139). Showcase: scale S = 1.2048 * KN_K. Match / game model (CharRenderer.draw): model matrix * KN_K.
- **Survivor's clothes on Kanishk** (tops, pants, shoes, glasses, caps, hairstyles; lobby, store, match, bots):
  - Cloth.CFG["kanishk"] (11-bone game model) and Cloth.CFG["knnative"] (18-bone showcase). Items without their own fit use fit["survivor"], so store.json is unchanged (no extra APK size).
  - Top worn: his shirt / vest / tie (prims 8, 9, 10) are hidden, bare skin arms (tube) are drawn from the shoulder to just below the elbow where his own forearm / hand mesh (prim 14) starts. Pants: prim 11 hidden. Shoes: prim 12 hidden (ankles, prim 13, stay). Store hairstyle or cap: his flat cap (prim 15) is hidden (new WearCfg.capHide).
  - Game model: cloth positions are scaled by 1 / KN_K (WearCfg.scale) because the whole model is drawn KN_K bigger.
  - Showcase: cloth bone matrix = nativeBone[SB2N[b]] * TINV[b] (tools/kn_tmap.py, S = 1.2048 * 1.046; table in KnShowcase.TINV and tools/kn_tinv_kotlin.txt).
- CharRenderer: FS, MATS_KN and cloth are now internal (shared with KnShowcase).
- Docs: CREDITS.md, assets/credits.txt (in game), tools/extra_credits.txt, tools/extract_credits.py, ASSET_LICENSES.md, LICENSE_STATUS.md; asset manifest re-synced (credits.txt size).

## Checked here (no Android SDK / Kotlin compiler / phone in this environment)
- Shaders (KnShowcase.VS / GVS / GFS, CharRenderer.FS) compile and link in WebGL2 (same GLSL ES 3.00).
- A WebGL2 harness with the real shaders, bone matrices of the HTML animation and the TINV table rendered Kanishk in 3 rifle poses wearing t-shirt / jeans / sneakers / cap / sunglasses, sweater / cargo pants / boots / hairstyle and his own suit: clothes follow the animation, gun in both hands, fingers curled.
- NOT compiled and NOT run on a phone: send the `e:` lines of the GitHub Actions build if the build fails.

## Still open
- Licence / source of the Kanishk model + the rifle animation clip (see LICENSE_STATUS.md). The M4A1 is a Free Fire fan model (CC-BY): replace before a Play Store release.
