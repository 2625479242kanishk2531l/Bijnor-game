# v87 - HTML (Wong) animations: WALK, RUN, JUMP game mein lag gaye (PARTIAL)

LAGA (data replace, purane tables hata diye):
- Locomotion.kt: walk + run ab HTML ke clips se (left/right alag curve, torso lean/twist/roll, arms). Run cadence 3.57 steps/s.
- JumpData.kt + JumpAnim.kt: jump ab HTML ke "jump" clip se (time constants badle).
- Ye sab bots par bhi lagta hai (same CharModel).

DATA TAIYAR, par game code mein NAHI laga:
- Locomotion.kt mein Loco.crouch() (HTML sit / sitwalk) - CharacterModel crouch block aur skinBaked abhi purane hain.
- VaultData.kt (window jump) - trigger + CharacterModel hook abhi nahi.
- Prone / crawl (lie, crawl) abhi purane hi hain.

NOT compiled (Android SDK / kotlinc nahi tha), phone par test nahi. GitHub Actions build ke `e:` lines bhejna agar fail ho.
Tools: tools/wong_anim/ (bake.js -> retarget.py -> gen_kotlin.py).
Licence: HTML ka run "Free Fire running animation GLB" se bana hai - source/licence unknown, Play Store se pehle check karo. Purane jump ka LukeDale65 credit ab is jump par lagu nahi hota.
