# v71 - 2 NAYE JUTE (total 4 shoes) - v70 par kaam

## Kya jodha
Pehle se 2 juta the (BLACK RED RUNNER, WHITE BLUE RUNNER - dono ek hi sneaker design, sirf rang alag). Ab 2 aur, jo un dono se **shape + rang + design** me alag hain:
- **BROWN LEATHER BOOT** (`boot_brown_leather`, 299) - moti lug-wali sole, heel block, tan leather, silai wala toe cap, peetal (brass) eyelets, cream laces, padded collar.
- **OXBLOOD FORMAL SHOE** (`derby_oxblood`, 299) - patli welted sole, stacked heel, gehra laal (oxblood) leather, burnished toe cap par chhote perforation dots, patli kali laces.
Ab STORE > FASHION > juta icon me 4 juta: 2 runner + boot + formal shoe, sab alag.

## Fit (character ke pair par)
- Dono ek hi measured foot envelope (foot_profile.json) par loft hue, jaise runners - isliye pair ke naap me. Right foot = bone 4, left = mirror (bone 3), animation (chalna / daudna / baithna / kudna) me pair ke saath hilta hai.
- Sole ka neecha hissa character ke zameen-contact par (boot -4.8 mm, formal -4.4 mm; runner -4.5 mm) - zameen me dhansta ya hawa me latakta nahi.
- Verify (Python, numeric): 6 store pants ke saath **0 poke-through**, hem aur juta ke beech clearance boot >= 13.7 mm, formal >= 15.9 mm. Character ki apni trouser: boot 1 vertex 0.75 mm, formal 1 vertex 0.13 mm (nazar nahi aata; runner jaisa).
- store.json check: purane 12 items (dono runners samet) byte-for-byte same; naye items ke index range / bone ids / weights / blob offsets sahi.

## Code
- **Kotlin me koi badlaav nahi** - v70 ka juta system (Cloth.kt / CharacterModel.kt / StoreView.kt / Account.kt / LobbyAvatarView.kt) data-driven hai, naye items `cat: "shoes"` se apne aap shoes section, 3D preview, BUY / WEAR me aa jate hain.
- Assets: store/store.json (+ boot_brown_leather.jpg, derby_oxblood.jpg), manifest.txt (sizes sync), credits (CREDITS.md + assets/credits.txt).
- Tools: tools/shoes_v69/shoe_mesh2.py (generator), pack_shoes2.py (store.json me jodta hai, dobara chalane par safe), verify_fit2.py (STYLE=boot|derby), verify_store2.py, render_preview2.py.

## Test
- Android SDK / Kotlin compiler yahan nahi tha, lekin is baar Kotlin file chhui hi nahi - sirf data (store.json + pictures + manifest) badla. Phone par dekhna: STORE > FASHION > juta icon > BUY / WEAR.
- store.json ab 10.3 MB (pehle 8.7 MB); manifest me size sahi hai, isliye "Damaged file" nahi aayega.
- Purane note ka bacha hua: verify_fit ka heel-tip "COVER" warning (script artefact, dono naye juton me bhi) - game me asar nahi, kyunki character ka apna sneaker store shoes ke saath chhupa rehta hai.

## Update (audit ke baad, aakhri halat)
- Heel fix: character ki heel wall ke peeche juta ~1.6 mm chhota padta tha (COVER worst 16.7 mm). Ek extra heel slice jodi -> ab worst ~4 mm (sirf hidden original sneaker ka kinara).
- Collar thoda aur andar (0.3 mm -> 3 mm shrink): character ki apni trouser ke saath poke-through ab runner/formal 0, boot 0.03 mm.
- Boot ke lug ab zameen-contact se neeche nahi jaate.
- Chaaron juton ko dobara pack kiya (dono runners ka mesh bhi naye heel/collar ke saath badla); baaki 10 store items byte-for-byte same.
- Pose: juta aur pants ka ankle dono 100% shin bone (4 / 3) par weighted hain, isliye har animation me ek saath hilte hain (check kiya).
- Kotlin: kuch nahi badla; wiring padh kar dekhi (CharacterModel / Cloth / StoreView / Account / LobbyAvatarView), koi galti nahi mili, lekin compile yahan nahi hua.
- Final verify (chaaron juton, packed store.json se): 6 store pants ke saath 0 poke-through, clearance runner >= 14.8 mm, boot >= 14.5 mm, formal >= 16.7 mm; apni trouser: runner 0, formal 0, boot 0.03 mm. Chaaron ki 3D render (jeans ke saath) dekhi - sab seedhe, pair ke naap me.
- Abhi bhi nahi hua: Kotlin compile (yahan compiler nahi) aur phone par game chala kar dekhna. GitHub Actions build / phone par STORE > FASHION > juta icon se check karo.
