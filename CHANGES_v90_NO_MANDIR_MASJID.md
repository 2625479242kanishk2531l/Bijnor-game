# v90 - map se SAARE mandir, masjid (aur shikhar jaisi mukut wali clock tower) jad se hata diye (v89 ke upar)

Game sirf maje ke liye hai, dharm / religion ke hisaab se nahi bata hona chahiye. Isliye map me mandir ya masjid ki shakl ki koi imaarat nahi rakhi.

## Kya mila
v52 me mandir / masjid hata diye gaye the, lekin v54 ne houses.bin dobara v43 ke template library se banaya aur wo wapas aa gaye the:
95 mandir (template 67-69) + 68 masjid (template 70-71) = 163 imaarat (1307 me se).
Dobara jaanch (har template ki shakl render karke dekhi): 7 clock tower (template 75-76) ke upar chhota stepped mukut hai jo mandir ke shikhar jaisa dikhta hai.
User ne kaha "ek bhi imaarat na bache", isliye wo bhi hata diye.

## Kya badla
- `app/src/main/assets/models/houses/houses.bin`: 170 imaarat (95 mandir + 68 masjid + 7 clock tower) poori tarah hata di -
  unka block (collision boxes, floors / seedhi / chhat surfaces, loot points), unke darwaze + khidkiyan (1037 pieces) aur instance entry.
  7 templates (67-71, 75-76) bhi file se nikal diye; baaki templates ka number badal gaya (Kotlin me kuch hard-coded nahi tha).
  Imaarat 1307 -> 1137, templates 78 -> 71, darwaze / khidkiyan 11652 -> 10615, collision boxes 67032 -> 61307, loot points 7330 -> 6505.
  File 19,759,436 -> 18,244,816 bytes.
- `app/src/main/assets/models/houses/roofs.bin`: wahi 170 entries hata di (houses.bin ke saath ek-ek ka mel zaroori hai). 835,184 -> 710,051 bytes.
- `manifest.txt`: dono files ke naye size (warna start par "Damaged file" aata).
- `tools/houses/tpl_lib.py`, `make_houses_v43.py`, `make_houses_towns.py`: 'mandir', 'masjid', 'clock' templates / placement lists se hata diye taaki houses dobara generate karne par wapas na aayen.
- Kotlin code me koi badlav nahi. `bijnor.bin` (zameen / sadak) nahi chhua: jahan imaarat thi wahan ab khuli sapaat zameen hai.

## Bache hue imaarat (1137)
64 ghar, 719 dukaan, 132 dhaba, 57 godown, 47 school, 44 petrol pump, 58 paani ki tanki (water tower), 9 hospital, 7 bank.

## Jaanch (Python, poori file)
- Bache hue 1137 blocks, templates aur instances original ke bilkul barabar (byte-by-byte), sirf numbering badli.
- Bache hue sabhi 71 templates ki shakl render karke dekhi: koi gumbad, minaar, shikhar ya stepped mukut nahi.
- Har bacha darwaza / khidki kisi na kisi bache hue ghar ke andar hai; hataye gaye footprints me koi darwaza nahi bacha; roofs.bin ki har entry apne ghar se mel khati hai.
- Kotlin code me dome / minaret / shikhar jaisa koi shape-builder nahi (grep).

## Dhyan do
- `tools/houses/out_v43/sites_v43.txt` (purana adhura output) me abhi bhi purani list hai; wo game me use nahi hota.
- Kotlin yahan compile nahi hua (Android SDK nahi hai); is badlav me Kotlin ko chhua hi nahi. Phone par: shehron me ghoom kar dekho ki FPS / crash na ho.
- Clock tower wapas chahiye (bina mukut ke) to bata dena; original v89 zip me wo maujood hain.
