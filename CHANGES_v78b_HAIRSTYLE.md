# v78b - HAIRSTYLE: BLONDE QUIFF FADE (STORE > FASHION > CAPS section, 399 coins)
- New item `hair_blonde_quiff` (cat "cap", so it is listed in the same CAPS section as the red cap). Must be BOUGHT first, then WEAR / REMOVE like every other item; it is put on the character's head automatically (store live preview, lobby, in-game).
- Look: faded sides + back (stubble -> black, wavy hairline), longer blonde-brown top with a raised front. Grown from the survivor's own scalp outline (tools/cap_v78/hair_mesh.py), 100 % on the head bone (11), so it turns / nods with the head.
- The character's own hair (prim 5) is hidden while it is worn (`WearCfg.hairHide`); taking the hairstyle off brings the original hair back.
- Own equip slot "hair" (`Wear.hair`, `account.eqCat["hair"]`, `StoreView.slotOf`): hairstyle AND cap can be worn together. The hairstyle is shorter than the original hair, so the red cap still fits over it (checked: >= 13 mm gap to the cap lining). Bots draw `hair = null`.
- store.json: 22 old items + red cap blob unchanged, new data appended (23 -> 24 items), + store/hair_blonde_quiff.jpg, manifest synced.
- Known limits: only ONE hairstyle so far; colour is vertex colour (no strand texture); Android build not run in the authoring environment - build once and check the store preview.
