# v92 - asli pahaadiyan (map ab scale jaisa flat nahi)

## Kya galat tha
v57 ka relief bahut dheere dheere badalta tha (400-900 m lambi lehrein, slope ~1 deg), isliye chalte waqt zameen flat hi lagti thi.
Upar se har ghar / sadak ke aas-paas ka bada flat hissa hills ko dabaa deta tha.

## Ab (tools/make_relief.py, original tools/orig/bijnor_flat_v52.bin se)
- Pahaadiyan 100-400 m chaudi, 10-20 m oonchi (max ~20 m, pehle ~10 m). Slope aam taur par 2-3 deg, pahaadi par 8-12 deg, sabse tez ~20 deg.
- Khule maidan halke upar-neeche (rolling), ghar ke aas-paas ki jagah "katora" (bowl) jaisi - ghar 2.40 m par baked hain isliye pahaadi ke upar crater na bane,
  ghar ke paas slope halki (0.11 m/m), sadak ke paas 0.20 m/m, door khule ilake me 0.20 m/m.
- Hard clip hata ke tanh (soft limit): ab pahaadi ki choti / ghati ka tala chapta nahi.
- Barish ke gadde (puddle pits) ab pahaadi par nahi bante (crater jaise dikhte the).
- Sadak ke dono taraf 10 m (pehle 4 m) bilkul flat: render mesh me vertex 12.8 m door hai, kam margin par mesh asphalt ke upar nikal aata tha.
- Zameen ki sabse neechi height 1.3 m hi hai (ghar 2.40 m par hain, samundar ke paas flat) - isliye "neechi" jagah sirf ~1 m (+ gadde ~1 m) neeche jaati hai,
  baaki sab zameen upar uthti hai.

## Jo FLAT hi hai (jaan boojh ke)
Har ghar + 18 m, har sadak + 10 m, spawn ke 36 m, samundar kinaare 40 m. Bijnor shehar ka beech ka hissa ghar/sadak se bhara hai, isliye wahan flat hi rahega.

## Kotlin change (chhota)
MapData.buildTerrain: zameen ka rang ab 14 m tak height ke saath badalta hai (pehle 7.5 m par ruk jaata tha), aur dhalaan ka mitti-rang 0.15 slope tak.
Baaki saara game code (chalna, camera, goli, bots, ped) height grid se hi chalta hai - koi aur badlav nahi.

## Check (yahan chalaye)
- Ghar ke footprint + 6 m me ground 2.40 m (max farq 2.4 cm, 1137 ghar).
- tools/check_relief.py: sadak ke upar mesh nikalna 0.22 % / worst 13 cm (v57: 0.25 % / 13 cm) - koi regression nahi.
- manifest.txt sync (bijnor.bin ka size).

## Test nahi hua
Kotlin compile / phone test nahi hua (yahan Android SDK nahi). GitHub Actions se build karke dekhna:
1. Khule maidan me chalo - saaf chadhai / utraai dikhe, camera zameen ke andar na jaye.
2. Pahaadi ke upar se door ke ghar dikhe, goli pahaadi ke aar-paar na jaye.
3. Pahaadi ke paas ke ghar ke aas-paas "katora" jaisi zameen, darwaze par koi seedhi deewar nahi.
4. Pedon ka lagna pahaadi par bhi theek.

## Aur oonchi / kam oonchi chahiye?
tools/make_relief.py ke upar: H_STD (13 -> bada = oonchi), HI (34, max), SLOPE_ROAD / SLOPE_HOUSE (dhalaan). Phir:
`python3 tools/make_relief.py` aur `python3 tools/sync_manifest.py`.
