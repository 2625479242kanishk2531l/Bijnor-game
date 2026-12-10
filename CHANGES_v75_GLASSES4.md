# v75 - 5th GLASSES: BLUE CAT-EYE SHADES (FASHION > glasses icon)
- New item **BLUE CAT-EYE SHADES** (cat "glasses", 299 coins): glossy royal-blue frame with raised outer corners (cat-eye), lime-green gradient lens. Now 5 pairs: BLACK WAYFARER, GOLD AVIATOR, RED ROUND, PINK SQUARE, BLUE CAT-EYE.
- Same pipeline / format as v72 - v74 (style `blue_cateye` in tools/glasses_v72/glasses_mesh.py, packed by tools/glasses_v72/pack_glasses_v75.py). Fit check: frame >= 3 mm from the face, arms >= 5 mm clear, pads touch the nose. No Kotlin change.
- store.json: 18 old items + blob byte-for-byte unchanged, new data only appended (18 -> 19 items), + store/sunglasses_blue_cateye.jpg, manifest.txt synced.
