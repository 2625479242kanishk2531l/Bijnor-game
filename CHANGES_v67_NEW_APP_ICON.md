# v67 - new game icon (the BIJNOR BATTLEGROUND 3D art)

The old launcher icon (vector pot/shape) is removed everywhere; the supplied artwork is the app icon now.
- res/mipmap-{mdpi..xxxhdpi}/ic_launcher.png + ic_launcher_round.png: the artwork (48/72/96/144/192 px).
- res/mipmap-anydpi-v26/ic_launcher(.xml, _round.xml): adaptive icon = softly blurred artwork as background + the whole artwork in the safe zone (nothing is cropped by round / squircle masks).
- res/drawable-nodpi/ic_launcher_bg_art.png, ic_launcher_fg_art.png (432 px) added; old drawable/ic_launcher_foreground.xml and ic_launcher_monochrome.xml deleted.
- PLAY_STORE/assets/icon-512.png: the exact artwork, 512x512 - upload this in Play Console > Store listing > App icon.
- AndroidManifest.xml unchanged (it already points to @mipmap/ic_launcher / ic_launcher_round). No Kotlin / game code changed.
