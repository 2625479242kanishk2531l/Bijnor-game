package com.bijnor.game

import kotlin.math.abs
import kotlin.math.acos
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * KANISHK rifle showcase - POSE ENGINE (pure maths, no Android classes, so it can be unit-tested on a plain JVM).
 *
 * Port of the "Collector Preview" HTML (rifle animation copied from the reference video 43402.mp4: 220 frames @ 60 fps, loops).
 * The native KANISHK rig has 18 bones (models/character/kn_native.json: parents + pivots). Every function below mirrors the function of the
 * same job in the HTML (rifPose, skin, fkA, ik2, bl, rfSamp ...). Matrices are 3x3 row-major DoubleArray(9) like the JS `m3`.
 * Output of KnAnim.update(): 18 skinning matrices in GL layout (column major) + the rifle transform + the two hand matrices of the finger shader.
 */
internal object KM {
    val I3 = doubleArrayOf(1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    fun m3(a: DoubleArray, b: DoubleArray): DoubleArray {
        val r = DoubleArray(9)
        for (i in 0..2) for (j in 0..2) r[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j]
        return r
    }
    fun mv(a: DoubleArray, v: DoubleArray) = doubleArrayOf(a[0] * v[0] + a[1] * v[1] + a[2] * v[2], a[3] * v[0] + a[4] * v[1] + a[5] * v[2], a[6] * v[0] + a[7] * v[1] + a[8] * v[2])
    fun rx(a: Double): DoubleArray { val c = cos(a); val s = sin(a); return doubleArrayOf(1.0, 0.0, 0.0, 0.0, c, -s, 0.0, s, c) }
    fun rz(a: Double): DoubleArray { val c = cos(a); val s = sin(a); return doubleArrayOf(c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0) }
    fun ry(a: Double): DoubleArray { val c = cos(a); val s = sin(a); return doubleArrayOf(c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c) }
    fun tr3(m: DoubleArray) = doubleArrayOf(m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8])
    fun unit(v: DoubleArray): DoubleArray { var l = hypot(hypot(v[0], v[1]), v[2]); if (l == 0.0) l = 1.0; return doubleArrayOf(v[0] / l, v[1] / l, v[2] / l) }
    fun xp(a: DoubleArray, b: DoubleArray) = doubleArrayOf(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    fun dp(a: DoubleArray, b: DoubleArray) = a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
    fun vadd(a: DoubleArray, b: DoubleArray) = doubleArrayOf(a[0] + b[0], a[1] + b[1], a[2] + b[2])
    fun vsub(a: DoubleArray, b: DoubleArray) = doubleArrayOf(a[0] - b[0], a[1] - b[1], a[2] - b[2])
    fun vmul(a: DoubleArray, k: Double) = doubleArrayOf(a[0] * k, a[1] * k, a[2] * k)
    fun len3(v: DoubleArray) = sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])

    /** rotation about the unit axis k by angle t */
    fun rax(k: DoubleArray, t: Double): DoubleArray {
        val c = cos(t); val s = sin(t); val v = 1 - c; val x = k[0]; val y = k[1]; val z = k[2]
        return doubleArrayOf(c + x * x * v, x * y * v - z * s, x * z * v + y * s, y * x * v + z * s, c + y * y * v, y * z * v - x * s, z * x * v - y * s, z * y * v + x * s, c + z * z * v)
    }
    /** shortest rotation that turns direction a into direction b (JS `rf`) */
    fun rotFromTo(a: DoubleArray, b: DoubleArray): DoubleArray {
        val k = xp(a, b); val s = len3(k); val c = dp(a, b)
        if (s < 1e-6) {
            if (c > 0) return I3
            return rax(unit(xp(a, if (abs(a[0]) < .9) doubleArrayOf(1.0, 0.0, 0.0) else doubleArrayOf(0.0, 1.0, 0.0))), Math.PI)
        }
        return rax(doubleArrayOf(k[0] / s, k[1] / s, k[2] / s), atan2(s, c))
    }
    fun m2q(m: DoubleArray): DoubleArray {
        val t = m[0] + m[4] + m[8]; val w: Double; val x: Double; val y: Double; val z: Double; val s: Double
        if (t > 0) { s = sqrt(t + 1) * 2; w = s / 4; x = (m[7] - m[5]) / s; y = (m[2] - m[6]) / s; z = (m[3] - m[1]) / s }
        else if (m[0] > m[4] && m[0] > m[8]) { s = sqrt(1 + m[0] - m[4] - m[8]) * 2; w = (m[7] - m[5]) / s; x = s / 4; y = (m[1] + m[3]) / s; z = (m[2] + m[6]) / s }
        else if (m[4] > m[8]) { s = sqrt(1 + m[4] - m[0] - m[8]) * 2; w = (m[2] - m[6]) / s; x = (m[1] + m[3]) / s; y = s / 4; z = (m[5] + m[7]) / s }
        else { s = sqrt(1 + m[8] - m[0] - m[4]) * 2; w = (m[3] - m[1]) / s; x = (m[2] + m[6]) / s; y = (m[5] + m[7]) / s; z = s / 4 }
        return doubleArrayOf(w, x, y, z)
    }
    fun q2m(q: DoubleArray): DoubleArray {
        val w = q[0]; val x = q[1]; val y = q[2]; val z = q[3]
        return doubleArrayOf(1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y))
    }
    /** slerp between two rotation matrices */
    fun bl(a: DoubleArray, b: DoubleArray, t: Double): DoubleArray {
        val qa = m2q(a); var qb = m2q(b); var d = qa[0] * qb[0] + qa[1] * qb[1] + qa[2] * qb[2] + qa[3] * qb[3]
        if (d < 0) { qb = DoubleArray(4) { -qb[it] }; d = -d }
        val r = DoubleArray(4)
        if (d > .9995) { for (i in 0..3) r[i] = qa[i] + (qb[i] - qa[i]) * t }
        else { val th = acos(d); val s = sin(th); val k0 = sin((1 - t) * th) / s; val k1 = sin(t * th) / s; for (i in 0..3) r[i] = qa[i] * k0 + qb[i] * k1 }
        val l = sqrt(r[0] * r[0] + r[1] * r[1] + r[2] * r[2] + r[3] * r[3])
        return q2m(doubleArrayOf(r[0] / l, r[1] / l, r[2] / l, r[3] / l))
    }
    fun qm(a: DoubleArray, b: DoubleArray) = doubleArrayOf(
        a[0] * b[0] - a[1] * b[1] - a[2] * b[2] - a[3] * b[3], a[0] * b[1] + a[1] * b[0] + a[2] * b[3] - a[3] * b[2],
        a[0] * b[2] - a[1] * b[3] + a[2] * b[0] + a[3] * b[1], a[0] * b[3] + a[1] * b[2] - a[2] * b[1] + a[3] * b[0])
    fun qc(a: DoubleArray) = doubleArrayOf(a[0], -a[1], -a[2], -a[3])
}

/** the rifle clip (220 frames @ 60 fps) = key frames of the HTML, sampled with a non-uniform Catmull-Rom spline (loops) */
internal object KnClip {
    const val RFN = 220
    const val FPS = 60.0
    const val SECONDS = RFN / FPS
    val CH = arrayOf("px", "py", "pz", "hy", "hp", "hr", "sy", "sp", "sr", "ny", "np", "nr", "lx", "lz", "la", "rx", "rz", "ra", "gx", "gy", "gz", "gyaw", "gpit", "grol", "lpx", "lpy", "lpz", "rpx", "rpy", "rpz")
    private val RD = doubleArrayOf(0.0, -.015, 0.0, 0.0, 0.0, 0.0, 0.0, .06, 0.0, 0.0, 0.0, 0.0, .14, 0.0, .15, -.14, 0.0, -.15, -.15, .09, .2, 1.3, .5, 0.0, .6, -1.0, -.3, -.6, -1.0, -.3)
    fun ci(name: String): Int { for (i in CH.indices) if (CH[i] == name) return i; throw IllegalArgumentException(name) }

    val RK0: List<Pair<Int, Array<Pair<String, Double>>>> = listOf(
        0 to arrayOf("gy" to 0.06),
        48 to arrayOf("sp" to 0.07, "ny" to 0.02),
        64 to arrayOf("hy" to -0.04, "sy" to -0.05, "ny" to -0.45, "np" to 0.12, "nr" to 0.05, "gpit" to 0.6),
        88 to arrayOf("hy" to -0.05, "sy" to -0.08, "ny" to -0.55, "np" to 0.15, "nr" to 0.05, "gpit" to 0.68, "gyaw" to 1.25, "gy" to 0.08),
        96 to arrayOf("ny" to -0.35, "np" to 0.12),
        101 to arrayOf("py" to -0.1, "hy" to 0.05, "sy" to 0.1, "ny" to 0.1, "np" to 0.25, "nr" to 0.25, "lx" to 0.28, "rx" to -0.26, "la" to 0.4, "ra" to -0.35, "gx" to -0.12, "gy" to 0.13, "gz" to 0.2, "gyaw" to 1.5, "gpit" to -0.05, "grol" to 0.0, "sp" to 0.12, "rpx" to -1.0, "rpy" to -0.6, "rpz" to -0.2),
        120 to arrayOf("py" to -0.11, "sy" to 0.14, "ny" to 0.1, "nr" to 0.25, "gy" to 0.14, "gyaw" to 1.4, "gpit" to -0.06),
        134 to arrayOf("gyaw" to 1.3, "gpit" to -0.15),
        142 to arrayOf("py" to -0.09, "hy" to 0.0, "sy" to 0.0, "ny" to -0.1, "np" to 0.2, "nr" to 0.3, "lx" to 0.22, "rx" to -0.2, "la" to 0.2, "ra" to -0.2, "gx" to -0.1, "gy" to 0.17, "gz" to 0.24, "gyaw" to 1.0, "gpit" to -0.28),
        152 to arrayOf("ny" to -0.05, "np" to 0.25, "nr" to 0.33, "gx" to -0.08, "gy" to 0.12, "gz" to 0.12, "gyaw" to 0.25, "gpit" to -0.2, "lpx" to 0.25, "lpz" to -0.1, "rpx" to -0.3, "rpy" to -1.0, "rpz" to -0.1),
        176 to arrayOf("ny" to -0.03, "nr" to 0.33),
        184 to arrayOf("py" to -0.04, "ny" to -0.05, "np" to 0.1, "nr" to 0.2, "gx" to -0.13, "gy" to 0.05, "gz" to 0.22, "gyaw" to 0.8, "gpit" to 0.25, "lpx" to 0.5, "lpz" to -0.25, "rpx" to -0.5, "rpz" to -0.25),
        192 to arrayOf("py" to -0.015, "np" to 0.0, "nr" to 0.0, "lx" to 0.14, "rx" to -0.14, "la" to 0.15, "ra" to -0.15, "gx" to -0.15, "gy" to 0.06, "gz" to 0.2, "gyaw" to 1.3, "gpit" to 0.5, "grol" to 0.0, "sp" to 0.06, "lpx" to 0.6, "lpz" to -0.3, "rpx" to -0.6, "rpy" to -1.0, "rpz" to -0.3),
        220 to arrayOf(),
    )

    const val RFP_LO = 147
    val RFP_V = doubleArrayOf(0.0, 0.0351, 0.0686, 0.0873, 0.1108, 0.1129, 0.1058, 0.1083, 0.1109, 0.1134, 0.1155, 0.1173, 0.1186, 0.1197, 0.1205, 0.1211, 0.1215, 0.1216, 0.1213, 0.1207, 0.1198, 0.1188, 0.1177, 0.1164, 0.1148, 0.1129, 0.1107, 0.1085, 0.1159, 0.1167, 0.1071, 0.0844, 0.0661, 0.0268, 0.0)
    const val RFY_LO = 140
    val RFY_V = doubleArrayOf(0.0, 0.0, 0.0, 0.0, 0.0, 0.0001, 0.0005, 0.002, 0.0057, 0.0135, 0.0265, 0.0441, 0.064, 0.083, 0.0988, 0.1106, 0.1195, 0.1273, 0.1356, 0.1439, 0.151, 0.1559, 0.1585, 0.1596, 0.1598, 0.1596, 0.1585, 0.1559, 0.151, 0.1436, 0.1345, 0.1248, 0.1146, 0.1036, 0.0908, 0.076, 0.0591, 0.0415, 0.0254, 0.0132, 0.0056, 0.002, 0.0005, 0.0001, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    private val keyF = IntArray(RK0.size)
    private val keyC = Array(RK0.size) { DoubleArray(CH.size) }
    init {
        val c = RD.copyOf()
        for ((n, kv) in RK0.withIndex()) {
            for ((name, v) in kv.second) c[ci(name)] = v
            keyF[n] = kv.first; System.arraycopy(c, 0, keyC[n], 0, c.size)
        }
        System.arraycopy(keyC[0], 0, keyC[keyC.size - 1], 0, CH.size)   // the loop closes: last key = first key
    }

    /** channels at frame f (0 .. RFN) -> out[CH.size] */
    fun sample(f: Double, out: DoubleArray) {
        val n = keyF.size
        var i = 0
        while (i < n - 2 && f >= keyF[i + 1]) i++
        val k0 = keyC[i]; val k1 = keyC[i + 1]
        val km = if (i > 0) keyC[i - 1] else keyC[n - 2]
        val kp = if (i + 2 < n) keyC[i + 2] else keyC[1]
        val f0 = keyF[i].toDouble(); val f1 = keyF[i + 1].toDouble()
        val fm = if (i > 0) keyF[i - 1].toDouble() else keyF[n - 2].toDouble()
        val fp = if (i + 2 < n) keyF[i + 2].toDouble() else keyF[1].toDouble()
        val tm = if (i > 0) fm else fm - RFN
        val tp = if (i + 2 < n) fp else fp + RFN
        val dt = f1 - f0; val s = (f - f0) / dt; val s2 = s * s; val s3 = s2 * s
        for (ch in CH.indices) {
            val p0 = k0[ch]; val p1 = k1[ch]
            val m0 = (p1 - km[ch]) / (f1 - tm) * dt; val m1 = (kp[ch] - p0) / (tp - f0) * dt
            out[ch] = (2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * m1
        }
    }

    private fun tab(lo: Int, v: DoubleArray, f: Double): Double {
        val k = f - lo; val n = v.size
        if (k <= -1 || k >= n) return 0.0
        val i = Math.floor(k).toInt(); val t = k - i
        val a = if (i < 0) 0.0 else v[i]; val b = if (i + 1 >= n) 0.0 else v[i + 1]
        return a + (b - a) * t
    }
    /** anti-clip: rifle pushed forward (torso-local z) / yawed about the left-hand grip so the stock stays outside the chest */
    fun push(f: Double) = tab(RFP_LO, RFP_V, f)
    fun yaw(f: Double) = tab(RFY_LO, RFY_V, f)
}

/**
 * One character animator: IDLE (arms hanging, breathing) <-> RIFLE clip, blended by `rf` (0 = idle, 1 = rifle).
 * update(dt, rifle) advances the clock and recomputes everything; read `bones`, `gunQ`, `gunO`, `handL`, `handR` afterwards.
 */
class KnAnim(private val par: IntArray, private val pv: Array<DoubleArray>) {
    companion object {
        const val GS = .72                       // rifle scale (HTML GS)
        private const val WRIST = .245
        private const val L1 = .362; private const val L2 = .438
        private val HG = arrayOf(doubleArrayOf(.038, .049, -.005), doubleArrayOf(-.005, .01, .005))   // fist hole offset inside the hand frame (HTML window.HG.c)
        // real grips measured on the M4 mesh (gun-local, z = muzzle, y = up): left hand = handguard, right hand = pistol grip
        private val GRIP_T = arrayOf(doubleArrayOf(0.0, .1167, .29), doubleArrayOf(0.0, .015, -.013))
        private val GRIP_U = arrayOf(doubleArrayOf(0.0, 0.0, 1.0), doubleArrayOf(0.0, -.91, -.41))
        private fun reach(th: Double, kn: Double) = L1 * cos(th) + L2 * cos(th - kn)
    }

    /** 18 x mat4 (column major, WebGL layout): world = B * bindPos */
    val bones = FloatArray(18 * 16)
    /** gun: rotation (3x3 row-major, already NOT scaled by GS) + position, in native model space */
    val gunQ = DoubleArray(9); val gunO = DoubleArray(3)
    /** 3x3 hand matrices of the finger shader, uniform (column major) layout */
    val handL = FloatArray(9); val handR = FloatArray(9)
    /** 0 = idle .. 1 = rifle (smoothed) */
    var rf = 0.0
    /** clip time (s) */
    var rfT = 0.0
    /** debugging / tests: when >= 0 this frame of the clip is posed instead of the running clip time */
    var seek = -1.0
    var ph = 0.0; var t0 = 0.0

    private val chan = DoubleArray(KnClip.CH.size)
    private val hus = arrayOf(KM.I3, KM.I3)
    private val ax0 = DoubleArray(3)

    // ---------------------------------------------------------------- skeleton
    private fun fk(d: Array<DoubleArray>, rt: DoubleArray): Pair<Array<DoubleArray>, Array<DoubleArray>> {
        val a = Array(18) { KM.I3 }; val t = Array(18) { DoubleArray(3) }
        for (i in 0 until 18) {
            val p = par[i]
            if (p < 0) { a[i] = d[i]; t[i] = doubleArrayOf(pv[0][0] + rt[0], pv[0][1] + rt[1], pv[0][2] + rt[2]) }
            else {
                a[i] = KM.m3(a[p], d[i])
                val r = KM.mv(a[p], doubleArrayOf(pv[i][0] - pv[p][0], pv[i][1] - pv[p][1], pv[i][2] - pv[p][2]))
                t[i] = doubleArrayOf(t[p][0] + r[0], t[p][1] + r[1], t[p][2] + r[2])
            }
        }
        return Pair(a, t)
    }
    private fun writeBones(d: Array<DoubleArray>, rt: DoubleArray) {
        val (a, t) = fk(d, rt)
        for (i in 0 until 18) {
            val m = a[i]; val q = KM.mv(m, pv[i]); val o = i * 16
            bones[o] = m[0].toFloat(); bones[o + 1] = m[3].toFloat(); bones[o + 2] = m[6].toFloat(); bones[o + 3] = 0f
            bones[o + 4] = m[1].toFloat(); bones[o + 5] = m[4].toFloat(); bones[o + 6] = m[7].toFloat(); bones[o + 7] = 0f
            bones[o + 8] = m[2].toFloat(); bones[o + 9] = m[5].toFloat(); bones[o + 10] = m[8].toFloat(); bones[o + 11] = 0f
            bones[o + 12] = (t[i][0] - q[0]).toFloat(); bones[o + 13] = (t[i][1] - q[1]).toFloat(); bones[o + 14] = (t[i][2] - q[2]).toFloat(); bones[o + 15] = 1f
        }
    }
    private fun dir(a: Int, b: Int) = KM.unit(doubleArrayOf(pv[b][0] - pv[a][0], pv[b][1] - pv[a][1], pv[b][2] - pv[a][2]))
    private fun blen(a: Int, b: Int) = hypot(hypot(pv[b][0] - pv[a][0], pv[b][1] - pv[a][1]), pv[b][2] - pv[a][2])

    /** 2-bone IK: shoulder S0, goal G, bone lengths L1 / L2, pole vector pv, parent frame Ap, bone directions d1 / d2 in the bind pose -> the two local rotations */
    private fun ik2(s0: DoubleArray, g: DoubleArray, l1: Double, l2: Double, pole: DoubleArray, ap: DoubleArray, d1: DoubleArray, d2: DoubleArray): Array<DoubleArray> {
        var u = KM.vsub(g, s0)
        val d = KM.len3(u); val dd = min((l1 + l2) * .998, max(abs(l1 - l2) * 1.02 + .01, d))
        u = doubleArrayOf(u[0] / d, u[1] / d, u[2] / d)
        val a = (l1 * l1 - l2 * l2 + dd * dd) / (2 * dd); val h = sqrt(max(0.0, l1 * l1 - a * a)); val k = KM.dp(pole, u)
        val p = KM.unit(doubleArrayOf(pole[0] - u[0] * k, pole[1] - u[1] * k, pole[2] - u[2] * k))
        val e = doubleArrayOf(s0[0] + u[0] * a + p[0] * h, s0[1] + u[1] * a + p[1] * h, s0[2] + u[2] * a + p[2] * h)
        val gc = doubleArrayOf(s0[0] + u[0] * dd, s0[1] + u[1] * dd, s0[2] + u[2] * dd)
        val e1 = KM.unit(KM.vsub(e, s0)); val r1 = KM.m3(KM.rotFromTo(KM.mv(ap, d1), e1), ap)
        val e2 = KM.unit(KM.vsub(gc, e)); val r2 = KM.m3(KM.rotFromTo(KM.mv(r1, d2), e2), r1)
        return arrayOf(KM.m3(KM.tr3(ap), r1), KM.m3(KM.tr3(r1), r2))
    }

    // ---------------------------------------------------------------- rifle pose (HTML rifPose)
    private fun eul(y: Double, p: Double, r: Double, w: Double) = KM.m3(KM.ry(y * w), KM.m3(KM.rx(p * w), KM.rz(r * w)))

    /** fills d[0..17] with the rifle pose; returns the root translation */
    private fun rifPose(d: Array<DoubleArray>): DoubleArray {
        val f = if (seek >= 0) seek else (rfT * 60) % KnClip.RFN
        KnClip.sample(f, chan)
        fun c(n: String) = chan[KnClip.ci(n)]
        val br = sin(t0 * 2.1)
        for (i in 0 until 18) d[i] = KM.I3
        d[0] = eul(c("hy"), c("hp"), c("hr"), 1.0); d[1] = eul(c("sy"), c("sp") + .012 * br, c("sr"), .3); d[2] = eul(c("sy"), c("sp"), c("sr"), .3); d[3] = eul(c("sy"), c("sp"), c("sr"), .4)
        d[4] = eul(c("ny"), c("np"), c("nr"), .35); d[5] = eul(c("ny"), c("np"), c("nr"), .65)
        val rt = doubleArrayOf(c("px"), c("py") + .004 * br, c("pz"))
        val (a, t) = fk(d, rt)
        val rg0 = KM.m3(KM.ry(c("gyaw")), KM.m3(KM.rx(c("gpit")), KM.rz(c("grol"))))
        val yawF = KnClip.yaw(f)
        val rg = KM.m3(KM.ry(c("gyaw") + yawF), KM.m3(KM.rx(c("gpit")), KM.rz(c("grol"))))
        val glc = doubleArrayOf(0.0, .1167 * GS, .29 * GS)
        val gg0 = KM.mv(rg0, glc); val gg1 = KM.mv(rg, glc)
        val gqw = KM.m3(a[3], rg)
        val gp = KM.mv(a[3], doubleArrayOf(c("gx") + gg0[0] - gg1[0], c("gy") + gg0[1] - gg1[1], c("gz") + gg0[2] - gg1[2] + KnClip.push(f)))
        val gw = doubleArrayOf(t[3][0] + gp[0], t[3][1] + gp[1], t[3][2] + gp[2])
        System.arraycopy(gqw, 0, gunQ, 0, 9); System.arraycopy(gw, 0, gunO, 0, 3)

        for (i in 0..1) {
            val b = if (i == 1) 9 else 6; val sx = if (i == 1) -1.0 else 1.0
            val polev = KM.mv(a[3], if (i == 1) doubleArrayOf(c("rpx"), c("rpy"), c("rpz")) else doubleArrayOf(c("lpx"), c("lpy"), c("lpz")))
            val cc = HG[i]
            var sl = 0.0
            for (pass in 0 until 4) {
                val tc = KM.vadd(gw, KM.mv(gqw, KM.vmul(doubleArrayOf(GRIP_T[i][0], GRIP_T[i][1], GRIP_T[i][2] - sl), GS)))
                val uw = KM.unit(KM.mv(gqw, GRIP_U[i]))
                // rest frame of the hand: ax = forearm / finger direction, n0 = palm (finger curl) direction, l0 = axis of the fist hole
                val ax = KM.unit(doubleArrayOf(sx * .888, -.458, .034))
                var n0 = doubleArrayOf(-sx * .513, -.858, -.004); n0 = KM.unit(KM.vsub(n0, KM.vmul(ax, KM.dp(n0, ax))))
                val l0 = KM.xp(n0, ax)
                val o = KM.mv(a[3], doubleArrayOf(pv[b + 1][0] - pv[3][0], pv[b + 1][1] - pv[3][1], pv[b + 1][2] - pv[3][2]))
                val s0 = KM.vadd(t[3], o)
                val l1 = blen(b + 1, b + 2); val d1 = dir(b + 1, b + 2)
                var wt = tc
                var q: Array<DoubleArray> = arrayOf(KM.I3, KM.I3)
                var r2 = KM.I3; var fw = ax0; var nw = ax0; var lw = ax0
                fun fr() {
                    val r1 = KM.m3(a[3], q[0]); r2 = KM.m3(r1, q[1])
                    fw = KM.unit(KM.mv(r2, ax))
                    var lv = KM.vsub(uw, KM.vmul(fw, KM.dp(uw, fw))); lv = KM.unit(lv); lw = lv
                    nw = KM.xp(fw, lw)
                }
                // the fist hole must sit exactly on the grip axis: solve the wrist position from the real forearm direction (3 passes)
                for (it in 0 until 3) {
                    q = ik2(s0, wt, l1, WRIST, polev, a[3], d1, ax); fr()
                    wt = KM.vsub(tc, KM.vadd(KM.vadd(KM.vmul(fw, cc[0]), KM.vmul(nw, cc[1])), KM.vmul(lw, cc[2])))
                }
                q = ik2(s0, wt, l1, WRIST, polev, a[3], d1, ax); fr()
                // left hand: when the pushed-out rifle puts the handguard beyond the reach of the arm, the hand slides back along the handguard (real shooters do this)
                if (i == 0 && pass < 3) {
                    val ov = KM.len3(KM.vsub(wt, s0)) - (l1 + WRIST) * .998
                    sl = max(0.0, min(.14, sl + (ov + .008) / GS * 1.4)); continue
                }
                val rh = KM.m3(doubleArrayOf(fw[0], nw[0], lw[0], fw[1], nw[1], lw[1], fw[2], nw[2], lw[2]), KM.tr3(doubleArrayOf(ax[0], n0[0], l0[0], ax[1], n0[1], l0[1], ax[2], n0[2], l0[2])))
                val rr = KM.m3(KM.tr3(r2), rh)
                var qi = KM.qc(KM.m2q(rr)); val ql = sqrt(qi[0] * qi[0] + qi[1] * qi[1] + qi[2] * qi[2] + qi[3] * qi[3]).let { if (it == 0.0) 1.0 else it }
                qi = DoubleArray(4) { qi[it] / ql }
                val pa = qi[1] * ax[0] + qi[2] * ax[1] + qi[3] * ax[2]
                var tw = doubleArrayOf(qi[0], ax[0] * pa, ax[1] * pa, ax[2] * pa)
                val tl = sqrt(tw[0] * tw[0] + tw[1] * tw[1] + tw[2] * tw[2] + tw[3] * tw[3])
                tw = if (tl < 1e-6) doubleArrayOf(1.0, 0.0, 0.0, 0.0) else DoubleArray(4) { tw[it] / tl }
                val tq = KM.qc(tw); val sq = KM.qc(KM.qm(qi, tq)); val tm = KM.q2m(tq)
                hus[i] = KM.q2m(sq)
                d[b + 1] = q[0]; d[b + 2] = KM.m3(q[1], tm)
                break
            }
        }
        for (i in 0..1) {
            val b = if (i == 1) 15 else 12
            val fx = if (i == 1) c("rx") else c("lx"); val fz = if (i == 1) c("rz") else c("lz"); val fa = if (i == 1) c("ra") else c("la")
            val g = doubleArrayOf(fx, pv[14][1], fz)
            val q = ik2(t[b], g, blen(b, b + 1), blen(b + 1, b + 2), doubleArrayOf(fx * .3, 0.0, 1.0), a[0], dir(b, b + 1), dir(b + 1, b + 2))
            d[b] = q[0]; d[b + 1] = q[1]
            val r1 = KM.m3(a[0], q[0]); val r2 = KM.m3(r1, q[1])
            d[b + 2] = KM.m3(KM.tr3(r2), KM.ry(fa))
        }
        return rt
    }

    /** advance the clock by dt seconds (clamped by the caller) and recompute every output. rifle = want the rifle clip. */
    fun update(dt: Double, rifle: Boolean) {
        val k = 1 - exp(-dt * 8)
        rf += ((if (rifle) 1.0 else 0.0) - rf) * k
        ph += 6.2832 * .5 * dt; t0 += dt
        if (rf > .02) rfT = (rfT + dt) % KnClip.SECONDS else rfT = 0.0
        compute()
    }

    /** pose at the current state (also used by the tests) */
    fun compute() {
        val s0 = sin(ph)
        val d = Array(18) { KM.I3 }
        val lc = .25; val lw = .85; val el = .12; val ar = .03
        d[2] = KM.rx(.02 * sin(2.2 * t0))
        d[6] = KM.rz(-lc); d[7] = KM.m3(KM.rz(lc), KM.m3(KM.rx(ar * s0), KM.rz(-lw)))
        d[8] = KM.m3(KM.rz(lw), KM.m3(KM.rx(-el), KM.rz(-lw)))
        d[9] = KM.rz(lc); d[10] = KM.m3(KM.rz(-lc), KM.m3(KM.rx(-ar * s0), KM.rz(lw)))
        d[11] = KM.m3(KM.rz(-lw), KM.m3(KM.rx(-el), KM.rz(lw)))
        var y = max(reach(0.0, 0.0), reach(0.0, 0.0)) - .8
        var rX = 0.0; var rZ = 0.0
        if (rf > .002) {
            val dr = Array(18) { KM.I3 }
            val rr = rifPose(dr); val w = rf
            for (i in 0 until 18) d[i] = if (w > .999) dr[i] else KM.bl(d[i], dr[i], w)
            y = y * (1 - w) + rr[1] * w; rX = rX * (1 - w) + rr[0] * w; rZ = rZ * (1 - w) + rr[2] * w
        }
        writeBones(d, doubleArrayOf(rX, y, rZ))
        for (i in 0..1) { val s = hus[i]; val o = if (i == 0) handL else handR; o[0] = s[0].toFloat(); o[1] = s[3].toFloat(); o[2] = s[6].toFloat(); o[3] = s[1].toFloat(); o[4] = s[4].toFloat(); o[5] = s[7].toFloat(); o[6] = s[2].toFloat(); o[7] = s[5].toFloat(); o[8] = s[8].toFloat() }
    }
}
