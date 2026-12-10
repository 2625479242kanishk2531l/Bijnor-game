# v96 - lobby music ("On & On" - Cartoon, Jeja ft. Daniel Levi, NCS)

## Kya jodha
- Tumhari mp4 se gaana nikala, awaaz barabar ki (-16 LUFS, ek jaisi), end ka khaali hissa hataya -> assets/audio/lobby_on_and_on.mp3 (3:25, 128 kbps stereo).
  Source video ka audio hi 48 kbps tha, isse behtar quality nahi ban sakti.
- Naya LobbyMusic.kt:
  - Lobby dikhte hi gaana apne aap shuru (1.5 s me dheere se). Lobby ke andar KISI bhi panel me jao (Store, Vault, Character, Profile, Exchange, Settings...) gaana chalta rehta hai, restart nahi hota.
  - START dabate hi (match loading shuru) 0.6 s me fade-out ho kar band. Match ke baad lobby me wapas aate hi shuru se phir bajta hai.
  - App background me jaye to ruk jata hai, wapas aaye to wahin se chalta hai. Gaana loop me bajta rehta hai.
- Settings > SOUND me do naye option:
  - "Lobby music" ON / OFF
  - "Lobby music volume" slider (0-100, default 60). Slider hilate hi awaaz live badalti hai.
  - Ye "Sound effects" aur "Volume" se alag hain: effects band karne se gaana band nahi hota, aur gaana band karne se effects band nahi hote. RESET ALL se default (ON, 60) ho jata hai.
- Prefs me music / musicVol save hote hain (app band karke kholne par yaad rehte hain).
- CREDITS.md aur in-app credits.txt me NCS ka credit jod diya.

## LICENSE - zaroor padho
NCS ki policy: video game me NCS music use karna "commercial use" maana jata hai (game free ho tab bhi) aur uske liye NCS ke saath Commercial License Agreement chahiye (https://ncs.io/usage-policy). Free license sirf YouTube / Twitch jaise content ke liye hai. Game ko Play Store par dalne se pehle NCS se license le lo, warna ye gaana hata dena (assets/audio/lobby_on_and_on.mp3 + LobbyMusic hook) ya apna / license wala gaana lagao.

## Test nahi hua
Kotlin compile / phone test nahi hua. GitHub Actions se build karke dekhna: lobby me gaana, panel badalna, START par band, Settings slider / toggle.
