# v65 - 2 T-shirts removed from the store (4 tops left)

Removed completely: DESERT STRIPE TEE (tee_desert_stripe) and CROSSHAIR V-NECK (tee_crimson_crosshair).
Store TOPS now: RAGLAN TEE, OLIVE SWEATER, HENLEY TEE, WHITE TEE.

- assets/store/store.json: both items AND their mesh data are gone from the binary blob (blob 6.75 MB -> 5.50 MB, file 9.03 MB -> 7.37 MB); offsets of the later items were re-based, their data is byte-identical to v64.
- assets/store/tee_desert_stripe.jpg, tee_crimson_crosshair.jpg: deleted.
- assets/manifest.txt: both picture lines deleted; sizes of store.json and credits.txt updated (0 mismatch).
- credits.txt / CREDITS.md / tools/extract_credits.py / ASSET_LICENSES.md: the "2 T-shirts" entries removed.
- tools/make_clothes.py: the two tee generators removed (now 6 items = pants only). tools/tops_v15/build_proc.py and tools/tops_v16/fix_colour_pictures.py deleted (only built these two tees); pack.py / fix_geometry.py / verify_lining.py cleaned.
- No Kotlin change was needed: the store lists whatever store.json holds.
