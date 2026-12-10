# v107 - map par ped bahut zyada (🌲 pine / spruce jungle)

Dono video jaise lambe, gehre hare pine ped ab map par ghane jungle me lagte hain.

## Kya badla (sirf TreeSystem.kt)
- 2 naye pine ped: spruce (taaza hara) aur fir (peela-hara, dhoop wala). Purana gehra pine bhi hai. Teeno 2-2 shape me.
- Naya step 5 `place()` me: 55 pine jungle (radius 40-130 m, har jungle me ~100-300 ped) + 500 akele pine kheton me. Kul ~9000 naye ped.
  Purane ped apni jagah hi hain (naya alag random stream). Naye ped bhi purane niyam se: sadak par nahi, shahar / ghar ke paas nahi, paani me nahi.
  Jungle ke ped bade (scale 1.0-1.6, ~10-15 m ooncha).
- Speed ke liye LOD: 70 m se door ka pine halka copy (~330 triangle, pura wala ~2200). Plane / freefall se door ke pine thode patle kiye (500 m ke baad har 2ra, 1000 m ke baad har 4tha).
- MAXI 640 -> 1000 (ek shape ke kitne ped ek frame me).
- Naye ped solid hain (trunk se takra sakte ho), satellite map par bhi dikhte hain, chidiya wali jungle awaaz bhi ghane jungle me badhegi.

## Kam / zyada karna ho to (TreeSystem.place(), step 5)
- `FOREST_COUNT = 55` jungle ki ginti, `FOREST_DENSITY = 0.0065f` ghanapan (0.01 = bahut ghana), `LONE_PINES = 500`.
- Phone slow chale to FOREST_COUNT ya FOREST_DENSITY kam karo. `LOD_R2` (70 m) ko kam karo to aur halka.

## Abhi bhi nahi hua
Kotlin compile / phone par dekhna nahi hua (yahan Android SDK nahi). GitHub Actions build karke dekho, error aaye to `e:` wali lines bhejo.
