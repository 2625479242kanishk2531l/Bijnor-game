package com.bijnor.game

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioTrack
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import java.nio.ByteOrder
import android.media.SoundPool
import android.os.Handler
import android.os.Looper
import java.io.File
import java.io.FileOutputStream
import java.util.concurrent.ConcurrentHashMap
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.pow
import kotlin.math.sin
import kotlin.random.Random

/**
 * Sound engine. The HTML builds every effect with WebAudio oscillators + filtered noise (audio.event()).
 * Here the very same recipes (frequency sweeps, noise cut-offs, gains, delays from audio.event) are rendered once
 * into PCM, written as small WAV files in the cache and played with SoundPool (low latency, stereo pan, distance gain).
 * Loops: wind (freefall / parachute) and the aircraft motor.
 */
class SoundFx(private val ctx: Context) {
    val drop = DropMusic(ctx)   // v98: skydive music (jump from the plane -> landing)
    private val SR = 22050
    private var pool: SoundPool? = null
    private val ids = ConcurrentHashMap<String, Int>()
    private val loaded = ConcurrentHashMap<Int, Boolean>()
    private var windStream = 0
    private var motorStream = 0
    private val main = Handler(Looper.getMainLooper())   // v29: sound that travels far arrives late (speed of sound)

    // v45 REAL LOADING: the loading screen waits until every sound is synthesised AND loaded into the SoundPool
    @Volatile private var built = false
    @Volatile private var total = 0
    @Volatile private var builtAt = 0L
    val ready: Boolean get() = built && (loaded.size >= total || System.nanoTime() - builtAt > 4_000_000_000L)
    val progress: Float get() = if (ready) 1f else if (built && total > 0) (loaded.size.toFloat() / total).coerceAtMost(0.98f) else 0f

    init {
        val attrs = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()
        val sp = SoundPool.Builder().setMaxStreams(16).setAudioAttributes(attrs).build()
        pool = sp
        sp.setOnLoadCompleteListener { _, id, status -> if (status == 0) loaded[id] = true }
        Thread {
            try {
                val dir = File(ctx.cacheDir, "sfx"); dir.mkdirs()
                val all = renderAll(); total = all.size
                for ((name, pcm) in all) {
                    val f = File(dir, "$name.wav"); writeWav(f, pcm)
                    ids[name] = sp.load(f.absolutePath, 1)
                }
            } catch (e: Throwable) { /* no sound is better than a crash */ }
            finally { if (total == 0 || ids.size < total) total = ids.size; builtAt = System.nanoTime(); built = true }
        }.start()
    }

    /** v97: footsteps rotate between three different recordings, so walking never sounds like one sample on repeat */
    /** v98: footsteps rotate between three recordings per surface (grass / dirt outside, hard floor inside a house), so walking never sounds like one sample on repeat */
    private fun pick(n: String, indoor: Boolean = false): String {
        if (n != "step") return n
        val k = Random.nextInt(3)
        return if (indoor) (if (k == 0) "stepH" else if (k == 1) "stepH2" else "stepH3") else (if (k == 0) "step" else if (k == 1) "step2" else "step3")
    }

    // ------------------------------------------------------------------ playback
    private fun idOf(name: String): Int { val id = ids[name] ?: return 0; return if (loaded[id] == true) id else 0 }

    fun play(name0: String, gain: Float = 1f, pan: Float = 0f) {
        val name = pick(name0)
        if (!Prefs.sfx) return
        val id = idOf(name); if (id == 0) return
        val v = (Prefs.vol / 100f * gain * 1.6f).coerceIn(0f, 1f)
        if (v < 0.004f) return
        val l = v * (if (pan > 0f) 1f - pan else 1f); val r = v * (if (pan < 0f) 1f + pan else 1f)
        val tonal = name.startsWith("win") || name.startsWith("alert") || name.startsWith("pickup") || name.startsWith("heal") || name.startsWith("tap")
        val jit = if (tonal) 0f else if (name.startsWith("step")) 0.16f else if (name.startsWith("shot")) 0.05f else 0.08f   // v98: pitch varies a little on every play, like real life
        pool?.play(id, l, r, 1, 0, 1f + (Random.nextFloat() - 0.5f) * jit)
    }

    /** Same distance gain / pan as audio.position(): gain 1/(1+d*.12), silent beyond 95 m. */
    fun playAt(name: String, x: Float, z: Float, lx: Float, lz: Float, yaw: Float, gain: Float = 1f) {
        val dx = x - lx; val dz = z - lz; val d = hypot(dx, dz)
        if (d > 95f) return
        val pan = ((dx * cos(yaw) + dz * sin(yaw)) / max(4f, d)).coerceIn(-0.9f, 0.9f)
        play(name, gain / (1f + d * 0.12f), pan)
    }

    /** v29: sound made by the player himself: inside a house it rings with a short room reverb. */
    fun playOwn(name0: String, indoor: Boolean, gain: Float = 1f) {
        val name = pick(name0, indoor)
        play(if (indoor && ids.containsKey(name + "_in")) name + "_in" else name, gain)
    }

    /**
     * v29 REAL 3-D sound. dist = metres from the ears, walls = solid partitions in between (0..3), srcIn / lisIn = source / listener are under a roof,
     * range = how far this sound carries in the open air.
     *  - volume falls with distance and reaches zero at `range` (each wall cuts the range by 38 % and the volume by 40 %)
     *  - far sounds lose their highs and get an echo tail (name_far), sounds behind a wall are dull and thick (name_muf),
     *    sounds with both of you inside a house ring with a room reverb (name_in)
     *  - a sound that travels farther than 25 m arrives late: 343 m/s
     */
    fun playWorld(name0: String, dist: Float, pan: Float, walls: Int, srcIn: Boolean, lisIn: Boolean, range: Float, gain: Float = 1f) {
        val name = pick(name0, srcIn)
        if (!Prefs.sfx) return
        var r = range
        for (i in 0 until walls) r *= 0.62f
        if (dist >= r) return
        val k = 1f - dist / r
        var g = gain * k * k / (1f + dist * 0.03f)
        for (i in 0 until walls) g *= 0.6f
        var v = name
        if (walls > 0) v = name + "_muf"
        else if (dist > range * 0.35f) v = name + "_far"
        else if (srcIn && lisIn) v = name + "_in"
        if (!ids.containsKey(v)) v = name
        val p = pan * (if (walls > 0) 0.6f else 1f)
        val delay = if (dist > 25f) ((dist - 25f) / 343f * 1000f).toLong() else 0L
        if (delay <= 0L) play(v, g, p) else main.postDelayed({ play(v, g, p) }, delay)
    }

    /** level 0..1 for the freefall / parachute wind loop and the aircraft motor loop. */
    fun ambience(wind: Float, motor: Float) {
        val sp = pool ?: return
        loop("wind", wind, true, sp); loop("motor", motor, false, sp)
    }

    private fun loop(name: String, level: Float, wind: Boolean, sp: SoundPool) {
        val stream = if (wind) windStream else motorStream
        val v = if (Prefs.sfx) (level * Prefs.vol / 100f * 3f).coerceIn(0f, 1f) else 0f
        if (v < 0.003f) { if (stream != 0) { sp.stop(stream); if (wind) windStream = 0 else motorStream = 0 }; return }
        if (stream == 0) {
            val id = idOf(name); if (id == 0) return
            val s = sp.play(id, v, v, 1, -1, 1f); if (wind) windStream = s else motorStream = s
        } else sp.setVolume(stream, v, v)
    }

    // ------------------------------------------------------------------ v95 jungle birds (assets/audio/birds_jungle.mp3 + birds_jungle_indoor.mp3)
    // Two seamless-loop tracks (open air with soft reverb / inside a house, dull) are decoded once and looped with AudioTrack (no gap at the loop point).
    // Level 0..1 comes from the renderer (jungle density, water bonus). It fades in / out slowly and is kept at ~5-8 % of the loudness of a gunshot.
    private val BIRD_GAIN = 0.065f      // about 6 % of a gunshot at any volume slider position. Raise / lower to make the birds louder / softer (0.05 = very faint, 0.09 = still soft)
    private val BIRD_INDOOR = 0.7f      // inside a house the birds are a bit softer again
    @Volatile private var birdsReady = false
    private var birdsLoading = false
    private var bOut: AudioTrack? = null
    private var bIn: AudioTrack? = null
    private var bRun = false
    private var bCur = 0f
    private var bMix = 0f
    private var bLast = 0L

    /** call every frame. level 0..1 = how much jungle there is around the player (0 = no birds at all), indoor = player is under a roof. */
    fun birds(level: Float, indoor: Boolean) {
        val now = System.nanoTime()
        val dt = if (bLast == 0L) 0.016f else ((now - bLast) / 1e9f).coerceIn(0f, 0.25f)
        bLast = now
        val target = if (Prefs.sfx) level.coerceIn(0f, 1f) else 0f
        if (!birdsReady) { if (target > 0.01f && !birdsLoading) loadBirds(); return }
        val a = bOut ?: return; val b = bIn ?: return
        val rate = if (target > bCur) dt / 4f else dt / 3f        // slow fade in (4 s) and fade out (3 s)
        bCur += (target - bCur).coerceIn(-rate, rate)
        val ti = if (indoor) 1f else 0f
        bMix += (ti - bMix).coerceIn(-dt / 1.2f, dt / 1.2f)       // walking through a door: 1.2 s cross-fade open air <-> room
        try {
            if (bCur < 0.003f) { if (bRun) { a.pause(); b.pause(); bRun = false }; return }
            if (!bRun) { a.setVolume(0f); b.setVolume(0f); a.play(); b.play(); bRun = true }
            val base = (Prefs.vol / 100f * 1.6f).coerceAtMost(1f) * BIRD_GAIN * bCur   // same slider curve and clamp as play(), so the ratio to a gunshot stays the same
            a.setVolume((base * (1f - bMix)).coerceIn(0f, 1f))
            b.setVolume((base * BIRD_INDOOR * bMix).coerceIn(0f, 1f))
        } catch (e: Throwable) { /* no birds is better than a crash */ }
    }

    private fun loadBirds() {
        birdsLoading = true
        Thread {
            try {
                val o = decodeAsset("audio/birds_jungle.mp3"); val i = decodeAsset("audio/birds_jungle_indoor.mp3")
                if (o != null && i != null) { val t1 = loopTrack(o.first, o.second); val t2 = try { loopTrack(i.first, i.second) } catch (e: Throwable) { t1.release(); throw e }; bOut = t1; bIn = t2 }
                birdsReady = bOut != null && bIn != null
            } catch (e: Throwable) { birdsReady = false }
        }.start()
    }

    private fun loopTrack(pcm: ShortArray, sr: Int): AudioTrack {
        val attrs = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()
        val fmt = AudioFormat.Builder().setSampleRate(sr).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build()
        val t = AudioTrack(attrs, fmt, pcm.size * 2, AudioTrack.MODE_STATIC, AudioManager.AUDIO_SESSION_ID_GENERATE)
        t.write(pcm, 0, pcm.size)
        t.setLoopPoints(0, pcm.size, -1)
        t.setVolume(0f)
        return t
    }

    /** mp3 asset -> mono 16-bit PCM (MediaExtractor + MediaCodec). 30 ms fades at both ends hide the mp3 encoder padding at the loop seam. */
    private fun decodeAsset(path: String): Pair<ShortArray, Int>? {
        val f = File(ctx.cacheDir, "birds_" + path.substringAfterLast('/'))
        ctx.assets.open(path).use { ins -> FileOutputStream(f).use { ins.copyTo(it) } }
        val ex = MediaExtractor()
        var codec: MediaCodec? = null
        try {
            ex.setDataSource(f.absolutePath)
            var track = -1; var mime = ""
            for (k in 0 until ex.trackCount) { val m = ex.getTrackFormat(k).getString(MediaFormat.KEY_MIME) ?: ""; if (m.startsWith("audio/")) { track = k; mime = m; break } }
            if (track < 0) return null
            ex.selectTrack(track)
            val fmt0 = ex.getTrackFormat(track)
            var sr = fmt0.getInteger(MediaFormat.KEY_SAMPLE_RATE); var ch = fmt0.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
            val c = MediaCodec.createDecoderByType(mime); codec = c
            c.configure(fmt0, null, null, 0); c.start()
            val info = MediaCodec.BufferInfo()
            var buf = ShortArray(sr * 60); var n = 0
            var inDone = false; var outDone = false
            val t0 = System.nanoTime()
            while (!outDone && System.nanoTime() - t0 < 20_000_000_000L) {
                if (!inDone) {
                    val ii = c.dequeueInputBuffer(5000)
                    if (ii >= 0) {
                        val ib = c.getInputBuffer(ii)!!
                        val sz = ex.readSampleData(ib, 0)
                        if (sz < 0) { c.queueInputBuffer(ii, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM); inDone = true }
                        else { c.queueInputBuffer(ii, 0, sz, ex.sampleTime, 0); ex.advance() }
                    }
                }
                val oi = c.dequeueOutputBuffer(info, 5000)
                if (oi >= 0) {
                    val ob = c.getOutputBuffer(oi)!!
                    ob.position(info.offset); ob.limit(info.offset + info.size)
                    val sb = ob.order(ByteOrder.nativeOrder()).asShortBuffer()
                    val cnt = sb.remaining()
                    if (n + cnt > buf.size) buf = buf.copyOf(max(buf.size * 2, n + cnt))
                    sb.get(buf, n, cnt); n += cnt
                    c.releaseOutputBuffer(oi, false)
                    if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) outDone = true
                } else if (oi == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    val nf = c.outputFormat
                    sr = nf.getInteger(MediaFormat.KEY_SAMPLE_RATE); ch = nf.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                }
            }
            if (n < sr) return null
            val frames = n / max(1, ch)
            val mono = ShortArray(frames)
            for (k in 0 until frames) { var a = 0; for (q in 0 until ch) a += buf[k * ch + q].toInt(); mono[k] = (a / ch).toShort() }
            val fade = (sr * 0.03f).toInt().coerceAtMost(frames / 4)
            for (k in 0 until fade) { val g = k / fade.toFloat(); mono[k] = (mono[k] * g).toInt().toShort(); mono[frames - 1 - k] = (mono[frames - 1 - k] * g).toInt().toShort() }
            return Pair(mono, sr)
        } catch (e: Throwable) {
            return null
        } finally {
            try { codec?.stop() } catch (e: Throwable) {}
            try { codec?.release() } catch (e: Throwable) {}
            try { ex.release() } catch (e: Throwable) {}
        }
    }

    private fun stopBirds() {
        try { bOut?.pause(); bIn?.pause() } catch (e: Throwable) {}
        bRun = false; bCur = 0f; bMix = 0f; bLast = 0L
    }

    // v98: a reload is three sounds in the animation's rhythm (magazine out -> magazine in -> bolt / slide), not one clip
    private val reloadJobs = java.util.concurrent.CopyOnWriteArrayList<Runnable>()
    fun reloadSeq(total: Float) {
        cancelReload()
        val t = total.coerceIn(0.8f, 6f)
        for ((nm, f) in listOf("magOut" to 0.16f, "magIn" to 0.58f, "bolt" to 0.88f)) {
            val r = Runnable { play(nm, 0.9f) }
            reloadJobs.add(r); main.postDelayed(r, (t * f * 1000f).toLong())
        }
    }
    fun cancelReload() { for (r in reloadJobs) main.removeCallbacks(r); reloadJobs.clear() }

    fun stopAll() {
        drop.silence(); cancelReload()
        val sp = pool ?: return
        if (windStream != 0) sp.stop(windStream); if (motorStream != 0) sp.stop(motorStream); windStream = 0; motorStream = 0
        stopBirds()
    }

    fun release() {
        drop.release()
        main.removeCallbacksAndMessages(null); stopAll(); pool?.release(); pool = null
        try { bOut?.release(); bIn?.release() } catch (e: Throwable) {}
        bOut = null; bIn = null; birdsReady = false
    }

    // ------------------------------------------------------------------ synthesis (audio.tone / audio.hiss / audio.voice)
    private class Buf(val sr: Int, seconds: Float, seed: Int) {
        val d = FloatArray((seconds * sr).toInt())
        private val rnd = Random(seed)
        /** voice(): 5 ms exponential attack to `g`, then exponential decay to 0.0001 at `dur`. */
        private fun env(t: Float, dur: Float, g: Float): Float {
            val a = 0.005f; val g0 = max(g, 0.0002f)
            return if (t < a) 0.0001f * (g0 / 0.0001f).pow(t / a) else g0 * (0.0001f / g0).pow(((t - a) / (dur - a)).coerceIn(0f, 1f))
        }
        /** type: 0 sine, 1 triangle, 2 square, 3 sawtooth. Exponential frequency ramp f0 -> f1. */
        fun tone(f0: Float, f1: Float, dur: Float, g: Float, type: Int = 0, delay: Float = 0f) {
            val s0 = (delay * sr).toInt(); val n = (dur * sr).toInt(); var ph = 0.0
            val fe = max(15f, f1)
            for (i in 0 until n) {
                val idx = s0 + i; if (idx >= d.size) break
                val t = i.toFloat() / sr
                val f = f0 * (fe / f0).pow(t / dur)
                ph += f.toDouble() / sr
                val x = (ph - floor(ph)).toFloat()
                val w = when (type) { 0 -> sin(2.0 * PI * x).toFloat(); 1 -> 4f * abs(x - 0.5f) - 1f; 2 -> if (x < 0.5f) 1f else -1f; else -> 2f * x - 1f }
                d[idx] += w * env(t, dur, g)
            }
        }
        /** v98: noise whose brightness falls while it fades (bright crack -> dark rumble) - how real blasts and gunshots die away. */
        fun sweep(dur: Float, g: Float, c0: Float, c1: Float, delay: Float = 0f) {
            val s0 = (delay * sr).toInt(); val n = (dur * sr).toInt()
            var y1 = 0f; var y2 = 0f
            for (i in 0 until n) {
                val idx = s0 + i; if (idx >= d.size) break
                val t = i.toFloat() / sr
                val c = c0 * (c1 / c0).pow(t / dur)
                val a = (1.0 - exp(-2.0 * PI * c / sr)).toFloat()
                y1 += a * ((rnd.nextFloat() * 2f - 1f) - y1); y2 += a * (y1 - y2)
                d[idx] += y2 * 2f * env(t, dur, g)
            }
        }
        /** v97: band-pass noise (resonant filter) around `center` Hz: gun cracks, clicks, cloth, metal, gravel. */
        fun bp(dur: Float, g: Float, center: Float, q: Float = 1.5f, delay: Float = 0f) {
            val s0 = (delay * sr).toInt(); val n = (dur * sr).toInt()
            val f = (2.0 * sin(PI * center.coerceAtMost(sr / 6.5f) / sr)).toFloat(); val k = 1f / q
            var lo = 0f; var bd = 0f
            for (i in 0 until n) {
                val idx = s0 + i; if (idx >= d.size) break
                val t = i.toFloat() / sr
                val hi = (rnd.nextFloat() * 2f - 1f) - lo - k * bd; bd += f * hi; lo += f * bd
                d[idx] += bd * 1.6f * env(t, dur, g)
            }
        }
        /** white noise through a 2-pole low-pass at `cutoff` Hz. */
        fun hiss(dur: Float, g: Float, cutoff: Float, delay: Float = 0f) {
            val s0 = (delay * sr).toInt(); val n = (dur * sr).toInt()
            val a = (1.0 - exp(-2.0 * PI * cutoff / sr)).toFloat()
            var y1 = 0f; var y2 = 0f
            for (i in 0 until n) {
                val idx = s0 + i; if (idx >= d.size) break
                val t = i.toFloat() / sr
                y1 += a * ((rnd.nextFloat() * 2f - 1f) - y1); y2 += a * (y1 - y2)
                d[idx] += y2 * 2.2f * env(t, dur, g)
            }
        }
    }

    private fun ev(seconds: Float, seed: Int = 1, f: (Buf) -> Unit): ShortArray {
        val b = Buf(SR, seconds, seed); f(b)
        return ShortArray(b.d.size) { (b.d[it].coerceIn(-1f, 1f) * 32000f).toInt().toShort() }
    }

    private fun renderAll(): Map<String, ShortArray> {
        val m = LinkedHashMap<String, ShortArray>()
        // shot index = weapon slot: 0 long gun, 1 short gun, 2 sniper
        m["reload"] = ev(0.36f, 5) { it.hiss(.1f, .13f, 2800f); it.tone(330f, 110f, .055f, .12f, 2); it.hiss(.09f, .16f, 4200f, .22f) }
        m["ready"] = ev(0.1f, 6) { it.tone(480f, 160f, .05f, .12f, 2); it.hiss(.045f, .12f, 4300f) }
        m["step"] = ev(0.08f, 7) { it.hiss(.055f, .14f, 650f); it.tone(115f, 50f, .045f, .11f) }
        m["jump"] = ev(0.14f, 8) { it.hiss(.12f, .1f, 750f) }
        m["splash"] = ev(0.32f, 31) { it.hiss(.32f, .22f, 900f) }
        m["swim"] = ev(0.14f, 32) { it.hiss(.10f, .14f, 700f) }
        m["shotS"] = ev(0.14f, 51) { it.hiss(.09f, .12f, 1800f); it.tone(260f, 90f, .05f, .12f, 1) }   // suppressed (VSS)
        m["land"] = ev(0.18f, 9) { it.hiss(.15f, .22f, 500f); it.tone(95f, 30f, .13f, .25f) }
        m["chute"] = ev(0.65f, 10) { it.hiss(.6f, .36f, 1400f); it.tone(130f, 40f, .18f, .2f, 1) }
        m["throw"] = ev(0.16f, 11) { it.hiss(.13f, .16f, 2300f); it.tone(650f, 320f, .045f, .07f, 2) }
        m["bounce"] = ev(0.09f, 12) { it.tone(230f, 80f, .065f, .22f, 1) }
        m["hit"] = ev(0.07f, 14) { it.tone(950f, 390f, .045f, .08f, 1) }
        m["hurt"] = ev(0.15f, 15) { it.hiss(.11f, .2f, 500f); it.tone(150f, 45f, .12f, .18f) }
        m["win"] = ev(1.5f, 40) { it.tone(523f, 523f, .2f, .13f, 2); it.tone(659f, 659f, .2f, .13f, 2, .16f); it.tone(784f, 784f, .22f, .13f, 2, .32f); it.tone(1047f, 1047f, .7f, .15f, 2, .5f); it.tone(1319f, 1319f, .6f, .08f, 0, .5f) }
        m["firework"] = ev(0.8f, 41) { it.tone(1200f, 300f, .22f, .1f, 1); it.hiss(.55f, .5f, 2600f, .18f); it.tone(120f, 40f, .4f, .4f, 0, .18f) }
        m["pickup"] = ev(0.25f, 16) { it.tone(560f, 560f, .1f, .1f); it.tone(840f, 840f, .14f, .08f, 0, .08f) }
        m["heal"] = ev(0.36f, 17) { it.tone(440f, 700f, .17f, .1f); it.tone(740f, 900f, .16f, .09f, 0, .14f) }
        m["alert"] = ev(0.4f, 18) { it.tone(880f, 880f, .1f, .12f, 1); it.tone(1175f, 1175f, .16f, .12f, 1, .12f) }
        m["glass"] = ev(0.55f, 61) { it.hiss(.06f, .9f, 9000f); it.tone(3300f, 2500f, .2f, .16f); it.tone(4800f, 3600f, .16f, .12f, 0, .03f); it.hiss(.34f, .28f, 7500f, .05f) }   // v30 window breaks
        m["doorc"] = ev(0.3f, 63) { it.hiss(.07f, .45f, 520f); it.tone(95f, 40f, .14f, .65f, 1, .05f); it.tone(1100f, 700f, .03f, .16f, 1, .17f) }   // v38 door shuts: wood thud + latch click
        m["whiz"] = ev(0.22f, 71) { it.tone(3400f, 700f, .16f, .26f, 3); it.hiss(.12f, .16f, 7000f) }    // v44 supersonic bullet crack as it passes
        m["whizS"] = ev(0.16f, 72) { it.tone(1500f, 420f, .11f, .16f, 1); it.hiss(.08f, .10f, 3500f) }   // v44 subsonic bullet (VSS / VSK): only a soft whoosh
        m["jam"] = ev(0.14f, 73) { it.tone(1300f, 500f, .025f, .22f, 2); it.hiss(.03f, .2f, 2600f, .07f); it.tone(260f, 120f, .04f, .14f, 1, .09f) }   // v44 dry click of a jammed gun
        m["unjam"] = ev(0.45f, 74) { it.tone(420f, 160f, .05f, .16f, 2); it.hiss(.06f, .14f, 3200f, .12f); it.tone(520f, 220f, .05f, .16f, 2, .34f) }   // v44 charging handle: clearing the jam
        m["door"] = ev(0.3f, 62) { it.tone(150f, 65f, .13f, .5f, 1); it.hiss(.2f, .1f, 700f, .05f) }   // v30 door swings
        // ===== v97 SOUND UPGRADE: layered recipes (sharp crack + body + boom + tail) replace the thin v1 effects =====
        m["shotS"] = ev(0.2f, 51) { it.hiss(.1f,.14f,2000f); it.tone(300f,100f,.05f,.1f,1); it.bp(.02f,.18f,1600f,2f,.02f) }   // suppressed: soft pfft + bolt clack
        m["reload"] = ev(0.8f, 5) { it.bp(.03f,.3f,1800f,3f); it.tone(300f,120f,.04f,.14f,2); it.bp(.05f,.15f,900f,2f,.25f); it.bp(.025f,.4f,2600f,4f,.42f); it.tone(420f,150f,.05f,.2f,2,.42f); it.hiss(.06f,.2f,3500f,.6f); it.tone(260f,90f,.05f,.18f,1,.68f) }   // mag out, mag in, slide
        m["ready"] = ev(0.2f, 6) { it.bp(.02f,.35f,2400f,4f); it.tone(450f,150f,.05f,.16f,2); it.bp(.03f,.3f,3000f,4f,.09f) }
        m["step"] = ev(0.14f, 7) { it.tone(130f,55f,.05f,.2f); it.hiss(.06f,.2f,800f); it.bp(.07f,.1f,2800f,1f,.02f) }   // walking: heel thump + dry rustle
        m["step2"] = ev(0.14f, 17) { it.tone(115f,50f,.055f,.2f); it.hiss(.07f,.2f,700f); it.bp(.05f,.12f,3200f,1f,.03f); it.hiss(.03f,.1f,1500f,.08f) }   // heel-toe
        m["step3"] = ev(0.14f, 27) { it.tone(145f,60f,.045f,.18f); it.hiss(.05f,.22f,950f); it.bp(.06f,.09f,2400f,1f,.025f) }
        m["jump"] = ev(0.22f, 8) { it.hiss(.14f,.16f,900f); it.bp(.12f,.1f,2200f,1f,.02f); it.tone(180f,90f,.06f,.1f) }
        m["land"] = ev(0.25f, 9) { it.tone(100f,32f,.15f,.4f); it.hiss(.12f,.35f,700f); it.bp(.08f,.15f,2000f,1f,.01f) }
        m["splash"] = ev(0.55f, 31) { it.hiss(.45f,.3f,1800f); it.bp(.3f,.2f,3000f,1f,.03f); it.tone(300f,80f,.12f,.2f); it.hiss(.3f,.14f,1100f,.15f) }
        m["swim"] = ev(0.25f, 32) { it.hiss(.2f,.16f,1200f); it.bp(.15f,.1f,2600f,1.2f,.03f) }
        m["hit"] = ev(0.12f, 14) { it.bp(.02f,.4f,2000f,2f); it.tone(700f,250f,.05f,.14f,1); it.hiss(.05f,.2f,1500f) }
        m["hurt"] = ev(0.28f, 15) { it.tone(210f,110f,.18f,.25f,3); it.hiss(.1f,.25f,600f); it.tone(140f,60f,.15f,.25f) }
        m["pickup"] = ev(0.4f, 16) { it.tone(880f,880f,.12f,.14f); it.tone(1320f,1320f,.25f,.12f,0,.07f); it.tone(2640f,2640f,.12f,.03f,0,.07f) }   // bright coin ding
        m["heal"] = ev(0.6f, 19) { it.tone(440f,520f,.2f,.1f); it.tone(660f,740f,.2f,.1f,0,.1f); it.tone(880f,980f,.3f,.1f,0,.2f); it.tone(1760f,1760f,.2f,.02f,0,.2f) }
        m["throw"] = ev(0.3f, 11) { it.bp(.02f,.3f,2800f,4f); it.hiss(.18f,.2f,1800f,.05f); it.tone(500f,200f,.06f,.08f,2,.02f) }
        m["bounce"] = ev(0.2f, 12) { it.tone(200f,70f,.08f,.3f,1); it.tone(2200f,1800f,.1f,.06f,0,.01f); it.bp(.03f,.2f,1500f,3f) }
        m["chute"] = ev(0.9f, 10) { it.hiss(.7f,.4f,1300f); it.bp(.5f,.25f,600f,.8f,.05f); it.tone(120f,35f,.25f,.3f,1,.05f) }   // parachute cloth snap
        m["glass"] = ev(0.8f, 61) { it.hiss(.05f,.9f,10000f); it.tone(3300f,2500f,.2f,.16f); it.tone(4800f,3600f,.16f,.12f,0,.03f); it.tone(5400f,4200f,.1f,.08f,0,.09f); it.tone(2900f,2300f,.1f,.08f,0,.16f); it.hiss(.5f,.3f,7500f,.05f) }
        m["door"] = ev(0.5f, 62) { it.tone(150f,65f,.13f,.45f,1); it.hiss(.3f,.12f,700f,.05f); it.tone(310f,260f,.3f,.05f,3,.05f) }   // thud + hinge creak
        m["tap"] = ev(0.06f, 81) { it.tone(1800f,900f,.025f,.18f,1); it.bp(.02f,.2f,3000f,3f) }   // lobby button click

        // ===== v98 REAL SOUND: noise that darkens as it fades (how real blasts / gunshots die away), per-material bullet impacts, hard-floor + wading steps, 3-part reload =====
        m["shot0"] = ev(0.5f, 2) { it.bp(.02f,.9f,3200f,1.2f); it.sweep(.28f,.9f,9000f,700f); it.tone(160f,34f,.16f,.7f,1); it.tone(75f,28f,.3f,.5f); it.hiss(.35f,.12f,600f,.05f) }   // rifle
        m["shot1"] = ev(0.3f, 3) { it.bp(.015f,.9f,3300f,1.5f); it.sweep(.16f,.85f,9000f,1500f); it.tone(210f,60f,.09f,.55f,1); it.hiss(.2f,.1f,800f,.03f) }   // pistol / smg
        m["shot2"] = ev(1.1f, 4) { it.bp(.025f,1f,2500f,1f); it.sweep(.7f,.95f,8000f,350f); it.tone(110f,26f,.4f,.9f,1); it.tone(58f,22f,.7f,.65f); it.hiss(.9f,.15f,450f,.08f) }   // sniper
        m["shotG"] = ev(0.7f, 52) { it.bp(.03f,1f,2200f,.8f); it.sweep(.5f,1f,7000f,500f); it.tone(130f,26f,.32f,.9f,1); it.bp(.03f,.25f,1200f,3f,.4f); it.tone(700f,300f,.04f,.08f,2,.48f) }   // shotgun + pump
        m["blast"] = ev(1.8f, 13) { it.sweep(1.2f,1f,9000f,250f); it.tone(90f,18f,1f,1f,0); it.tone(55f,15f,1.4f,.8f,0); it.hiss(1.4f,.25f,400f,.1f); it.bp(.4f,.2f,1000f,.7f,.3f) }
        m["magOut"] = ev(0.25f, 84) { it.bp(.015f,.6f,2600f,3f); it.tone(900f,400f,.04f,.12f,2,.01f); it.bp(.08f,.25f,1200f,2f,.06f); it.tone(180f,90f,.05f,.18f,1,.14f) }   // release click, magazine slides out
        m["magIn"] = ev(0.2f, 85) { it.bp(.05f,.3f,900f,2f); it.tone(260f,120f,.04f,.3f,1,.03f); it.bp(.02f,.6f,2800f,4f,.04f); it.tone(450f,200f,.05f,.18f,2,.04f) }   // magazine slides in and seats
        m["bolt"] = ev(0.25f, 86) { it.bp(.02f,.45f,2200f,4f); it.tone(480f,160f,.05f,.2f,2); it.bp(.025f,.5f,3000f,4f,.12f); it.tone(350f,120f,.05f,.2f,2,.12f) }   // charging handle / slide
        m["hitStone"] = ev(0.22f, 71) { it.bp(.012f,.7f,3200f,1.5f); it.hiss(.05f,.5f,6000f); it.tone(1900f,1400f,.07f,.1f); it.hiss(.12f,.18f,2500f,.01f); it.bp(.06f,.12f,3000f,2f,.04f) }   // concrete / rock: sharp crack + chips
        m["hitWood"] = ev(0.2f, 72) { it.tone(260f,110f,.06f,.45f,1); it.bp(.05f,.45f,1400f,2f); it.hiss(.06f,.3f,3500f); it.bp(.08f,.12f,2600f,2f,.03f) }   // wood: dull thock + splinters
        m["hitDirt"] = ev(0.2f, 73) { it.tone(120f,50f,.08f,.4f,1); it.hiss(.12f,.35f,900f); it.hiss(.05f,.15f,2400f) }   // ground: soft thud + dust
        m["hitWater"] = ev(0.3f, 74) { it.tone(500f,160f,.08f,.3f); it.hiss(.15f,.3f,2200f); it.tone(900f,300f,.1f,.12f,0,.03f) }   // water: plop
        m["stepH"] = ev(0.12f, 41) { it.bp(.015f,.6f,2400f,2f); it.tone(170f,70f,.05f,.28f); it.hiss(.03f,.15f,3500f) }   // hard floor (inside a house): heel click
        m["stepH2"] = ev(0.12f, 42) { it.bp(.012f,.55f,2800f,2f); it.tone(150f,65f,.055f,.26f); it.bp(.03f,.12f,1800f,2f,.05f) }
        m["stepH3"] = ev(0.12f, 43) { it.bp(.015f,.5f,2100f,2f); it.tone(190f,80f,.045f,.25f); it.hiss(.03f,.12f,3000f,.04f) }
        m["stepW"] = ev(0.3f, 75) { it.hiss(.2f,.3f,1600f); it.bp(.15f,.2f,2500f,1f,.02f); it.tone(200f,80f,.07f,.15f) }   // wading through shallow water
        // v99: Sound Lab (offline refresh) samples replace the synthesised recipe of the same name. Number = mix level (1.0 = exactly as in the lab).
        // Done before the variant loop below, so _far / _muf / _in are made from the new samples too. A missing file keeps the old recipe.
        for ((name, level) in listOf("shot1" to 1.0f, "shotS" to 1.0f, "whiz" to 1.0f, "whizS" to 0.7f, "jam" to 0.7f, "unjam" to 0.7f, "magOut" to 0.7f, "magIn" to 0.7f, "bolt" to 0.7f, "ready" to 0.7f, "hitStone" to 1.0f, "hitWood" to 1.0f, "hitDirt" to 1.0f, "hitWater" to 1.0f, "hit" to 1.0f, "hurt" to 1.0f, "step" to 0.4f, "step2" to 0.4f, "step3" to 0.4f, "stepH" to 0.4f, "stepH2" to 0.4f, "stepH3" to 0.4f, "stepW" to 0.4f, "jump" to 0.45f, "land" to 0.7f, "swim" to 0.45f, "throw" to 0.7f, "bounce" to 0.7f, "doorc" to 0.7f, "pickup" to 0.7f, "alert" to 1.0f, "tap" to 0.45f)) {
            labSample(name, level)?.let { m[name] = it }
        }
        // v29 real acoustics: every important sound also exists as _far (distance: dull + echo tail), _muf (behind a wall: very dull) and _in (room reverb)
        for (base in listOf("shot0", "shot1", "shot2", "shotS", "shotG", "blast", "land", "step", "step2", "step3", "stepH", "stepH2", "stepH3", "jump", "bounce", "hitStone", "hitWood", "hitDirt")) {
            val src = m[base] ?: continue
            val heavy = base.startsWith("shot") || base == "blast"
            m[base + "_muf"] = lowPass(lowPass(src, 380f), 380f)
            m[base + "_far"] = if (heavy) verb(lowPass(src, 1500f), 1.5f, 1.6f, 0.6f, 1.0f)   // far shot: dull thump + the long tail bouncing back from hills and walls
                               else if (base == "land") echo(lowPass(src, 1400f), floatArrayOf(0.17f, 0.36f), floatArrayOf(0.35f, 0.18f))
                               else lowPass(src, 1400f)
            m[base + "_in"] = if (heavy) verb(lowPass(src, 7000f), 0.45f, 0.7f, 0.25f, 1.1f)   // inside a house: dense short room reverb
                              else echo(src, floatArrayOf(0.03f, 0.06f), floatArrayOf(0.22f, 0.12f))
            if (heavy) m[base] = verb(src, 0.65f, 1.2f, 0.55f, 0.5f)   // open air: even close shots keep a natural tail
        }
        // loops: wind (noise, low-pass 950 Hz) and aircraft motor (61 Hz saw through a 190 Hz low-pass)
        m["wind"] = run {
            val n = SR * 2; val a = (1.0 - exp(-2.0 * PI * 950.0 / SR)).toFloat(); val r = Random(99)
            var y1 = 0f; var y2 = 0f; val f = FloatArray(n)
            for (i in 0 until n) { y1 += a * ((r.nextFloat() * 2f - 1f) - y1); y2 += a * (y1 - y2); f[i] = y2 * 2.4f }
            val fade = SR / 10 // cross-fade the tail into the head so the loop seam does not click
            for (i in 0 until fade) { val k = i / fade.toFloat(); f[i] = f[i] * k + f[n - fade + i] * (1f - k) }
            ShortArray(n - fade) { (f[it].coerceIn(-1f, 1f) * 24000f).toInt().toShort() }
        }
        m["motor"] = run {
            val n = SR; val f = FloatArray(n); val a = (1.0 - exp(-2.0 * PI * 190.0 / SR)).toFloat(); var y = 0f; var y2 = 0f
            for (i in 0 until n) { val x = (61.0 * i / SR) % 1.0; y += a * ((2.0 * x - 1.0).toFloat() - y); y2 += a * (y - y2); f[i] = y2 * 1.8f }
            ShortArray(n) { (f[it].coerceIn(-1f, 1f) * 24000f).toInt().toShort() }
        }
        return m
    }

    /** v99: assets/audio/sfx/<name>.wav (22050 Hz, mono, 16-bit, plain 44-byte header) -> PCM scaled by `level` */
    private fun labSample(name: String, level: Float): ShortArray? = try {
        val bytes = ctx.assets.open("audio/sfx/$name.wav").use { it.readBytes() }
        val sb = java.nio.ByteBuffer.wrap(bytes, 44, bytes.size - 44).slice().order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
        ShortArray(sb.remaining()) { (sb.get(it) * level).toInt().toShort() }
    } catch (e: Throwable) { null }

    /** two 1-pole low-passes in a row are made by calling this twice */
    /** v98: smooth room / open-air reverb (8 damped comb filters + 4 all-pass): a real diffuse tail instead of a few separate echoes. rt = decay seconds, size = room scale. */
    private fun verb(a: ShortArray, rt: Float, size: Float, damp: Float, wet: Float): ShortArray {
        val n = a.size + (rt * SR).toInt()
        val x = FloatArray(n); for (i in a.indices) x[i] = a[i] / 32768f
        val acc = FloatArray(n)
        for (d0 in intArrayOf(558, 594, 638, 678, 711, 745, 778, 808)) {
            val d = maxOf(8, (d0 * size).toInt()); val fb = Math.pow(10.0, -3.0 * d / (rt * SR)).toFloat()
            val buf = FloatArray(d); var p = 0; var lp = 0f
            for (i in 0 until n) { val o = buf[p]; lp = o * (1f - damp) + lp * damp; buf[p] = x[i] + lp * fb; p++; if (p == d) p = 0; acc[i] += o }
        }
        for (d0 in intArrayOf(278, 220, 170, 112)) {
            val d = maxOf(4, (d0 * size).toInt()); val buf = FloatArray(d); var p = 0
            for (i in 0 until n) { val b = buf[p]; val xi = acc[i]; acc[i] = b - xi; buf[p] = xi + b * 0.5f; p++; if (p == d) p = 0 }
        }
        return ShortArray(n) { ((x[it] + acc[it] * wet * 0.12f) * 32000f).coerceIn(-32000f, 32000f).toInt().toShort() }
    }

    private fun lowPass(a: ShortArray, cutoff: Float): ShortArray {
        val k = (1.0 - exp(-2.0 * PI * cutoff / SR)).toFloat()
        val o = ShortArray(a.size); var y = 0f
        for (i in a.indices) { y += k * (a[i].toFloat() - y); o[i] = y.toInt().toShort() }
        return o
    }

    /** adds delayed, quieter copies (room reflections / far echoes) behind the sound */
    private fun echo(a: ShortArray, delays: FloatArray, gains: FloatArray): ShortArray {
        var extra = 0; for (d in delays) extra = max(extra, (d * SR).toInt())
        val o = FloatArray(a.size + extra)
        for (i in a.indices) o[i] += a[i].toFloat()
        for (q in delays.indices) { val s0 = (delays[q] * SR).toInt(); for (i in a.indices) o[i + s0] += a[i].toFloat() * gains[q] }
        return ShortArray(o.size) { o[it].coerceIn(-32000f, 32000f).toInt().toShort() }
    }

    private fun writeWav(f: File, pcm: ShortArray) {
        FileOutputStream(f).use { o ->
            val dataLen = pcm.size * 2
            fun i32(v: Int) = byteArrayOf(v.toByte(), (v shr 8).toByte(), (v shr 16).toByte(), (v shr 24).toByte())
            fun i16(v: Int) = byteArrayOf(v.toByte(), (v shr 8).toByte())
            o.write("RIFF".toByteArray()); o.write(i32(36 + dataLen)); o.write("WAVE".toByteArray()); o.write("fmt ".toByteArray())
            o.write(i32(16)); o.write(i16(1)); o.write(i16(1)); o.write(i32(SR)); o.write(i32(SR * 2)); o.write(i16(2)); o.write(i16(16))
            o.write("data".toByteArray()); o.write(i32(dataLen))
            val b = ByteArray(dataLen); for (i in pcm.indices) { b[i * 2] = pcm[i].toInt().toByte(); b[i * 2 + 1] = (pcm[i].toInt() shr 8).toByte() }
            o.write(b)
        }
    }
}
