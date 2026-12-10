# v98 - skydive music + realistic sound upgrade

## 1) Skydive music (naya, original)
- Jaise hi player plane se JUMP dabata hai, music fade-in hoke bajta hai; freefall aur parachute dono me chalta hai; zameen par landing ke baad apne aap fade-out hoke band ho jata hai.
- Player mar jaye / match khatam ho / game pause ho / app background me jaye to bhi band ho jata hai (pause khulne par wahin se chalta hai).
- Music ka file: app/src/main/assets/audio/skydive_drop.ogg - ye is game ke liye naya compose kiya gaya original track hai (126 BPM, E minor). Kisi game / gaane se copy nahi hai, isliye copyright ka issue nahi.
- Settings > SOUND ka Music ON/OFF aur volume isi par bhi lagta hai (lobby music jaisa). Code: DropMusic.kt, trigger: GameRenderer.ambience().

## 2) Real sound upgrade (SoundFx.kt + GameRenderer.kt)
- Goli lagne ki awaaz ab sunai deti hai: patthar / diwar, lakdi, mitti, paani - har cheez par alag awaaz (player aur bots dono ki goliyon ke liye, door ke hisab se halki / der se).
- Reload ab teen hisson me: magazine nikalna -> daalna -> slide/bolt, animation ki timing par. Weapon badalne par rukh jata hai.
- Footsteps: bahar ghaas / mitti ki 3 awaaz, ghar ke andar pakki zameen ki 3 awaaz, ghutne tak paani me chalte time paani ki awaaz.
- Har goli / kadam ka pitch thoda alag (ek hi sample baar baar nahi lagta).
- Gunshot / blast: awaaz pehle tez aur chamakdaar, phir gehri hoke dabti hai (asli jaisa), aur khule me / ghar ke andar / door se alag reverb tail.

## Test nahi hua
Kotlin compile / phone par test nahi hua. GitHub Actions se build karke suno. Awaaz tez / halki lage to SoundFx.kt me us recipe ka gain (doosra number) badlo; music ka volume Settings me.
