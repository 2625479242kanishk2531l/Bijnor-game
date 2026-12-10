package com.bijnor.game

import android.opengl.GLES30 as GL
import android.opengl.Matrix

// ====================================================================================================================
//  v108: REAL SKY. Before this the sky was one flat clear colour. Now a full-screen pass draws, behind the whole world:
//   - a blue gradient: weather horizon colour (the same colour the distant fog fades into, so land melts into the horizon) -> deep blue overhead
//   - a sun (disc + glow) exactly where the world light comes from (SUN of the main shader)
//   - moving clouds (fbm noise): a few white ones in clear weather, grey and covering everything in rain / storm; lit on the sun side
//   - lightning flash brightens it. No textures, no assets. Below the horizon the pass costs almost nothing (no cloud maths).
//  If the shader cannot be built the game falls back to the old flat colour.
// ====================================================================================================================
class SkyDome {
    private var prog = 0; private var vao = 0
    private var uInv = 0; private var uEye = 0; private var uHor = 0; private var uT = 0
    private var uCloud = 0; private var uFlash = 0; private var uSunDim = 0; private var uQ = 0
    private val inv = FloatArray(16)
    var ready = false; private set

    private val VS = """#version 300 es
out vec2 vP;
void main(){
  vec2 p = vec2(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0);
  vP = p; gl_Position = vec4(p, 1.0, 1.0);
}"""

    private val FS = """#version 300 es
precision highp float;
in vec2 vP; out vec4 o;
uniform mat4 uInv; uniform vec3 uEye; uniform vec3 uHor;
uniform float uT; uniform float uCloud; uniform float uFlash; uniform float uSunDim; uniform float uQ;
const vec3 SUNN = vec3(-0.5652, 0.6935, 0.3596) / 0.96429;
float hs(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float ns(vec2 p){
  vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hs(i), hs(i + vec2(1.0, 0.0)), f.x), mix(hs(i + vec2(0.0, 1.0)), hs(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p){
  float a = 0.5; float s = 0.0;
  for(int k = 0; k < 4; k++){ s += a * ns(p); p = p * 2.03 + vec2(17.3, 9.1); a *= 0.5; }
  return s;
}
void main(){
  vec4 w = uInv * vec4(vP, 1.0, 1.0);
  vec3 d = normalize(w.xyz / w.w - uEye);
  float up = d.y;
  float t = pow(clamp(up, 0.0, 1.0), 0.5);
  vec3 zen = mix(vec3(0.10, 0.31, 0.72), uHor * 0.62, uCloud);
  vec3 mid = mix(uHor, vec3(0.38, 0.60, 0.92), 0.55 * (1.0 - uCloud * 0.8));
  vec3 col = mix(mix(uHor, mid, smoothstep(0.0, 0.35, t)), zen, smoothstep(0.35, 1.0, t));
  float sd = max(dot(d, SUNN), 0.0);
  float sunK = 1.0 - uSunDim;
  col += vec3(1.0, 0.85, 0.6) * pow(sd, 4.0) * 0.12 * sunK;   // warm haze round the sun
  float c = 0.0;
  if(up > 0.0){
    vec2 p = d.xz / (up + 0.12) * 0.55 + vec2(uT * 0.010, uT * 0.004);
    float dn = fbm(p);
    float lo = mix(0.50, 0.22, uCloud);
    c = smoothstep(lo, lo + 0.22, dn) * smoothstep(0.0, 0.14, up);
    if(c > 0.001){
      float dn2 = (uQ > 0.5) ? fbm(p + SUNN.xz * 0.09) : dn;
      float lit = clamp(0.72 + (dn - dn2) * 3.2, 0.35, 1.15);
      vec3 cc = mix(vec3(0.50, 0.54, 0.62), vec3(1.0, 0.99, 0.97), lit * 0.9);
      cc = mix(cc, vec3(0.30, 0.32, 0.37), uCloud * 0.75);
      cc += vec3(1.0, 0.9, 0.7) * pow(sd, 6.0) * 0.25 * sunK;   // bright rim of the clouds near the sun
      col = mix(col, cc, c * 0.95);
    }
  }
  float disc = smoothstep(0.99955, 0.99985, sd);
  col += (vec3(1.0, 0.95, 0.82) * disc * 2.2 + vec3(1.0, 0.88, 0.62) * pow(sd, 220.0) * 0.8 + vec3(1.0, 0.9, 0.7) * pow(sd, 18.0) * 0.18) * sunK * (1.0 - c * 0.92);
  col += vec3(0.8, 0.85, 1.0) * uFlash * 0.5;
  o = vec4(clamp(col, 0.0, 1.0), 1.0);
}"""

    private fun compile(type: Int, src: String): Int {
        val s = GL.glCreateShader(type); GL.glShaderSource(s, src); GL.glCompileShader(s)
        val ok = IntArray(1); GL.glGetShaderiv(s, GL.GL_COMPILE_STATUS, ok, 0)
        if (ok[0] == 0) { android.util.Log.e("SkyDome", GL.glGetShaderInfoLog(s)); return 0 }
        return s
    }

    /** call from onSurfaceCreated (GL thread); safe to call again after the GL context was lost */
    fun init() {
        ready = false
        val v = compile(GL.GL_VERTEX_SHADER, VS); val f = compile(GL.GL_FRAGMENT_SHADER, FS)
        if (v == 0 || f == 0) return
        val p = GL.glCreateProgram(); GL.glAttachShader(p, v); GL.glAttachShader(p, f); GL.glLinkProgram(p)
        val ok = IntArray(1); GL.glGetProgramiv(p, GL.GL_LINK_STATUS, ok, 0)
        if (ok[0] == 0) { android.util.Log.e("SkyDome", GL.glGetProgramInfoLog(p)); return }
        prog = p
        uInv = GL.glGetUniformLocation(p, "uInv"); uEye = GL.glGetUniformLocation(p, "uEye"); uHor = GL.glGetUniformLocation(p, "uHor")
        uT = GL.glGetUniformLocation(p, "uT"); uCloud = GL.glGetUniformLocation(p, "uCloud"); uFlash = GL.glGetUniformLocation(p, "uFlash")
        uSunDim = GL.glGetUniformLocation(p, "uSunDim"); uQ = GL.glGetUniformLocation(p, "uQ")
        val a = IntArray(1); GL.glGenVertexArrays(1, a, 0); vao = a[0]
        ready = true
    }

    /** Draw the sky into the freshly cleared frame (call right after glClear, before the world). vp = the view-projection of this pass. */
    fun draw(vp: FloatArray, ex: Float, ey: Float, ez: Float, hr: Float, hg: Float, hb: Float, time: Float, cloud: Float, flash: Float, sunDim: Float, quality: Float) {
        if (!ready) return
        if (!Matrix.invertM(inv, 0, vp, 0)) return
        GL.glDisable(GL.GL_DEPTH_TEST); GL.glDepthMask(false); GL.glDisable(GL.GL_CULL_FACE); GL.glDisable(GL.GL_BLEND)
        GL.glUseProgram(prog)
        GL.glUniformMatrix4fv(uInv, 1, false, inv, 0)
        GL.glUniform3f(uEye, ex, ey, ez); GL.glUniform3f(uHor, hr, hg, hb)
        GL.glUniform1f(uT, time); GL.glUniform1f(uCloud, cloud); GL.glUniform1f(uFlash, flash); GL.glUniform1f(uSunDim, sunDim); GL.glUniform1f(uQ, quality)
        GL.glBindVertexArray(vao); GL.glDrawArrays(GL.GL_TRIANGLES, 0, 3); GL.glBindVertexArray(0)
        GL.glDepthMask(true); GL.glEnable(GL.GL_DEPTH_TEST)
    }
}
