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
 * v102: oil drums. RED = explodes after RED_HITS bullets, BLUE = bursts into a smoke screen after BLUE_HITS bullets.
 * Model: "Dirty oil barrel - 5MB" by adventurer, CC BY 4.0 (texture resized; blue colour made in the shader).
 */
class BarrelSystem(private val map: MapData) {
    class Barrel(val x: Float, val y: Float, val z: Float, val yaw: Float, val red: Boolean) {
        var hits = 0; var alive = true; var lastHit = -1f
        val box = MapData.Box(x - 0.29f, x + 0.29f, y, y + H, z - 0.29f, z + 0.29f)
    }
    private class P(var x: Float, var y: Float, var z: Float, var vx: Float, var vy: Float, var vz: Float,
                    val s0: Float, val s1: Float, val max: Float, val shade: Float, val fire: Boolean) { var t = 0f }
    private class Smoke(val x: Float, val y: Float, val z: Float) { var t = 0f; var next = 0f }
    /** v103: a ruptured red barrel that lies on the ground and can be WORN (loot item LootType.BARREL). Not shootable, not solid. */
    class Suit(val x: Float, val y: Float, val z: Float, val yaw: Float) { var taken = false }

    val barrels = ArrayList<Barrel>()
    val suits = ArrayList<Suit>()
    private val parts = ArrayList<P>()
    private val smokes = ArrayList<Smoke>()
    private val rnd = Random(102)

    init { map.setProps(emptyList()); place(); placeSuits(); map.setProps(barrels.map { it.box }) }

    // ------------------------------------------------------------------ placement (same spots every match)
    private fun ok(x: Float, z: Float): Boolean {
        if (abs(x) > MapData.LAND_HALF_X - 25f || abs(z) > MapData.LAND_HALF_Z - 25f) return false
        if (map.roadAt(x, z) || !map.onMainland(x, z) || map.waterDepth(x, z) > 0.02f) return false
        if (map.terrainBlocked(x, z, 0.8f) || map.circleBlocked(x, z, 0.9f)) return false
        if (map.houses.any { x > it.minX - 1.8f && x < it.maxX + 1.8f && z > it.minZ - 1.8f && z < it.maxZ + 1.8f }) return false
        if (map.boxesAt(x, z)?.any { x > it.minX - 0.9f && x < it.maxX + 0.9f && z > it.minZ - 0.9f && z < it.maxZ + 0.9f } == true) return false
        return hypot(x - map.spawn[0], z - map.spawn[2]) > 12f
    }

    private fun add(x: Float, z: Float) {
        var near: Barrel? = null; var nd = 1e9f
        for (b in barrels) { val d = hypot(b.x - x, b.z - z); if (d < nd) { nd = d; near = b } }
        if (nd < GAP || !ok(x, z)) return
        // colour = opposite of the nearest drum, so red and blue are spread evenly
        barrels.add(Barrel(x, map.meshY(x, z), z, rnd.nextFloat() * 6.28f, near?.red != true))
    }

    private fun place() {
        for (h in map.houses.shuffled(Random(20261210))) {   // beside houses in towns and villages
            if (barrels.size >= 170) break
            val cx = (h.minX + h.maxX) * 0.5f; val cz = (h.minZ + h.maxZ) * 0.5f
            when (rnd.nextInt(4)) {
                0 -> add(h.minX - 2.3f, cz); 1 -> add(h.maxX + 2.3f, cz); 2 -> add(cx, h.minZ - 2.3f); else -> add(cx, h.maxZ + 2.3f)
            }
        }
        var tries = 0; val town = barrels.size
        while (barrels.size < town + 150 && tries++ < 6000)   // open fields and roadsides
            add((rnd.nextFloat() * 2f - 1f) * MapData.LAND_HALF_X, (rnd.nextFloat() * 2f - 1f) * MapData.LAND_HALF_Z)
    }

    /** v103: wearable barrels. Own random source, so the shootable drums stay exactly where they were. At least 14 m from any drum, 70 m from each other. */
    private fun placeSuits() {
        val sr = Random(1032026)
        fun addSuit(x: Float, z: Float) {
            if (!ok(x, z)) return
            for (b in barrels) if (hypot(b.x - x, b.z - z) < SUIT_FROM_DRUM) return
            for (s in suits) if (hypot(s.x - x, s.z - z) < SUIT_GAP) return
            suits.add(Suit(x, map.meshY(x, z), z, sr.nextFloat() * 6.28f))
        }
        for (h in map.houses.shuffled(Random(1032027))) {   // beside houses
            if (suits.size >= SUIT_TOWN) break
            val cx = (h.minX + h.maxX) * 0.5f; val cz = (h.minZ + h.maxZ) * 0.5f
            when (sr.nextInt(4)) {
                0 -> addSuit(h.minX - 3.4f, cz); 1 -> addSuit(h.maxX + 3.4f, cz); 2 -> addSuit(cx, h.minZ - 3.4f); else -> addSuit(cx, h.maxZ + 3.4f)
            }
        }
        var tries = 0; val town = suits.size
        while (suits.size < town + SUIT_FIELD && tries++ < 6000)   // open fields and roadsides
            addSuit((sr.nextFloat() * 2f - 1f) * MapData.LAND_HALF_X, (sr.nextFloat() * 2f - 1f) * MapData.LAND_HALF_Z)
    }

    /** the player took the wearable barrel that lay at (x, z): it disappears from the ground */
    fun takeSuitAt(x: Float, z: Float) {
        var best: Suit? = null; var bd = 2f
        for (s in suits) { if (s.taken) continue; val d = hypot(s.x - x, s.z - z); if (d < bd) { bd = d; best = s } }
        best?.taken = true
    }

    // ------------------------------------------------------------------ bullets
    /** distance along the ray to the first drum, or -1. The drum found is left in [lastHit]. */
    var lastHit: Barrel? = null; private set
    fun ray(ox: Float, oy: Float, oz: Float, dx: Float, dy: Float, dz: Float, maxD: Float): Float {
        var best = -1f; lastHit = null
        for (b in barrels) {
            if (!b.alive || abs(b.x - ox) > maxD + 1f || abs(b.z - oz) > maxD + 1f) continue
            val t = MapData.rayBody(ox, oy, oz, dx, dy, dz, b.x, b.z, 0.31f, 0.31f, b.y, b.y + H, maxD)
            if (t >= 0f && (best < 0f || t < best)) { best = t; lastHit = b }
        }
        return best
    }

    /** one bullet on a drum; true = it bursts now. Shotgun pellets of one shot count once. */
    fun hit(b: Barrel, clock: Float): Boolean {
        if (!b.alive || (b.lastHit >= 0f && clock - b.lastHit < 0.03f)) return false
        b.lastHit = clock; b.hits++
        if (b.red && b.hits >= RED_HITS - 3) repeat(3) { puff(b.x, b.y + H, b.z, 0.3f, 0.9f, 0.15f) }   // warning: it starts to smoke
        if (b.hits < (if (b.red) RED_HITS else BLUE_HITS)) return false
        b.alive = false; map.removeProp(b.box)
        if (b.red) explode(b.x, b.y, b.z) else smokes.add(Smoke(b.x, b.y, b.z))
        return true
    }

    private fun r(a: Float) = (rnd.nextFloat() * 2f - 1f) * a

    private fun puff(x: Float, y: Float, z: Float, size: Float, life: Float, shade: Float) {
        parts.add(P(x + r(0.2f), y, z + r(0.2f), r(0.25f), 0.7f + r(0.3f), r(0.25f), size * 0.5f, size * 2f, life, shade, false))
    }

    private fun explode(x: Float, y: Float, z: Float) {
        repeat(45) { parts.add(P(x + r(0.5f), y + 0.6f + r(0.4f), z + r(0.5f), r(5f), r(2.5f) + 2.5f, r(5f), 0.8f, 2.6f, 0.45f + rnd.nextFloat() * 0.45f, 0f, true)) }
        repeat(35) { parts.add(P(x + r(1f), y + 0.8f + r(0.5f), z + r(1f), r(2.5f), 1.2f + rnd.nextFloat() * 2.2f, r(2.5f), 0.9f, 3.4f, 2.5f + rnd.nextFloat() * 2f, 0.12f, false)) }
    }

    /** true if a smoke cloud lies between the two points (bots cannot see through it) */
    fun smoked(ax: Float, az: Float, bx: Float, bz: Float): Boolean {
        val dx = bx - ax; val dz = bz - az; val l2 = max(0.01f, dx * dx + dz * dz)
        return smokes.any { s ->
            val k = (((s.x - ax) * dx + (s.z - az) * dz) / l2).coerceIn(0f, 1f)
            s.t > 1.2f && s.t < SMOKE_T && hypot(ax + dx * k - s.x, az + dz * k - s.z) < 3.5f
        }
    }

    fun update(dt: Float) {
        val si = smokes.iterator()
        while (si.hasNext()) {
            val s = si.next(); s.t += dt; s.next -= dt
            if (s.t > SMOKE_T + 2f) { si.remove(); continue }
            if (s.t < SMOKE_T && s.next <= 0f) {
                s.next = 0.08f
                parts.add(P(s.x + r(1.2f), s.y + 0.3f + rnd.nextFloat(), s.z + r(1.2f), r(0.9f), 0.15f + rnd.nextFloat() * 0.35f, r(0.9f),
                    0.8f, 3.6f, 4f, 0.68f + r(0.08f), false))
            }
        }
        val i = parts.iterator()
        while (i.hasNext()) {
            val p = i.next(); p.t += dt
            if (p.t >= p.max) { i.remove(); continue }
            p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt
            val k = max(0f, 1f - 1.1f * dt); p.vx *= k; p.vz *= k; p.vy *= max(0f, 1f - 0.5f * dt)
        }
        while (parts.size > MAXP) parts.removeAt(0)
    }

    // ------------------------------------------------------------------ GL
    private var prog = 0; private var pprog = 0; private var tex = 0
    private var vao = 0; private var inst = 0; private var count = 0
    private var pvao = 0; private var pinst = 0
    private val data = FloatArray(MAXD * 8)
    private val pdata = FloatArray(MAXP * 8)
    private val buf: ByteBuffer = ByteBuffer.allocateDirect(max(MAXD, MAXP) * 32).order(ByteOrder.nativeOrder())

    private fun program(vs: String, fs: String): Int {
        val p = GL.glCreateProgram()
        for ((type, src) in listOf(GL.GL_VERTEX_SHADER to vs, GL.GL_FRAGMENT_SHADER to fs)) {
            val s = GL.glCreateShader(type); GL.glShaderSource(s, src); GL.glCompileShader(s); GL.glAttachShader(p, s)
        }
        GL.glLinkProgram(p)
        val ok = IntArray(1); GL.glGetProgramiv(p, GL.GL_LINK_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException("barrel shader " + GL.glGetProgramInfoLog(p))
        return p
    }

    private fun buffer(target: Int, bytes: Int, data: ByteBuffer?, usage: Int): Int {
        val b = IntArray(1); GL.glGenBuffers(1, b, 0); GL.glBindBuffer(target, b[0]); GL.glBufferData(target, bytes, data, usage); return b[0]
    }

    private fun attr(loc: Int, size: Int, stride: Int, off: Int, div: Int) {
        GL.glEnableVertexAttribArray(loc); GL.glVertexAttribPointer(loc, size, GL.GL_FLOAT, false, stride, off); GL.glVertexAttribDivisor(loc, div)
    }

    fun initGl(ctx: Context) {
        prog = 0
        val p1 = program(VS, FS); pprog = program(PVS, PFS)
        val bb = ByteBuffer.wrap(ctx.assets.open("models/barrel/barrel.bin").use { it.readBytes() }).order(ByteOrder.LITTLE_ENDIAN)
        val nv = bb.getInt(0); count = bb.getInt(4)
        val vb = ByteBuffer.allocateDirect(nv * 32).order(ByteOrder.nativeOrder()); for (k in 0 until nv * 8) vb.putFloat(k * 4, bb.getFloat(8 + k * 4))
        val ib = ByteBuffer.allocateDirect(count * 4).order(ByteOrder.nativeOrder()); for (k in 0 until count) ib.putInt(k * 4, bb.getInt(8 + nv * 32 + k * 4))
        val va = IntArray(2); GL.glGenVertexArrays(2, va, 0); vao = va[0]; pvao = va[1]
        GL.glBindVertexArray(vao)
        buffer(GL.GL_ARRAY_BUFFER, nv * 32, vb, GL.GL_STATIC_DRAW); attr(0, 3, 32, 0, 0); attr(1, 3, 32, 12, 0); attr(2, 2, 32, 24, 0)
        buffer(GL.GL_ELEMENT_ARRAY_BUFFER, count * 4, ib, GL.GL_STATIC_DRAW)
        inst = buffer(GL.GL_ARRAY_BUFFER, MAXD * 32, null, GL.GL_DYNAMIC_DRAW); attr(4, 4, 32, 0, 1); attr(5, 4, 32, 16, 1)
        GL.glBindVertexArray(pvao)
        pinst = buffer(GL.GL_ARRAY_BUFFER, MAXP * 32, null, GL.GL_DYNAMIC_DRAW); attr(0, 4, 32, 0, 1); attr(1, 4, 32, 16, 1)
        GL.glBindVertexArray(0); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
        val bmp = ctx.assets.open("models/barrel/barrel.jpg").use { BitmapFactory.decodeStream(it) } ?: throw RuntimeException("barrel texture")
        val t = IntArray(1); GL.glGenTextures(1, t, 0); tex = t[0]
        GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        GLUtils.texImage2D(GL.GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle(); GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
        prog = p1
    }

    private fun upload(vbo: Int, d: FloatArray, n: Int) {
        buf.clear(); buf.asFloatBuffer().put(d, 0, n * 8)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, vbo); GL.glBufferSubData(GL.GL_ARRAY_BUFFER, 0, n * 32, buf); GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)
    }

    /** the drums. The caller must glUseProgram(own program) again afterwards. */
    fun draw(vp: FloatArray, ex: Float, ez: Float, range: Float, dim: Float, skyR: Float, skyG: Float, skyB: Float, fog: Float) {
        if (prog == 0) return
        var n = 0
        for (b in barrels) {
            if (n >= MAXD || abs(b.x - ex) > range || abs(b.z - ez) > range) continue
            val o = n++ * 8
            data[o] = b.x; data[o + 1] = b.y; data[o + 2] = b.z; data[o + 3] = b.yaw
            // v103: a burst drum keeps its colour (blue stays blue, red turns orange) but looks scorched black; it is not dimmed any more
            data[o + 4] = if (b.red) 0f else 1f; data[o + 5] = if (b.alive) H else H * 0.28f; data[o + 6] = 1f; data[o + 7] = if (b.alive) 0f else 1f
        }
        for (s in suits) {   // v103: the ruptured red barrels that can be worn: full height, orange + black
            if (s.taken || n >= MAXD || abs(s.x - ex) > range || abs(s.z - ez) > range) continue
            val o = n++ * 8
            data[o] = s.x; data[o + 1] = s.y; data[o + 2] = s.z; data[o + 3] = s.yaw
            data[o + 4] = 0f; data[o + 5] = H; data[o + 6] = 1f; data[o + 7] = 1f
        }
        if (n == 0) return
        upload(inst, data, n)
        submit(vp, ex, ez, dim, skyR, skyG, skyB, fog, n, 1f)
    }

    /** v103: the barrel the player WEARS (third-person body). s = size, y = bottom of the barrel. The caller must glUseProgram(own program) again afterwards. */
    fun drawWorn(vp: FloatArray, x: Float, y: Float, z: Float, yaw: Float, s: Float, ex: Float, ez: Float, dim: Float, skyR: Float, skyG: Float, skyB: Float, fog: Float) {
        if (prog == 0) return
        data[0] = x; data[1] = y; data[2] = z; data[3] = yaw; data[4] = 0f; data[5] = s; data[6] = 1f; data[7] = 1f
        upload(inst, data, 1)
        submit(vp, ex, ez, dim, skyR, skyG, skyB, fog, 1, s)
    }

    private fun submit(vp: FloatArray, ex: Float, ez: Float, dim: Float, skyR: Float, skyG: Float, skyB: Float, fog: Float, n: Int, wide: Float) {
        GL.glUseProgram(prog)
        GL.glUniformMatrix4fv(GL.glGetUniformLocation(prog, "uVP"), 1, false, vp, 0)
        GL.glUniform3f(GL.glGetUniformLocation(prog, "uSky"), skyR, skyG, skyB)
        GL.glUniform3f(GL.glGetUniformLocation(prog, "uEnv"), ex, ez, fog)
        GL.glUniform1f(GL.glGetUniformLocation(prog, "uDim"), dim)
        GL.glUniform1f(GL.glGetUniformLocation(prog, "uXZ"), wide)
        GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, tex)
        GL.glBindVertexArray(vao); GL.glDrawElementsInstanced(GL.GL_TRIANGLES, count, GL.GL_UNSIGNED_INT, 0, n); GL.glBindVertexArray(0)
    }

    /** fire and smoke, drawn after the solid world. view = camera matrix. */
    fun drawParticles(vp: FloatArray, view: FloatArray) {
        if (prog == 0 || parts.isEmpty()) return
        GL.glUseProgram(pprog)
        GL.glUniformMatrix4fv(GL.glGetUniformLocation(pprog, "uVP"), 1, false, vp, 0)
        GL.glUniform3f(GL.glGetUniformLocation(pprog, "uR"), view[0], view[4], view[8])
        GL.glUniform3f(GL.glGetUniformLocation(pprog, "uU"), view[1], view[5], view[9])
        GL.glEnable(GL.GL_BLEND); GL.glDepthMask(false); GL.glBindVertexArray(pvao)
        for (fire in booleanArrayOf(false, true)) {
            var n = 0
            for (p in parts) {
                if (p.fire != fire) continue
                val k = p.t / p.max; val o = n++ * 8
                pdata[o] = p.x; pdata[o + 1] = p.y; pdata[o + 2] = p.z; pdata[o + 3] = p.s0 + (p.s1 - p.s0) * sqrt(k)
                if (fire) { pdata[o + 4] = 1f; pdata[o + 5] = 0.75f - 0.55f * k; pdata[o + 6] = 0.2f - 0.18f * k; pdata[o + 7] = 0.85f * (1f - k) }
                else { pdata[o + 4] = p.shade; pdata[o + 5] = p.shade; pdata[o + 6] = p.shade * 1.03f; pdata[o + 7] = min(1f, k * 8f) * 0.8f * min(1f, (1f - k) * 2.5f) }
            }
            if (n == 0) continue
            upload(pinst, pdata, n)
            GL.glBlendFunc(GL.GL_SRC_ALPHA, if (fire) GL.GL_ONE else GL.GL_ONE_MINUS_SRC_ALPHA)
            GL.glDrawArraysInstanced(GL.GL_TRIANGLE_STRIP, 0, 4, n)
        }
        GL.glBindVertexArray(0); GL.glDepthMask(true); GL.glDisable(GL.GL_BLEND)
    }

    companion object {
        const val RED_HITS = 8
        const val BLUE_HITS = 3
        const val H = 1.0f            // drum height (m)
        private const val GAP = 28f   // no two drums closer than this
        private const val SMOKE_T = 14f
        private const val MAXD = 120
        private const val SUIT_TOWN = 20       // v103: wearable barrels beside houses
        private const val SUIT_FIELD = 20      // v103: wearable barrels in fields / roadsides
        private const val SUIT_GAP = 70f       // v103: no two wearable barrels closer than this
        private const val SUIT_FROM_DRUM = 14f // v103: and none closer than this to a shootable drum
        private const val MAXP = 700

        private val VS = """#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor; layout(location=2) in vec2 aUV;
layout(location=4) in vec4 iPos; layout(location=5) in vec4 iPar;
uniform mat4 uVP; uniform vec3 uEnv; uniform float uXZ;
out vec3 vN; out vec2 vUV; out vec4 vPar; out float vD; out float vLY;
void main(){
  float c=cos(iPos.w), s=sin(iPos.w);
  vec3 p=aPos*vec3(uXZ, iPar.y, uXZ);
  vec3 w=iPos.xyz+vec3(c*p.x-s*p.z, p.y, s*p.x+c*p.z);
  vN=vec3(c*aNor.x-s*aNor.z, aNor.y, s*aNor.x+c*aNor.z);
  vUV=aUV; vPar=iPar; vLY=aPos.y; vD=distance(w.xz,uEnv.xy);
  gl_Position=uVP*vec4(w,1.0);
}"""
        private val FS = """#version 300 es
precision highp float;
in vec3 vN; in vec2 vUV; in vec4 vPar; in float vD; in float vLY;
uniform sampler2D uTex; uniform vec3 uSky; uniform vec3 uEnv; uniform float uDim;
out vec4 o;
void main(){
  vec3 a=texture(uTex,vUV).rgb;
  float red=smoothstep(0.05,0.15,a.r-max(a.g,a.b));
  vec3 paint = vPar.x>0.5 ? vec3(a.g*0.5, a.r*0.55, a.r*1.55) : a*vec3(1.45,1.0,1.0);
  vec3 base=mix(a,paint,red);
  vec3 glow=vec3(0.0);
  if(vPar.w>0.5){   // v103: burst drum. Blue stays blue but scorched black; red turns orange with black soot and a few glowing cracks
    float n=0.5+0.5*sin(vUV.x*61.0+sin(vUV.y*23.0)*2.0)*sin(vUV.y*83.0+vUV.x*19.0);
    float h=fract(sin(dot(floor(vUV*vec2(90.0,140.0)),vec2(12.9898,78.233)))*43758.5453);
    float soot=clamp(0.18+0.45*n+0.20*h+0.20*clamp(vLY,0.0,1.2),0.0,1.0);
    if(vPar.x>0.5){
      vec3 blue=vec3(0.04,0.18,0.60)*(0.55+0.8*a.r);
      base=mix(mix(a*0.5,blue,red),vec3(0.015,0.016,0.02),soot*0.70);
    } else {
      vec3 org=vec3(0.98,0.40,0.05)*(0.55+0.7*a.r);
      base=mix(mix(a*0.5,org,red),vec3(0.02,0.017,0.014),soot*0.90);
      glow=vec3(1.0,0.42,0.05)*smoothstep(0.80,0.95,0.55*n+0.45*h)*(1.0-soot*0.45)*red*0.55;
    }
  } else base*=vPar.z;
  a=base;
  float sun=max(dot(normalize(vN), vec3(-0.5652,0.6935,0.3596)),0.0);
  vec3 col=a*(0.75+0.7*sun)*(1.0-0.45*uDim)+glow*(1.0-0.4*uDim);
  float f=clamp((vD-160.0*uEnv.z)/(740.0*uEnv.z),0.0,1.0);
  o=vec4(mix(col,uSky,f),1.0);
}"""
        private val PVS = """#version 300 es
layout(location=0) in vec4 iPos; layout(location=1) in vec4 iCol;
uniform mat4 uVP; uniform vec3 uR; uniform vec3 uU;
out vec2 vQ; out vec4 vC;
void main(){
  vec2 q=vec2(float(gl_VertexID & 1), float(gl_VertexID >> 1))*2.0-1.0;
  vQ=q; vC=iCol;
  gl_Position=uVP*vec4(iPos.xyz+(uR*q.x+uU*q.y)*iPos.w*0.5, 1.0);
}"""
        private val PFS = """#version 300 es
precision mediump float;
in vec2 vQ; in vec4 vC;
out vec4 o;
void main(){
  float d=length(vQ);
  float lump=0.12*sin(vQ.x*7.0+vC.r*40.0)*sin(vQ.y*6.0);
  float a=smoothstep(1.0,0.25,d+lump)*vC.a;
  if(a<0.01) discard;
  o=vec4(vC.rgb*(1.0+0.12*vQ.y),a);
}"""
    }
}
