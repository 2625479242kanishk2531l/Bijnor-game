# v95 - jungle me chidiyon ki halki awaaz

## Kya jodha
- Tumhari video (43874.mp4) ki audio se shuru ke 5 second kaat diye (usme shuru ka thump tha), 250 Hz se neeche ki gurgurahat hata di, aakhri ruka hua hissa bhi hata diya.
- Loop seamless banaya (2.5 s crossfade), beech me jhatka nahi aata. Halka smooth reverb (1.7 s) mix kiya.
- Do MP3 (assets/audio/):
  - birds_jungle.mp3 = khuli jagah ke liye (reverb ke saath)
  - birds_jungle_indoor.mp3 = ghar ke andar ke liye (halka dabba hua, chhote kamre jaisa reverb)
- Game me kab bajti hai:
  - sirf player ke LAND hone ke baad (airState == 3), jahaz / freefall / parachute me nahi.
  - Player ke 45 m ke andar jitne zyada asli ped (patthar / jhaadi nahi), utni awaaz (0 se 1). Do-char akele ped ya sadak ke kinare ke ped = lagbhag kuch nahi. Jungle nahi = awaaz bilkul band.
  - Paani (nadi / talab) 40 m ke andar ho to awaaz thodi si badh jaati hai.
  - Ghar ke andar: agar ghar ke paas (45 m) jungle hai to andar bhi halki awaaz aati hai (dabi hui); jungle nahi to andar bhi nahi.
  - Chalte hue andar / bahar jaane par 1.2 s me smooth badalti hai. Shuru me 4 s me dheere dheere aati hai, jungle chhodne par 3 s me gayab.
  - Pause, match khatam, paani ke neeche, sound OFF = band.
- Awaaz: golee ki awaaz ka lagbhag 6 % (slider kahin bhi ho). Volume slider (Prefs.vol) ke saath chalti hai.

## Tune karna ho to
- SoundFx.kt: `BIRD_GAIN` (0.065). Aur dheemi = 0.05, thodi zyada = 0.10. `BIRD_INDOOR` (0.7) = ghar ke andar kitni.
- TreeSystem.kt: `JUNGLE_R / JUNGLE_LO / JUNGLE_HI` (45 m, 2.0, 5.0). Chidiya jaldi chahiye = LO / HI kam karo, kam jagah = badhao.

## Test nahi hua
Kotlin compile / phone test nahi hua (yaha build ka tareeka nahi hai). GitHub Actions se build karke dekhna: jungle me awaaz, ghar ke andar, aur jungle se bahar band hona. Agar mp3 decode fail hua to game bina chidiya ke chalta hai (crash nahi).

## Verify me mile aur theek kiye
- Awaaz slider ke saath galat badh rahi thi (slider 100 par golee ka ~11 %). Ab golee jaisa hi clamp, har slider par ~6 %.
- "Ghar ke andar hai ya nahi" har frame check hota tha; ab ~3 baar per second (halka).
- Dusra track fail hone par pehla track leak hota tha; ab release hota hai.
- Match chhodne / pause / app background par awaaz band hoti hai (silence -> stopAll -> birds band) - check kiya.
## Dhyan do (license)
Awaaz tumhari video 43874.mp4 se li gayi hai. Agar wo video / awaaz kisi stock site ki hai to Play Store par dalne se pehle uska license / credit check karo (CREDITS.md me jodna pad sakta hai).
