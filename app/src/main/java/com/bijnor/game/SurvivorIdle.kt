package com.bijnor.game

import kotlin.math.sin

/**
 * v105 SURVIVOR LOBBY IDLE.
 * Kanishk plays his rifle clip in the lobby every 10 s; the Survivor used to just stand. Now he does a little action of his own every 10 s too,
 * three of them one after the other:  0 = waves with his right hand,  1 = cheers (both arms up),  2 = hands on hips + looks left / right.
 * Everything is driven through CharPose.AIR (all angles given directly, 0 = the normal standing pose, so the blend in / out is seamless).
 * Arm conventions (see CharModel.skin): x = raise forward, z = sideways (LEFT arm outward = negative, RIGHT arm outward = positive); forearm angles continue the same turn.
 *
 * TUNING: DUR = length of every action (s). The 10 s pause between actions is in LobbyAvatarView (svWait >= 10.0).
 */
object SurvivorIdle {
    val DUR = floatArrayOf(3.6f, 3.2f, 4.2f)
    const val COUNT = 3

    private fun sstep(x: Float): Float { val t = x.coerceIn(0f, 1f); return t * t * (3f - 2f * t) }

    /** back to the plain standing pose (call every frame when no action runs) */
    fun clear(p: CharPose) {
        p.mode = CharPose.RELAXED
        p.exTw = 0f
        p.exArmLx = 0f; p.exArmRx = 0f; p.exArmLz = 0f; p.exArmRz = 0f
        p.exForeLx = 0f; p.exForeRx = 0f; p.exForeLz = 0f; p.exForeRz = 0f
        p.exLegLx = 0f; p.exLegRx = 0f; p.exLegLz = 0f; p.exLegRz = 0f; p.exKneeL = 0f; p.exKneeR = 0f
        p.headYaw = 0f; p.headPitch = 0f
    }

    /** pose of action [clip] at time [t] seconds after it started */
    fun apply(p: CharPose, clip: Int, t: Float) {
        clear(p)
        val k = clip.coerceIn(0, COUNT - 1); val d = DUR[k]
        val w = sstep(t / 0.45f) * sstep((d - t) / 0.45f)      // 0 -> 1 -> 0: soft start and end
        if (w <= 0.001f) return
        p.mode = CharPose.AIR
        when (k) {
            0 -> {   // WAVE: right arm out to the side, forearm up, the forearm swings
                p.exArmRz = 1.75f * w
                p.exForeRz = (1.30f + 0.40f * sin(t * 9f)) * w
                p.exArmLz = -0.08f * w
                p.headYaw = 0.22f * sin(t * 1.6f) * w
                p.exTw = 0.05f * w
            }
            1 -> {   // CHEER: both arms up in a V, a little shake, head looks around
                val sh = 0.10f * sin(t * 8f)
                p.exArmRz = (2.55f + sh) * w; p.exArmLz = -(2.55f - sh) * w
                p.exForeRz = 0.20f * w; p.exForeLz = -0.20f * w
                p.headYaw = 0.18f * sin(t * 2.2f) * w
            }
            else -> {   // HANDS ON HIPS + LOOK AROUND
                p.exArmRz = 0.75f * w; p.exForeRz = -1.35f * w
                p.exArmLz = -0.75f * w; p.exForeLz = 1.35f * w
                p.headYaw = 0.80f * sin(t * 1.7f) * w
                p.exTw = 0.10f * sin(t * 1.7f) * w
            }
        }
    }
}
