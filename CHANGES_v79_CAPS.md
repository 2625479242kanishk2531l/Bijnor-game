# v79 - CAPS: 3 DIFFERENT CAPS (STORE > FASHION > CAPS) + FIT FIXES
Three caps, three different shapes (tools/cap_v78/caps_v80.py):
- **RED BASEBALL CAP** (`cap_red_baseball`, 299): structured round crown, 6 panels, star badge, long curved visor.
- **BROWN FLAT CAP** (`cap_brown_flat`, 349): low, wide 8-panel newsboy cap - tight band, crown balloons outwards and sags forward, short stiff brim, tweed weave.
- **GREY WOOL BEANIE** (`cap_grey_beanie`, 249): ribbed knit, folded dark cuff low on the forehead, crown slumps backwards, pom-pom. No visor.
- (The earlier "BLACK SNAPBACK" looked too much like the red cap and was replaced by the flat cap.)
Fit fixes: old red cap was too wide/loose and had a flat disc on top -> tighter outline of head+hair, thinner shell, round superellipse crown that closes above the highest hair level, smoother visor ends. Hairstyle lifted 0.8 mm off the scalp.
Verified (tools/cap_v78/verify_caps_v80.py, real inside-the-lining test on ~76-89 k head/hair points): 0 points outside any cap, worst clearance hair->lining 1.4-2.1 mm, cap >= 2.1 mm from skin/brows/lashes/ears, >= 5.9 mm from the quiff hairstyle (cap + hairstyle together), glasses (all 6) >= 18 mm (beanie) / >= 31 mm (others), >= 106 mm from neck/chest for +-0.9 rad head nod. 100 % on head bone 11. In-game: bots never wear caps (cap = null), player draw uses Wear.cap by default.
store.json: everything before the red cap is byte-for-byte unchanged; caps + hairstyle re-packed (26 items), new store pictures, manifest.txt synced. Re-pack: `python3 tools/cap_v78/pack_caps_v79.py` then `python3 tools/sync_manifest.py` (needs the restored character, see protect_character.py). source_assets/ is NOT in the zip.
Not testable here: the Android build itself (no Gradle/SDK) - build once and check the store preview.
