# v83 KANISHK - Stage B (PARTIAL)

## Done
- app/src/main/java/com/bijnor/game/KnPose.kt (NEW): rifle-animation pose engine ported from the preview HTML to Kotlin
  (pure maths, no Android classes). Compiled with kotlinc and compared with the HTML in a browser (17 test cases:
  all 220 clip key frames areas, idle<->rifle blend): bone matrices error ~1e-8, gun + hand matrices exact.
- tools/kn_tmap.py + tools/kn_tinv_kotlin.txt: native-rig -> survivor-rig matrices (TINV) for putting the Survivor's
  clothes on the native Kanishk pose.
- KnPose.kt is NOT used by the game yet (no behaviour change), so the Stage A build is unchanged.

## NOT done (see list in chat)
1. KnShowcase.kt: GL drawing (18-bone shader with finger curl, M4A1 gun) - data is ready in kn_native.json/.bin, kn_gun.png
2. LobbyAvatarView: use it; STORE preview = rifle loop; LOBBY = idle 10 s -> animation once -> idle 10 s -> repeat
3. Same size as Survivor (Kanishk is ~4.6 % shorter: 2.045 vs 2.139 -> scale 1.046)
4. Survivor's clothes on Kanishk: store.json needs fit["kanishk"] for every item + Cloth.CFG["kanishk"] (hide prims 8,9,10 top, 11 pants, 12 shoes, 15 cap; cut arm prim 14)
5. CREDITS.md / ASSET_LICENSES.md / LICENSE_STATUS.md: M4A1 by IT'z Tamjid (CC-BY-4.0) credit is mandatory; Kanishk model/animation source unknown
6. Nothing compiled with Android SDK / tested on a phone (run the GitHub Actions build)
