# v86 WONG ANIMATION - sirf DATA taiyaar (Kotlin code abhi NAHI laga)

Kiya gaya:
- HTML (wong_3d_freefire_new_jump.html) ke saare animations Node se bake kiye: idle, walk, run, sit, sitwalk, lie, crawl, jump, newjump (window vault).
- File: app/src/main/assets/models/anim/wong.anim (94128 bytes, manifest.txt mein add).
- Format: header "WNGA", clipCount, K=75. Har frame = 18 bone local quaternion (x,y,z,w, game axes, F=diag(-1,1,-1) conjugated) + root offset (x,y,z).
- Bake script: tools/wong_anim/bake.js

NAHI kiya (abhi baaki):
- WongAnim.kt (loader + retarget 18 bone -> game ke 12 bone), CharacterModel.kt / JumpAnim.kt / GameRenderer.kt mein hook, window-jump trigger.
- Game mein purane animations abhi bhi chal rahe hain. Is zip ko build karne par gameplay mein koi badlav nahi dikhega.
- Arms ke liye bind-pose correction chahiye (game ke arms neeche, HTML ka rig T-pose jaisa).
