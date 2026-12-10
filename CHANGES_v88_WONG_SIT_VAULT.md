# v88 - HTML (Wong) animations: SIT / SIT-WALK aur WINDOW JUMP ab game mein lage hain

Pehle se lage (v87): WALK, RUN, JUMP.
Ab LAGA (v88):
- SIT / crouch + sit-walk: HTML ke "sit" aur "sitwalk" clips (Loco.crouch). CharacterModel.skinOld ka purana crouch formula hata diya.
  Bina gun: legs + torso + arms HTML ke sit pose se. Gun ke saath (pistol pack, skinBaked): legs aur baithne ki gehrai HTML se, chest/arms/gun pack ke aim pose mein (gun na hile).
- WINDOW JUMP: HTML ka "newjump" clip (VaultData) ab JumpAnim.kt mein VaultAnim + JumpAnimState.vault se chalta hai.
  Body ka rotation (pitch/roll/yaw hip ke around) CharacterModel.skinOld mein lagaya, torso roll/twist bhi.
  Trigger (GameRenderer.windowVault + MapData.windowAhead): window ki taraf JUMP dabao -
  * chalte hue: sabut (intact) glass toot jata hai (glass sound + bots ko awaaz), phir vault animation chalti hai
  * khade hue: sirf pehle se tooti (broken) window par vault chalta hai
  Physics wahi purani jump (6.2 m/s) hai, sirf animation badli hai. Sill 0.7 m hai, jump 0.96 m uthta hai.

NAHI badla:
- Prone / crawl (lie, crawl) abhi purane hi hain: HTML crawl ke hath ka retarget stable nahi nikla (forearm angles beech mein flip hote hain).
- Gun Walk / Gun Run (HTML) - game mein pehle se pistol animation pack hai, wahi chal raha hai.

NOT compiled (Android SDK / kotlinc nahi tha), phone par test nahi. Sirf bracket check hua. GitHub Actions build ke `e:` lines bhejna agar fail ho.
Licence: HTML ke clips ka source/licence unknown (v87 note dekho), Play Store se pehle check karo.

## Update (aakhri): prone / crawl ke liye tool joda (game code mein abhi NAHI laga)
- tools/wong_anim/prone_quat.py: HTML "lie" + "crawl" ko quaternion se retarget karta hai (Euler angle crawl mein gimbal par toot rahe the, knee 3.5 rad tak ja raha tha).
  FK check: thigh / shin / upper arm / forearm ki direction ka error ~0 deg, frame-to-frame step < 8 deg. Yani data ab saaf nikalta hai.
- tools/wong_anim/prone_extract.py: pehla (Euler + DP) prayog, reference ke liye.
- Game mein prone / crawl abhi bhi purane hain. Agla step: ye quaternion data Kotlin table banakar CharacterModel ke prone block mein lagana.
- Gun Walk / Gun Run: HTML mein bhi walk / run ki legs + torso hai aur bandook par haath IK se lagte hain; game mein wahi (Loco legs + pistol pack ka IK) pehle se chal raha hai.
