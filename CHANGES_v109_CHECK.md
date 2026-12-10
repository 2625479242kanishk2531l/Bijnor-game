# v109 - v107 (ped) + v108 (sky) ki jaanch

## Jo jaancha aur theek nikla
- tools/audit_v57.py: 0 FAIL, 0 WARN (ghar, sadak, spawn).
- Saari 77 Kotlin files: bracket ( ) { } [ ] barabar, koi class / fun / val do baar declare nahi, `Object.naam` wale sab hawale maujood.
- Naye pine jungle ka Python copy asli bijnor.bin + houses.bin par chalaya: 55 jungle + 500 akele pine = 8606 naye ped, jungle apni maang ka ~99 % bhar jaata hai, 0 ped sadak par, sabse neecha ped 1.3 m ooncha zameen par (paani / kinara nahi). Placement ~30 000 try = bahut halka.
- Sky shader ka CPU preview: saaf din, sooraj ki taraf, toofan - teeno theek.

## Jo sudhara
- TreeSystem.spotOk: har try par 1137 gharon ka loop tha. Ab har 64 m cell ke sirf apne ghar dekhta hai (nateeja bilkul wahi, par game shuru hone me kam der). `houseCells` init{} se PEHLE declare hai (Kotlin me property init ka kram).
- Satellite map par ped ke dot 2.1 -> 1.6 px: 8600 naye ped ke saath jungle thoda saaf dikhe, sadak na dhake.

## Abhi bhi nahi hua
Kotlin compile / phone par dekhna (Android SDK nahi). GitHub Actions build karke dekho, error aaye to `e:` wali lines bhejo.
