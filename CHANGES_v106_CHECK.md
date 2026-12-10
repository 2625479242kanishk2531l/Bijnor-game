# v106 - v104 + v105 ki jaanch

## Jo gadbad mili aur theek ki
- STORE / VAULT me Survivor lagaataar harkat (loop) karta tha - kapde try karte waqt haath upar/side me aakar top ko dhak dete. Ab wahan bhi lobby jaisa hi 10 s ka schedule hai (10 s khada, ek harkat). (LobbyAvatarView: svAction(dt, false))

## Jo jaancha aur theek nikla
- Haath ke angles ka ganit (rotZ/rotX ka kram, kandhe x = +-0.27): wave me kalai seedhi upar, cheer me haath upar-bahar V me, kamar par haath me haath kamar ki unchai (~1.0) aur badan ki seema par. Koi haath peeche / badan ke andar nahi.
- Harkat ke weight 0 par pose bilkul khade pose jaisa (AIR zeros = RELAXED), isliye shuru / ant me jhatka nahi.
- Naam-takraav (ns, sw, b) aur bracket check: MapData / GrassSystem / LobbyAvatarView / SurvivorIdle me koi nahi.
- Zameen ke rang ke zones (Kotlin hash ko Python me utaar kar): ~28 % sookhi mitti, ~27 % ghani ghaas, baaki halki ghaas. Ghaas ~58 % zameen par ugne ki ijaazat.
- audit_v57.py: 0 FAIL, 0 WARN. check_relief.py: sadak par mesh worst 6.5 cm.

## Abhi bhi nahi hua
Kotlin compile / phone par dekhna (Android SDK nahi). GitHub Actions build karke dekho, error aaye to `e:` wali lines bhejo.
