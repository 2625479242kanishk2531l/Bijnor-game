package com.bijnor.game

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import java.io.File
import java.io.FileOutputStream

/**
 * v98 SKYDIVE MUSIC (assets/audio/skydive_drop.ogg - an original track composed for this game, nothing copied).
 *  - starts the moment the player jumps out of the plane (quick fade-in) and plays through the dive and the parachute ride
 *  - fades out by itself after the landing (also when the player dies, the match ends or the app goes to the background)
 *  - pauses while the game is paused; same Settings > SOUND music switch + volume as the lobby music
 * set() is called every frame by the renderer (cheap); the real work runs on the UI thread.
 */
class DropMusic(private val ctx: Context) {
    private val ui = Handler(Looper.getMainLooper())
    private var mp: MediaPlayer? = null
    private var prepared = false
    private var preparing = false
    private var failed = false
    @Volatile private var active = false   // jumped out of the plane and not landed yet
    @Volatile private var hold = false     // game paused
    @Volatile private var away = false     // silence(): app in the background / match left
    @Volatile private var fresh = false    // next start begins at 0:00
    private var fade = 0f

    private val want: Boolean get() = active && !hold && !away && Prefs.music && Prefs.musicVol > 0 && !failed

    /** a = in the air (jumped, not landed), h = game paused, ready = still in the plane or in the air: load the track now so it starts at once */
    fun set(a: Boolean, h: Boolean, ready: Boolean) {
        val back = away; away = false
        if (!back && a == active && h == hold && !(ready && mp == null && !preparing && !failed)) return
        if (a && !active) fresh = true
        active = a; hold = h
        ui.post { if (ready || want) ensurePlayer(); kick() }
    }

    fun silence() { away = true; ui.post { fade = 0f; try { mp?.pause() } catch (e: Throwable) { } } }

    fun release() {
        ui.removeCallbacksAndMessages(null)
        try { mp?.release() } catch (e: Throwable) { }
        mp = null; prepared = false; preparing = false
    }

    private fun kick() { ui.removeCallbacks(tick); ui.post(tick) }

    private fun ensurePlayer() {
        if (mp != null || preparing || failed) return
        try {
            val p = MediaPlayer()
            p.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
            try {
                ctx.assets.openFd("audio/skydive_drop.ogg").use { p.setDataSource(it.fileDescriptor, it.startOffset, it.length) }
            } catch (e: Throwable) {   // stored compressed: copy it to the cache and play from there
                val f = File(ctx.cacheDir, "skydive_drop.ogg")
                if (!f.exists() || f.length() < 1000L) ctx.assets.open("audio/skydive_drop.ogg").use { i -> FileOutputStream(f).use { i.copyTo(it) } }
                p.setDataSource(f.absolutePath)
            }
            p.isLooping = true
            p.setVolume(0f, 0f)
            p.setOnPreparedListener { prepared = true; preparing = false; kick() }
            p.setOnErrorListener { _, _, _ -> failed = true; prepared = false; preparing = false; try { p.release() } catch (e: Throwable) { }; if (mp === p) mp = null; true }
            mp = p; preparing = true
            p.prepareAsync()
        } catch (e: Throwable) { failed = true; mp = null; preparing = false }   // no music is better than a crash
    }

    private val tick = object : Runnable {
        override fun run() {
            val p = mp; val w = want
            fade = if (w) (fade + 0.07f).coerceAtMost(1f) else (fade - 0.03f).coerceAtLeast(0f)   // 0.6 s in, 1.4 s out
            if (p != null && prepared) {
                try {
                    val x = Prefs.musicVol / 100f
                    val v = (fade * x * x).coerceIn(0f, 1f)
                    p.setVolume(v, v)
                    if (w && !p.isPlaying) { if (fresh) { p.seekTo(0); fresh = false }; p.start() }
                    if (!w && fade <= 0f && p.isPlaying) p.pause()
                } catch (e: Throwable) { }
            }
            val idle = if (w) (p != null && prepared && fade >= 1f) else fade <= 0f
            if (idle && !w) return
            ui.postDelayed(this, if (idle) 250L else 40L)
        }
    }
}
