# v105 - Survivor ab lobby me khud harkat karta hai

Pehle: Kanishk har 10 second me apna rifle clip chalata tha, Survivor bas khada rehta tha.
Ab: Survivor bhi wahi schedule follow karta hai - 10 s khada, ek harkat, harkat khatam hone ke 10 s baad agli. Teen harkatein baari-baari se:
1. Haath hilana (wave) - daaya haath side me, kalai hilti hai, sir halka idhar-udhar.
2. Khushi (cheer) - dono haath upar V me, halka hilna.
3. Kamar par haath + idhar-udhar dekhna.
Harkat ke dauran wo Kanishk ki tarah camera ki taraf mud jaata hai aur turntable ruk jaata hai.  Haath se ghumaoge to wahi pehle jaisa.

## Files
NAYI: SurvivorIdle.kt (teeno harkat ke angles). BADLI: LobbyAvatarView.kt (schedule + hook). Game ke andar (match) koi badlav nahi.

## Tuning
SurvivorIdle.DUR = harkat ki lambai (s). 10 s ka gap: LobbyAvatarView me `svWait >= 10.0`.
Angles SurvivorIdle.apply me: armRz = haath side me / upar, foreRz = kalai ka mod, headYaw = sir ghumana.

## Test nahi hua
Compile / phone par dekha nahi (Android SDK nahi). Angles skin() ke sign-niyam se nikaale hain (left arm outward = negative, right = positive).
Agar koi haath galat taraf ghoome (peeche / body ke andar), to us harkat ke angle ka sign ulta kar do aur batao, main theek kar dunga.
