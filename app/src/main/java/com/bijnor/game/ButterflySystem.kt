package com.bijnor.game

import android.content.Context
import android.graphics.BitmapFactory
import android.opengl.GLES30 as GL
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*
import kotlin.random.Random

/**
 * v100: butterflies + the flower plants they love.
 * Model: "Monarch Butterfly (Danaus plexippus) - Animated" by Animal Animator, CC BY 4.0 (reduced to two detail levels, recoloured,
 * wing beat done in the vertex shader). Own small shader. Everything lives only around the player, so it is cheap on the whole map.
 * A butterfly sits (wings slowly open / close) on a flower, grass tuft, shrub or tree leaf, takes off, flutters to another one.
 */
class ButterflySystem(private val map: MapData) {
    /** x, y, z = point in still air; rx, ry, rz = offset from the plant's root, needed to sway with it */
    private class Perch(val x: Float, val y: Float, val z: Float, val kind: Int,   // 0 flower, 1 grass, 2 tree / shrub
                        val rx: Float = 0f, val ry: Float = 0f, val rz: Float = 0f, val ph: Float = 0f, val sc: Float = 1f)
    private class Fly {
        var x = 0f; var y = 0f; var z = 0f; var yaw = 0f; var color = 0; var size = 1f; var phase = 0f
        var at: Perch? = null; var from: Perch? = null; var to: Perch? = null
        var t = 0f; var dur = 1f; var wait = 0f; var flap = 1.4f
    }
    private class Mesh(val vao: Int, val inst: Int, val count: Int)

    private val rnd = Random(System.nanoTime())
    private val flies = ArrayList<Fly>()
    private var perches = ArrayList<Perch>()
    private var scanX = 1e9f; private var scanZ = 1e9f
    private var time = 0f; private var last = 0L
    private var grassSeen = 28f
    private val flowers = HashMap<Int, FloatArray>()   // cell -> (x, y, z, yaw, size, colour)*

    // ------------------------------------------------------------------ world
    private fun flowerCell(gx: Int, gz: Int): FloatArray = flowers.getOrPut((gx + 512) * 1024 + (gz + 512)) {
        val r = Random(gx * 73856093 xor gz * 19349663)
        val out = ArrayList<Float>()
        if (r.nextFloat() < 0.65f) {   // a small bed of 3..8 plants, mostly one colour
            val cx = (gx + r.nextFloat()) * CELL; val cz = (gz + r.nextFloat()) * CELL
            val col = r.nextInt(FLOWER_COL.size)
            repeat(3 + r.nextInt(6)) {
                val x = cx + (r.nextFloat() - 0.5f) * 4f; val z = cz + (r.nextFloat() - 0.5f) * 4f
                val yaw = r.nextFloat() * 6.28f; val s = 0.75f + r.nextFloat() * 0.5f
                val c = if (r.nextFloat() < 0.8f) col else r.nextInt(FLOWER_COL.size)
                if (spotOk(x, z)) { out.add(x); out.add(map.meshY(x, z)); out.add(z); out.add(yaw); out.add(s); out.add(c.toFloat()) }
            }
        }
        out.toFloatArray()
    }

    private fun spotOk(x: Float, z: Float): Boolean {
        if (abs(x) > MapData.LAND_HALF_X - 5f || abs(z) > MapData.LAND_HALF_Z - 5f) return false
        if (map.roadAt(x, z) || !map.onMainland(x, z) || map.waterDepth(x, z) > 0.02f || map.terrainBlocked(x, z, 0.4f)) return false
        return map.houses.none { x > it.minX - 0.8f && x < it.maxX + 0.8f && z > it.minZ - 0.8f && z < it.maxZ + 0.8f }
    }

    private fun scan(px: Float, pz: Float, trees: TreeSystem?, grass: GrassSystem?) {
        scanX = px; scanZ = pz
        val out = ArrayList<Perch>()
        for (gz in floor((pz - RANGE) / CELL).toInt()..floor((pz + RANGE) / CELL).toInt())
            for (gx in floor((px - RANGE) / CELL).toInt()..floor((px + RANGE) / CELL).toInt()) {
                val f = flowerCell(gx, gz)
                for (k in f.indices step 6) out.add(Perch(f[k], f[k + 1] + TOP * f[k + 4], f[k + 2], 0))
            }
        grass?.perches(px, pz, grassSeen) { x, y, z, rx, ry, rz, ph, sc -> out.add(Perch(x + rx, y + ry, z + rz, 1, rx, ry, rz, ph, sc)) }
        trees?.perches(px, pz, RANGE) { x, y, z, rx, ry, rz, ph, sc -> out.add(Perch(x + rx, y + ry, z + rz, 2, rx, ry, rz, ph, sc)) }
        perches = out
        if (flowers.size > 1200) flowers.clear()
    }

    /** a free perch between lo and hi metres from (x, z). Flowers are chosen most often. */
    private fun pick(x: Float, z: Float, lo: Float, hi: Float): Perch? {
        val r = rnd.nextFloat()
        val kind = if (r < 0.55f) 0 else if (r < 0.75f) 1 else 2
        var any: Perch? = null
        if (perches.isEmpty()) return null
        repeat(60) {
            val p = perches[rnd.nextInt(perches.size)]
            val d = hypot(p.x - x, p.z - z)
            if (d >= lo && d <= hi && flies.none { f -> (f.at ?: f.to)?.let { q -> abs(q.x - p.x) + abs(q.z - p.z) < 0.15f } == true }) {
                if (p.kind == kind) return p
                any = p
            }
        }
        return any
    }

    /** same wind movement as the grass / tree vertex shader, so a sitting butterfly moves with its leaf */
    private fun sway(f: Fly, p: Perch, t: Float, w: Float) {
        var sx = 0f; var sz = 0f
        val bx = p.x - p.rx; val bz = p.z - p.rz
        if (p.kind == 1) {
            val h = (p.ry / p.sc).coerceIn(0f, 1f); val k = h * h
            val gust = 0.7f + 0.3f * sin(t * 0.6f + bx * 0.05f + bz * 0.04f)
            val wave = sin(t * 1.6f + bx * 0.35f + bz * 0.27f + p.ph) * 0.5f + 0.5f
            val amp = (0.05f + 0.16f * w) * gust * p.sc
            sx = wave * amp * k; sz = sin(t * 1.3f + p.ph + bz * 0.3f) * amp * 0.4f * k
        } else if (p.kind == 2) {
            val gust = 0.65f + 0.35f * sin(t * 0.7f + p.ph * 0.3f) + 0.25f * sin(t * 1.9f + 1f)
            val k = (p.ry * p.ry * 0.009f + hypot(p.rx, p.rz) * 0.05f * min(p.ry, 1f)) * w * gust
            sx = k * 0.55f + sin(t * 1.4f + p.ry * 0.35f + p.ph) * k * 0.35f
            sz = sin(t * 1.1f + p.rx * 0.4f + p.ph) * k * 0.25f
        }
        f.x = p.x + sx; f.y = p.y; f.z = p.z + sz
    }

    /** true if the straight way from a to b goes through a house */
    private fun blocked(a: Perch, b: Perch): Boolean {
        for (i in 1..8) {
            val k = i / 8f
            val x = a.x + (b.x - a.x) * k; val z = a.z + (b.z - a.z) * k
            if (map.houses.any { x > it.minX && x < it.maxX && z > it.minZ && z < it.maxZ }) return true
        }
        return false
    }

    private fun sit(f: Fly, p: Perch) {
        f.at = p; f.to = null; f.x = p.x; f.y = p.y; f.z = p.z; f.wait = 3f + rnd.nextFloat() * 8f
    }

    private fun takeOff(f: Fly) {
        val a = f.at ?: return
        val b = pick(a.x, a.z, 1.5f, 14f)
        if (b == null || blocked(a, b)) { f.wait = 1f; return }
        f.from = a; f.to = b; f.at = null; f.t = 0f
        f.dur = max(1.2f, hypot(b.x - a.x, b.z - a.z) / (1.1f + rnd.nextFloat() * 0.8f))
    }

    private fun update(dt: Float, cx: Float, cz: Float, px: Float, py: Float, pz: Float, rain: Float, windT: Float, wind: Float, want: Int) {
        while (flies.size > want) flies.removeAt(flies.size - 1)
        var spawned = 0
        while (flies.size < want && spawned < 4) {
            val p = pick(cx, cz, 2f, RANGE) ?: break
            val f = Fly(); f.color = flies.size % TINT.size; f.size = 0.8f + rnd.nextFloat() * 0.4f
            f.phase = rnd.nextFloat() * 6.28f; f.yaw = rnd.nextFloat() * 6.28f
            sit(f, p); f.wait *= rnd.nextFloat(); flies.add(f); spawned++
        }
        for (f in flies) {
            if (hypot(f.x - cx, f.z - cz) > RANGE + 12f) { pick(cx, cz, RANGE * 0.5f, RANGE)?.let { sit(f, it) }; continue }
            if (f.at != null) {
                f.at?.let { sway(f, it, windT, wind) }
                f.wait -= dt
                // wings: mostly closed upright, now and then slowly opening to bask
                val open = max(0f, sin(time * 1.3f + f.phase)).pow(2)
                f.flap = 1.45f - 1.25f * open
                val scared = abs(f.y - py) < 3f && hypot(f.x - px, f.z - pz) < 1.8f
                if (scared || (f.wait <= 0f && rain < 0.3f)) takeOff(f)
            } else {
                val a = f.from ?: continue; val b = f.to ?: continue
                f.t += dt / f.dur
                if (f.t >= 1f) { sit(f, b); continue }
                val u = f.t * f.t * (3f - 2f * f.t)
                val dx = b.x - a.x; val dz = b.z - a.z; val l = max(0.1f, hypot(dx, dz))
                val env = sin(PI.toFloat() * f.t)
                val side = sin(time * 3.1f + f.phase) * 0.35f * env
                val nx = a.x + dx * u - dz / l * side
                val nz = a.z + dz * u + dx / l * side
                val ny = a.y + (b.y - a.y) * u + env * (0.5f + min(1.2f, l * 0.08f)) + sin(time * 9f + f.phase) * 0.07f * env
                if (abs(nx - f.x) + abs(nz - f.z) > 1e-4f) f.yaw = atan2(nz - f.z, nx - f.x)
                f.x = nx; f.y = max(ny, map.meshY(nx, nz) + 0.1f); f.z = nz
                f.flap = 0.35f + 0.95f * sin(time * 22f + f.phase)
            }
        }
    }

    // ------------------------------------------------------------------ GL
    private var prog = 0; private var tex = 0
    private var uVP = 0; private var uEye = 0; private var uSky = 0; private var uFog = 0; private var uDim = 0
    private var near: Mesh? = null; private var far: Mesh? = null; private var plant: Mesh? = null
    private val data = Array(3) { FloatArray(MAXI * 8) }
    private val n = IntArray(3)
    private val buf: ByteBuffer = ByteBuffer.allocateDirect(MAXI * 32).order(ByteOrder.nativeOrder())

    private fun shader(type: Int, src: String): Int {
        val s = GL.glCreateShader(type); GL.glShaderSource(s, src); GL.glCompileShader(s)
        val ok = IntArray(1); GL.glGetShaderiv(s, GL.GL_COMPILE_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException(GL.glGetShaderInfoLog(s))
        return s
    }

    private fun mesh(v: FloatArray, idx: IntArray): Mesh {
        val va = IntArray(1); GL.glGenVertexArrays(1, va, 0); GL.glBindVertexArray(va[0])
        val b = IntArray(3); GL.glGenBuffers(3, b, 0)
        val vb = ByteBuffer.allocateDirect(v.size * 4).order(ByteOrder.nativeOrder()); vb.asFloatBuffer().put(v)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, b[0]); GL.glBufferData(GL.GL_ARRAY_BUFFER, v.size * 4, vb, GL.GL_STATIC_DRAW)
        val ib = ByteBuffer.allocateDirect(idx.size * 4).order(ByteOrder.nativeOrder()); ib.asIntBuffer().put(idx)
        GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, b[1]); GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, idx.size * 4, ib, GL.GL_STATIC_DRAW)
        val sizes = intArrayOf(3, 3, 2, 1); var off = 0
        for (i in sizes.indices) { GL.glEnableVertexAttribArray(i); GL.glVertexAttribPointer(i, sizes[i], GL.GL_FLOAT, false, 36, off); off += sizes[i] * 4 }
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, b[2]); GL.glBufferData(GL.GL_ARRAY_BUFFER, MAXI * 32, null, GL.GL_DYNAMIC_DRAW)
        for (i in 0..1) { GL.glEnableVertexAttribArray(4 + i); GL.glVertexAttribPointer(4 + i, 4, GL.GL_FLOAT, false, 32, i * 16); GL.glVertexAttribDivisor(4 + i, 1) }
        GL.glBindVertexArray(0); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
        return Mesh(va[0], b[2], idx.size)
    }

    private fun load(ctx: Context, name: String): Mesh {
        val bb = ByteBuffer.wrap(ctx.assets.open("models/butterfly/$name.bin").use { it.readBytes() }).order(ByteOrder.LITTLE_ENDIAN)
        val nv = bb.getInt(0); val ni = bb.getInt(4)
        return mesh(FloatArray(nv * 9) { bb.getFloat(8 + it * 4) }, IntArray(ni) { bb.getInt(8 + nv * 36 + it * 4) })
    }

    /** flower plant: 3 stems with leaves and a 6-petal blossom each. type 3 petal, 4 centre, 5 green */
    private fun flowerMesh(): Mesh {
        val v = ArrayList<Float>(); val ix = ArrayList<Int>()
        fun tri(type: Float, vararg p: Float) {
            for (k in 0..2) { ix.add(v.size / 9); for (c in 0..2) v.add(p[k * 3 + c]); v.add(0f); v.add(1f); v.add(0f); v.add(0f); v.add(0f); v.add(type) }
        }
        val heads = arrayOf(floatArrayOf(0f, TOP, 0f), floatArrayOf(0.14f, TOP * 0.74f, 0.06f), floatArrayOf(-0.09f, TOP * 0.62f, -0.12f))
        for (h in heads) {
            val x = h[0]; val y = h[1]; val z = h[2]
            tri(5f, -0.008f, 0f, 0f, 0.008f, 0f, 0f, x, y - 0.01f, z)
            tri(5f, 0f, 0f, -0.008f, 0f, 0f, 0.008f, x, y - 0.01f, z)
            tri(5f, x * 0.4f, y * 0.4f, z * 0.4f, x * 0.4f + 0.12f, y * 0.52f, z * 0.4f + 0.02f, x * 0.4f + 0.05f, y * 0.46f, z * 0.4f + 0.07f)
            tri(5f, x * 0.3f, y * 0.3f, z * 0.3f, x * 0.3f - 0.11f, y * 0.4f, z * 0.3f - 0.02f, x * 0.3f - 0.04f, y * 0.36f, z * 0.3f - 0.07f)
            for (k in 0 until 6) {
                val a = k * 1.0472f
                tri(3f, x, y - 0.008f, z, x + cos(a - 0.45f) * 0.065f, y + 0.004f, z + sin(a - 0.45f) * 0.065f, x + cos(a + 0.45f) * 0.065f, y + 0.004f, z + sin(a + 0.45f) * 0.065f)
                tri(4f, x, y, z, x + cos(a) * 0.022f, y - 0.002f, z + sin(a) * 0.022f, x + cos(a + 1.0472f) * 0.022f, y - 0.002f, z + sin(a + 1.0472f) * 0.022f)
            }
        }
        return mesh(v.toFloatArray(), ix.toIntArray())
    }

    /** call from onSurfaceCreated (GL thread). Any failure = no butterflies, the game still runs. */
    fun initGl(ctx: Context) {
        prog = 0
        val p = GL.glCreateProgram()
        GL.glAttachShader(p, shader(GL.GL_VERTEX_SHADER, VS)); GL.glAttachShader(p, shader(GL.GL_FRAGMENT_SHADER, FS)); GL.glLinkProgram(p)
        val ok = IntArray(1); GL.glGetProgramiv(p, GL.GL_LINK_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException(GL.glGetProgramInfoLog(p))
        uVP = GL.glGetUniformLocation(p, "uVP"); uEye = GL.glGetUniformLocation(p, "uEye"); uSky = GL.glGetUniformLocation(p, "uSky")
        uFog = GL.glGetUniformLocation(p, "uFog"); uDim = GL.glGetUniformLocation(p, "uDim")
        near = load(ctx, "near"); far = load(ctx, "far"); plant = flowerMesh()
        val bmp = ctx.assets.open("models/butterfly/atlas.jpg").use { BitmapFactory.decodeStream(it) } ?: throw RuntimeException("butterfly texture")
        val t = IntArray(1); GL.glGenTextures(1, t, 0); tex = t[0]
        GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        GLUtils.texImage2D(GL.GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle(); GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        prog = p
    }

    private fun put(i: Int, x: Float, y: Float, z: Float, yaw: Float, s: Float, flap: Float, c: FloatArray) {
        if (n[i] >= MAXI) return
        val a = data[i]; val o = n[i]++ * 8
        a[o] = x; a[o + 1] = y; a[o + 2] = z; a[o + 3] = yaw; a[o + 4] = s; a[o + 5] = flap
        // colour packed in two floats: red+green, blue (blue < 0 = keep the natural monarch orange)
        a[o + 6] = if (c.isEmpty()) 0f else floor(c[0] * 255f) + c[1] * 0.99f
        a[o + 7] = if (c.isEmpty()) -1f else c[2]
    }

    /** update + draw, once per frame after the grass. The caller must call glUseProgram(own program) again afterwards. */
    fun draw(vp: FloatArray, ex: Float, ey: Float, ez: Float, px: Float, py: Float, pz: Float, trees: TreeSystem?, grass: GrassSystem?,
             windT: Float, wind: Float, rain: Float, dim: Float, skyR: Float, skyG: Float, skyB: Float, fog: Float, gfx: String) {
        if (prog == 0) return
        val now = System.nanoTime()
        val dt = if (last == 0L) 0.016f else ((now - last) / 1e9f).coerceIn(0f, 0.1f)
        last = now; time += dt
        grassSeen = when (gfx) { "high" -> 43f; "low" -> 16f; else -> 28f }   // grass draw distance minus its 12 m fade
        if (hypot(ex - scanX, ez - scanZ) > 8f) scan(ex, ez, trees, grass)
        update(dt, ex, ez, px, py, pz, rain, windT, wind, when (gfx) { "high" -> 48; "low" -> 18; else -> 32 })

        n.fill(0)
        for (f in flies) {
            if (f.at?.kind == 1 && hypot(f.x - ex, f.z - ez) > grassSeen) continue   // that grass is not drawn: do not float in the air
            val close = hypot(f.x - ex, f.z - ez) < 7f && n[0] < 10
            put(if (close) 0 else 1, f.x, f.y, f.z, f.yaw, f.size, f.flap, TINT[f.color])
        }
        val fr = if (gfx == "low") 28f else RANGE
        for (gz in floor((ez - fr) / CELL).toInt()..floor((ez + fr) / CELL).toInt())
            for (gx in floor((ex - fr) / CELL).toInt()..floor((ex + fr) / CELL).toInt()) {
                val f = flowerCell(gx, gz)
                for (k in f.indices step 6) {
                    val grow = ((fr - hypot(f[k] - ex, f[k + 2] - ez)) / 8f).coerceIn(0f, 1f)   // flowers grow in smoothly, no popping
                    if (grow > 0f) put(2, f[k], f[k + 1], f[k + 2], f[k + 3], f[k + 4] * grow, 0f, FLOWER_COL[f[k + 5].toInt()])
                }
            }

        GL.glUseProgram(prog)
        GL.glUniformMatrix4fv(uVP, 1, false, vp, 0); GL.glUniform3f(uEye, ex, ey, ez)
        GL.glUniform3f(uSky, skyR, skyG, skyB); GL.glUniform1f(uFog, fog); GL.glUniform1f(uDim, dim)
        GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        for (i in 0..2) {
            val m = (if (i == 0) near else if (i == 1) far else plant) ?: continue
            if (n[i] == 0) continue
            buf.clear(); buf.asFloatBuffer().put(data[i], 0, n[i] * 8)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, m.inst); GL.glBufferSubData(GL.GL_ARRAY_BUFFER, 0, n[i] * 32, buf)
            GL.glBindVertexArray(m.vao); GL.glDrawElementsInstanced(GL.GL_TRIANGLES, m.count, GL.GL_UNSIGNED_INT, 0, n[i])
        }
        GL.glBindVertexArray(0); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
    }

    companion object {
        private const val CELL = 14f
        private const val RANGE = 40f
        private const val TOP = 0.5f      // height of a flower plant (m)
        private const val MAXI = 600
        private val NONE = FloatArray(0)
        private val TINT = arrayOf(NONE, floatArrayOf(1f, 0.85f, 0.1f), floatArrayOf(0.15f, 0.5f, 1f), NONE,
            floatArrayOf(0.95f, 0.95f, 0.9f), floatArrayOf(0.95f, 0.25f, 0.55f), floatArrayOf(0.55f, 0.85f, 0.2f), floatArrayOf(0.6f, 0.3f, 0.95f))
        private val FLOWER_COL = arrayOf(floatArrayOf(0.9f, 0.12f, 0.15f), floatArrayOf(1f, 0.75f, 0.05f), floatArrayOf(0.95f, 0.4f, 0.65f),
            floatArrayOf(0.95f, 0.95f, 0.92f), floatArrayOf(0.55f, 0.3f, 0.85f), floatArrayOf(1f, 0.45f, 0.05f))

        private val VS = """#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor; layout(location=2) in vec2 aUV; layout(location=3) in float aType;
layout(location=4) in vec4 iPos; layout(location=5) in vec4 iPar;
uniform mat4 uVP; uniform vec3 uEye;
out vec3 vN; out vec2 vUV; out float vD; out float vType; out vec4 vTint;
void main(){
  vec3 p=aPos; vec3 nr=aNor;
  if(abs(aType)>0.5 && abs(aType)<2.5){          // wing: rotate round the hinge (bind pose is 81 degrees up)
    float s=sign(aType);
    float e=iPar.y - ((abs(aType)>1.5 && iPar.y<1.3) ? 0.08 : 0.0);
    float d=e-1.414, c=cos(d), sn=sin(d);
    float o=(p.z-s*0.005)*s, u=p.y-0.024;
    p.z=s*0.005+s*(o*c-u*sn); p.y=0.024+o*sn+u*c;
    float no=nr.z*s, nu=nr.y; nr.z=s*(no*c-nu*sn); nr.y=no*sn+nu*c;
  }
  float cy=cos(iPos.w), sy=sin(iPos.w);
  p*=iPar.x;
  vec3 w=iPos.xyz+vec3(cy*p.x-sy*p.z, p.y, sy*p.x+cy*p.z);
  vN=vec3(cy*nr.x-sy*nr.z, nr.y, sy*nr.x+cy*nr.z);
  float rg=floor(iPar.z);
  vTint=vec4(rg/255.0, fract(iPar.z)/0.99, max(iPar.w,0.0), iPar.w<0.0 ? 0.0 : 1.0);
  vUV=aUV; vType=aType; vD=distance(w,uEye);
  gl_Position=uVP*vec4(w,1.0);
}"""
        private val FS = """#version 300 es
precision mediump float;
in vec3 vN; in vec2 vUV; in float vD; in float vType; in vec4 vTint;
uniform sampler2D uTex; uniform vec3 uSky; uniform float uFog; uniform float uDim;
out vec4 o;
void main(){
  vec3 a;
  if(vType>4.5) a=vec3(0.18,0.42,0.12);
  else if(vType>3.5) a=vec3(0.95,0.7,0.08);
  else if(vType>2.5) a=vTint.rgb;
  else {
    a=texture(uTex,vUV).rgb;
    if(abs(vType)>0.5){      // recolour only the orange parts; black veins and white dots stay
      float mx=max(a.r,max(a.g,a.b)), mn=min(a.r,min(a.g,a.b));
      float k=smoothstep(0.25,0.6,(mx-mn)/max(mx,0.01))*smoothstep(0.2,0.45,mx)*vTint.a;
      a=mix(a, vTint.rgb*mx*1.1, k);
    }
  }
  float sun=abs(dot(normalize(vN), vec3(-0.5652,0.6935,0.3596)));
  vec3 c=a*(0.68+0.42*sun)*(1.0-0.45*uDim);
  float f=clamp((vD-160.0*uFog)/(740.0*uFog),0.0,1.0);
  o=vec4(mix(c,uSky,f),1.0);
}"""
    }
}
