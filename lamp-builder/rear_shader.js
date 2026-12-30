const PANEL_FS = `#version 300 es
precision highp float;in vec3 vP,vN;in vec2 vUv;out vec4 o;uniform vec3 uEye;uniform vec4 uLit;uniform sampler2D uTex,uTex2;
void main(){vec3 a=texture(uTex,vUv).rgb,b=texture(uTex2,vUv).rgb,t=max(a,b),n=normalize(vN),v=normalize(uEye-vP);if(dot(n,v)<0.)n=-n;vec2 q=vUv*vec2(600.,125.)/2.6,w=fwidth(q),g=abs(fract(q)-.5)*2.;
 float d=1.-smoothstep(.25,.9,length(g)),k=mix(d*2.1,1.,smoothstep(.08,.26,max(w.x,w.y))),f=pow(1.-max(dot(n,v),0.),5.);vec3 r=reflect(-v,n);
 float sky=smoothstep(-.1,.7,r.y);vec3 c=vec3(.0055,.0022,.0026)+(.04+.6*f)*mix(vec3(.02,.021,.026),vec3(.42,.50,.62),uLit.z)*sky+vec3(.10,.10,.11)*(t.r*.5+t.b*.22)*(.12+uLit.z);
 vec2 p=uLit.xy,l=vec2(a.r*a.r,b.r*b.r)*p*p;c+=vec3(1.,.012,.016)*(dot(vec2(a.r,b.r),p)*2.4+dot(vec2(a.g,b.g),p)*k*.44+b.b*p.y*.07+uLit.w*k*.36*(1.-b.b*.5))+vec3(1.,.36,.28)*(l.x+l.y)*.24;o=vec4(c,1);}`;
