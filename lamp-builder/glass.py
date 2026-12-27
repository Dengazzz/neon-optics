""""""
import json, re

GLSL = '''uniform vec3 uZen,uHaze,uSunC,uPaint;uniform vec4 uSkyP; // clouds, their drift, strength of the mirror, wet road
float hs(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*7.31);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
float band(float x,float a,float b,float w){return smoothstep(a-w,a+w,x)*(1.-smoothstep(b-w,b+w,x));}
vec3 town(vec3 c,float px){ // c: left, up, ahead; what a clean curved cover shows
 vec3 w=normalize(uWorld*c);float day=uDay*(1.-uCover*.85),up=max(w.z,0.);
 // sky
 vec2 q=w.xy/(up+.1);float cl=smoothstep(.62-.55*uSkyP.x,.98-.45*uSkyP.x,ns(q*1.1+uSkyP.y)*.62+ns(q*2.7-uSkyP.y)*.38);
 vec3 dsky=mix(mix(uHaze,uZen,smoothstep(0.,.55,up)),mix(vec3(1.),uHaze,.35)*(.75+.35*up),cl*smoothstep(.02,.14,up));
 vec3 nsky=mix(vec3(.060,.046,.040),vec3(.012,.015,.026),smoothstep(0.,.45,up));vec3 sky=mix(nsky,dsky*1.15,day);
 float sd=max(dot(w,uSun),0.);sky+=uSunC*day*(1.-cl*.8)*(26.*smoothstep(.99955-px*.02,.99985,sd)+1.6*pow(sd,260.)+.35*pow(sd,18.));
 // houses along both sides and across the street
 float tx=15./max(abs(w.x),1e-3),ty=27./max(abs(w.y),1e-3),t=min(tx,ty);bool sx=tx<ty;float along=sx?uPos.y+w.y*t:uPos.x+w.x*t,high=.65+w.z*t,row=sx?sign(w.x)*3.:sign(w.y)*7.,fp=px*t+.004*t;
 float id=floor(along/13.),h0=hs(vec2(id,row)),H=h0>.86?2.2:6.+19.*h0*h0+4.*hs(vec2(id,row+20.)),x=along-id*13.,wall=smoothstep(fp,-fp,high-H);
 vec2 g=vec2(along/2.17,high/3.1),gi=floor(g),gf=g-gi;float wk=smoothstep(.75,.25,fp/2.),win=mix(.42,band(gf.x,.18,.82,fp/2.2)*band(gf.y,.24,.80,fp/3.1),wk)*step(3.6,high),lit=mix(.34,step(.64,hs(gi+row*31.)),wk);
 vec3 wc=mix(vec3(1.,.70,.38),vec3(.72,.86,1.),step(.62,hs(gi.yx+row*7.)));float shop=band(high,.5,3.2,.12+fp)*band(x,1.,12.,.2+fp);vec3 sc=.5+.5*cos(6.2832*(hs(vec2(id,row+3.))+vec3(0.,.33,.67)));
 vec3 nw=vec3(.016,.014,.016)+wc*win*lit*1.15+mix(vec3(1.,.80,.55),sc,.45)*shop*1.3+sc*3.2*band(high,3.7,4.25,.05+fp)*band(x,2.5,2.5+7.*h0,.2+fp);
 float sunny=max(dot(sx?vec3(-sign(w.x),0.,0.):vec3(0.,-sign(w.y),0.),uSun),0.);vec3 dw=mix(vec3(.36,.33,.30),vec3(.50,.46,.40),hs(vec2(id,row+9.)))*(uHaze*.62+uSunC*sunny*1.1);dw=mix(dw,uZen*.30+vec3(.02),win*.85);dw=mix(dw,dw*.45,shop);
 vec3 house=mix(nw,dw,day);house=mix(sky,house,exp(-t*.006));vec3 r=mix(sky,house,wall);
 // road with lane marks, darker towards the car, its own bumper colour right under the lamp
 if(w.z<.0){float gt=.65/max(-w.z,.004);if(gt<t){float lat=c.x/max(-c.y,.004)*.65,run=dot(uPos,normalize(uWorld[2].xy+1e-5))+c.z/max(-c.y,.004)*.65,fg=px*gt+.004*gt;
  float mark=(1.-smoothstep(.06,.06+fg,abs(abs(lat)-1.9)))*band(fract(run/7.),.1,.55,fg/7.)/(1.+fg*4.);vec3 road=mix(vec3(.022,.020,.020)+nsky*.45+vec3(.10,.075,.05)*exp(-pow(length(fract((uPos+w.xy*gt)/20.+.5)-.5)*4.2,2.)),vec3(.13,.13,.135)*(uHaze+uSunC*max(uSun.z,0.)),day);road+=mark*mix(vec3(.10,.095,.085),vec3(.50),day);
  road=mix(road,sky*.6+road*.5,uSkyP.w*.7);r=mix(road,r,smoothstep(4.,60.,gt)*.5);vec3 pn=uPaint*mix(vec3(.16,.15,.15),uHaze*.7+uSunC*.5,day);r=mix(r,pn,smoothstep(1.5,.70,gt)*.85);}}
 // street lamps keep their places overhead
 float uz=max(w.z,.03);vec2 hit=uPos+w.xy/uz*6.2,ce=floor(hit/20.+.5),cell=hit-ce*20.;float far=exp(-dot(w.xy,w.xy)/(uz*uz)*.020)*smoothstep(.05,.22,w.z),d=length(cell*vec2(1.,.55)),s=.42+px*7.;
 r+=mix(vec3(1.,.72,.42),vec3(.84,.92,1.),step(.5,fract(sin(dot(ce,vec2(12.99,78.23)))*437.5)))*far*(1.-day)*(30.*exp(-d*d/(s*s))+.9*exp(-d*1.1))/(1.+px*30.);
 for(int i=0;i<4;i++)if(uCar[i].w>0.){float a=max(dot(c,uCar[i].xyz),0.);r+=vec3(.92,.96,1.)*uCar[i].w*(1.6*pow(a,3000.)+.10*pow(a,90.));}
 return r;}
'''

JS = "      if (u.uZen) { const s9 = v.sky || {}, rgb = (a, d) => (Array.isArray(a) && a.length > 2 ? a : d).slice(0, 3).map((x) => Math.pow(clamp(Number(x) || 0, 0, 1.6), 2.2)); gl.uniform3fv(u.uZen, rgb(s9.zenith, [.22, .48, .85])); gl.uniform3fv(u.uHaze, rgb(s9.haze, [.68, .76, .86])); gl.uniform3fv(u.uSunC, rgb(s9.sunLight, [.95, .93, .88])); gl.uniform3fv(u.uPaint, rgb(paint9, [.3, .3, .32])); gl.uniform4f(u.uSkyP, clamp(Number(s9.clouds ?? .3) || 0, 0, 1), (Number(s9.cloudShift) || 0) * .5, clamp(cfg.mirror === undefined ? 1 : Number(cfg.mirror), 0, 3), clamp(Number(v.wet) || 0, 0, 1)); }\n"


def glass(s, swap):
    i = s.index('const GLASS = COMMON'); j = s.index('vec3 emi(', i); s = s[:j] + GLSL + s[j:]

    s = swap(s, " vec3 c=env(reflect(-v,n),.05)*f*(1.25+wet*1.5)*(uFrit>.5?mix(.55,.35,uDay):1.)+uColor*uDrl*.0012+vec3(.002)*ink;",
             " vec3 bulge=vec3(0.);if(uMs.x>1.&&uFrit>.5){vec2 tb=((vL*uLx).xy-uBox.xy)/uBox.z;tb=clamp((tb+uMs.z)/uMs.xy*2.-1.,-1.,1.);bulge=uAx*vec3(tb*vec2(.20,.26)+vec2(0.,.05),0.);} // a cover is always a little domed, the flat ones of the game too\n vec3 nw=normalize(n+bulge+vec3(sin(vL.y*21.+vL.x*8.),sin(vL.x*17.-vL.y*9.),0.)*.012),rr1=reflect(-v,nw);float gz=1.-max(dot(nw,v),0.),f2=mix(.062+.94*pow(gz,4.6),f,wet),px=min(length(fwidth(rr1)),.6);\n vec3 rr2=reflect(-v,normalize(nw+vec3(.030,-.022,.0))),mir=town(rr1,px+.004)*(1.+wet*.8);mir+=town(rr2,px+.05)*.35;\n vec3 c=mir*f2*uSkyP.z*(1.-.35*ink)+uColor*uDrl*.0012+vec3(.002)*ink;f=mix(f,f2,min(uSkyP.z,1.));")
    s = swap(s, "      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);", JS + "      if (u.uMap) { gl.activeTexture(gl.TEXTURE4);")
    s = swap(s, "    ride.f = mm(t.frontHeight);", "    if (m && Array.isArray(m.paint)) paint9 = m.paint;\n    ride.f = mm(t.frontHeight);")
    s = swap(s, "  const ride = { f: 0, r: 0 };", "  let paint9 = null; const ride = { f: 0, r: 0 };")
    m = re.search(r'(id="nfsu2-widget">)(.*?)(</script>)', s, re.S); M = json.loads(m[2]); at = next(i for i, x in enumerate(M['settings']) if x['key'] == 'coverGlow') + 1
    M['settings'].insert(at, {'key': 'mirror', 'label': 'Street reflected in the cover glass', 'group': 'Lamps', 'type': 'number', 'default': 1, 'min': 0, 'max': 3, 'step': 0.1, 'help': 'Sky, houses, street lamps and your paint sliding over the clear cover.'})
    return s[:m.start(2)] + '\n' + json.dumps(M, indent=2, ensure_ascii=False) + '\n' + s[m.end(2):]
