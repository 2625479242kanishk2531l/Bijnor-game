# v73 - 2 MORE GLASSES in the STORE (FASHION > glasses icon): now 3 pairs
- (later additions: v74 PINK SQUARE, v75 BLUE CAT-EYE, v76 SILVER SLIM - see CHANGES_v74_GLASSES3.md, CHANGES_v75_GLASSES4.md, CHANGES_v76_GLASSES5.md)
- New item **GOLD AVIATOR SHADES** (cat "glasses", 299 coins): thin polished-gold wire frame, teardrop lenses (wider at the top), amber -> orange gradient lens with a sun streak, gold nose pads + hinges.
- New item **RED ROUND SHADES** (cat "glasses", 299 coins): glossy red round sport frame, cyan / teal mirror lenses, silver pads + hinges.
- The 3 pairs are clearly different from each other: BLACK WAYFARER (black frame, dark blue lens), GOLD AVIATOR (gold frame, amber lens, teardrop shape), RED ROUND (red frame, cyan mirror lens, round shape).
- Both are fitted to the survivor's own face with the same pipeline as v72 (measured after FaceTune): frame never closer than 3 mm to the face, arms 5+ mm clear of skin / hair, pads touch the nose, 100 % skinned to bone 11 (the head bone). Same item format ("cat": "glasses", fit.survivor) -> NO Kotlin change needed: the store grid, 3D preview, BUY / WEAR / REMOVE, lobby avatar, save / login sync all work per id.
- store.json: the 15 old items and the old blob are byte-for-byte unchanged (new data only appended: 15 -> 17 items). New pictures store/sunglasses_gold_aviator.jpg + store/sunglasses_red_round.jpg, manifest.txt synced (store.json size + 2 new lines).
- Tools: tools/glasses_v72/glasses_mesh.py now has STYLES + use(name) (black_wayfarer output is bit-identical to v72), new tools/glasses_v72/pack_glasses_v73.py (idempotent), verify_glasses.py takes a style name:
  `python3 tools/protect_character.py restore` -> `python3 tools/glasses_v72/verify_glasses.py gold_aviator` -> `python3 tools/glasses_v72/pack_glasses_v73.py` -> `python3 tools/sync_manifest.py`
  (delete source_assets/character_restored afterwards, never ship the plain character files).
