# v103 - burnt drums + wearable oil barrel

## 1. Burst drums change colour
- A drum that was shot to pieces is no longer just darker: BLUE stays blue but looks scorched black, RED turns ORANGE with black soot (a few glowing cracks).
- Same look as before for the flat stump (28 % height); it is no longer dimmed to 25 %.
- Code: BarrelSystem.kt (fragment shader, instance param w = burnt).

## 2. Wearable oil barrel (like the video)
- New loot type LootType.BARREL (Loot.kt). 40 ruptured red barrels (orange + black) lie on the map: 20 beside houses, 20 in fields / roadsides.
  At least 70 m from each other and 14 m from every shootable drum. They are NOT the shootable drums: shootable drums can never be worn.
- Pick it up like any loot (tap the row "OIL BARREL (WEAR)"): it is worn at once, the character stands INSIDE the barrel, only the legs show below it
  (third-person body, GameRenderer.drawPlayerBody -> BarrelSystem.drawWorn). The gun model is hidden while wearing; no prone inside a barrel.
- Take it off ONLY from the BACKPACK: row "Oil Barrel - WEARING - TAP TO TAKE OFF" (orange button). It then disappears by itself (no item is dropped).
- Disguise: a bot cannot spot you beyond 18 m while you stand still in the barrel and do not shoot (Bots.disguised). Remove the one line
  `botSys.disguised = ...` in GameRenderer.kt if you do not want this.
- A red drum that explodes within 6 m still kills you, barrel or not.

## Re-check fixes (v103b)
- Worn barrel is now 1.70x (was 1.52x) and starts 0.34 m above the feet: the character is 1.96 m tall (1.78 x PLAYER_K 1.10), the old size left the head outside.
- Burnt-drum shader now uses highp: the soot noise needs it, on mediump the black patches would have turned into flat bands.
- Backpack panel: one row more than before, so the row height shrinks on small screens (panel always fits).

## Files
BarrelSystem.kt, Loot.kt, GameRenderer.kt, GameScreen.kt, Bots.kt.
Not compiled and not tested on a phone (no Kotlin / Android build here).
