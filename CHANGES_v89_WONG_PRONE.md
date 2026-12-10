# v89 - HTML (Wong) animations: PRONE (lie) + CRAWL ab game mein lage hain (face-down)

Pehle se lage (v87/v88): WALK, RUN, JUMP, SIT, SIT-WALK, WINDOW JUMP.
Ab LAGA (v89):
- Face-down prone: HTML ke "lie" (still, breathing) aur "crawl" (moving) clips. Legs, torso, pelvis roll hamesha clip se; arms bhi clip se (rifle na ho to).
  Rifle ke saath arms gun pose mein rehte hain.
- Naye files: ProneData.kt (generated), ProneAnim.kt (sampler). CharacterModel.skinOld me prone block badla (quaternion limbs).
- Purane leopard-crawl formulas sirf BACK (face-up) pose aur swim ke liye bache hain (HTML me wo pose nahi hai).
- hipY prone 0.17 -> 0.19.
- Tools: tools/wong_anim/gen_prone_kotlin.py, sim_prone.py.

NAHI badla: Gun Walk/Run (game ka pistol pack, reload/fire ke liye).
NOT compiled with Android SDK, phone par test nahi. Build fail ho to `e:` lines bhejna.
- Prone crawl cadence 0.45 -> 0.85 (Gait.omega): crawl cycle ~1 s, kam foot-sliding.
