/* The camera side of Light and Lens (WebGL 1): blur behind and before the subject, glow around what is very bright, and a gray view to judge light and dark.
   It works on the finished picture. A sharp thing never smears onto what is behind it, because a point only spreads as far as its own blur. */
const GDKLensView = (() => {
  'use strict';
  const V = 'attribute vec2 aPos; varying vec2 vUv; void main(){ vUv=aPos*.5+.5; gl_Position=vec4(aPos,0.,1.); }', H = 'precision highp float; varying vec2 vUv; ';
  const FAR = `precision highp float; varying vec2 vUv; varying float vD; uniform sampler2D uC; uniform float uCut; void main(){ if(uCut>0.&&texture2D(uC,vUv).a<uCut) discard; vec3 e=fract(min(vD/200.,.9999)*vec3(1.,255.,65025.)); gl_FragColor=vec4(e-e.yzz*vec3(1./255.,1./255.,0.),1.); }`;
  const FARV = 'attribute vec3 aPos; attribute vec2 aUv; varying vec2 vUv; varying float vD; uniform mat4 uMVP; void main(){ vUv=aUv; gl_Position=uMVP*vec4(aPos,1.); vD=gl_Position.w; }';
  const BRIGHT = H + `uniform sampler2D uA; uniform vec2 uPx; void main(){ vec3 s=vec3(0.); for(int i=0;i<4;i++){ vec2 o=vec2(mod(float(i),2.)-.5,floor(float(i)/2.)-.5)*2.; vec3 c=texture2D(uA,vUv+o*uPx).rgb; c*=c; float m=max(c.r,max(c.g,c.b)); s+=c*smoothstep(.62,.98,m); } gl_FragColor=vec4(s*.25,1.); }`;
  const SOFT = H + `uniform sampler2D uA; uniform vec2 uPx; void main(){ vec3 s=vec3(0.); float w=0.; for(int i=-8;i<=8;i++){ float k=exp(-float(i*i)/24.); s+=texture2D(uA,vUv+uPx*float(i)).rgb*k; w+=k; } gl_FragColor=vec4(s/w,1.); }`;
  const END = H + `uniform sampler2D uA,uD,uG1,uG2; uniform vec2 uPx; uniform float uSpot,uFocus,uMost,uGlow,uGray;
float far(vec2 u){ vec3 e=texture2D(uD,u).rgb; return dot(e,vec3(1.,1./255.,1./65025.))*200.; }
float coc(float d){ return min(uSpot*abs(d-uFocus)/max(d,.05),uMost); }
void main(){ vec3 c=texture2D(uA,vUv).rgb;
 if(uSpot>0.){ float d=far(vUv),own=coc(d),turn=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)*6.283,z=max(own,6.),w=1./(z*z); vec3 s=c*c*w;
  for(int i=0;i<64;i++){ float q=sqrt((float(i)+.5)/64.),a=turn+float(i)*2.39996,r=q*uMost; vec2 u=vUv+vec2(cos(a),sin(a))*r*uPx; float e=far(u),k=coc(e); if(e>d) k=min(k,own); float m=max(k,6.),t=smoothstep(r-2.,r+2.,k)/(m*m); vec3 x=texture2D(uA,u).rgb; s+=x*x*t; w+=t; } c=sqrt(s/w); }
 if(uGlow>0.) c=sqrt(c*c+(texture2D(uG1,vUv).rgb*.55+texture2D(uG2,vUv).rgb*.75)*uGlow);
 if(uGray>.5) c=vec3(pow(dot(c*c,vec3(.2126,.7152,.0722)),.5)); gl_FragColor=vec4(c,1.); }`;

  function create(gl) {
    let bad = ''; const program = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) bad = gl.getShaderInfoLog(o) || 'shader'; gl.attachShader(p, o); }
      gl.bindAttribLocation(p, 0, 'aPos'); gl.bindAttribLocation(p, 2, 'aUv'); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) { bad = bad || gl.getProgramInfoLog(p) || 'link'; return { p, u: {} }; }
      const u = {}; for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u }; };
    const P = { far: program(FARV, FAR), bright: program(V, BRIGHT), soft: program(V, SOFT), end: program(V, END) }; if (bad) { console.warn('The lens is off:', bad); return null; }
    const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const tex = linear => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, linear ? gl.LINEAR : gl.NEAREST], [gl.TEXTURE_MAG_FILTER, linear ? gl.LINEAR : gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; };
    let R = null, W = 0, Hh = 0;
    function room(w, h) { if (!R) { gl.activeTexture(gl.TEXTURE0); R = { fbo: gl.createFramebuffer(), rb: gl.createRenderbuffer(), pic: tex(true), far: tex(false), g: [0, 1, 2, 3].map(() => tex(true)) }; } if (W === w && Hh === h) return; W = w; Hh = h;
      const size = (t, a, b, f) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, f, a, b, 0, f, gl.UNSIGNED_BYTE, null); }; gl.activeTexture(gl.TEXTURE0); size(R.pic, w, h, gl.RGB); size(R.far, w, h, gl.RGBA); R.g.forEach((t, i) => size(t, Math.max(1, w >> (i < 2 ? 2 : 4)), Math.max(1, h >> (i < 2 ? 2 : 4)), gl.RGBA)); gl.bindRenderbuffer(gl.RENDERBUFFER, R.rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, w, h); }
    const onto = (t, w, h, depth) => { gl.bindFramebuffer(gl.FRAMEBUFFER, t ? R.fbo : null); if (t) { gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth ? R.rb : null); } gl.viewport(0, 0, w, h); };
    const fill = () => { gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2); gl.drawArrays(gl.TRIANGLES, 0, 3); };
    const use = (P0, maps) => { gl.useProgram(P0.p); maps.forEach(([n, t], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); if (P0.u[n]) gl.uniform1i(P0.u[n], i); }); };
    return {
      /* draws: as in the surface view; cut(d) gives { tex, at } for parts with see-through pixels. spot is the blur of a far point as a share of the picture height. */
      apply({ w, h, draws, vp, mul, cut, spot, focus, glow, gray }) {
        room(w, h); gl.disable(gl.BLEND); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, R.pic); gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, w, h); const big = spot * h / 2, most = Math.min(h * .03, 40);
        if (big > .4 && draws) { for (let i = 0; i < 4; i++) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, null); } onto(R.far, w, h, true); gl.clearColor(1, 1, 1, 1); gl.enable(gl.DEPTH_TEST); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(P.far.p); gl.uniform1i(P.far.u.uC, 0); gl.activeTexture(gl.TEXTURE0); gl.enableVertexAttribArray(0); gl.disableVertexAttribArray(1); gl.enableVertexAttribArray(2);
          for (const d of draws) { const c = cut(d); gl.uniform1f(P.far.u.uCut, c ? c.at : 0); gl.bindTexture(gl.TEXTURE_2D, c ? c.tex : null); gl.bindBuffer(gl.ARRAY_BUFFER, d.g.vbo); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 32, 0); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 32, 24); gl.uniformMatrix4fv(P.far.u.uMVP, false, mul(vp, d.model)); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, d.g.ibo); gl.drawElements(gl.TRIANGLES, d.g.idx.length, d.g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0); } }
        gl.disable(gl.DEPTH_TEST);
        if (glow > 0) for (const [a, b, from, n] of [[R.g[0], R.g[1], R.pic, 4], [R.g[2], R.g[3], R.g[0], 16]]) { const gw = Math.max(1, w / n | 0), gh = Math.max(1, h / n | 0);
          onto(a, gw, gh); if (n === 4) { use(P.bright, [['uA', from]]); gl.uniform2f(P.bright.u.uPx, 1 / w, 1 / h); } else { use(P.soft, [['uA', from]]); gl.uniform2f(P.soft.u.uPx, .5 / gw, 0); } fill();
          onto(b, gw, gh); use(P.soft, [['uA', a]]); gl.uniform2f(P.soft.u.uPx, 1 / gw, 0); fill(); onto(a, gw, gh); use(P.soft, [['uA', b]]); gl.uniform2f(P.soft.u.uPx, 0, 1 / gh); fill(); }
        onto(null, w, h); use(P.end, [['uA', R.pic], ['uD', R.far], ['uG1', R.g[0]], ['uG2', R.g[2]]]); const u = P.end.u; gl.uniform2f(u.uPx, 1 / w, 1 / h); gl.uniform1f(u.uSpot, big > .4 && draws ? big : 0); gl.uniform1f(u.uFocus, focus); gl.uniform1f(u.uMost, Math.max(1, Math.min(big > .4 ? Math.max(big, 2) : 1, most))); gl.uniform1f(u.uGlow, glow); gl.uniform1f(u.uGray, gray ? 1 : 0); fill();
        for (let i = 3; i >= 0; i--) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, null); } gl.enable(gl.DEPTH_TEST); for (const i of [0, 1, 2]) gl.enableVertexAttribArray(i);
      }
    };
  }
  return { create };
})();
if (typeof module !== 'undefined') module.exports = GDKLensView;
