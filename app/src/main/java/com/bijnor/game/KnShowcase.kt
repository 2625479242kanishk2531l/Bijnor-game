package com.bijnor.game

import android.content.Context
import android.graphics.BitmapFactory
import android.opengl.GLES30 as GL
import android.opengl.GLUtils
import android.opengl.Matrix
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * KANISHK showcase (v84): the 18-bone model (assets/models/character/kn_native.*) with the collector's rifle animation, the real M4A1 and fingers that close around
 * the grips (port of collector_preview_rifle_animation_final6.html: PC shader = KnShowcase.VS, pose = KnAnim in KnPose.kt, gun = kn_gun.png).
 * Used by LobbyAvatarView for the lobby (idle, the rifle clip once every 10 s) and the store preview (rifle clip in a loop).
 *
 * The Survivor's store clothes (tops, pants, shoes, glasses, caps, hairstyles) are worn by this model too: every cloth vertex is cut for the Survivor rig (12 bones),
 * so it is mapped onto the matching 18-bone bone through TINV (tools/kn_tmap.py): cloth bone matrix = nativeBone[SB2N[b]] * TINV[b].
 * Native units -> world: diag(-S, S, -S) (S = 1.2048 * KN_K): the model faces -z like the Survivor and is exactly as tall as the Survivor.
 */
class KnShowcase(private val ctx: Context, private val chars: CharRenderer) {
    companion object {
        /** native model units -> Survivor units. MUST match S of tools/kn_tmap.py (1.2048 * KN_K) or the clothes do not sit on the body. */
        const val S = 1.2048f * KN_K
        /** Survivor cloth bone (body, thighL, thighR, shinL, shinR, upperL, upperR, foreL, foreR, handL, handR, head) -> bone of the 18-bone rig */
        private val SB2N = intArrayOf(2, 12, 15, 13, 16, 7, 10, 8, 11, 8, 11, 5)
        /** survivor space -> native space per cloth bone: 3x3 (row-major) + translation, from tools/kn_tmap.py (S = 1.2048 * 1.046) */
        private val TINV = arrayOf(
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.793512f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, 0.000000f, 0.000000f, 0.000000f),
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.724000f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, -0.005221f, 0.116040f, -0.002000f),
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.724000f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, 0.005221f, 0.116040f, -0.002000f),
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.938889f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, -0.007221f, 0.000000f, -0.016903f),
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.938889f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, 0.006221f, 0.000000f, -0.016903f),
        floatArrayOf(-0.478903f, -0.584814f, 0.034941f, -0.630106f, 0.463944f, 0.019983f, -0.037884f, -0.019543f, -0.792327f, 1.018335f, 0.435085f, -0.032592f),
        floatArrayOf(-0.479548f, 0.581868f, -0.036615f, 0.629603f, 0.463707f, 0.017375f, 0.036884f, -0.022444f, -0.792304f, -1.015242f, 0.435617f, -0.027478f),
        floatArrayOf(-0.469731f, -0.635672f, 0.070248f, -0.639176f, 0.469570f, -0.024885f, -0.021635f, -0.071316f, -0.790004f, 1.086959f, 0.425745f, 0.040272f),
        floatArrayOf(-0.469731f, 0.635672f, -0.070248f, 0.639176f, 0.469570f, -0.024885f, 0.021635f, -0.071316f, -0.790004f, -1.087959f, 0.425745f, 0.041272f),
        floatArrayOf(-0.469731f, -0.635672f, 0.070248f, -0.639176f, 0.469570f, -0.024885f, -0.021635f, -0.071316f, -0.790004f, 1.086959f, 0.425745f, 0.040272f),
        floatArrayOf(-0.469731f, 0.635672f, -0.070248f, 0.639176f, 0.469570f, -0.024885f, 0.021635f, -0.071316f, -0.790004f, -1.087959f, 0.425745f, 0.041272f),
        floatArrayOf(-0.793512f, -0.000000f, -0.000000f, 0.000000f, 0.793512f, 0.000000f, -0.000000f, -0.000000f, -0.793512f, 0.000000f, 0.000000f, 0.000000f)
        )
        private val FA = floatArrayOf(1f, .6f, .6f)    // finger curl (left hand), HTML window.LH.f
        private val TA = floatArrayOf(.4f, .5f, .75f)  // thumb curl (left hand), HTML window.LH.t
        private val GCB = floatArrayOf(0.5529f, 0.5765f, 0.6118f)   // gun colours of the HTML: #8d939c / #0f1115
        private val GCD = floatArrayOf(0.0588f, 0.0667f, 0.0824f)

        private val VS = """#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor; layout(location=2) in vec2 aUV; layout(location=3) in vec4 aSI; layout(location=4) in vec4 aSW;
uniform mat4 uVP; uniform mat4 uModel; uniform mat4 uBones[18]; uniform vec3 uEye;
uniform float uF; uniform vec3 uFA; uniform vec3 uTA; uniform mat3 uWL; uniform mat3 uWR;
out vec3 vN; out vec2 vUV; out float vD; out vec3 vW;
vec3 rA(vec3 v, vec3 k, float a){ float c = cos(a); float s = sin(a); return v*c + cross(k,v)*s + k*dot(k,v)*(1.0-c); }
vec3 cj(vec3 p, float d, vec3 ax, vec3 kk, float jd, float an, float cu){ float m = smoothstep(jd-0.01, jd+0.01, d)*cu; vec3 K = ax*jd; return K + rA(p-K, kk, an*m); }
void main(){
  vec3 P = aPos;
  if(uF > 0.001){
    for(int k=0;k<4;k++){
      if(aSW[k] > 0.5){
        int bi = int(aSI[k] + 0.5);
        if(bi == 8 || bi == 11){
          float sx = bi == 8 ? 1.0 : -1.0;
          vec3 e = vec3(sx*0.413, 1.248, -0.063);
          vec3 ax = normalize(vec3(sx*0.888, -0.458, 0.034));
          vec3 nh = normalize(vec3(-sx*0.513, -0.858, -0.004));
          vec3 q = P - e; float d = dot(q,ax); vec3 kk = normalize(cross(ax,nh)); vec3 pp = q;
          vec3 fa = bi == 8 ? uFA : vec3(1.25,1.45,1.0);
          vec3 ta = bi == 8 ? uTA : vec3(0.8,0.9,0.9);
          if(smoothstep(0.036,0.05,q.z)*step(0.26,d) > 0.5){
            pp = cj(cj(q,d,ax,kk,0.325,ta.x,uF), d,ax,kk,0.285,ta.y,uF);
            vec3 Pv = ax*0.285 + vec3(0.0,0.0,0.045);
            pp = Pv + rA(pp-Pv, ax, ta.z*sx*uF*smoothstep(0.26,0.32,d));
          } else {
            pp = cj(cj(cj(q,d,ax,kk,0.375,fa.z,uF), d,ax,kk,0.343,fa.y,uF), d,ax,kk,0.305,fa.x,uF);
          }
          mat3 SM = bi == 8 ? uWL : uWR;
          vec3 W0 = ax*0.245; float mw = smoothstep(0.215,0.275,d); vec3 rel = pp - W0;
          pp = W0 + mix(rel, SM*rel, mw);
          P = e + pp;
        }
      }
    }
  }
  vec4 q4 = vec4(P,1.0); vec4 s = vec4(0.0); vec3 m = vec3(0.0);
  for(int k=0;k<4;k++){ mat4 b = uBones[int(aSI[k] + 0.5)]; s += aSW[k]*(b*q4); m += aSW[k]*(mat3(b)*aNor); }
  vec4 w = uModel*s; gl_Position = uVP*w; vN = mat3(uModel)*m; vUV = aUV; vD = distance(w.xyz,uEye); vW = w.xyz;
}"""
        private val GVS = """#version 300 es
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNor; layout(location=2) in vec2 aUV;
uniform mat4 uVP; uniform mat4 uModel; uniform mat3 uQ; uniform vec3 uO; uniform vec3 uEye;
out vec3 vN; out vec2 vUV; out float vD;
void main(){ vec4 w = uModel*vec4(uQ*aPos + uO, 1.0); gl_Position = uVP*w; vN = mat3(uModel)*(uQ*aNor); vUV = aUV; vD = distance(w.xyz,uEye); }"""
        private val GFS = """#version 300 es
precision highp float;
in vec3 vN; in vec2 vUV; in float vD;
uniform sampler2D uTex; uniform vec3 uCB; uniform vec3 uCD; uniform float uFog;
const vec3 SUN = vec3(-0.5652,0.6935,0.3596);
out vec4 o;
void main(){
  float l = texture(uTex, vUV).r;
  vec3 b = mix(uCD, uCB, smoothstep(0.25,0.75,l));
  float nl = length(vN); vec3 n = nl > 1e-6 ? vN/nl : vec3(0.0,1.0,0.0);
  if(!gl_FrontFacing) n = -n;
  vec3 hemi = mix(vec3(0.49,0.54,0.31), vec3(0.81,0.89,1.0), 0.5+0.5*n.y);
  float d = max(dot(n,SUN),0.0);
  vec3 lit = b*(hemi*0.62 + vec3(1.0,0.91,0.78)*d*0.95) + vec3(0.12,0.115,0.10)*b;
  float f = clamp((vD-160.0*uFog)/(740.0*uFog),0.0,1.0);
  o = vec4(mix(lit, vec3(0.74,0.84,0.93), f*f), 1.0);
}"""
    }

    private class Prim(val vao: Int, val count: Int, val mat: Int)

    private val prims = ArrayList<Prim>()
    private val texIds = ArrayList<Int>()
    private var anim: KnAnim? = null
    private var prog = 0; private var gunProg = 0
    private var gunVao = 0; private var gunCount = 0; private var gunTex = 0
    private val tinvM = FloatArray(12 * 16)
    private val clothBones = FloatArray(12 * 16)
    private val mNat = FloatArray(16)
    private val gq = FloatArray(9); private val go = FloatArray(3)
    private var uVP = 0; private var uModel = 0; private var uBones = 0; private var uEye = 0; private var uFog = 0; private var uTint = 0; private var uTex = 0
    private var uMat = 0; private var uBump = 0; private var uAT = 0; private var uF = 0; private var uFA = 0; private var uTA = 0; private var uWL = 0; private var uWR = 0
    private var gVP = 0; private var gModel = 0; private var gQ = 0; private var gO = 0; private var gEye = 0; private var gTex = 0; private var gCB = 0; private var gCD = 0; private var gFog = 0

    @Volatile var ready = false
        private set
    /** 0 = standing .. 1 = rifle (smoothed by KnAnim), the gun is drawn above 0.5 */
    val rifleAmount: Double get() = anim?.rf ?: 0.0
    /** length of the rifle clip in seconds */
    val clipSeconds: Double get() = KnClip.SECONDS

    private fun compile(type: Int, src: String): Int {
        val s = GL.glCreateShader(type); GL.glShaderSource(s, src); GL.glCompileShader(s)
        val ok = IntArray(1); GL.glGetShaderiv(s, GL.GL_COMPILE_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException("Kanishk shader: " + GL.glGetShaderInfoLog(s))
        return s
    }
    private fun program(vs: String, fs: String): Int {
        val p = GL.glCreateProgram()
        GL.glAttachShader(p, compile(GL.GL_VERTEX_SHADER, vs)); GL.glAttachShader(p, compile(GL.GL_FRAGMENT_SHADER, fs))
        GL.glLinkProgram(p)
        return p
    }

    /** call on the GL thread after CharRenderer.init(). A failure only means ready = false (the caller then draws the 11-bone game model instead). */
    fun init() {
        ready = false; prims.clear(); texIds.clear()
        try {
            prog = program(VS, chars.FS)
            gunProg = program(GVS, GFS)
            uVP = GL.glGetUniformLocation(prog, "uVP"); uModel = GL.glGetUniformLocation(prog, "uModel"); uBones = GL.glGetUniformLocation(prog, "uBones")
            uEye = GL.glGetUniformLocation(prog, "uEye"); uFog = GL.glGetUniformLocation(prog, "uFog"); uTint = GL.glGetUniformLocation(prog, "uTint"); uTex = GL.glGetUniformLocation(prog, "uTex")
            uMat = GL.glGetUniformLocation(prog, "uMat"); uBump = GL.glGetUniformLocation(prog, "uBump"); uAT = GL.glGetUniformLocation(prog, "uAT")
            uF = GL.glGetUniformLocation(prog, "uF"); uFA = GL.glGetUniformLocation(prog, "uFA"); uTA = GL.glGetUniformLocation(prog, "uTA")
            uWL = GL.glGetUniformLocation(prog, "uWL"); uWR = GL.glGetUniformLocation(prog, "uWR")
            gVP = GL.glGetUniformLocation(gunProg, "uVP"); gModel = GL.glGetUniformLocation(gunProg, "uModel"); gQ = GL.glGetUniformLocation(gunProg, "uQ"); gO = GL.glGetUniformLocation(gunProg, "uO")
            gEye = GL.glGetUniformLocation(gunProg, "uEye"); gTex = GL.glGetUniformLocation(gunProg, "uTex"); gCB = GL.glGetUniformLocation(gunProg, "uCB"); gCD = GL.glGetUniformLocation(gunProg, "uCD"); gFog = GL.glGetUniformLocation(gunProg, "uFog")

            for (b in 0 until 12) {   // 3x3 row-major + translation -> column-major mat4
                val r = TINV[b]; val o = b * 16
                for (c in 0..2) for (rr in 0..2) tinvM[o + c * 4 + rr] = r[rr * 3 + c]
                tinvM[o + 3] = 0f; tinvM[o + 7] = 0f; tinvM[o + 11] = 0f
                tinvM[o + 12] = r[9]; tinvM[o + 13] = r[10]; tinvM[o + 14] = r[11]; tinvM[o + 15] = 1f
            }

            val meta = JSONObject(Prot.open(ctx, "models/character/kn_native.json").use { String(it.readBytes()) })
            val bin = Prot.open(ctx, "models/character/" + meta.getString("bin")).use { it.readBytes() }
            val bb = ByteBuffer.wrap(bin).order(ByteOrder.LITTLE_ENDIAN)
            val parA = meta.getJSONArray("parents"); val pvA = meta.getJSONArray("pv")
            val par = IntArray(18) { parA.getInt(it) }
            val pv = Array(18) { i -> val a = pvA.getJSONArray(i); doubleArrayOf(a.getDouble(0), a.getDouble(1), a.getDouble(2)) }
            anim = KnAnim(par, pv)

            val pa = meta.getJSONArray("prims")
            for (pi in 0 until pa.length()) {
                val p = pa.getJSONObject(pi); val n = p.getInt("n"); val ni = p.getInt("i")
                val pos = p.getInt("pos"); val nor = p.getInt("nor"); val uv = p.getInt("uv"); val idx = p.getInt("idx"); val si = p.getInt("si"); val sw = p.getInt("sw")
                val vb = FloatArray(n * 16)
                for (v in 0 until n) {
                    val o = v * 16
                    vb[o] = bb.getFloat(pos + v * 12); vb[o + 1] = bb.getFloat(pos + v * 12 + 4); vb[o + 2] = bb.getFloat(pos + v * 12 + 8)
                    vb[o + 3] = bin[nor + v * 3] / 127f; vb[o + 4] = bin[nor + v * 3 + 1] / 127f; vb[o + 5] = bin[nor + v * 3 + 2] / 127f
                    vb[o + 6] = bb.getFloat(uv + v * 8); vb[o + 7] = bb.getFloat(uv + v * 8 + 4)
                    var s = 0f
                    for (k in 0..3) s += (bin[sw + v * 4 + k].toInt() and 255)
                    if (s == 0f) s = 1f
                    for (k in 0..3) { vb[o + 8 + k] = (bin[si + v * 4 + k].toInt() and 255).toFloat(); vb[o + 12 + k] = (bin[sw + v * 4 + k].toInt() and 255) / s }
                }
                val ib = IntArray(ni) { (bin[idx + it * 2].toInt() and 255) or ((bin[idx + it * 2 + 1].toInt() and 255) shl 8) }
                prims.add(upload(vb, ib, 64, 5, p.getInt("mat")))
            }
            val ta = meta.getJSONArray("tex")
            for (i in 0 until ta.length()) texIds.add(loadTex("models/character/" + ta.getString(i)))

            // the M4A1: stride 32 (position, normal, uv), uint16 indices
            val gnv = meta.getInt("gunNV"); val gni = meta.getInt("gunNI"); val gv0 = meta.getInt("gunV"); val gi0 = meta.getInt("gunI")
            val gv = FloatArray(gnv * 8) { bb.getFloat(gv0 + it * 4) }
            val gi = IntArray(gni) { (bin[gi0 + it * 2].toInt() and 255) or ((bin[gi0 + it * 2 + 1].toInt() and 255) shl 8) }
            val g = upload(gv, gi, 32, 3, 0)
            gunVao = g.vao; gunCount = g.count
            gunTex = loadTex("models/character/" + meta.getString("gunTex"))
            ready = true
        } catch (e: Throwable) { ready = false }
    }

    private fun upload(v: FloatArray, idx: IntArray, stride: Int, attrs: Int, mat: Int): Prim {
        val vao = IntArray(1); GL.glGenVertexArrays(1, vao, 0); GL.glBindVertexArray(vao[0])
        val b = IntArray(2); GL.glGenBuffers(2, b, 0)
        val vb = ByteBuffer.allocateDirect(v.size * 4).order(ByteOrder.nativeOrder()); vb.asFloatBuffer().put(v)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, b[0]); GL.glBufferData(GL.GL_ARRAY_BUFFER, v.size * 4, vb, GL.GL_STATIC_DRAW)
        val ib = ByteBuffer.allocateDirect(idx.size * 4).order(ByteOrder.nativeOrder()); ib.asIntBuffer().put(idx)
        GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, b[1]); GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, idx.size * 4, ib, GL.GL_STATIC_DRAW)
        GL.glEnableVertexAttribArray(0); GL.glVertexAttribPointer(0, 3, GL.GL_FLOAT, false, stride, 0)
        GL.glEnableVertexAttribArray(1); GL.glVertexAttribPointer(1, 3, GL.GL_FLOAT, false, stride, 12)
        GL.glEnableVertexAttribArray(2); GL.glVertexAttribPointer(2, 2, GL.GL_FLOAT, false, stride, 24)
        if (attrs >= 5) {
            GL.glEnableVertexAttribArray(3); GL.glVertexAttribPointer(3, 4, GL.GL_FLOAT, false, stride, 32)
            GL.glEnableVertexAttribArray(4); GL.glVertexAttribPointer(4, 4, GL.GL_FLOAT, false, stride, 48)
        }
        GL.glBindVertexArray(0)
        return Prim(vao[0], idx.size, mat)
    }

    private fun loadTex(path: String): Int {
        val mx = IntArray(1); GL.glGetIntegerv(GL.GL_MAX_TEXTURE_SIZE, mx, 0)
        val lim = if (mx[0] > 0) mx[0] else 2048
        val bo = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        Prot.open(ctx, path).use { BitmapFactory.decodeStream(it, null, bo) }
        var ss = 1
        while (maxOf(bo.outWidth, bo.outHeight) / ss > lim) ss *= 2
        val opt = BitmapFactory.Options().apply { inSampleSize = ss }
        val bmp = Prot.open(ctx, path).use { BitmapFactory.decodeStream(it, null, opt) } ?: return 0
        val id = IntArray(1); GL.glGenTextures(1, id, 0)
        GL.glBindTexture(GL.GL_TEXTURE_2D, id[0])
        GLUtils.texImage2D(GL.GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
        GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)
        return id[0]
    }

    /** advance the animation by dt seconds (callers clamp dt). rifle = play / hold the rifle clip, false = stand (the clip blends out). */
    fun step(dt: Float, rifle: Boolean) { anim?.update(dt.toDouble(), rifle) }

    /**
     * Draw Kanishk (+ clothes + rifle). `model` = world matrix of the character root as for CharRenderer.draw (position, yaw, scale; origin = feet).
     * Leaves the cloth / gun program bound (the caller draws nothing else with an old state).
     */
    fun draw(vp: FloatArray, model: FloatArray, ex: Float, ey: Float, ez: Float, fog: Float, wear: String?, pants: String?, shoes: String?, glasses: String?, cap: String?, hair: String?) {
        val a = anim ?: return
        if (!ready || prog == 0) return
        Matrix.scaleM(mNat, 0, model, 0, -S, S, -S)   // native units -> Survivor units, facing -z (det > 0: no winding flip)
        val cl = chars.cloth
        val cfg = Cloth.CFG["knnative"]
        val wcfg = if (cfg != null && wear != null && cl.has(wear)) cfg else null
        val pcfg = if (cfg != null && pants != null && cl.has(pants)) cfg else null
        val scfg = if (cfg != null && shoes != null && cl.has(shoes)) cfg else null
        val gcfg = if (cfg != null && glasses != null && cl.has(glasses)) cfg else null
        val ccfg = if (cfg != null && cap != null && cl.has(cap)) cfg else null
        val hcfg = if (cfg != null && hair != null && cl.has(hair)) cfg else null

        val cull = GL.glIsEnabled(GL.GL_CULL_FACE)
        if (cull) GL.glDisable(GL.GL_CULL_FACE)
        GL.glUseProgram(prog)
        GL.glUniformMatrix4fv(uVP, 1, false, vp, 0); GL.glUniformMatrix4fv(uModel, 1, false, mNat, 0)
        GL.glUniformMatrix4fv(uBones, 18, false, a.bones, 0)
        GL.glUniform3f(uEye, ex, ey, ez); GL.glUniform1f(uFog, fog); GL.glUniform3f(uTint, 1f, 1f, 1f); GL.glUniform1i(uTex, 0); GL.glUniform1f(uAT, 1f)
        GL.glUniform1f(uF, a.rf.toFloat()); GL.glUniform3fv(uFA, 1, FA, 0); GL.glUniform3fv(uTA, 1, TA, 0)
        GL.glUniformMatrix3fv(uWL, 1, false, a.handL, 0); GL.glUniformMatrix3fv(uWR, 1, false, a.handR, 0)
        GL.glActiveTexture(GL.GL_TEXTURE0)
        val mk = chars.MATS_KN
        for ((pi, p) in prims.withIndex()) {
            if (pcfg != null && pcfg.pantsHide.contains(pi)) continue
            if (scfg != null && scfg.shoesHide.contains(pi)) continue
            if (hcfg != null && hcfg.hairHide.contains(pi)) continue
            if (ccfg != null && ccfg.capHide.contains(pi)) continue
            if (wcfg != null && wcfg.hide.contains(pi)) continue
            val mt = mk[if (pi < mk.size) pi else mk.size - 1]
            GL.glUniform4f(uMat, mt[0], mt[1], mt[2], mt[3]); GL.glUniform1f(uBump, mt[4])
            GL.glBindTexture(GL.GL_TEXTURE_2D, texIds.getOrElse(p.mat) { 0 })
            GL.glBindVertexArray(p.vao); GL.glDrawElements(GL.GL_TRIANGLES, p.count, GL.GL_UNSIGNED_INT, 0)
        }
        GL.glBindVertexArray(0)

        // the Survivor's clothes: cloth bone = native bone * TINV
        if (wcfg != null || pcfg != null || scfg != null || gcfg != null || ccfg != null || hcfg != null) {
            for (b in 0 until 12) Matrix.multiplyMM(clothBones, b * 16, a.bones, SB2N[b] * 16, tinvM, b * 16)
            cl.draw(if (wcfg != null) wear else null, if (pcfg != null) pants else null, if (scfg != null) shoes else null, "knnative", clothBones, vp, mNat, ex, ey, ez, fog,
                if (gcfg != null) glasses else null, if (ccfg != null) cap else null, if (hcfg != null) hair else null)
        }

        // the rifle (only while the rifle pose is up)
        if (a.rf > 0.5 && gunProg != 0 && gunVao != 0) {
            val q = a.gunQ; val gs = KnAnim.GS
            gq[0] = (q[0] * gs).toFloat(); gq[1] = (q[3] * gs).toFloat(); gq[2] = (q[6] * gs).toFloat()
            gq[3] = (q[1] * gs).toFloat(); gq[4] = (q[4] * gs).toFloat(); gq[5] = (q[7] * gs).toFloat()
            gq[6] = (q[2] * gs).toFloat(); gq[7] = (q[5] * gs).toFloat(); gq[8] = (q[8] * gs).toFloat()
            go[0] = a.gunO[0].toFloat(); go[1] = a.gunO[1].toFloat(); go[2] = a.gunO[2].toFloat()
            GL.glUseProgram(gunProg)
            GL.glUniformMatrix4fv(gVP, 1, false, vp, 0); GL.glUniformMatrix4fv(gModel, 1, false, mNat, 0)
            GL.glUniformMatrix3fv(gQ, 1, false, gq, 0); GL.glUniform3fv(gO, 1, go, 0)
            GL.glUniform3f(gEye, ex, ey, ez); GL.glUniform1f(gFog, fog)
            GL.glUniform3fv(gCB, 1, GCB, 0); GL.glUniform3fv(gCD, 1, GCD, 0)
            GL.glUniform1i(gTex, 0); GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, gunTex)
            GL.glBindVertexArray(gunVao); GL.glDrawElements(GL.GL_TRIANGLES, gunCount, GL.GL_UNSIGNED_INT, 0)
            GL.glBindVertexArray(0)
        }
        if (cull) GL.glEnable(GL.GL_CULL_FACE)
    }
}
