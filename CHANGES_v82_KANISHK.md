# v82 KANISHK (PARTIAL - Stage A only)

Done (NOT compiled, NOT tested on a phone):
- Characters.kt: KANISHK added (599 coins).
- Account.kt: Account.ownsChar(), Store.fixProfile() (unowned character falls back to survivor). MainActivity calls it at start.
- ui/char_card_kanishk.png rebuilt (640x1000 RGBA, no distortion, no baked plate; code draws the plate).
- CharacterSelectView / StoreView: per-character card art (ui/char_card_<id>.png), unowned card shows "BUY IN STORE" and cannot be selected.
- StoreView.onPreviewChar -> LobbyAvatarView.previewChar: tapped PRESET card is shown on the 3D avatar.
- CharacterModel.kt: loads "kanishk" (falls back to survivor if it fails), own MATS_KN table, alpha test (uAT) only for Kanishk, FaceTune / head re-weight / blink only for survivor.
- Assets checked: kanishk.json/.bin, kn_native.json/.bin and all textures decode, offsets fit, manifest synced.

NOT done: KnShowcase.kt (rifle animation in lobby/store). Pose math was verified in Python against the HTML (error ~1e-7) but is not yet in Kotlin.
Licences still to add: M4A1 "Free Fire M4A1 gun - Anime version" by IT'z Tamjid, CC-BY-4.0 (credit mandatory); source/licence of the Kanishk model and animations still unknown.
