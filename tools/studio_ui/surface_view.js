/* Draws real surfaces in the Creator Studio viewport (WebGL 1): maps laid on by real size from three sides, so any model works without unwrapping,
   measured-style shine (GGX, Smith, Schlick), a photo studio in the reflections, soft shadows, skin that glows a little red at the shadow edge, woven cloth sheen, and hair strands.
   Hair follows the three light paths of Marschner 2003 in the short form of Karis 2016 (off the strand, through it, back out of it). */
const GDKSurfaceView = (() => {
  'use strict';
  const HEAD = `#extension GL_OES_standard_derivatives : enable
precision highp float; varying vec3 vP,vN,vR,vRN,vT; varying vec2 vUv; varying float vFlip;
uniform vec3 uCam,uKey,uFill,uRim; uniform mat4 uShadowM; uniform sampler2D uShadow; uniform float uWide,uDeep,uAlpha,uGlow; uniform vec2 uTurn;
// uPlace 0: the photo studio. 1: a place under an open sky (tools/studio_ui/light_mood.js)
uniform vec3 KEYC,FILLC,uTop,uHor,uGnd,uSunG,uDisc,uDiscC; uniform float uPlace,uAmb,uFogK,uExpo,uSoft; uniform vec4 uLamp[4]; uniform vec3 uLampC[4]; uniform sampler2D uLampS; uniform float uLampN; const float PI=3.14159265; vec3 LAMP=vec3(0.);
float unpackD(vec4 c){ return dot(c,vec4(1.,1./255.,1./65025.,1./16581375.)); }
float rnd(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
float inside2(vec2 p){ vec2 e=smoothstep(vec2(.5),vec2(.46),abs(p-.5)); return e.x*e.y; }
// sizes in metres; uWide is the width the shadow picture covers, uDeep its depth
float shadowAt(vec3 wp,vec3 N,float soft){ float px=uWide/2048.; vec3 p=(uShadowM*vec4(wp+N*(.0012+px*1.2),1.)).xyz*.5+.5; float a=rnd(gl_FragCoord.xy)*6.283,s=0.,r0=max(soft*uSoft,px*1.4)/uWide,b=(.0015+px*.8)/uDeep; for(int i=0;i<16;i++){ float r=sqrt((float(i)+.5)/16.),t=a+float(i)*2.39996; s+=step(p.z-b,unpackD(texture2D(uShadow,p.xy+vec2(cos(t),sin(t))*r*r0))); } return mix(1.,s/16.,inside2(p.xy)); }
float thickness(vec3 wp){ vec3 p=(uShadowM*vec4(wp,1.)).xyz*.5+.5; float a=rnd(gl_FragCoord.xy)*6.283,s=0.,r0=max(.015,uWide/1400.)/uWide; for(int i=0;i<24;i++){ float r=sqrt((float(i)+.5)/24.),t=a+float(i)*2.39996; s+=max(0.,(p.z-unpackD(texture2D(uShadow,p.xy+vec2(cos(t),sin(t))*r*r0)))*uDeep-.001); } return s/24.*inside2(p.xy); }
vec3 turn(vec3 d){ return vec3(d.x*uTurn.x-d.z*uTurn.y,d.y,d.x*uTurn.y+d.z*uTurn.x); }
float box(vec3 d,vec3 c,vec3 u,vec2 hs,float blur){ float z=max(dot(d,c),.01); vec3 v=cross(c,u); vec2 p=vec2(dot(d,u),dot(d,v))/z,e=smoothstep(hs+blur,hs-blur,abs(p)); return e.x*e.y*step(.011,z); }
vec3 heaven(vec3 d,float r){ float y=d.y; vec3 c=mix(uHor,uTop,pow(clamp(y,0.,1.),.55)); c=mix(c,uGnd,smoothstep(r*.5,-.34-r*.5,y)); return c+uSunG*pow(max(0.,dot(d,uDisc)),mix(7.,1.5,r)); }
vec3 room(vec3 w,float r){ if(uPlace>.5) return heaven(w,r); vec3 d=turn(w); float b=.05+r*1.5,n=1./(1.+r*1.5); vec3 c=mix(vec3(.10,.085,.075),vec3(.16,.19,.25),smoothstep(-.35-r,.35+r,d.y));
 c+=vec3(3.6,3.3,2.9)*box(d,normalize(vec3(-.62,.74,.48)),normalize(vec3(.61,0.,.79)),vec2(.42,.55),b)*n; c+=vec3(1.1,1.5,2.1)*box(d,normalize(vec3(.90,.25,-.15)),normalize(vec3(.16,0.,.98)),vec2(.18,1.),b)*n; c+=vec3(.55,.50,.46)*box(d,normalize(vec3(.35,.25,1.)),normalize(vec3(1.,0.,-.35)),vec2(.9,.35),b)*n; return c; }
vec3 around(vec3 w){ if(uPlace>.5) return uAmb*mix(uGnd,mix(uHor,uTop,.55),smoothstep(-1.,1.,w.y))+uSunG*.35*max(0.,dot(w,uDisc)); vec3 n=turn(w); return mix(vec3(.15,.125,.11),vec3(.26,.30,.38),n.y*.5+.5)+vec3(.30,.27,.24)*max(0.,dot(n,normalize(vec3(-.5,.5,.7)))); }
vec3 squeeze(vec3 c){ return (c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); }
vec3 fogged(vec3 c){ vec3 v=vP-uCam; float d=length(v); v/=max(d,1e-4); return mix(c,mix(uHor,uTop,.12)+uSunG*.8*pow(max(0.,dot(v,uDisc)),6.),1.-exp(-uFogK*max(0.,d-1.))); }
// What stands between a lamp and a point. Each lamp looks out of the six sides of a cube; the pictures lie in one sheet, three across.
float lampSee(vec3 d,float row){ vec3 a=abs(d); vec2 uv; float m,col,neg; if(a.x>=a.y&&a.x>=a.z){ m=a.x; uv=d.zy; col=0.; neg=step(d.x,0.); } else if(a.y>=a.z){ m=a.y; uv=d.xz; col=1.; neg=step(d.y,0.); } else { m=a.z; uv=d.xy; col=2.; neg=step(d.z,0.); }
 uv=clamp(uv/m*.5+.5,.002,.998); return dot(texture2D(uLampS,(vec2(col,neg+row*2.)+uv)/vec2(3.,4.)),vec4(1.,1./255.,1./65025.,1./16581375.))*12.; }
float lampLit(vec3 p,vec3 n,vec4 lamp,float row){ if(row>=uLampN-.5) return 1.; vec3 d=p+n*.008-lamp.xyz; float r=length(d); if(r<lamp.w*1.2||r>11.) return 1.; vec3 f=d/r,t=normalize(abs(f.y)<.9?cross(f,vec3(0.,1.,0.)):cross(f,vec3(1.,0.,0.))),b=cross(f,t); float s=0.,turn=rnd(gl_FragCoord.xy+row*17.)*6.283,wide=min(lamp.w*.55,r*.2)+r*.003;
 for(int i=0;i<12;i++){ float k=sqrt((float(i)+.5)/12.)*wide,a=turn+float(i)*2.39996; s+=step(r-.012-r*.012-k*.5,lampSee(d+t*cos(a)*k+b*sin(a)*k,row)); } return s/12.; }
// Under a sky, strong color keeps its hue: squeezing each channel alone turns firelight yellow.
vec3 hued(vec3 c){ float p=max(c.r,max(c.g,max(c.b,1e-4))),q=squeeze(vec3(p)).r; return pow(clamp(mix(squeeze(c),mix(c/p*q,vec3(q),.3*smoothstep(2.5,14.,p)),.75),0.,1.),vec3(1./2.2)); }
// The camera does not open so far that what is next to a lamp burns out.
vec3 tamed(vec3 c){ float p=max(c.r,max(c.g,c.b))*uExpo; return c/(1.+.55*p); }
vec3 film(vec3 c){ if(uPlace>.5) return hued(fogged(c+tamed(LAMP))*uExpo); c*=.92; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); return pow(clamp(c,0.,1.),vec3(1./2.2)); }
vec3 toLin(vec3 c){ return c*(c*(c*.305306+.682171)+.012522878); }
`;
  const VERT = `attribute vec3 aPos,aNrm,aRest,aRestN,aT; attribute vec2 aUv; uniform mat4 uMVP,uModel; uniform vec3 uSize; uniform float uFlipN,uGrain; varying vec3 vP,vN,vR,vRN,vT; varying vec2 vUv; varying float vFlip;
vec3 lay(vec3 v){ return uGrain>1.5?v.xzy:(uGrain>.5?v.yxz:v); }
void main(){ vec4 w=uModel*vec4(aPos,1.); mat3 M=mat3(uModel[0].xyz,uModel[1].xyz,uModel[2].xyz); vP=w.xyz; vN=M*(aNrm/(uSize*uSize))*uFlipN; vT=M*aT; vR=lay(aRest*uSize); vRN=lay(aRestN/uSize); vUv=aUv; vFlip=uFlipN; gl_Position=uMVP*vec4(aPos,1.); }`;
  const SURFACE = HEAD + `uniform sampler2D uC,uNm,uO,uPaint; uniform float uTile,uBump,uF0,uSheen,uSkin,uPainted,uRoughK,uMetalK,uEmit; uniform vec3 uTint,uMean;
float D(float nh,float a){ float a2=a*a,d=nh*nh*(a2-1.)+1.; return a2/(PI*d*d); }
float Vis(float nl,float nv,float a){ float a2=a*a; return .5/(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2)+1e-5); }
vec3 envF(vec3 f0,float r,float nv){ vec4 q=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; vec2 ab=vec2(-1.04,1.04)*a+q.zw; return f0*ab.x+ab.y; }
void side(vec2 u,float w,vec3 ax,vec3 ay,inout vec3 col,inout vec3 orm,inout vec3 g){ u/=uTile; col+=w*toLin(texture2D(uC,u).rgb); orm+=w*texture2D(uO,u).rgb; vec2 s=(texture2D(uNm,u).xy*2.-1.)*uBump*w; g+=ax*s.x+ay*s.y; }
void main(){ vec4 pt=texture2D(uPaint,uPainted>2.5?fract(vUv*2.):vUv); if(uPainted>.5&&uPainted<2.5&&pt.a<.12) discard;
 vec3 V=normalize(uCam-vP),G=normalize(vN); if(gl_FrontFacing!=(vFlip>0.)) G=-G; vec3 rn=normalize(vRN),w=pow(abs(rn),vec3(6.)); w/=w.x+w.y+w.z; vec3 col=vec3(0.),orm=vec3(0.),g=vec3(0.);
 side(vR.zy,w.x,vec3(0.,0.,1.),vec3(0.,1.,0.),col,orm,g); side(vR.xz,w.y,vec3(1.,0.,0.),vec3(0.,0.,1.),col,orm,g); side(vR.xy,w.z,vec3(1.,0.,0.),vec3(0.,1.,0.),col,orm,g);
 // relief found on the resting model is carried to the posed one, so the grain stays put while the body bends
 vec3 dp1=dFdx(vR),dp2=dFdy(vR),q1=dFdx(vP),q2=dFdy(vP); g-=rn*dot(g,rn); vec3 b1=cross(dp2,rn),b2=cross(rn,dp1); float det=dot(dp1,b1); vec3 N=G; if(abs(det)>1e-16){ vec3 gw=q1*(dot(g,b1)/det)+q2*(dot(g,b2)/det); float L=length(gw); if(L>1e-7) N=normalize(G+gw*(length(g)/L)); }
 vec3 tone=col/uMean,base=uTint; if(uPainted>2.5){ vec3 t=pt.rgb,u=pow(uTint,vec3(1./2.2)); base=toLin(clamp(mix(u*t*1.45,t,.65),0.,1.)); } else if(uPainted>.5) base=toLin(pt.rgb); col=min(base*mix(vec3(1.),tone,uPainted>.5?.55:1.),vec3(.97));
 float nv=max(dot(N,V),.02),r=clamp(orm.g*uRoughK,.045,1.),m=clamp(uMetalK>0.?orm.b*uMetalK:0.,0.,1.),ao=orm.r; vec3 nx=dFdx(N),ny=dFdy(N); r=sqrt(min(1.,r*r+min(.18,.35*(dot(nx,nx)+dot(ny,ny))))); float a=r*r; vec3 f0=mix(vec3(uF0),col,m),dif=col*(1.-m),o=vec3(0.);
 float shade=shadowAt(vP,G,uSkin>.5?.0022:.0011);
 for(int i=0;i<2;i++){ vec3 L=i==0?uKey:uFill,C=i==0?KEYC:FILLC; float nl=dot(N,L),gl=dot(G,L),sh=i==0?shade:1.; vec3 H=normalize(L+V); float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.),l=max(nl,0.); vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
  float spec=D(nh,a)*Vis(l,nv,a); if(uSkin>.5) spec=mix(spec,D(nh,a*.35)*Vis(l,nv,a*.35),.18); o+=C*sh*l*spec*F*PI*.32;
  vec3 dd=vec3(l*sh); if(uSkin>.5){ vec3 wr=vec3(.17,.08,.05),nn=vec3(mix(gl,nl,.25),mix(gl,nl,.7),mix(gl,nl,.9)); dd=clamp((nn+wr)/((1.+wr)*(1.+wr)),0.,1.)*pow(vec3(max(sh,.0001)),vec3(.86,.98,1.02)); }
  o+=C*dd*dif*(1.-F); float s=sqrt(max(0.,1.-nh*nh)); o+=C*sh*l*uSheen*4.222*pow(s+1e-4,2.222)/(2.*PI)/(4.*(l+nv-l*nv)+.02)*sqrt(col)*2.2; }
 if(uPlace>.5) for(int i=0;i<4;i++){ vec3 q=uLamp[i].xyz-vP; float d2=dot(q,q),fall=1./(d2+uLamp[i].w*uLamp[i].w+.006); if(fall*max(uLampC[i].r,uLampC[i].b)*uExpo<.004) continue; fall*=lampLit(vP,G,uLamp[i],float(i)); vec3 L=q*inversesqrt(d2+1e-6),H=normalize(L+V); float nl=dot(N,L),l=max(nl,0.),vh=max(dot(V,H),0.); vec3 F=f0+(1.-f0)*pow(1.-vh,5.),wr=uSkin>.5?vec3(.25,.10,.05):vec3(0.); LAMP+=uLampC[i]*fall*(dif*(1.-F)*max(vec3(0.),(vec3(nl)+wr)/((1.+wr)*(1.+wr)))+l*min(D(max(dot(N,H),0.),max(a,.05))*Vis(l,nv,max(a,.05)),6.)*F*PI*.32+l*uSheen*dif*.4); }
 vec3 R=reflect(-V,N); float hz=min(1.,1.+dot(R,G)); o+=dif*around(N)*ao*(uSkin>.5?vec3(1.10,.98,.95):vec3(1.))+room(R,r)*envF(f0,r,nv)*mix(ao,1.,m*.5)*hz*hz+uSheen*sqrt(col)*pow(1.-nv,3.)*.5*around(N)*ao+col*uEmit;
 gl_FragColor=vec4(film(o)+uGlow*vec3(.12,.12,.16),uAlpha); }`;
  const HAIR = HEAD + `uniform sampler2D uC; uniform vec3 uTint; uniform float uRoughK,uCards;
float g(float B,float t){ return exp(-.5*t*t/(B*B))/(2.5066*B); } float Fr(float c){ return .0465+.9535*pow(1.-clamp(c,0.,1.),5.); }
vec3 strand(vec3 T,vec3 L,vec3 V,vec3 C,float rough,float back){ float VL=dot(V,L),sL=clamp(dot(T,L),-1.,1.),sV=clamp(dot(T,V),-1.,1.),cD=max(cos(.5*abs(asin(sV)-asin(sL))),.05); vec3 Lp=L-sL*T,Vp=V-sV*T; float cP=dot(Lp,Vp)*inversesqrt(dot(Lp,Lp)*dot(Vp,Vp)+1e-4),cH=sqrt(clamp(.5+.5*cP,0.,1.)),np=1.19/cD+.36*cD; vec3 B=rough*rough*vec3(1.,.5,2.)+.02,S=vec3(0.);
 float A=.035,sa=-.06994,ca=.99755,sh=2.*sa*(ca*cH*sqrt(1.-sV*sV)+sa*sV); S+=g(B.x*1.414*max(cH,.1),sL+sV-sh)*.25*cH*Fr(sqrt(clamp(.5+.5*VL,0.,1.)))*mix(1.,back,clamp(-VL,0.,1.));
 float a=1./np,h=cH*(1.+a*(.6-.8*cP)),f=Fr(cD*sqrt(clamp(1.-h*h,0.,1.))); S+=g(B.y,sL+sV-A)*exp(-3.65*cP-3.98)*(1.-f)*(1.-f)*pow(C,vec3(.5*sqrt(max(0.,1.-h*h*a*a))/cD))*back;
 f=Fr(cD*.5); S+=g(B.z,sL+sV-4.*A)*exp(17.*cP-16.78)*(1.-f)*(1.-f)*f*pow(C,vec3(.8/cD)); return max(S,0.); }
vec3 scatter(vec3 T,vec3 N,vec3 L,vec3 V,vec3 C,float sh){ float k=1.-abs(dot(T,L)); vec3 F=normalize(normalize(V-T*dot(V,T))*.4+N*.6); float d=mix(clamp((dot(F,L)+1.)/4.,0.,1.),k,.33)/PI,lum=max(dot(C,vec3(.3,.59,.11)),1e-4); return sqrt(C)*d*pow(C/lum,vec3(.35-.25*sh))*.85; }
void main(){ float lay=uCards>.5?floor(vUv.x):11.; vec2 u=uCards>.5?vUv:vec2(fract(vUv.x*6.)*.11+.0075,vUv.y); vec4 t=texture2D(uC,u); float al=1.; if(uCards>.5){ vec2 d=vec2(length(dFdx(vUv)*vec2(1024.)),length(dFdy(vUv)*vec2(1024.))); float a=t.a*(1.+.22*max(0.,log2(max(d.x,d.y)))); al=clamp((a-.33)/max(fwidth(a),.08)+.5,0.,1.); if(al<.06) discard; }
 vec3 V=normalize(uCam-vP),N=normalize(vN),T=normalize(vT+1e-6); if(dot(N,V)<0.) N=-N; N=normalize(N-T*dot(N,T)*.9); float id=t.r,rid=fract(floor(lay/4.)*.37+.13); vec3 bt=normalize(cross(N,T)); T=normalize(T+N*(id-.5)*.16+bt*(fract(id*7.3)-.5)*.10);
 vec3 tip=min(uTint*.86,vec3(.9)),C=mix(tip*vec3(.50,.43,.41),tip,smoothstep(0.,.7,uCards>.5?vUv.y:.55)); C*=mix(.68,1.36,fract(id*3.7+rid)); C=mix(C,C*vec3(1.25,1.02,.72),step(.86,fract(id*5.1+rid*3.))*.8);
 float occ=mix(.30,1.,t.g)*(.45+.55*mod(lay,4.)/3.); if(uCards>.5) occ*=mix(.72,1.,smoothstep(0.,.08,vUv.y)); vec3 o=vec3(0.); float rough=clamp(.30*uRoughK,.16,.6);
 for(int i=0;i<2;i++){ vec3 L=i==0?uKey:uFill,K=i==0?KEYC:FILLC; float nl=dot(N,L),sh=i==0?exp(-thickness(vP+N*.0012)*73.):.8; sh*=smoothstep(-.55,.60,nl); o+=K*PI*(strand(T,L,V,C,rough,sh*.8)*sh*1.7+scatter(T,N,L,V,C,sh)*mix(.20,1.,sh))*occ; }
 if(uPlace>.5) for(int i=0;i<4;i++){ vec3 q=uLamp[i].xyz-vP; float d2=dot(q,q); vec3 L=q*inversesqrt(d2+1e-6); float sh=smoothstep(-.45,.7,dot(N,L)); LAMP+=lampLit(vP,N,uLamp[i],float(i))*uLampC[i]/(d2+uLamp[i].w*uLamp[i].w+.02)*PI*(strand(T,L,V,C,max(rough,.3),sh*.5)*.5+scatter(T,N,L,V,C,sh))*occ*sh; }
 vec3 R=reflect(-V,N),Re=normalize(R-T*dot(R,T)*.75); o+=room(Re,.55)*(.022+.16*C)*occ*occ+around(N)*sqrt(C)*C*1.5*occ; gl_FragColor=vec4(film(o)+uGlow*vec3(.12,.12,.16),uAlpha*al); }`;
  const SKY = HEAD.replace('#extension GL_OES_standard_derivatives : enable\n', '') + `uniform vec3 uRight,uUp,uFwd; uniform float uStars,uCloud; varying vec2 vQ;
float h2(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); } float nz(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1.,0.)),f.x),mix(h2(i+vec2(0.,1.)),h2(i+1.),f.x),f.y); }
float puff(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*nz(p); p=p*2.03+17.; a*=.5; } return s; }
void main(){ vec3 d=normalize(uFwd+uRight*vQ.x+uUp*vQ.y); vec3 c=heaven(d,0.); float s=dot(d,uDisc),up=smoothstep(0.,.04,d.y);
 if(d.y>.01){ vec2 q=d.xz/(d.y+.12); float n=puff(q*.9+3.),w=smoothstep(.62-uCloud*.42,.95-uCloud*.25,n)*smoothstep(.01,.16,d.y); c=mix(c,(uHor*.55+uTop*.35+KEYC*.10+uSunG*pow(max(s,0.),5.)*2.)*(1.15-.35*n),w*.75*(1.-uCloud*.35)); c+=uDiscC*(smoothstep(.99985,.99995,s)+.10*exp((s-1.)*1400.))*(1.-w*.8)*up;
  vec2 g=vec2(atan(d.x,d.z)*70.,asin(d.y)*90.),id=floor(g); float k=h2(id),r=length(fract(g)-.5-.3*(vec2(h2(id+7.),h2(id+13.))-.5)); c+=uStars*step(.965,k)*smoothstep(.16,.02,r)*(.03+.16*fract(k*91.))*(1.-w)*smoothstep(.03,.3,d.y); }
 float n=rnd(gl_FragCoord.xy)-.5; gl_FragColor=vec4(hued(c*uExpo)+n/255.,1.); }`;
  const SKYV = `attribute vec3 aPos; varying vec2 vQ; uniform vec2 uTan; varying vec3 vP,vN,vR,vRN,vT; varying vec2 vUv; varying float vFlip; void main(){ vQ=aPos.xy*uTan; vP=vN=vR=vRN=vT=vec3(0.); vUv=vec2(0.); vFlip=1.; gl_Position=vec4(aPos.xy,.99999,1.); }`;
  const DEPTH = `precision highp float; varying vec2 vUv; uniform sampler2D uC; uniform float uCut; void main(){ if(uCut>0.&&texture2D(uC,vUv).a<uCut) discard; vec4 e=fract(min(gl_FragCoord.z,.99999)*vec4(1.,255.,65025.,16581375.)); gl_FragColor=e-e.yzww*vec4(1./255.,1./255.,1./255.,0.); }`;
  const DEPTHV = `attribute vec3 aPos; attribute vec2 aUv; varying vec2 vUv; uniform mat4 uMVP; void main(){ vUv=aUv; gl_Position=uMVP*vec4(aPos,1.); }`;
  // Distance from a lamp, one side of its cube at a time. What sits inside the flame itself throws no shadow.
  const LAMPV = `attribute vec3 aPos; attribute vec2 aUv; varying vec2 vUv; varying vec3 vD; uniform mat4 uModel; uniform vec3 uAt,uU,uV,uM; void main(){ vUv=aUv; vD=(uModel*vec4(aPos,1.)).xyz-uAt; float m=dot(vD,uM); gl_Position=vec4(dot(vD,uU),dot(vD,uV),(m*12.02-.48)/11.98,m); }`;
  const LAMPF = `precision highp float; varying vec2 vUv; varying vec3 vD; uniform sampler2D uC; uniform float uCut,uSkip; void main(){ if(uCut>0.&&texture2D(uC,vUv).a<uCut) discard; float r=length(vD); if(r<uSkip) discard; vec4 e=fract(min(r/12.,.99999)*vec4(1.,255.,65025.,16581375.)); gl_FragColor=e-e.yzww*vec4(1./255.,1./255.,1./255.,0.); }`;
  const SIDES = [[[1,0,0],[0,0,1],[0,1,0]], [[-1,0,0],[0,0,1],[0,1,0]], [[0,1,0],[1,0,0],[0,0,1]], [[0,-1,0],[1,0,0],[0,0,1]], [[0,0,1],[1,0,0],[0,1,0]], [[0,0,-1],[1,0,0],[0,1,0]]], TILE = 512;
  const KEY = [-0.5751, 0.6864, 0.4452], FILL = [0.9514, 0.2643, -0.1586], SHADOW = 2048;

  /* Direction of the strand at every point: where v grows along the surface. verts has 8 numbers per point (place, normal, uv). */
  function strandDirection(verts, idx, out) { const n = verts.length / 8, t = out && out.length === n * 3 ? out.fill(0) : new Float32Array(n * 3);
    for (let i = 0; i < idx.length; i += 3) { const a = idx[i] * 8, b = idx[i+1] * 8, c = idx[i+2] * 8, u1 = verts[b+6] - verts[a+6], v1 = verts[b+7] - verts[a+7], u2 = verts[c+6] - verts[a+6], v2 = verts[c+7] - verts[a+7], r = u1*v2 - u2*v1, s = r < 0 ? -1 : 1; for (let k = 0; k < 3; k++) { const d = ((verts[c+k] - verts[a+k]) * u1 - (verts[b+k] - verts[a+k]) * u2) * s; t[idx[i]*3+k] += d; t[idx[i+1]*3+k] += d; t[idx[i+2]*3+k] += d; } }
    for (let i = 0; i < n; i++) { const l = Math.hypot(t[i*3], t[i*3+1], t[i*3+2]); if (l > 1e-20) for (let k = 0; k < 3; k++) t[i*3+k] /= l; else t[i*3+1] = -1; } return t; }

  function create(gl, maps, later) {
    const hp = gl.getShaderPrecisionFormat(gl.FRAGMENT_SHADER, gl.HIGH_FLOAT); if (!hp || !hp.precision || !gl.getExtension('OES_standard_derivatives')) return null;
    const AT = ['aPos', 'aNrm', 'aUv', 'aRest', 'aRestN', 'aT'], aniso = gl.getExtension('EXT_texture_filter_anisotropic'), texs = new Map(); let error = '';
    const program = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) error = gl.getShaderInfoLog(o) || 'shader'; gl.attachShader(p, o); } AT.forEach((n, i) => gl.bindAttribLocation(p, i, n)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) error = error || gl.getProgramInfoLog(p) || 'link'; const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); } return { p, u }; };
    const P = { surface: program(VERT, SURFACE), hair: program(VERT, HAIR), depth: program(DEPTHV, DEPTH), sky: program(SKYV, SKY), lamp: program(LAMPV, LAMPF) }; if (error) { console.warn('Real surfaces are off:', error); return null; }
    const texture = (key, w, h, px) => { if (texs.has(key)) return texs.get(key); const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, px); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT))); texs.set(key, t); return t; };
    const atlas = () => { const s = maps.strands(); return texture('strands', s.width, s.height, s.pixels); };
    const fbo = gl.createFramebuffer(), sh = gl.createTexture(), rb = gl.createRenderbuffer(); gl.bindTexture(gl.TEXTURE_2D, sh); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, SHADOW, SHADOW, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindRenderbuffer(gl.RENDERBUFFER, rb); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, SHADOW, SHADOW); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, sh, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, rb); const whole = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE; gl.bindFramebuffer(gl.FRAMEBUFFER, null); if (!whole) return null;
    let lampRoom = null; // made the first time a lamp is lit
    const lampTarget = () => { if (lampRoom) return lampRoom; const w = TILE * 3, h = TILE * 4, tx = gl.createTexture(), r = gl.createRenderbuffer(), f = gl.createFramebuffer(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tx); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
      gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, w, h); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); return lampRoom = { tx, f, w, h }; };
    /* Where a part is in the world, as a box; a few points are enough, with a little room added. */
    const boxOf = d => { const v = d.verts, M = d.model, n = v.length / 8, step = Math.max(1, Math.floor(n / 300)), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < n; i += step) for (let k = 0; k < 3; k++) { const q = M[k] * v[i*8] + M[4+k] * v[i*8+1] + M[8+k] * v[i*8+2] + M[12+k]; if (q < lo[k]) lo[k] = q; if (q > hi[k]) hi[k] = q; } const pad = step > 1 ? .05 * Math.hypot(...hi.map((q, k) => q - lo[k])) : 0; return { lo: lo.map(q => q - pad), hi: hi.map(q => q + pad) }; };
    function lampShadows(draws) { const list = F.lamps.slice(0, 2); if (!list.length) return; const T = lampTarget(), { p, u } = P.lamp; gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, null); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, null);
      gl.bindFramebuffer(gl.FRAMEBUFFER, T.f); gl.viewport(0, 0, T.w, T.h); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(p); gl.uniform1i(u.uC, 0); const all = draws.filter(d => api.takes(d.obj)).map(d => ({ d, b: boxOf(d) }));
      list.forEach((l, row) => { const reach = Math.min(11, Math.sqrt(Math.max(...l.light) * F.place.exposure / .004)), near = all.filter(({ b }) => Math.hypot(...l.at.map((v, k) => Math.max(b.lo[k] - v, 0, v - b.hi[k]))) < reach); gl.uniform3fv(u.uAt, l.at.map((v, k) => v + [.0013, .0017, .0019][k])); /* a corner exactly level with the lamp is cut wrongly by some drivers */ gl.uniform1f(u.uSkip, l.size * 1.1);
        SIDES.forEach(([m, U, V], s) => { const axis = m.findIndex(Boolean), neg = s % 2; gl.viewport(axis * TILE, (neg + row * 2) * TILE, TILE, TILE); gl.uniform3fv(u.uM, m); gl.uniform3fv(u.uU, U); gl.uniform3fv(u.uV, V);
          for (const { d, b } of near) { const deep = neg ? l.at[axis] - b.lo[axis] : b.hi[axis] - l.at[axis]; if (deep <= 0 || [0, 1, 2].some(k => k !== axis && (b.lo[k] - l.at[k] > deep || l.at[k] - b.hi[k] > deep))) continue; const c = api.cut(d); gl.uniform1f(u.uCut, c ? c.at : 0); if (c) gl.bindTexture(gl.TEXTURE_2D, c.tex);
            attrib(0, d.g.vbo, 3, 32, 0); attrib(2, d.g.vbo, 2, 32, 24); gl.uniformMatrix4fv(u.uModel, false, d.model); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, d.g.ibo); gl.drawElements(gl.TRIANGLES, d.g.idx.length, d.g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0); } }); }); }
    const waiting = new Set(); let F = null, skyBuf = null;
    // A map takes up to a second to make, so while someone is working it is made between frames and the part shows plain until then.
    const mapOf = (name, now) => { if (now || maps.has(name)) return maps.get(name); if (!waiting.has(name)) { waiting.add(name); setTimeout(() => { maps.get(name); waiting.delete(name); later(); }, 30); } return maps.get('plain'); };
    const attrib = (i, buf, n, stride, off) => { gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, stride, off); };
    const isHair = o => o.material === 'hair';
    const api = {
      takes: o => o.material !== 'energy' && !((o.emissive || 0) >= 0.5),
      dir: turn => { const c = Math.cos(turn || 0), s = Math.sin(turn || 0), r = d => [d[0]*c + d[2]*s, d[1], -d[0]*s + d[2]*c]; return { key: r(KEY), fill: r(FILL) }; },
      /* draws: [{ obj, g, model, flip, skinned, paint }], one per drawn part and mirror side. */
      frame({ eye, center, dist, turn, draws, now, math, place, lamps }) {
        const own = this.dir(turn), key = place ? place.keyDir : own.key, fill = own.fill, half = Math.min(60, Math.max(0.25, dist * 0.8)), deep = Math.max(half * 2.5, 8), from = center.map((v, k) => v + key[k] * deep), vp = math.mul(math.ortho(half, 1, 0.01, deep * 2), math.look(from, center, [0, 1, 0]));
        F = { eye, key, fill, vp, wide: half * 2, deep: deep * 2 - 0.01, turn: [Math.cos(turn || 0), Math.sin(turn || 0)], now, place, lamps: place && lamps || [] };
        for (const unit of [5, 0]) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, null); } // never read the shadow picture while drawing it
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo); gl.viewport(0, 0, SHADOW, SHADOW); gl.disable(gl.BLEND); gl.enable(gl.DEPTH_TEST); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.useProgram(P.depth.p); gl.uniform1i(P.depth.u.uC, 0); gl.activeTexture(gl.TEXTURE0); for (const i of [1, 3, 4, 5]) gl.disableVertexAttribArray(i);
        for (const d of draws) { if (!this.takes(d.obj)) continue; const cut = d.obj.strands ? 0.4 : d.paint && d.paint.own ? 0.12 : 0; gl.uniform1f(P.depth.u.uCut, cut); if (cut) gl.bindTexture(gl.TEXTURE_2D, d.obj.strands ? atlas() : d.paint.tex); attrib(0, d.g.vbo, 3, 32, 0); attrib(2, d.g.vbo, 2, 32, 24); gl.uniformMatrix4fv(P.depth.u.uMVP, false, math.mul(vp, d.model)); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, d.g.ibo); gl.drawElements(gl.TRIANGLES, d.g.idx.length, d.g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0); }
        lampShadows(draws); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      },
      /* Light and air of the place, or the photo studio. */
      air(u) { const p = F.place, S = GDKLightMood.STUDIO, v = (n, a) => { if (u[n]) gl.uniform3fv(u[n], a); }, f = (n, a) => { if (u[n]) gl.uniform1f(u[n], a); }, no = [0, 0, 0];
        f('uPlace', p ? 1 : 0); v('KEYC', p ? p.key : S.key); v('FILLC', p ? no : S.fill); v('uTop', p ? p.top : no); v('uHor', p ? p.horizon : no); v('uGnd', p ? p.ground : no); v('uSunG', p ? p.glow : no); v('uDisc', p ? p.discDir : [0, 1, 0]); v('uDiscC', p ? p.disc : no); f('uFogK', p ? p.fog : 0); f('uAmb', p ? p.ambient : 1); f('uExpo', p ? p.exposure : 1); f('uSoft', p ? p.soft : 1);
        const at = new Float32Array(16), c = new Float32Array(12); F.lamps.slice(0, 4).forEach((l, i) => { at.set([...l.at, l.size], i * 4); c.set(l.light, i * 3); }); if (u['uLamp[0]']) gl.uniform4fv(u['uLamp[0]'], at); if (u['uLampC[0]']) gl.uniform3fv(u['uLampC[0]'], c); },
      /* The sky behind everything. tan: half the width and height of the view at distance 1, or null for a flat projection. */
      sky({ right, up, fwd, tan }) { if (!F.place) return; const { p, u } = P.sky; if (!skyBuf) { skyBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, skyBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), gl.STATIC_DRAW); }
        gl.useProgram(p); gl.disable(gl.DEPTH_TEST); attrib(0, skyBuf, 3, 0, 0); for (const i of [1, 2, 3, 4, 5]) gl.disableVertexAttribArray(i); this.air(u); gl.uniform3fv(u.uRight, right); gl.uniform3fv(u.uUp, up); gl.uniform3fv(u.uFwd, fwd); gl.uniform2fv(u.uTan, tan); gl.uniform1f(u.uStars, F.place.stars); gl.uniform1f(u.uCloud, F.place.cloud); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.enable(gl.DEPTH_TEST); for (const i of [0, 1, 2]) gl.enableVertexAttribArray(i); },
      cut: d => d.obj.strands ? { tex: atlas(), at: .4 } : d.paint && d.paint.own ? { tex: d.paint.tex, at: .12 } : null,
      /* Draws one part. Leaves only points 0 to 2 switched on, as the plain shader expects. */
      draw(d, mvp, tint, glow) {
        const o = d.obj, g = d.g, hair = isHair(o), { p, u } = hair ? P.hair : P.surface, size = d.skinned ? [1, 1, 1] : o.scale.map(v => Math.abs(v) || 1e-6); gl.useProgram(p);
        attrib(0, g.vbo, 3, 32, 0); attrib(1, g.vbo, 3, 32, 12); attrib(2, g.vbo, 2, 32, 24);
        if (d.skinned) { if (!g.restBuf || g.restKey !== g.bindKey) { g.restBuf = g.restBuf || gl.createBuffer(); g.restKey = g.bindKey; const n = g.bindPos.length / 3, a = new Float32Array(n * 6); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { a[i*6+k] = g.bindPos[i*3+k]; a[i*6+3+k] = g.bindNrm[i*3+k]; } gl.bindBuffer(gl.ARRAY_BUFFER, g.restBuf); gl.bufferData(gl.ARRAY_BUFFER, a, gl.STATIC_DRAW); } attrib(3, g.restBuf, 3, 24, 0); attrib(4, g.restBuf, 3, 24, 12); } else { attrib(3, g.vbo, 3, 32, 0); attrib(4, g.vbo, 3, 32, 12); }
        if (hair) { if (!g.dirBuf || g.dirFor !== d.verts) { g.dirBuf = g.dirBuf || gl.createBuffer(); g.dirFor = d.verts; g.dirs = strandDirection(d.verts, g.idx, g.dirs); gl.bindBuffer(gl.ARRAY_BUFFER, g.dirBuf); gl.bufferData(gl.ARRAY_BUFFER, g.dirs, gl.DYNAMIC_DRAW); } attrib(5, g.dirBuf, 3, 12, 0); } else { gl.disableVertexAttribArray(5); gl.vertexAttrib3f(5, 0, 1, 0); }
        const t = (unit, name, tx) => { if (!u[name]) return; gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tx); gl.uniform1i(u[name], unit); }, f = (n, v) => { if (u[n]) gl.uniform1f(u[n], v); }, v3 = (n, v) => { if (u[n]) gl.uniform3fv(u[n], v); };
        this.air(u); gl.uniformMatrix4fv(u.uMVP, false, mvp); gl.uniformMatrix4fv(u.uModel, false, d.model); gl.uniformMatrix4fv(u.uShadowM, false, F.vp); v3('uCam', F.eye); v3('uKey', F.key); v3('uFill', F.fill); v3('uSize', size); gl.uniform2fv(u.uTurn, F.turn); f('uWide', F.wide); f('uDeep', F.deep); f('uLampN', Math.min(2, F.lamps.length)); t(6, 'uLampS', F.lamps.length ? lampTarget().tx : texture('white', 1, 1, new Uint8Array([255, 255, 255, 255]))); f('uAlpha', 1); f('uGlow', glow); f('uFlipN', d.flip); t(5, 'uShadow', sh);
        const rgb = tint.map(maps.lin); v3('uTint', rgb);
        if (hair) { f('uGrain', 0); f('uCards', o.strands ? 1 : 0); f('uRoughK', (o.roughness ?? 0.55) / 0.55); t(1, 'uC', atlas()); if (o.strands) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); }
        else { const m = mapOf(o.material, F.now), L = m.look, plain = m.name === 'plain'; t(1, 'uC', texture(m.name + 'c', m.size, m.size, m.color)); t(2, 'uNm', texture(m.name + 'n', m.size, m.size, m.normal)); t(3, 'uO', texture(m.name + 'o', m.size, m.size, m.orm)); t(4, 'uPaint', d.paint ? d.paint.tex : texture('white', 1, 1, new Uint8Array([255, 255, 255, 255])));
          const k = o.material && !plain ? GDKRealWorld.MATERIALS[o.material] : null, metal = o.metallic ?? 0.2; v3('uMean', m.mean); f('uTile', m.tile * (o.grain || 1)); f('uBump', (L.bump || 0) * (o.relief ?? 1)); f('uF0', L.f0 || 0.04); f('uSheen', L.sheen || 0); f('uSkin', L.skin || 0); f('uPainted', d.paint ? (d.paint.own ? 1 : 3) : 0); f('uGrain', L.grain ? grainAxis(g, size) : 0); f('uEmit', o.emissive || 0);
          if (plain) { f('uRoughK', o.roughness ?? 0.55); if (u.uMetalK) gl.uniform1f(u.uMetalK, 0); plainMetal(o, metal, t); } else { f('uRoughK', (o.roughness ?? k.roughness) / k.roughness); f('uMetalK', k.metallic ? metal : 0); } }
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, g.ibo); gl.drawElements(gl.TRIANGLES, g.idx.length, g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
        if (hair && o.strands) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); for (const i of [3, 4, 5]) gl.disableVertexAttribArray(i); gl.activeTexture(gl.TEXTURE0);

        function plainMetal(ob, v) { if (v > 0.01) { t(3, 'uO', texture('metal', 1, 1, new Uint8Array([255, 255, 255, 255]))); f('uMetalK', v); } }
      },
      ready: names => { for (const n of names) maps.get(n); }
    };
    return api;
  }
  /* Grain runs along the longest side of the part: 0 = up, 1 = across, 2 = front to back. */
  function grainAxis(g, size) { const q = g.bindPos || g.pos; if (g.boxFor !== q) { const lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9]; for (let i = 0; i < q.length; i++) { lo[i%3] = Math.min(lo[i%3], q[i]); hi[i%3] = Math.max(hi[i%3], q[i]); } g.boxFor = q; g.box = hi.map((v, k) => v - lo[k]); } const [x, y, z] = g.box.map((v, k) => v * size[k]); return z > y * 1.5 && z >= x ? 2 : x > y * 1.5 ? 1 : 0; }
  return { create, strandDirection, grainAxis };
})();
if (typeof module !== 'undefined') module.exports = GDKSurfaceView;
