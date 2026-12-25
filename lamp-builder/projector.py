"""The projector lens in five layers of depth: bowl, source, step, meniscus glass, shroud. Measured in lens radii, zero at the clamp ring."""

PARTS = '''      { // the projector, from the depth to the glass: bowl, source, step, then the lens itself as a clear layer of its own
        const L9 = 200 * (i % 6 + 1), S9 = SEG(112), uv9 = 1 / (Ru * .865), turn9 = (pf, m, round, into = g) => into.lathe(c, F, pf.map(([r, z]) => [Ru * r, Ru * z]), m + L9, S9, round, uv9, tn), N9 = SEG(32), row = (n, fn) => Array.from({ length: n + 1 }, (_, k) => fn(k / n));
        turn9(row(N9, (q) => { const r = .845 - (.845 - .15) * q; return [r, -1.02 + .952 * r * r]; }), M.lBowl, true);
        turn9([[.17, -.985], [.17, -.955], [.155, -.94], [.135, -.94], [.12, -.965], [0, -.965]], M.lCore, false);
        turn9([[.845, -.34], [.80, -.325], [.785, -.31], [.785, -.265], [.80, -.25], [.845, -.235], [.875, -.215]], M.lStep, false);
        const D9 = g.dome = g.dome || new Mesh();
        turn9(row(N9, (q) => { const r = q * .85; return [r, -.262 + .05 * (1 - (r / .85) ** 2)]; }), M.lBack, true, D9); // rear face, slightly hollow: drawn before the front one
        turn9(row(N9, (q) => { const a = (1 - q) * Math.PI / 2 * .93; return [.862 * Math.sin(a) / Math.sin(Math.PI / 2 * .93), -.225 + .335 * (Math.cos(a) - Math.cos(Math.PI / 2 * .93))]; }), kind === M.low ? M.lLow : kind === M.high ? M.lHigh : M.lBi, true, D9);
      }
'''

# reflections of the long studio lights: an environment map for the glass, the bowl and the edges
GLSL_ENV = '''// two long studio lights: their stretched reflections give the glass its volume
float bar(vec3 c,vec3 d,vec3 a,vec2 s,float k){float t=dot(c,d);if(t<.05)return 0.;vec2 q=abs(vec2(dot(c,a),dot(c,cross(d,a)))/t)-s;float w=.012+k*.55;vec2 e=1.-smoothstep(vec2(-w),vec2(w),q);return e.x*e.y/(1.+k*6.);}
vec3 strips(vec3 c,float k){c.z=abs(c.z);vec3 d1=normalize(vec3(.10,.52,.80)),d2=normalize(vec3(-.55,-.10,.80));
 return (vec3(.90,.96,1.)*1.25*bar(c,d1,normalize(cross(vec3(.10,1.,0.),d1)),vec2(.62,.045),k)+vec3(1.,.93,.84)*.55*bar(c,d2,normalize(cross(vec3(1.,.25,0.),d2)),vec2(.42,.022),k))*(1.+2.2*uDay);}
void main(){'''

GLSL = ''' if(m>=58&&m<=64){ // ---- projector in five layers; lengths in lens radii, z=0 at the clamp ring ----
  vec4 L=li>=0?uLens[li]:vec4(0);float kindL=m==61?1.:m==62?2.:m==63?3.:L.w,on=min(kindL<.5?max(uLow,uHigh):kindL<1.5?uLow:kindL<2.5?uHigh:max(uLow,uHigh),2.);bool cutOn=kindL>.5&&kindL<1.5||kindL>2.5&&uHigh<.01;
  vec3 tone=kindL>1.5&&uHigh>2.?mix(uFlash,vec3(1),.35):vec3(.93,.97,1.);float dem=0.;if(li>=0&&uGlow[li].w>.5){tone=uGlow[li].rgb;if(uGlow[li].w>1.5)dem=step(.01,uEyes);}on=max(on,dem*.55);
  float f=max(dot(n,v),0.);vec2 p=vUv*.865;vec3 metal=vec3(.30,.315,.35);
  if(m==58){float r=length(p);vec3 rf=reflect(-v,n);col=vec3(.0025)+(env(rf,.25)*.85+strips(rf,.22)*.5)*metal*(.35+.65*smoothstep(.10,.80,r))+tone*min(on,1.)*metal*(.50*exp(-r*2.6)+.30*pow(max(dot(rf,normalize(uAx*vec3(-p,.55))),0.),5.));o=vec4(col,1);return;}
  if(m==59){float r=length(p);vec3 rf=reflect(-v,n);float chip=1.-smoothstep(.085,.10,max(abs(p.x)*.62,abs(p.y)));col=env(rf,.2)*metal*.5+mix(vec3(.004),vec3(.075,.055,.012),chip)*(1.+2.*uDay)+tone*min(on,1.)*(.08+.55*chip);o=vec4(col,1);return;}
  if(m==60){vec3 rf=reflect(-v,n);float flat0=abs(dot(n,uAx[2]));col=vec3(.003)+(env(rf,.14)+strips(rf,.10))*metal*mix(.30,1.5,smoothstep(.25,.75,flat0)*(1.-smoothstep(.93,.99,flat0)))+tone*min(on,1.)*(.05+.20*smoothstep(.2,.8,flat0));o=vec4(col,1);return;}
  float fr=.045+.955*pow(1.-f,5.);
  if(m==64){vec3 rf=reflect(-v,n);col=(env(rf,.08)*.35+strips(rf,.03)*.30)*fr*2.;o=vec4(col,.05);return;} // rear face: a second, weaker reflection that moves against the first
  // front face: the ray is bent into the glass and followed down to the bowl
  vec3 d0=refract(-v,n,1./1.55),d=normalize(d0*uAx*vec3(1.55,1.55,1.));float rr=min(dot(p,p)/.748,1.),z0=-.225+.335*sqrt(1.-.98*rr)*.96;d.z=min(d.z,-.15);
  float qa=.952*dot(d.xy,d.xy),qb=1.904*dot(p,d.xy)-d.z,qc=.952*dot(p,p)-1.02-z0,t=-2.*qc/(qb+sqrt(max(qb*qb-4.*qa*qc,0.)));vec3 h=vec3(p,z0)+d*t;float hr=length(h.xy);
  vec3 nb=normalize(vec3(-1.904*h.xy,1.)),rb=uAx*reflect(d,nb);vec3 deep=(env(rb,.25)*.9+strips(rb,.20)*.55)*metal*(.30+.70*smoothstep(.12,.7,hr));
  float w=fwidth(hr)+.012;deep=mix(deep,vec3(.0025)+env(rb,.3)*metal*.2,smoothstep(.785-w,.785+w,hr));deep+=metal*(.10+.9*env(rb,.3))*soft(hr,.80,.012+w)*.8; // the step, seen through the glass
  float chip=1.-smoothstep(.10,.13,max(abs(h.x)*.62,abs(h.y)));deep=mix(deep,vec3(.05,.040,.014)*(1.+2.*uDay),chip*.8)+metal*.16*soft(hr,.17,.012+w);
  // light: the edge and the chamfer are the brightest, the middle stays calm and never burns out
  vec2 q=-vUv*1.05+(d0*uAx).xy*.62;float cut=q.y+.05+.10*smoothstep(-.02,.10,q.x),cw=fwidth(cut)+.018,up=cutOn?smoothstep(-cw,cw,cut):1.,e=length(vUv);
  float o1=1.-exp(-on*.9);vec2 hp=h.xy-vec2(0.,-.10);float ray=.62+.38*sin(atan(hp.y,hp.x)*26.)*keep(fwidth(atan(hp.y,hp.x)*26.)/6.28)*smoothstep(.15,.45,length(hp)); // fine facets of the bowl carry the light
  vec3 cool=mix(tone,tone*vec3(.62,.80,1.08),smoothstep(.15,.8,e));
  vec3 lamp=cool*o1*(up*((.10+.95*exp(-dot(hp,hp)*11.)+.17*exp(-dot(hp,hp)*2.2))*ray+.42*pow(e,8.))+(1.-up)*(.018+.05*pow(e,6.)))+tone*o1*.60*soft(e,.955,.028);
  if(cutOn)lamp+=vec3(.12,.30,1.)*o1*.45*exp(-cut*cut/(cw*cw*2.+.0008))*exp(-q.x*q.x*2.);
  vec3 coat=mix(vec3(.42,.20,1.),vec3(.14,.45,1.),smoothstep(.35,.95,f)),rf=reflect(-v,n);
  vec3 clear=env(rf,.05)*(fr+coat*.10)+strips(rf,.02)*(.16+fr)+coat*.012*soft(e,.72,.16)*(1.+3.*uDay);
  float a=clamp(.66+.22*o1*up+fr*.4,0.,.96);col=deep*a+lamp+clear;o=vec4(col,a);return;}
'''


def lens(s, swap):
    """The old lens (an opaque ball with painted depth) is replaced by real layers."""
    s = swap(s, 'aSkC: 57 }', 'aSkC: 57, lBowl: 58, lCore: 59, lStep: 60, lLow: 61, lHigh: 62, lBi: 63, lBack: 64 }')
    a = s.index("      g.lathe(c, F, Array.from({ length: SEG(16) + 1 }, (_, k) => { const a = (1 - k / SEG(16)) * 1.12;"); b = s.index('\n', a) + 1; s = s[:a] + PARTS + s[b:]
    # clear lens glass: a mesh of its own, drawn after everything opaque and before the front glass of the lamp, writes no depth
    s = swap(s, 'f, g, rim, glass, hull,', 'f, g, rim, glass, dome: g.dome || new Mesh(), hull,')
    s = swap(s, "of ['g', 'rim', 'glass'])", "of ['g', 'rim', 'glass', 'dome'])", 2)
    s = swap(s, "gl.depthMask(false); use(G.glass); shown.gpu.glass.draw();\n    gl.disable(gl.BLEND)", "gl.depthMask(false); if (shown.gpu.dome) { use(G.solid); shown.gpu.dome.draw(); } use(G.glass); shown.gpu.glass.draw();\n    gl.disable(gl.BLEND)")
    i = s.index('const FS = COMMON'); j = s.index('void main(){', i); s = s[:j] + GLSL_ENV + s[j + len('void main(){'):]
    k = s.index(' if(m>=38){ // ---- aggressive lamps', j); s = s[:k] + GLSL + s[k:]
    return swap(s, "min(env(r,rough)*F*occ+lit(", "min((env(r,rough)+(m==40?strips(r,rough)*.55:vec3(0)))*F*occ+lit(")
