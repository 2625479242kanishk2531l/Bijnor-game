# v104 - oonchi/neechi zameen + Free Fire jaisa zameen ka rang

## 1. Oonchai / gehrai (tools/make_relief.py -> assets/maps/bijnor.bin)
- Map ke bade hisse (1-2 km) ab ya to UNCHE (highland / plateau, +26 m tak) ya NEECHE (basin, charo taraf oonchi deewar) hain. Beech me pehle jaisi lehrati pahaadiyan.
- Sabse oonchi jagah ab ~40 m (pehle ~20 m). Ghar ke paas halka katora (dhalaan 0.15), ghar se door dhalaan badhti jaati hai, isliye pahaadi ooncha uthti hai par ghar crater me nahi baithta. Sadak ke paas 0.34. Max slope ~29 deg, aam taur par ~4.6 deg.
- Neeche ke basin ka tala chhoti-chhoti unchai ke saath (bilkul sapaat nahi).
- Ghar, sadak, spawn, samundar kinara BILKUL FLAT hi hain (ghar 2.40 m par baked hain). Isliye shehar / gaon ke beech me zameen utni nahi uthti; khule maidan me asar sabse zyada dikhega.
- Sadak ke dono taraf flat margin 10 m -> 13 m (check_relief.py: sadak ke upar mesh nikalna worst 6.5 cm, pehle 13 cm).
- Neeche ki hadd (1.3 m) jaan-bujh kar nahi badli: sea level 0 m hai, usse neeche jaate hi talaab/paani ban jaata. Gehraai "aas-paas ki pahaadi se" mehsoos hogi.

## 2. Zameen ka rang (MapData.buildTerrain)
- Samundar ke paas bilkul safed-krim ret (55 m tak poori safed, 130 m tak dheere dheere mitti me badalti hai).
- Kahin sookhi pakki khaki mitti (bare ground), kahin halki ghaas wali hari zameen, kahin ghani hari ghaas. Bade ~300 m ke ilaake, noise se.
- Pahaadi ke upar ka sookha-peela rang kam kiya (pehle hari zameen peeli ho jaati thi). Ret par dhalaan/unchai ka rang nahi chadhta.
- Minimap / badi map isi rang se bante hain, to wahan bhi naya rang dikhega.

## 3. Ghaas ke tufts (GrassSystem.spotOk)
- Ghaas ab sirf hari zameen par (bare ground par nahi) aur ret (samundar ke 70 m ke andar) par bilkul nahi.

## Badle gaye files
MapData.kt, GrassSystem.kt, tools/make_relief.py, assets/maps/bijnor.bin, CHANGES_v104_RELIEF_GROUND.md

## Test nahi hua
Kotlin compile / phone test yahan nahi ho sakta. GitHub Actions se build karke dekhna; error aaye to `e:` wali lines bhej dena.
Tuning: make_relief.py me H_STD, `26.0 * HL` (highland ooncha), `17.0 * BS` (basin), SLOPE_* ; phir `python3 tools/make_relief.py` aur `python3 tools/sync_manifest.py`.
Rang: MapData.buildTerrain me bare / lite / thick / sand ke numbers.

## Purani check scripts
tools/houses/audit_map.py aur check_houses.py purane (sirf 7 baked ghar ke zamane ke) hain - ORIGINAL v103b par bhi crash / FAIL dete hain, mere badlav se nahi. Ab ke liye sahi checks: tools/audit_v57.py (0 FAIL) aur tools/check_relief.py (sadak par mesh worst 6.5 cm).
