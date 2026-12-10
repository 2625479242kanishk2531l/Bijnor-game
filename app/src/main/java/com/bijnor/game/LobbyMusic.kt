package com.bijnor.game

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import java.io.File
import java.io.FileOutputStream

/**
 * v96 LOBBY MUSIC (assets/audio/lobby_on_and_on.mp3).
 *  - plays the whole time the player is in the lobby phase: lobby itself and every panel opened from it (store, vault, character, profile, exchange, settings ...)
 *  - stops (soft fade-out) the moment a match starts loading; comes back (from the beginning) when the player is in the lobby again
 *  - app in background = paused, back in front = continues
 *  - own volume + on/off in Settings > SOUND (Prefs.music / Prefs.musicVol); changes are heard live
 * All calls come from the UI thread.
 */
class LobbyMusic(private val ctx: Context) {
    private val ui = Handler(Looper.getMainLooper())
    private var mp: MediaPlayer? = null
    private var prepared = false
    private var preparing = false
    private var failed = false
    private var lobby = false          // the player is in the lobby phase
    private var away = false           // the app is in the background
    private var fresh = false          // next start begins from 0:00
    private var fade = 0f              // 0..1, smooth in / out
    private var ticking = false

    val inLobby: Boolean get() = lobby   // v97: used for the lobby tap click
    private val wantPlay: Boolean get() = lobby && !away && Prefs.music && Prefs.musicVol > 0 && !failed

    /** true = the lobby phase starts (lobby shown), false = it ends (a match starts loading). Calling it again with the same value changes nothing, so moving between panels never restarts the song. */
    fun lobby(on: Boolean) {
        if (on == lobby) { refresh(); return }
        lobby = on
        if (on) fresh = true
        refresh()
    }

    fun background(b: Boolean) { away = b; if (b) { fade = 0f; try { mp?.pause() } catch (e: Throwable) {} } ; refresh() }

    /** call after Prefs.music / Prefs.musicVol changed */
    fun refresh() {
        if (wantPlay) ensurePlayer()
        if (wantPlay || fade > 0f) { ui.removeCallbacks(tick); ticking = false; startTick() }   // react at once (fade out when the match starts, new volume while dragging the slider)
    }

    fun release() {
        ui.removeCallbacksAndMessages(null); ticking = false
        try { mp?.release() } catch (e: Throwable) {}
        mp = null; prepared = false; preparing = false
    }

    private fun ensurePlayer() {
        if (mp != null || preparing || failed) return
        try {
            val p = MediaPlayer()
            p.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
            try {
                ctx.assets.openFd("audio/lobby_on_and_on.mp3").use { p.setDataSource(it.fileDescriptor, it.startOffset, it.length) }
            } catch (e: Throwable) {   // stored compressed: copy it to the cache and play from there
                val f = File(ctx.cacheDir, "lobby_on_and_on.mp3")
                if (!f.exists() || f.length() < 1000L) ctx.assets.open("audio/lobby_on_and_on.mp3").use { i -> FileOutputStream(f).use { i.copyTo(it) } }
                p.setDataSource(f.absolutePath)
            }
            p.isLooping = true
            p.setVolume(0f, 0f)
            p.setOnPreparedListener { prepared = true; preparing = false; refresh() }
            p.setOnErrorListener { _, _, _ -> failed = true; prepared = false; preparing = false; try { p.release() } catch (e: Throwable) {}; if (mp === p) mp = null; true }
            mp = p; preparing = true
            p.prepareAsync()
        } catch (e: Throwable) { failed = true; mp = null; preparing = false }   // no music is better than a crash
    }

    private fun startTick() { if (!ticking) { ticking = true; ui.postDelayed(tick, 40L) } }

    private val tick = object : Runnable {
        override fun run() {
            val p = mp
            val want = wantPlay
            // fade: 1.5 s in, 0.6 s out
            fade = if (want) (fade + 0.027f).coerceAtMost(1f) else (fade - 0.067f).coerceAtLeast(0f)
            if (p != null && prepared) {
                try {
                    val x = Prefs.musicVol / 100f
                    val v = (fade * x * x).coerceIn(0f, 1f)   // squared curve: finer control at the quiet end
                    p.setVolume(v, v)
                    if (want && !p.isPlaying) { if (fresh) { p.seekTo(0); fresh = false }; p.start() }
                    if (!want && fade <= 0f && p.isPlaying) p.pause()
                } catch (e: Throwable) { }
            }
            val idle = if (want) (p != null && prepared && fade >= 1f) else fade <= 0f
            if (idle && !want) { ticking = false; return }
            if (idle && want) { ticking = true; ui.postDelayed(this, 250L); return }   // steady state: only watch for setting changes
            ui.postDelayed(this, 40L)
        }
    }
}
