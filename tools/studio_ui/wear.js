/* Weather and wear: one set of sliders for the whole scene, or for one part. Every mark has one cause: the sky (wet, snow), the ground (mud), still air (dust),
   use (worn edges) or damp (moss). Facts, faults and sources: research/sheets/weather-and-wear.json */
const GDKWear = (() => {
  'use strict';
  const KEYS = ['wet', 'snow', 'mud', 'dust', 'worn', 'moss'], NONE = { wet: 0, snow: 0, mud: 0, dust: 0, worn: 0, moss: 0, fall: 'none' };
  const PRESETS = { clean: { label: 'Clean and dry' }, rain: { label: 'Rain', wet: .9, fall: 'rain' }, after: { label: 'After the rain', wet: .55, mud: .2 }, snow: { label: 'Snowfall', snow: .7, fall: 'snow' }, road: { label: 'Long muddy road', mud: .65, worn: .35, dust: .1 }, old: { label: 'Old and left alone', dust: .55, worn: .6, moss: .55 } };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), num = v => Number.isFinite(Number(v)) ? clamp(Number(v), 0, 1) : 0;
  /* Anything read from a file goes through here. part: keep only what this part has of its own. */
  function clean(d, part) { d = d || {}; const o = {}; for (const k of KEYS) if (!part) o[k] = num(d[k]); else if (d[k] !== undefined && d[k] !== null && Number.isFinite(Number(d[k]))) o[k] = num(d[k]); if (!part) o.fall = d.fall === 'rain' || d.fall === 'snow' ? d.fall : 'none'; return o; }
  const of = (scene, own) => ({ ...clean(scene), ...clean(own, true) }), any = s => KEYS.some(k => s[k] > 0);
  /* How each material takes it. soak: share that drinks water and goes dark. shine: roughness when wet. melt: snow that does not stay.
     moss: whether moss grows. to: color of a worn edge (linear) and how far it goes there. rub: how wear changes the shine. */
  const LOOKS = { flesh: [.15, .26, .9, 0, [.5, .25, .2], 0, 1], bone: [.2, .25, .3, .3, [.6, .55, .45], .3, .8], hair: [.6, .3, .35, 0, [0, 0, 0], 0, 1], wool: [1, .62, .1, 0, [.50, .46, .40], .45, 1], leather: [.8, .30, .1, .2, [.40, .25, .14], .75, 1.15], wood: [.85, .34, 0, .9, [.46, .33, .20], .75, 1.1], bark: [.9, .45, 0, 1, [.30, .20, .12], .5, 1], stone: [.75, .28, 0, 1, [.55, .53, .50], .6, 1.05], clay: [.9, .32, 0, .9, [.55, .36, .24], .6, 1.05], glass: [0, .05, .5, 0, [.8, .8, .8], .3, 3], ice: [0, .06, 0, 0, [.8, .85, .9], .4, 2], steel: [0, .16, 0, 0, [.72, .71, .69], .85, .6], bronze: [0, .16, 0, .1, [.83, .55, .25], .85, .6], gold: [0, .14, 0, 0, [1, .78, .34], .7, .7], plain: [.7, .35, 0, .6, [.45, .42, .38], .5, 1] };
  const rooted = b => /^(root|world|ground|scene)/i.test(b || ''); // such parts belong to the place; other wood is carried, and hands keep moss off
  const look = o => { const v = LOOKS[o.material] || LOOKS.plain; return { soak: v[0], shine: v[1], melt: v[2], moss: o.bone && !rooted(o.bone) && o.material === 'wood' ? v[3] * .35 : v[3], to: v[4], share: v[5], rub: v[6] }; };
  /* Falling rain or snow closes the sky and thickens the air. */
  function sky(light, s) { if (!light || light.mood === 'studio' || !s || s.fall === 'none') return light; const k = Math.max(.4, s[s.fall === 'rain' ? 'wet' : 'snow']); return { ...light, cloud: Math.max(light.cloud, .6 + .35 * k), fog: Math.max(light.fog, .18 + .15 * k) }; }

  /* Distance to the nearest edge that sticks out (first number) and the nearest hollow (second), in metres, on the resting model.
     soft: cloth and skin, where a fold is no edge and only the rim counts. Fine meshes carry it at their points. Coarse ones, such as a box of twelve triangles, get a small block of distances around them, because their points all sit on edges. */
  const N = 40, COLS = 8, ROWS = N / COLS;
  function edges(pos, idx, soft) {
    const n = pos.length / 3, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < pos.length; i++) { const k = i % 3; if (pos[i] < lo[k]) lo[k] = pos[i]; if (pos[i] > hi[k]) hi[k] = pos[i]; }
    const sides = hi.map((v, k) => v - lo[k]).sort((a, b) => b - a), wide = clamp(.05 * Math.max(sides[1], sides[0] * .1), .0012, .014), reach = wide * 4;
    const same = new Map(), id = new Int32Array(n), at = []; for (let i = 0; i < n; i++) { const key = `${Math.round(pos[i*3] * 2e4)},${Math.round(pos[i*3+1] * 2e4)},${Math.round(pos[i*3+2] * 2e4)}`; let v = same.get(key); if (v === undefined) { v = at.length; at.push([pos[i*3], pos[i*3+1], pos[i*3+2]]); same.set(key, v); } id[i] = v; }
    const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2], cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
    const seen = new Map(), faces = []; for (let i = 0; i < idx.length; i += 3) { const t = [id[idx[i]], id[idx[i+1]], id[idx[i+2]]]; if (t[0] === t[1] || t[1] === t[2] || t[0] === t[2]) continue; const c = cross(sub(at[t[1]], at[t[0]]), sub(at[t[2]], at[t[0]])), l = Math.hypot(...c); if (l < 1e-14) continue; const f = faces.length; faces.push({ n: c.map(v => v / l), area: l / 2, mid: [0, 1, 2].map(k => (at[t[0]][k] + at[t[1]][k] + at[t[2]][k]) / 3) }); for (let k = 0; k < 3; k++) { const a = t[k], b = t[(k+1)%3], key = a < b ? a * at.length + b : b * at.length + a, e = seen.get(key); if (e) e.f.push(f); else seen.set(key, { a, b, f: [f] }); } }
    const out = [[], []]; let sum = 0; for (const e of seen.values()) { const L = Math.hypot(...sub(at[e.a], at[e.b])); sum += L; if (e.f.length === 1) { out[0].push(e); continue; } if (soft) continue; const A = faces[e.f[0]], B = faces[e.f[1]], turn = Math.acos(clamp(dot(A.n, B.n), -1, 1)), h = (A.area + B.area) / Math.max(L, 1e-9); if (turn > .5 || (turn > .25 && h > L * .2 && turn / Math.max(h, 1e-9) > .8 / wide)) out[dot(A.n, sub(B.mid, A.mid)) < 0 ? 0 : 1].push(e); }
    const fine = sum / Math.max(1, seen.size) < wide * 1.5;
    if (fine) { const d = [new Float32Array(at.length).fill(reach), new Float32Array(at.length).fill(reach)], near = Array.from(at, () => []); for (const e of seen.values()) { const L = Math.hypot(...sub(at[e.a], at[e.b])); near[e.a].push([e.b, L]); near[e.b].push([e.a, L]); }
      for (const k of [0, 1]) { let front = []; for (const e of out[k]) for (const v of [e.a, e.b]) if (d[k][v]) { d[k][v] = 0; front.push(v); } while (front.length) { const next = []; for (const v of front) for (const [w, L] of near[v]) if (d[k][v] + L < d[k][w] - 1e-6) { d[k][w] = d[k][v] + L; next.push(w); } front = next; } }
      const points = new Float32Array(n * 3); for (let i = 0; i < n; i++) { points[i*3] = d[0][id[i]]; points[i*3+1] = d[1][id[i]]; } return { points, wide, reach, lo, hi, sharp: out[0].length, hollow: out[1].length }; }
    const size = hi.map((v, k) => Math.max(v - lo[k], 1e-4)), cell = size.map(v => v / (N - 1)), far = Math.max(reach, 2 * Math.hypot(...cell.filter(c => c < wide * 4))), grid = [new Float32Array(N*N*N).fill(far), new Float32Array(N*N*N).fill(far)];
    for (const k of [0, 1]) for (const e of out[k]) { const a = at[e.a], b = at[e.b], ab = sub(b, a), l2 = dot(ab, ab) || 1e-12, from = [0, 1, 2].map(i => clamp(Math.floor((Math.min(a[i], b[i]) - far - lo[i]) / cell[i]), 0, N - 1)), to = [0, 1, 2].map(i => clamp(Math.ceil((Math.max(a[i], b[i]) + far - lo[i]) / cell[i]), 0, N - 1));
      for (let z = from[2]; z <= to[2]; z++) for (let y = from[1]; y <= to[1]; y++) for (let x = from[0]; x <= to[0]; x++) { const px = lo[0] + x * cell[0] - a[0], py = lo[1] + y * cell[1] - a[1], pz = lo[2] + z * cell[2] - a[2], t = clamp((px*ab[0] + py*ab[1] + pz*ab[2]) / l2, 0, 1), q = Math.hypot(px - ab[0]*t, py - ab[1]*t, pz - ab[2]*t), i = (z*N + y)*N + x; if (q < grid[k][i]) grid[k][i] = q; } }
    const w = N * COLS, h = N * ROWS, px = new Uint8Array(w * h * 4); for (let z = 0; z < N; z++) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const o = ((Math.floor(z / COLS) * N + y) * w + (z % COLS) * N + x) * 4, i = (z*N + y)*N + x; px[o] = Math.round(grid[0][i] / far * 255); px[o+1] = Math.round(grid[1][i] / far * 255); px[o+3] = 255; }
    return { grid: { w, h, px }, wide, reach: far, lo, hi, sharp: out[0].length, hollow: out[1].length };
  }

  const GLSL = `uniform float uWOn,uWet,uSnow,uMud,uDust,uWorn,uMoss,uRainOn,uTime,uSoak,uShine,uMelt,uMossy,uToK,uRub,uFlat,uEMode,uEWide,uEFar; uniform vec3 uTo,uELo,uESize; uniform sampler2D uEdge,uCover; uniform mat4 uCoverM; uniform vec2 uCoverS;
float wh(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float wn(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); vec2 e=vec2(0.,1.); return mix(mix(mix(wh(i),wh(i+e.yxx),f.x),mix(wh(i+e.xyx),wh(i+e.yyx),f.x),f.y),mix(mix(wh(i+e.xxy),wh(i+e.yxy),f.x),mix(wh(i+e.xyy),wh(i+e.yyy),f.x),f.y),f.z); }
float wf(vec3 p){ return wn(p)*.53+wn(p*2.1+7.)*.27+wn(p*4.3+19.)*.20; }
// 1 where the sky is open above, 0 under something; spread in metres
float openSky(vec3 wp,float spread){ vec3 p=(uCoverM*vec4(wp,1.)).xyz*.5+.5; vec2 e=abs(p.xy-.5); if(max(e.x,e.y)>.495) return 1.; float s=0.,r0=max(spread,uCoverS.x/700.)/uCoverS.x,b=.02/uCoverS.y; /* same spots everywhere: a random turn would leave grain in the snow */ for(int i=0;i<20;i++){ float r=sqrt((float(i)+.5)/20.),t=float(i)*2.39996; s+=step(p.z-b,unpackD(texture2D(uCover,p.xy+vec2(cos(t),sin(t))*r*r0))); } return s/20.; }
vec2 edgeTile(vec3 c,float z){ vec2 o=vec2(mod(z,${COLS}.),floor(z/${COLS}.)); return texture2D(uEdge,(o*${N}.+.5+c.xy*${N - 1}.)/vec2(${N * COLS}.,${N * ROWS}.)).xy; }
vec2 edgeAt(vec3 q){ if(uEMode<.5) return vec2(1.); if(uEMode<1.5) return vT.xy; vec3 c=clamp((q-uELo)/uESize,0.,1.); float z=c.z*${N - 1}.,a=min(floor(z),${N - 2}.); return mix(edgeTile(c,a),edgeTile(c,a+1.),z-a)*uEFar; }
void weather(vec3 G,inout vec3 N,inout vec3 col,inout float r,inout float m,inout float ao,inout float sheen,inout float f0){
 vec3 q=vW.xyz; float n1=wf(q*(uFlat>.5?1.7:9.)),n2=wf(q*(uFlat>.5?11.:41.)+5.),soak=uSoak; vec2 e=edgeAt(q);
 if(uWorn>0.&&uEMode>.5){ float band=uEWide*(.25+1.25*uWorn),px=length(fwidth(q)),k=smoothstep(band,band*.3,e.x+(n2-.45)*band*1.5)*smoothstep(0.,.2,uWorn)*smoothstep(.6,1.8,band/max(px,1e-7))*uToK; col=mix(col,uTo*(.75+.5*n2),k); r=clamp(mix(r,r*uRub,k),.05,1.);
  float deep=uWorn*.5*smoothstep(uEWide*2.5,0.,e.y); col*=1.-deep; r=mix(r,.9,deep); }
 float hollow=uEMode>.5?smoothstep(uEWide*3.,0.,e.y):0.,up=G.y;
 if(uMoss>0.&&uMossy>0.){ float g=uMoss*uMossy*(uFlat>.5?.75:1.),k=smoothstep(.50,.60,n1*.62+n2*.38+(g*(.55+.35*up+.25*hollow+.15*max(0.,-G.z))-.38)*.62)*smoothstep(0.,.1,g); vec3 b=vec3(dFdx(n2),dFdy(n2),0.); col=mix(col,vec3(.045,.066,.018)*(.45+1.1*n2),k); r=mix(r,.95,k); m*=1.-k; soak=mix(soak,1.,k); }
 if(uDust>0.){ float k=(uFlat>.5?.4:1.)*clamp(uDust*((.12+.88*smoothstep(.1,.95,up))*(.45+.9*n1)+hollow*.6),0.,1.)*(1.-.9*min(1.,uWet*1.5)); col=mix(col,vec3(.33,.275,.20),k*.82); r=mix(r,.95,k); m*=1.-k; sheen*=1.-k*.5; }
 if(uMud>0.){ float k; if(uFlat>.5) k=smoothstep(.10,.22,wf(vec3(vP.x,0.,vP.z)*1.1+40.)-.60+.26*uMud)*.9; else { float h=max(0.,vW.w),top=.10+.62*uMud; k=max(smoothstep(top*.72,top*.28,h+(n1-.5)*top*.9),smoothstep(.60,.655,n2*.62+n1*.38+.13*uMud*(1.-h/top))*smoothstep(top*1.9,top*.9,h)*(1.-.8*max(up,0.))); k*=smoothstep(0.,.08,uMud); } col=mix(col,vec3(.058,.036,.021)*(.45+1.1*n2),k*.96); r=mix(r,mix(.50,.92,n1),k); m*=1.-k; sheen*=1.-k; soak=mix(soak,.8,k); N=normalize(mix(N,G,k*.5)); }
 if(uWet>0.){ float E=openSky(vP+G*.10+vec3(0.,.12,0.),uFlat>.5?.05:.22),w=uWet*E,lum=dot(col,vec3(.25,.65,.10)); col=max(mix(vec3(lum),col,1.+.22*soak*w),0.)*mix(1.,.5,soak*w); r=mix(r,min(r,uShine),w); sheen*=1.-.8*w;
  if(uFlat>.5){ float pd=smoothstep(.0,.05,wf(vec3(vP.x,0.,vP.z)*.8+11.)-.72+.30*uWet)*smoothstep(.93,.97,up)*smoothstep(.35,.9,E); vec3 P=vec3(0.,1.,0.);
   if(uRainOn>.5&&uRainOn<1.5) for(int i=0;i<2;i++){ vec2 u=vP.xz/(.16+.09*float(i))+float(i)*3.7,c=floor(u); float s=wh(vec3(c,float(i))),t=fract(uTime*1.25+s),k=floor(uTime*1.25+s); vec2 d=fract(u)-.3-.4*vec2(wh(vec3(c,k)),wh(vec3(c,k+9.))); float l=length(d),wv=sin((l-t*.42)*55.)*smoothstep(.07,.0,abs(l-t*.42))*(1.-t); P.xz+=d/max(l,1e-3)*wv*.35; }
   col=mix(col,col*.42,pd); r=mix(r,.045,pd); N=normalize(mix(N,normalize(P),pd)); m*=1.-pd; f0=mix(f0,.022,pd); } }
 if(uSnow>0.){ float E=openSky(vP+G*.02+vec3(0.,.02,0.),uFlat>.5?.30:.07),k=smoothstep(.74-.42*uSnow,.86-.36*uSnow,up+(n1-.5)*.42+(n2-.5)*.30)*smoothstep(uFlat>.5?.12:.15,uFlat>.5?.45:.75,E+(n2-.5)*.3)*smoothstep(0.,.12,uSnow)*(1.-uMelt); vec3 dx=dFdx(vP),dy=dFdy(vP); vec3 g=dx*dFdx(k)/max(dot(dx,dx),1e-9)+dy*dFdy(k)/max(dot(dy,dy),1e-9); col=mix(col,vec3(.80,.84,.90),k); r=mix(r,.78,k); m*=1.-k; sheen*=1.-k; ao=mix(ao,1.,k); N=normalize(mix(N,G,k*.85)-g*.006/(1.+.006*length(g))); } }
`;
  /* The same rules in numbers, for the file that leaves the Studio: what lies on top of a point (color and cover) and how much darker it gets. */
  const fr = v => v - Math.floor(v), wh = (x, y, z) => { x = fr(x * .1031); y = fr(y * .1031); z = fr(z * .1031); const d = x * (z + 31.32) + y * (y + 31.32) + z * (x + 31.32); x += d; y += d; z += d; return fr((x + y) * z); };
  const mix = (a, b, t) => a + (b - a) * t, step = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  function wn(x, y, z) { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let a = x - i, b = y - j, c = z - k; a = a*a*(3-2*a); b = b*b*(3-2*b); c = c*c*(3-2*c); const q = (u, v, w) => wh(i + u, j + v, k + w); return mix(mix(mix(q(0,0,0), q(1,0,0), a), mix(q(0,1,0), q(1,1,0), a), b), mix(mix(q(0,0,1), q(1,0,1), a), mix(q(0,1,1), q(1,1,1), a), b), c); }
  const wf = (x, y, z) => wn(x, y, z) * .53 + wn(x*2.1+7, y*2.1+7, z*2.1+7) * .27 + wn(x*4.3+19, y*4.3+19, z*4.3+19) * .20;
  /* p: place in the world, n: direction it faces, q: place on the resting model, h: height above the ground at rest, open: 1 under the sky, edge: [edge, hollow] in metres or null. */
  function at({ p, n, q, h, open = 1, edge = null, wide = .01, flat = false }, s, L) {
    const a = flat ? 1.7 : 9, b = flat ? 11 : 41, n1 = wf(q[0]*a, q[1]*a, q[2]*a), n2 = wf(q[0]*b+5, q[1]*b+5, q[2]*b+5), up = n[1], over = [0, 0, 0]; let cover = 0, dark = 1, soak = L.soak;
    const put = (c, k) => { k = clamp(k, 0, 1); for (let i = 0; i < 3; i++) over[i] = mix(over[i] * cover, c[i], k); cover = cover * (1 - k) + k; if (cover > 1e-6) for (let i = 0; i < 3; i++) over[i] = over[i] / cover; }, hollow = edge ? step(wide * 3, 0, edge[1]) : 0, out = { worn: 0, moss: 0, dust: 0, mud: 0, wet: 0, snow: 0 };
    if (s.worn > 0 && edge) { const band = wide * (.25 + 1.25 * s.worn); put(L.to, out.worn = step(band, band * .3, edge[0] + (n2 - .45) * band * 1.5) * step(0, .2, s.worn) * L.share); }
    if (s.moss * L.moss > 0) { const g = s.moss * L.moss * (flat ? .75 : 1); put([.045, .066, .018], out.moss = step(.50, .60, n1 * .62 + n2 * .38 + (g * (.55 + .35 * up + .25 * hollow + .15 * Math.max(0, -n[2])) - .38) * .62) * step(0, .1, g)); soak = mix(soak, 1, out.moss); }
    if (s.dust > 0) put([.33, .275, .20], .82 * (out.dust = (flat ? .4 : 1) * clamp(s.dust * ((.12 + .88 * step(.1, .95, up)) * (.45 + .9 * n1) + hollow * .6), 0, 1) * (1 - .9 * Math.min(1, s.wet * 1.5))));
    if (s.mud > 0) { if (flat) out.mud = step(.10, .22, wf(p[0]*1.1+40, 40, p[2]*1.1+40) - .60 + .26 * s.mud) * .9; else { const y = Math.max(0, h), top = .10 + .62 * s.mud; out.mud = Math.max(step(top * .72, top * .28, y + (n1 - .5) * top * .9), step(.60, .655, n2 * .62 + n1 * .38 + .13 * s.mud * (1 - y / top)) * step(top * 1.9, top * .9, y) * (1 - .8 * Math.max(up, 0))) * step(0, .08, s.mud); } put([.058, .036, .021], out.mud * .96); soak = mix(soak, .8, out.mud); }
    if (s.wet > 0) { out.wet = s.wet * open; dark = mix(1, .5, soak * out.wet); for (let i = 0; i < 3; i++) over[i] *= dark; }
    if (s.snow > 0) put([.80, .84, .90], out.snow = step(.74 - .42 * s.snow, .86 - .36 * s.snow, up + (n1 - .5) * .42 + (n2 - .5) * .30) * step(.15, .75, open) * step(0, .12, s.snow) * (1 - L.melt));
    return { over, cover, dark, ...out };
  }
  return { KEYS, NONE, PRESETS, LOOKS, clean, of, any, look, sky, edges, at, GLSL };
})();
if (typeof module !== 'undefined') module.exports = GDKWear;
