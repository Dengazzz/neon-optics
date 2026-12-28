""""""
CODE = {'graf': 69, 'titan': 82, 'alu': 83, 'grain': 84, 'anod': 85, 'flute': 86, 'piano': 38, 'black': 51, 'chrome': 40, 'carbon': 42}

LOFT = r'''      // ---- housings: any cross-section to any other, flat facets stay flat, round parts stay round ----
      for (const [R9, mats, cap, ao9, turn9] of RE.lf || []) { const rows = R9.map(([f, z, ref]) => { const m = f.length / 2; return Array.from({ length: m }, (_, i) => { const p = [f[i * 2], f[i * 2 + 1]], zz = Array.isArray(z) ? z[i] : z; return at(Q(p), ref < 0 ? read(T0, p[0], p[1]) - zz * u : lens[ref].t + zz * u); }); }), n = rows[0].length;
        for (let k = 0; k < rows.length - 1; k++) { if (mats[k] < 0) continue; const a = rows[k], b = rows[k + 1], N9 = a.map((p, i) => { const j = (i + 1) % n; let q = cross(sub(a[j], b[i]), sub(b[j], a[i])); if (Math.hypot(...q) < 1e-14) return F; q = unitVector(q); return dot(q, F) < 0 ? q.map((v) => -v) : q; }), run = [0]; for (let i = 0; i < n; i++) run.push(run[i] + Math.hypot(...sub(a[(i + 1) % n], a[i])) / u);
          const vn = (i, s) => { const o = N9[(i + s + n) % n]; return dot(o, N9[i]) > .955 ? unitVector(N9[i].map((v, e) => v + o[e])) : N9[i]; };
          for (let i = 0; i < n; i++) { const j = (i + 1) % n, na = vn(i, -1), nb = vn(i, 1), m = mats[k] + OWN; g.quad(g.add(a[i], na, run[i], ao9[k], m), g.add(a[j], nb, run[i + 1], ao9[k], m), g.add(b[j], nb, run[i + 1], ao9[k + 1], m), g.add(b[i], na, run[i], ao9[k + 1], m)); } }
        if (cap >= 0) { const l = rows[rows.length - 1], c = [0, 1, 2].map((e) => l.reduce((s, p) => s + p[e], 0) / n), nn = (() => { let q = unitVector(cross(sub(l[0], c), sub(l[n >> 2], c))); return dot(q, F) < 0 ? q.map((v) => -v) : q; })(), id = l.map((p) => g.add(p, nn, 0, ao9[rows.length - 1], cap + OWN)), mid = g.add(c, nn, 0, ao9[rows.length - 1], cap + OWN); for (let i = 0; i < n; i++) g.i.push(mid, id[i], id[(i + 1) % n]); } }
'''
MATS = r'''
  else if(m==82){float gr=sin(p.y*41.+sin(p.x*.9)*.6)*sin(p.y*27.3+1.7),kg=keep(fwidth(p.y)*6.);n=normalize(n+uAx*vec3(0.,gr*.035*kg,0.));alb=vec3(.050,.052,.057);f0=vec3(.50,.51,.545);rough=.36;alb*=mix(1.,.30,uDay);f0*=mix(1.,.42,uDay);} // satin titanium
  else if(m==83){alb=vec3(.016);f0=vec3(.80,.82,.86);rough=.15;f0*=mix(1.,.6,uDay);} // aluminium deposited in vacuum
  else if(m==84||m==86){vec2 gq=p*3.1;float kg=keep(fwidth(gq.x)*1.3);vec2 ig=floor(gq);float ha=fract(sin(dot(ig,vec2(12.99,78.23)))*437.5),hb=fract(ha*57.31);n=normalize(n+uAx*vec3((vec2(ha,hb)-.5)*.07*kg,0.));alb=vec3(.0085,.0088,.0095);f0=vec3(.036);rough=.50;
   if(m==86){float q=dot(p,uRib.xy)/uRib.z,kw=keep(fwidth(q)),x=fract(q)-.5;n=normalize(n+uAx*vec3(uRib.xy,0.)*x*1.5*kw);f0=vec3(.060);rough=.34;occ=mix(.7,1.-.8*smoothstep(.32,.5,abs(x)),kw);}} // moulded grain, the same with optics grooves
  else if(m==69){vec2 gq=p*3.4;float kg=keep(fwidth(gq.x)*1.3);vec2 ig=floor(gq);float ha=fract(sin(dot(ig,vec2(12.99,78.23)))*437.5),hb=fract(ha*57.31);n=normalize(n+uAx*vec3((vec2(ha,hb)-.5)*.05*kg,0.));alb=vec3(.034,.036,.041);f0=vec3(.115,.119,.130);rough=.52;} // dark satin graphite: soft shading, no mirror lines
  else if(m==85){alb=vec3(.050,.004,.003);f0=vec3(.62,.055,.035);rough=.24;} // coloured anodising
'''


BLADE = r'''  if(m>=87&&m<=90){ // flat light plates with a crisp outline: tail, brake, reverse, turn signal
   float d=max(vUv.y,0.),ww=fwidth(d)+.01,f=max(dot(n,v),0.),face=smoothstep(.35,.75,abs(dot(n,uAx[2]))),core=smoothstep(.22,.30+ww,d),fr=.045+.955*pow(1.-f,5.);
   vec3 tn=m==89?vec3(1.,.97,.92):m==90?vec3(1.,.27,.008):vec3(1.,.006,.012),idle=m==89?vec3(.040,.043,.048):m==90?vec3(.030,.0085,.0009):vec3(.026,.0010,.0018);
   float on=m==87?min(uDrl,1.3)*.62+uStop*.30:m==88?uDrl*.07+uStop*.85:m==89?uRev*1.15:uAmber*step(vUv.x,uFill+.001)*.80;
   col=idle*(1.+2.2*uDay)*mix(.30,1.,core)+env(reflect(-v,n),.05)*fr*1.1+mix(tn,vec3(1.,m==89?1.:tn.g+.008,m==89?1.:tn.b+.004),core*min(on,1.))*on*mix(.30,1.,core)*mix(.15,1.,face);o=vec4(col,1);return;}
'''

BLADE += r'''  if(m>=91&&m<=98){ // modern modules: micro-lens array, matrix cells, crystal, crisp signature line, edge-lit blades
   float d=max(vUv.y,0.),ww=fwidth(d)+.01,f=max(dot(n,v),0.),face=smoothstep(.35,.75,abs(dot(n,uAx[2]))),core=smoothstep(.20,.28+ww,d),fr=.045+.955*pow(1.-f,5.),eye=min(uEyes,1.4),dr=min(uDrl,1.3);
   bool red=m>=95&&m<=97;vec3 RD=vec3(1.,.006,.012);vec3 refl=env(reflect(-v,n),.05)*fr*1.1;
   if(m==91){vec2 q=p/1.25,h=vec2(1.,1.732),a=mod(q,h)-h*.5,b=mod(q-h*.5,h)-h*.5,c=dot(a,a)<dot(b,b)?a:b;float kd=keep(fwidth(q.x)*1.4),r=length(c),dome=smoothstep(.52,.36,r);vec3 nn=normalize(n+uAx*vec3(c*1.5*kd,0.));vec3 gl=env(reflect(-v,nn),.10)*vec3(.55,.62,.80);
    col=vec3(.006,.007,.010)*(1.+3.*uDay)+gl*(.16+.35*dome)*core+vec3(.88,.94,1.)*eye*core*mix(.42,mix(.10,.95,dome*(1.-r*.9)),kd)*mix(.1,1.,face);o=vec4(col,1);return;}
   if(m==92||m==97){float dome=smoothstep(.15,2.1,d),hot=smoothstep(.5,2.6,d);vec3 nn=normalize(n+uAx*vec3(dFdx(d)*0.,(.5-dome)*.5,0.));vec3 tn=red?RD:mix(uColor,vec3(1.),.55);float on=red?uDrl*.30+uStop*.75:eye*.80;vec3 idle=red?vec3(.030,.0012,.002):vec3(.020,.023,.028);
    col=idle*(1.+2.2*uDay)*mix(.35,1.3,dome)+env(reflect(-v,nn),.08)*(red?vec3(.30,.05,.05):vec3(.30,.33,.38))*dome+refl+tn*on*core*mix(.35,1.,hot)*mix(.15,1.,face);o=vec4(col,1);return;}
   if(m==93||m==96){vec2 q=p/3.4;float s1=q.x+q.y*.577,s2=q.x-q.y*.577;vec2 id=floor(vec2(s1,s2));vec2 fr2=fract(vec2(s1,s2));float tri=step(fr2.y,fr2.x);float h1=fract(sin(dot(id+tri*17.,vec2(12.99,78.23)))*437.5),h2=fract(h1*91.7);vec3 nn=normalize(n+uAx*vec3((vec2(h1,h2)-.5)*1.1,0.));
    float e=min(min(min(fr2.x,1.-fr2.x),min(fr2.y,1.-fr2.y)),abs(fr2.x-fr2.y)),kw=keep(fwidth(s1)*2.),seam=smoothstep(.0,.05+fwidth(s1),e);vec3 tn=red?RD:uColor;float on=red?uDrl*.36+uStop*.70:dr*.85;vec3 spec=env(reflect(-v,nn),.04)*(red?vec3(.55,.06,.06):vec3(.60,.64,.72));
    float sp=mix(.55,mix(.18,1.15,h1*h1),kw);col=(red?vec3(.020,.0008,.0012):vec3(.014,.016,.020))*(1.+2.*uDay)+spec*mix(.35,1.,seam)*(1.-.35*uDay)+tn*on*core*sp*mix(1.25,1.,seam)*mix(.15,1.,face)+refl;o=vec4(col,1);return;}
   if(m==94){vec3 tn=uColor;col=vec3(.030,.033,.038)*(1.+2.4*uDay)*mix(.35,1.,core)+refl+mix(tn,vec3(1.),core*.55*min(dr,1.))*dr*.95*mix(.30,1.,core)*mix(.15,1.,face);o=vec4(col,1);return;}
   if(m==95){float lip=smoothstep(1.15+ww,.85,d),deep=exp(-max(d-1.,0.)*.42);float on=uDrl*.75+uStop*.35;col=vec3(.012,.0005,.0009)*(1.+3.*uDay)+env(reflect(-v,n),.05)*(fr*1.2+.03)+RD*(on*(lip*.95+deep*.20)+uStop*.42*core)*mix(.25,1.,face);o=vec4(col,1);return;}
   vec3 bl=vec3(.03,.22,1.);col=vec3(.002,.005,.018)*(1.+3.*uDay)+refl+mix(bl,vec3(.45,.7,1.),core*.35)*(dr*.60)*mix(.3,1.,core)*mix(.15,1.,face);o=vec4(col,1);return;}
'''


def apply(s, swap):
    s = swap(s, 'aSilver: 68 }', 'aSilver: 68, aTitan: 82, aAlu: 83, aGrain: 84, aAnod: 85, aFlute: 86, aGraf: 69 }')
    s = swap(s, 'M.aFrost, M.aSilver], ZM', 'M.aFrost, M.aSilver, M.aTitan, M.aAlu, M.aGrain, M.aAnod, M.aFlute, M.aGraf], ZM')
    s = swap(s, '      // barrels: each stands on its own in the dark', LOFT + '      // barrels: each stands on its own in the dark')
    s = swap(s, "() => .9, { roll: .7, wall: 0, skirt: (r, top)", "() => .9, { roll: RE.ed ? 1.25 : .7, em: RE.pe && RE.pe[PLT.indexOf(o)] >= 0 ? RE.pe[PLT.indexOf(o)] : RE.ed ? MAT[o.mt === undefined || o.mt < 0 ? ZM[o.l] : o.mt] : M.aEdge, wall: 0, skirt: (r, top)")
    s = swap(s, "{ sk: o.sk }); band(i1", "{ sk: o.sk, body: RE.ed ? MAT[o.mt < 0 ? ZM[o.l] : o.mt] : MAT[1] }); band(i1")
    s = swap(s, "aoM, { roll: .7, wall: 7,", "aoM, { roll: .7, em: RE.ed ? RIB : M.aEdge, wall: 7,")
    s = swap(s, "aoF, { roll: 1.1, wall: 3.4,", "aoF, { roll: 1.1, em: RE.ed ? MAT[ZM[0]] : M.aEdge, wall: 3.4,")
    s = swap(s, "  else if(m==68){alb=", MATS[1:].rstrip().replace('\n  else if(m==82)', '  else if(m==82)') + "\n  else if(m==68){alb=")
    s = swap(s, '  if(m>=70&&m<=81){', BLADE + '  if(m>=70&&m<=81){')
    s = swap(s, 'if(own&&m!=41&&m!=68){f0*=', 'if(own&&m!=41&&m!=68&&m!=69&&m<82){f0*=')
    s = swap(s, '(m==40||m==68?strips(r,rough)*(m==68?.80:.55):', '(m==40||m==68||m==82||m==83||m==85?strips(r,rough)*(m==83?1.:m==68?.80:m==82?.85:.55):')
    s = swap(s, '(m==40||m==68?1.5:m==41', '(m==40||m==68||m==83?1.5:m==82?.9:m==41')
    s = swap(s, "let keep2 = 1, sum = 0, sw = 0;\n        for (const l of lens) {", "let keep2 = 1, sum = 0, sw = 0;\n        if (!RE.ed) for (const l of lens) {")
    s = swap(s, "on=max(uAmber,.12*step(.01,uEyes));}\n   if(role==1", "on=max(uAmber,.05*step(.01,uEyes));}\n   if(role==1")
    s = swap(s, 'if (code < 70) continue; const role = (code - 70) % 4,', 'if (code < 70 || code === 88 || code === 89 || code === 91 || code === 92 || code === 98) continue; const role = code === 87 || code >= 93 ? 0 : code === 90 ? 3 : (code - 70) % 4,')
    return s
