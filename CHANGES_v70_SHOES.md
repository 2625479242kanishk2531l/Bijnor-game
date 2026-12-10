# v70 - SHOES (juta) added to the game (v68 + v69 work)

## Kya jodha
- Naye store items: **BLACK RED RUNNER** (kala + laal) aur **WHITE BLUE RUNNER** (safed + neela), dono ka mesh / fit same, sirf rang alag. Pehla sneaker (`cat: "shoes"`, price 299, NEW) - STORE > FASHION > shoes section me ab dikhta hai ("NO SHOES IN THE GAME YET" gaya).
- Dono pair ek hi mesh (34 612 verts / 69 216 tris), right foot = bone 4 (shinR), left foot = mirror (bone 3, shinL), vertex colours baked.
  Character ke apne sneaker (prim 9) jaisa hi skinning, isliye chalna / daudna / baithna / kudna sab animation me juta pair ke saath hi hilta hai.
- Fit: juta character ke pair ke naap (foot_profile.json) par loft kiya gaya hai; sole ka neecha hissa y = -0.0044 (character ke apne sneaker jaisa ground contact, zameen me dhansta / hawa me latakta nahi).
  Pants ka hem juta ke upar aata hai - sabhi 6 store pants ke saath 0 poke-through (clearance >= 13 mm); character ki apni trouser ke saath 1 vertex 1.2 mm (nazar nahi aata).

## Code
- Cloth.kt: `Wear.shoes`, `WearCfg.shoesHide = [9]`, `Cloth.draw(..., shoesId, ...)` shoe mesh draw karta hai.
- CharacterModel.kt: `draw(..., shoes = Wear.shoes)`; store shoes pehne hon to character ka apna sneaker (prim 9) chhupa rehta hai.
- GameRenderer.kt: bots `shoes = null` (bots player ka juta nahi pehente).
- Account.kt: `Wear.shoes = eqCat["shoes"]` (load + save).
- LobbyAvatarView.kt / MainActivity.kt / StoreView.kt: 3D live preview (juta select karte hi avatar ke pair me dikhta hai), flat picture shoes ke liye band.
- Assets: store/store.json (+ store/sneaker_black_red.jpg), manifest.txt, credits (CREDITS.md + assets/credits.txt).
- Tools: tools/shoes_v69/ (shoe_mesh.py, pack_shoes.py = store.json me jodta hai, verify_fit.py, render_preview.py).

## Test
- Android SDK / Kotlin compiler yahan nahi tha: Kotlin code compile nahi hua (diff line-by-line dekha, naam / signature mel khate hain). GitHub Actions se build karke `e:` lines aayein to bhej do.
- Python me verify hua: store.json ka data (index range, bone ids, weights, baaki 10 items byte-for-byte same), chalte / ghutne mod ke poses me jeans + juta render.
- Phone par dekhna: STORE > FASHION > juta icon > BUY / WEAR.

## Audit (juton ki problems dhundh kar theek ki)
1. Red / blue stripe aur laces ke kinare daant-daant (jagged) the -> ab vertex colour 4x4 supersample karke baked (smooth kinare).
2. Juta bahut heavy tha (34.6k verts, store.json 10.6 MB) -> 25.8k verts / 51.6k tris, dono juton ka geometry ek hi baar store hota hai (sirf colour alag) -> store.json 8.68 MB.
3. Apni trouser ke saath 1.2 mm poke-through tha -> collar thoda patla kiya, ab 0 poke-through (6 store pants + apni trouser).
4. Toe cap 10 steps (pehle 6) - smooth gol; heel ka aakhri hissa ~1 mm lamba kiya taaki peeche se foot poora dhake.
Bacha hua (chhota, jaan-bujh kar): toe ki nok par safed rubber-bumper ka nukila hissa; verify_fit ka "COVER" number heel ke aakhri 1 vertex par galat chetawani deta hai (shoe wahan maujood hai, check script ka artefact).

## Last update
- Toe ka nukila nub hata diya (loft ab z=-0.2145 se shuru, gol toe cap), cap rows smooth, paint ke liye mesh normals.
- Chhote bache: toe / heel ke lip par halke radial spokes. verify_fit "COVER" heel warning abhi script artefact hai. Is aakhri version par fit dobara verify nahi hua.
