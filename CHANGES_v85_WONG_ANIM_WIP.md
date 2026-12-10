# v85 WONG ANIMATION - ADHURA (code abhi game mein nahi laga)

Koi Kotlin code badla nahi gaya. Sirf jaanch hui:
- HTML ka rig (18 bones) = kn_native rig. Game ka player 12-bone rig use karta hai.
- Retarget: game ka rig HTML rig ko Y axis par 180 deg ghumaya hua hai (x aur z ulte). R_game = F * R_html * F, F = diag(-1,1,-1).
- Jump ke liye sirf JumpAnim.sample(t, out) badalna kaafi hai (15 columns, JumpData jaisa).
- Walk/run ke liye Loco.sample (Locomotion.kt) badalna hai. Crouch aur prone ke liye CharacterModel.skinOld ke crouch/prone block.
- HTML ka window jump trigger game mein nahi hai, alag se banana hoga.
