# v68 - coin / diamond / "+" bar highlighted (ultra)

Same treatment as the lobby buttons (v66). ProfileBar.kt + GlowUi.kt only; hit areas, data and everything else unchanged.
- Coin + diamond plate now uses Glow.menuPlate(): black shadow, pulsing cyan + gold glow, deep-navy body, thick gold border.
- Coin (+20 %), diamond (+15 %) and the numbers (+17 %, white with a thick black outline) are bigger; coin and diamond glows are stronger; the divider is gold.
- "+" button: bigger, pulsing gold + white glow, thick dark border, bold black plus with a white edge.
- Profile plate (avatar / name / level) NOT touched. The bar is also used in STORE / CHARACTER screens, so it looks the same there.
Not compiled here (no Android SDK) - build with GitHub Actions and check the lobby.
