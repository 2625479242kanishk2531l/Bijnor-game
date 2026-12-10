# v108 - asli aasmaan (sky)

Pehle sky sirf ek seedha rang tha (flat colour). Ab har frame me pehle poora aasmaan banta hai, uske upar duniya.

## Kya hai
- Neela gradient: kshitij (horizon) par halka neela - wahi rang jisme door ki zameen ka fog ghulta hai (isliye zameen aur aasmaan jud jaate hain) - sir ke upar gehra neela.
- Sooraj: disc + chamak, theek wahan jahan se duniya ki roshni aa rahi hai (shader ka SUN).
- Chalte hue badal: saaf mausam me kuch safed badal, baarish / toofan me kaale-grey badal jo poora aasmaan dhak lete hain. Sooraj ki taraf ke kinare chamakte hain.
- Bijli chamakne par aasmaan bhi chamakta hai. Sooraj badal ke peeche chhup jaata hai, toofan me dim.
- Scope (lens) wale pass me bhi sky dikhta hai. Plane / freefall me bhi.
- Koi image / asset nahi, sab shader me. Zameen ke piksel par badal ka hisaab nahi hota, isliye sasta hai. Gfx "low" me badal ki chhaya wala hissa band.

## Files
- Naya: `SkyDome.kt`
- `GameRenderer.kt`: `private val sky = SkyDome()`, `sky.init()` onSurfaceCreated me, `sky.draw(...)` scenePass me glClear ke turant baad (3 chhoti line).

## Badalna ho to (SkyDome.kt, fragment shader)
- Badal zyada / kam: `float lo = mix(0.50, 0.22, uCloud);` (0.50 ko 0.42 karo = zyada badal, 0.58 = kam).
- Badal ki raftaar: `uT * 0.010`, `uT * 0.004`.
- Aasmaan ka neela: `vec3(0.10, 0.31, 0.72)` (sir ke upar ka rang).

## Abhi bhi nahi hua
Kotlin compile / phone par dekhna nahi hua (Android SDK nahi). Shader ka CPU par numpy se preview dekha (neela gradient + badal + toofan theek), par asli GPU par nahi chala. GitHub Actions build karke dekho; shader me error aaya to logcat me tag `SkyDome` dekho aur wo line bhejo (tab purana flat rang apne aap wapas aa jaata hai).
