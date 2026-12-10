# v66 - lobby buttons STORE / CHARACTER / VAULT now stand out (ultra highlight)

Problem: the three left lobby buttons were blue-on-blue glass plates and almost vanished into the sunset background.
Fix (LobbyView.kt + GlowUi.kt, drawing only - touch areas / actions unchanged):
- New Glow.menuPlate(): black drop shadow, strong pulsing cyan + gold outer glow, solid deep-navy body with a top gloss, cyan inner rim,
  thick (4.2 dp) gold border + white hairline. The glow "breathes" (each button a little out of step).
- Buttons are bigger: 60 dp high x 250 dp wide (small screens 48 x 200); gold shield badge 18% bigger.
- Labels bigger and bolder: white text with a thick black outline (auto-shrinks if the plate is narrow).
- Chevrons >> are thick gold with a black shadow.
- The profile bar / coin bar / Settings still use the old Glow.plate().
NOT compiled here (no Android SDK): build with GitHub Actions "Build Bijnor" and look at the lobby.
