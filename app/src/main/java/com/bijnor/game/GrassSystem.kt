package com.bijnor.game

import android.content.Context
import android.graphics.BitmapFactory
import android.opengl.GLES30 as GL
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.sqrt

// ====================================================================================================================
//  v93 GRASS  (model: assets/models/grass/reeds.bin + reeds.png, made from grass.glb "Grass_Reeds" by tools/make_grass.py)
//  - Free-Fire style: knee..waist high tufts in PATCHES with bare earth between them (not a carpet over the whole map).
//  - Built lazily per 16 m cell around the camera (the map is 4.5 x 3.9 km - far too big to pre-place), so start-up costs nothing.
//  - One instanced draw call. Wind sway + distance fade are done in the vertex shader (uTreeOn = 2).
//  - Never on roads, inside towns, near houses, in water, or on the spawn point. Grass has no collider (you walk through it).
//
//  TUNING - everything you may want to change is in the block below.
// ====================================================================================================================
class GrassSystem(private val map: MapData) {

    companion object {
        // ---- SIZE (metres, tuft height). Free Fire: about knee .. waist of the character
        const val H_MIN = 0.55f
        const val H_MAX = 1.05f
        // ---- second kind: green BLADE tufts (grass__1_.glb). Height in metres.
        const val BH_MIN = 0.45f
        const val BH_MAX = 0.85f
        // ---- mix: noise map of ~70 m areas. Below KIND_A = reeds only, above KIND_B = blade tufts only, in between a mix.
        const val KIND_A = 0.38f
        const val KIND_B = 0.62f
        // ---- WHERE: patch map. Value > PATCH_START = grass, > PATCH_FULL = thick grass. Raise PATCH_START = fewer / smaller patches.
        const val PATCH_START = 0.56f
        const val PATCH_FULL = 0.72f
        const val PATCH_SIZE = 45f      // metres: size of one big patch (bigger = larger fields of grass)
        const val GAP_SIZE = 14f        // metres: size of the small bare holes inside a patch
        // ---- clear zones (metres)
        const val ROAD_CLEAR = 2.5f
        const val HOUSE_CLEAR = 6f
        const val SPAWN_CLEAR = 8f
        // ---- cell grid
        private const val CELL = 16f
        private const val N = 14            // candidates per cell side (spacing 16 / 14 = 1.14 m)
        private const val MAXI = 4000       // max tufts of ONE kind drawn per frame
        private const val KINDS = 2         // 0 = reeds, 1 = blades
        private const val BUDGET = 8        // new cells built per frame
        private const val TS = 12           // vertex: pos3 nor3 uv2 col3 flex1 (same as TreeSystem)
    }

    // ------------------------------------------------------------------ noise
    private fun h2(ix: Int, iz: Int, seed: Int): Float {
        var h = ix * 374761393 + iz * 668265263 + seed * 1274126177.toInt()
        h = (h xor (h ushr 13)) * 1274126177
        h = h xor (h ushr 16)
        return (h and 0xFFFFFF) / 16777216f
    }

    private fun vnoise(x: Float, z: Float, seed: Int): Float {
        val ix = floor(x).toInt(); val iz = floor(z).toInt()
        var fx = x - ix; var fz = z - iz
        fx = fx * fx * (3f - 2f * fx); fz = fz * fz * (3f - 2f * fz)
        val a = h2(ix, iz, seed); val b = h2(ix + 1, iz, seed); val c = h2(ix, iz + 1, seed); val d = h2(ix + 1, iz + 1, seed)
        return a + (b - a) * fx + (c - a) * fz + (a - b - c + d) * fx * fz
    }

    /** 0..1: where grass grows (big patches, with small holes inside) */
    private fun patch(x: Float, z: Float): Float {
        val big = vnoise(x / PATCH_SIZE, z / PATCH_SIZE, 11)
        val gap = vnoise(x / GAP_SIZE + 40f, z / GAP_SIZE + 9f, 23)
        return big * 0.7f + gap * 0.3f
    }

    // ------------------------------------------------------------------ placement rules
    private fun cityR(i: Int): Float = when (i) {
        0 -> 450f
        in 1..5, 14, 16, 17 -> 260f
        19, 28, 13 -> 130f
        else -> 190f
    }

    private fun inTown(x: Float, z: Float): Boolean {
        for ((i, l) in BijnorLabels.ALL.withIndex()) {
            val dx = x - l.x; val dz = z - l.z; val r = cityR(i)
            if (dx * dx + dz * dz < r * r) return true
        }
        return false
    }

    private val HB = 32f
    private val houseBuckets = HashMap<Int, ArrayList<Int>>()
    private fun hkey(ix: Int, iz: Int) = (ix + 400) * 1024 + (iz + 400)

    private fun buildHouseBuckets() {
        for ((i, h) in map.houses.withIndex()) {
            val x0 = floor((h.minX - HOUSE_CLEAR) / HB).toInt(); val x1 = floor((h.maxX + HOUSE_CLEAR) / HB).toInt()
            val z0 = floor((h.minZ - HOUSE_CLEAR) / HB).toInt(); val z1 = floor((h.maxZ + HOUSE_CLEAR) / HB).toInt()
            for (a in x0..x1) for (b in z0..z1) houseBuckets.getOrPut(hkey(a, b)) { ArrayList() }.add(i)
        }
    }

    private fun nearHouse(x: Float, z: Float): Boolean {
        val l = houseBuckets[hkey(floor(x / HB).toInt(), floor(z / HB).toInt())] ?: return false
        for (i in l) {
            val h = map.houses[i]
            if (x > h.minX - HOUSE_CLEAR && x < h.maxX + HOUSE_CLEAR && z > h.minZ - HOUSE_CLEAR && z < h.maxZ + HOUSE_CLEAR) return true
        }
        return false
    }

    private fun spotOk(x: Float, z: Float): Boolean {
        if (abs(x) > MapData.LAND_HALF_X - 20f || abs(z) > MapData.LAND_HALF_Z - 20f) return false
        if (map.roadAt(x, z)) return false
        if (map.roadAt(x + ROAD_CLEAR, z) || map.roadAt(x - ROAD_CLEAR, z) || map.roadAt(x, z + ROAD_CLEAR) || map.roadAt(x, z - ROAD_CLEAR)) return false
        if (!map.onMainland(x, z)) return false
        if (map.waterDepth(x, z) > 0.02f) return false
        if (map.terrainBlocked(x, z, 0.6f)) return false   // cliffs / unwalkable cells
        if (map.ground(x, z) < 1.3f) return false
        if (map.coastDist(x, z) < 70f) return false          // v104: white beach sand - no grass
        if (MapData.grassZone(x, z) < 0.25f) return false    // v104: bare hard ground - no grass (grass only on the green ground)
        if (nearHouse(x, z)) return false
        if (inTown(x, z)) return false
        val sp = map.spawn
        val sx = x - sp[0]; val sz = z - sp[2]
        if (sx * sx + sz * sz < SPAWN_CLEAR * SPAWN_CLEAR) return false
        return true
    }

    // ------------------------------------------------------------------ cells (x, y, z, yaw, scale, phase, tint) per tuft
    private val EMPTY = FloatArray(0)
    private val cache = HashMap<Int, FloatArray>()
    private fun ckey(gx: Int, gz: Int) = (gx + 256) * 512 + (gz + 256)
    private val IS = 8

    private fun buildCell(gx: Int, gz: Int): FloatArray {
        val out = ArrayList<Float>()
        val x0 = gx * CELL; val z0 = gz * CELL
        val sp = CELL / N
        for (i in 0 until N) for (j in 0 until N) {
            val gi = gx * N + i; val gj = gz * N + j
            val x = x0 + (i + 0.15f + 0.7f * h2(gi, gj, 71)) * sp
            val z = z0 + (j + 0.15f + 0.7f * h2(gi, gj, 72)) * sp
            val p = patch(x, z)
            if (p <= PATCH_START) continue
            val dens = ((p - PATCH_START) / (PATCH_FULL - PATCH_START)).coerceIn(0f, 1f)
            if (h2(gi, gj, 73) > Math.pow(dens.toDouble(), 0.8).toFloat() * 0.92f + 0.04f * dens) continue
            if (!spotOk(x, z)) continue
            val r = h2(gi, gj, 74)
            val kn = vnoise(x / 70f + 200f, z / 70f + 50f, 31)
            val pB = ((kn - KIND_A) / (KIND_B - KIND_A)).coerceIn(0f, 1f)
            val kind = if (h2(gi, gj, 78) < pB) 1 else 0
            val sc = (if (kind == 1) BH_MIN + (BH_MAX - BH_MIN) * r else H_MIN + (H_MAX - H_MIN) * r) * (0.78f + 0.3f * dens)
            out.add(x); out.add(map.meshY(x, z) - 0.03f); out.add(z)
            out.add(h2(gi, gj, 75) * 6.2832f); out.add(sc); out.add(h2(gi, gj, 76) * 6.2832f); out.add(h2(gi, gj, 77)); out.add(kind.toFloat())
        }
        return if (out.isEmpty()) EMPTY else out.toFloatArray()
    }

    // ------------------------------------------------------------------ GL (one mesh + texture + instance buffer per kind)
    private class Kind(val vao: Int, val inst: Int, val tex: Int, val idxCount: Int)
    private val kinds = ArrayList<Kind>()
    private var glReady = false
    private var instBuf: ByteBuffer? = null
    private val instData = Array(KINDS) { FloatArray(MAXI * 8) }
    private val instN = IntArray(KINDS)
    private val FILES = arrayOf("reeds", "blades")

    private val tips = Array(KINDS) { emptyList<FloatArray>() }

    /** v101: real blade points of some tufts around (px, pz). add(base x, y, z, offset x, y, z, sway phase, tuft scale) */
    fun perches(px: Float, pz: Float, range: Float, add: (Float, Float, Float, Float, Float, Float, Float, Float) -> Unit) {
        for (gz in floor((pz - range) / CELL).toInt()..floor((pz + range) / CELL).toInt())
            for (gx in floor((px - range) / CELL).toInt()..floor((px + range) / CELL).toInt()) {
                val c = cache.getOrPut(ckey(gx, gz)) { buildCell(gx, gz) }
                for (k in c.indices step IS * 11) {
                    val t = tips[if (c[k + 7] > 0.5f) 1 else 0]
                    if (t.isEmpty()) continue
                    val v = t[(k / IS) % t.size]; val sc = c[k + 4]
                    val cy = kotlin.math.cos(c[k + 3]); val sy = kotlin.math.sin(c[k + 3])
                    add(c[k], c[k + 1], c[k + 2], (cy * v[0] + sy * v[2]) * sc, v[1] * sc, (-sy * v[0] + cy * v[2]) * sc, c[k + 5], sc)
                }
            }
    }

    init { buildHouseBuckets() }

    private fun loadKind(ctx: Context, name: String): Kind {
        val bytes = ctx.assets.open("models/grass/$name.bin").use { it.readBytes() }
        val bb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val nv = bb.getInt(0); val ni = bb.getInt(4)
        val verts = FloatArray(nv * TS); for (k in verts.indices) verts[k] = bb.getFloat(8 + k * 4)
        tips[if (name == "blades") 1 else 0] = (0 until nv).filter { verts[it * TS + 1] in 0.6f..0.95f }
            .map { floatArrayOf(verts[it * TS], verts[it * TS + 1], verts[it * TS + 2]) }
        val idx = IntArray(ni); val io = 8 + nv * TS * 4; for (k in 0 until ni) idx[k] = bb.getInt(io + k * 4)

        val opt = BitmapFactory.Options(); opt.inPremultiplied = false
        val bmp = ctx.assets.open("models/grass/$name.png").use { BitmapFactory.decodeStream(it, null, opt) } ?: throw RuntimeException("grass texture $name")
        val t = IntArray(1); GL.glGenTextures(1, t, 0)
        GL.glBindTexture(GL.GL_TEXTURE_2D, t[0])
        GLUtils.texImage2D(GL.GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
        GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)

        val va = IntArray(1); GL.glGenVertexArrays(1, va, 0); GL.glBindVertexArray(va[0])
        val b = IntArray(3); GL.glGenBuffers(3, b, 0)
        val vb = ByteBuffer.allocateDirect(verts.size * 4).order(ByteOrder.nativeOrder()); vb.asFloatBuffer().put(verts)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, b[0]); GL.glBufferData(GL.GL_ARRAY_BUFFER, verts.size * 4, vb, GL.GL_STATIC_DRAW)
        val ib = ByteBuffer.allocateDirect(idx.size * 4).order(ByteOrder.nativeOrder()); ib.asIntBuffer().put(idx)
        GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, b[1]); GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, idx.size * 4, ib, GL.GL_STATIC_DRAW)
        val st = TS * 4
        GL.glEnableVertexAttribArray(0); GL.glVertexAttribPointer(0, 3, GL.GL_FLOAT, false, st, 0)
        GL.glEnableVertexAttribArray(1); GL.glVertexAttribPointer(1, 3, GL.GL_FLOAT, false, st, 12)
        GL.glEnableVertexAttribArray(2); GL.glVertexAttribPointer(2, 2, GL.GL_FLOAT, false, st, 24)
        GL.glEnableVertexAttribArray(3); GL.glVertexAttribPointer(3, 3, GL.GL_FLOAT, false, st, 32)
        GL.glEnableVertexAttribArray(4); GL.glVertexAttribPointer(4, 1, GL.GL_FLOAT, false, st, 44)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, b[2])
        GL.glBufferData(GL.GL_ARRAY_BUFFER, MAXI * 32, ByteBuffer.allocateDirect(MAXI * 32).order(ByteOrder.nativeOrder()), GL.GL_DYNAMIC_DRAW)
        GL.glEnableVertexAttribArray(5); GL.glVertexAttribPointer(5, 4, GL.GL_FLOAT, false, 32, 0); GL.glVertexAttribDivisor(5, 1)
        GL.glEnableVertexAttribArray(6); GL.glVertexAttribPointer(6, 4, GL.GL_FLOAT, false, 32, 16); GL.glVertexAttribDivisor(6, 1)
        GL.glBindVertexArray(0)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
        return Kind(va[0], b[2], t[0], ni)
    }

    /** call from onSurfaceCreated (GL thread); safe to call again after the GL context was lost. Any failure = no grass, the game still runs. */
    fun initGl(ctx: Context) {
        glReady = false
        kinds.clear()
        for (f in FILES) kinds.add(loadKind(ctx, f))
        instBuf = ByteBuffer.allocateDirect(MAXI * 32).order(ByteOrder.nativeOrder())
        glReady = true
    }

    /**
     * Draw every tuft within [range] m of the camera (cx, cz); fx, fz = horizontal view direction.
     * The caller sets uTreeOn = 2 before (grass branch of the vertex shader) and 0 after.
     */
    fun draw(uMode: Int, cx: Float, cz: Float, fx: Float, fz: Float, range: Float) {
        if (!glReady) return
        val gx0 = floor((cx - range) / CELL).toInt(); val gx1 = floor((cx + range) / CELL).toInt()
        val gz0 = floor((cz - range) / CELL).toInt(); val gz1 = floor((cz + range) / CELL).toInt()
        val fl = sqrt(fx * fx + fz * fz); val useDir = fl > 0.35f
        val ux = if (useDir) fx / fl else 0f; val uz = if (useDir) fz / fl else 0f
        val r2 = range * range
        java.util.Arrays.fill(instN, 0)
        var built = 0
        val fadeLen = 12f
        for (gz in gz0..gz1) for (gx in gx0..gx1) {
            val key = ckey(gx, gz)
            var c = cache[key]
            if (c == null) {
                if (built >= BUDGET) continue
                c = try { buildCell(gx, gz) } catch (e: Throwable) { EMPTY }
                cache[key] = c; built++
            }
            if (c.isEmpty()) continue
            var k = 0
            while (k < c.size) {
                val x = c[k]; val z = c[k + 2]
                val dx = x - cx; val dz = z - cz
                val d2 = dx * dx + dz * dz
                if (d2 < r2 && !(useDir && d2 > 36f && dx * ux + dz * uz < -3f)) {
                    val d = sqrt(d2)
                    val far = ((range - d) / fadeLen).coerceIn(0f, 1f)
                    val nt = ((d - 0.6f) / 1.6f).coerceIn(0f, 1f)   // tufts right at the camera shrink, so grass never fills the whole screen
                    val fade = far * (0.35f + 0.65f * nt * nt * (3f - 2f * nt))
                    val kd = if (c[k + 7] > 0.5f) 1 else 0
                    val n = instN[kd]
                    if (fade > 0.02f && n < MAXI) {
                        val a = instData[kd]; val o = n * 8
                        a[o] = x; a[o + 1] = c[k + 1]; a[o + 2] = z; a[o + 3] = c[k + 3]
                        a[o + 4] = c[k + 4]; a[o + 5] = c[k + 5]; a[o + 6] = fade; a[o + 7] = c[k + 6]
                        instN[kd] = n + 1
                    }
                }
                k += IS
            }
        }
        if (cache.size > 1500) {   // forget the cells that are far behind us
            val far = (range + 64f) * (range + 64f)
            val iter = cache.entries.iterator()
            while (iter.hasNext()) {
                val e = iter.next(); val kx = e.key / 512 - 256; val kz = e.key % 512 - 256
                val ddx = (kx + 0.5f) * CELL - cx; val ddz = (kz + 0.5f) * CELL - cz
                if (ddx * ddx + ddz * ddz > far) iter.remove()
            }
        }
        val bb = instBuf ?: return
        GL.glActiveTexture(GL.GL_TEXTURE0)
        for (kd in 0 until KINDS) {
            val n = instN[kd]; if (n == 0 || kd >= kinds.size) continue
            val kk = kinds[kd]
            bb.clear(); bb.asFloatBuffer().put(instData[kd], 0, n * 8)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, kk.inst)
            GL.glBufferSubData(GL.GL_ARRAY_BUFFER, 0, n * 32, bb)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
            GL.glUniform1i(uMode, if (kd == 0) 9 else 10)
            GL.glBindTexture(GL.GL_TEXTURE_2D, kk.tex)
            GL.glBindVertexArray(kk.vao)
            GL.glDrawElementsInstanced(GL.GL_TRIANGLES, kk.idxCount, GL.GL_UNSIGNED_INT, 0, n)
        }
        GL.glBindVertexArray(0)
    }
}
