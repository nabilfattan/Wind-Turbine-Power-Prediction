import * as T from 'three'

// Visualisasi kualitatif. Jarak, kecepatan rambat dan pilinan adalah parameter
// grafis. Tidak dipakai untuk menghitung daya atau menyatakan hasil CFD.
export function buatAliran(parent: T.Group) {
  const pos: number[] = [],
    data: number[] = [],
    tri: number[] = []
  // Distribusi deterministik supaya pergantian tab tidak mengacak jalur.
  let seed = 9017
  function random() {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  function strip(
    mode: number,
    r: number,
    a: number,
    phase: number,
    weight: number,
    n: number,
  ) {
    const base = pos.length / 3
    for (let i = 0; i <= n; i++) {
      for (const side of [-1, 1]) {
        pos.push(i / n, side, mode)
        data.push(r, a, phase, weight)
      }
      const j = base + i * 2
      if (i < n) tri.push(j, j + 1, j + 2, j + 1, j + 3, j + 2)
    }
  }
  // Seeding melintasi luas piringan rotor. Jalur cadangan berada di luar sudu.
  for (let i = 0; i < 44; i++) {
    const r = Math.sqrt(0.19 + ((i + 0.5) / 44) * 8.4)
    strip(
      0,
      r,
      i * 2.39996323 + 0.11 * random(),
      random(),
      0.62 + 0.38 * random(),
      152,
    )
  }
  for (let i = 0; i < 78; i++) {
    strip(
      1,
      Math.sqrt(0.18 + random() * 8.8),
      random() * Math.PI * 2,
      random(),
      0.58 + random() * 0.42,
      26,
    )
  }
  for (let i = 0; i < 3; i++) strip(2, 3, (i * Math.PI * 2) / 3, 0, 1, 130)
  const g = new T.BufferGeometry()
  g.setIndex(tri)
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3))
  g.setAttribute('lane', new T.Float32BufferAttribute(data, 4))
  const u = {
    windHistory:{value:new Float32Array(32)},
    yaw:{value:0},aligned:{value:1},sub:{value:0},
    travel: { value: 0 },
    rot: { value: 0.51 },
    spin: { value: 0 },
    pitch: { value: 0.6 },
    size: { value: 0.015 },
    speed: { value: 0 },
    intensity: { value: 1 },
  }
  const mat = new T.ShaderMaterial({
    uniforms: u,
    side: T.DoubleSide,
    transparent: true,
    depthWrite: false,
    forceSinglePass: true,
    vertexShader: `
    attribute vec4 lane;
    uniform float windHistory[32],yaw,aligned,sub;
    vec3 turn(vec3 pt, float a){
      float c=cos(a), s=sin(a);
      return vec3(c*pt.x+s*pt.z,pt.y,c*pt.z-s*pt.x);
    }
    float directionAt(float d){
      float h=clamp(10.+d*.96-sub,0.,30.99);
      int i=int(h);
      return mix(windHistory[i],windHistory[i+1],fract(h));
    }
    uniform float travel,rot,spin,pitch,size,speed;
    varying vec4 tex;
    varying vec2 flags; varying vec2 screenUV;
    // d bertambah searah aliran; pusat poros pada z=0.765.
    vec3 flow(float d) {
      float r0=lane.x;
      float p=lane.y;
      float q=lane.z*6.283185;
      float downstream=max(0.,d);
      float cone=smoothstep(-1.,5.5,d);
      float influence=1.-smoothstep(2.64,3.26,r0);
      float wake=cone*spin*influence*aligned;
      float phi=p+spin*influence*.72*(1.-exp(-.39*downstream));
      float radial=r0*(.94+.06*smoothstep(-4.,.7,d)+.14*cone*spin);
      // Jalur membelok untuk menghindari hub.
      radial+=.23*exp(-d*d*.55)*(1.-smoothstep(.32,1.05,r0));
      float t=d-.63*travel;
      float drift=sin(.78*t+sin(p))+.36*sin(1.67*t+q);
      vec2 offset=vec2(cos(phi),sin(phi))*radial;
      offset+=vec2(.055*cos(t*.9+p),.063*drift);
      offset+=wake*vec2(.16*sin(1.74*t+q)+.064*cos(2.99*t+p),.125*cos(1.64*t+q)+.06*sin(2.92*t+q));
      // Jejak ujung bilah terbawa ke belakang mengikuti posisi sudu.
      if(position.z>1.5){
         float theta=p+rot+1.5708+pitch*downstream;
         vec2 tip=vec2(cos(theta),sin(theta))*(3.+.34*(1.-exp(-.44*downstream)));
         return turn(vec3(tip.x,tip.y*.997+.057,.765-.075*tip.y*exp(-downstream)),yaw)+turn(vec3(0.,0.,-d),directionAt(d));
      }
      return turn(vec3(offset.x,offset.y+.057,.765-d),directionAt(d));
    }
    void main(){
      float kind=position.z;
      float t=position.x;
      float d=mix(-10.,11.,t);
      float k=lane.z;
      float phase=travel*(.88+.19*lane.w+.035*sin(lane.y));
      if(kind>.5){
         float track=25.;
         float head=mod(lane.z*track+phase,track)-10.;
         float traveled=head-(1.-t)*(.35+.96*lane.w+.019*speed);
         d=traveled-max(0.,traveled)*(1.-1./(1.+.36*spin));
         if(kind>1.5)d=t*9.;
      }
      vec3 pt=flow(d);
      vec4 mv=modelViewMatrix*vec4(pt,1.);
      vec3 tangent=mat3(modelViewMatrix)*(flow(d+.022)-pt);
      vec2 normal=vec2(-tangent.y,tangent.x)/max(length(tangent.xy),.00001);
      float halfWidth=size*(kind<.5?2.7:(kind<1.5?2.65:5.4))*lane.w;
      mv.xy+=normal*position.y*halfWidth;
      gl_Position=projectionMatrix*mv;
      screenUV=gl_Position.xy/gl_Position.w;
      tex=vec4(position.y,d,k,lane.w);
      flags=vec2(kind,t);
    }`,
    fragmentShader: `
    uniform float travel,spin,intensity,aligned;
    varying vec4 tex; varying vec2 flags; varying vec2 screenUV;
    void main(){
      float d=tex.y, k=tex.z, w=tex.w;
      float mode=flags.x,t=flags.y;
      float width=tex.x*tex.x;
      float rear=smoothstep(.0,3.5,d);
      float fade=smoothstep(-9.9,-5.4,d)*(1.-smoothstep(4.,10.,d));
      fade*=1.-smoothstep(.78,1.03,max(abs(screenUV.x),abs(screenUV.y)));
      float crossfade=1.-.52*exp(-d*d*.54);
      float alpha=0.;
      vec3 color=mix(vec3(.025,.64,.88),vec3(.09,.41,.94),rear);
      if(mode<.5){
        float tail=fract((d+max(d,.0)*.36*spin-travel)*.19+k);
        float crest=smoothstep(.20,.95,tail)*(1.-smoothstep(.95,1.,tail));
        float ridge=exp(-width*16.);
        alpha=(.105+.33*crest)*(.87*ridge+.23*exp(-width*3.));
        color=mix(color,vec3(.08,.45,.96),k*.54);
      }else if(mode<1.5){
        float trail=smoothstep(.0,.94,t)*(1.-smoothstep(.94,1.,t));
        alpha=trail*(.73*exp(-width*7.)+.17*exp(-width*3.));
        color=mix(vec3(.02,.53,.95),vec3(.0,.32,.9),rear);
      }else{
        alpha=pow(aligned,5.)*spin*smoothstep(.0,.32,d)*(1.-smoothstep(.5,7.,d))*(.25*exp(-width*35.)+.115*exp(-width*4.));
        color=vec3(.055,.455,.98);
      }
      gl_FragColor=vec4(color,min(.94,alpha*fade*w*crossfade*intensity));
    }`,
  })
  const mesh = new T.Mesh(g, mat)
  mesh.frustumCulled = false
  parent.add(mesh)
  return {
    update(
      dt: number,
      v: number,
      rotation: number,
      rate: number,
      enabled: boolean,
      height: number,
      strength = .75,
      angles:Float32Array,
      heading:number,
      alignment:number,
      partial:number,
    ) {
      mesh.visible = enabled && v > 0 && strength > 0
      if (!mesh.visible) return
      const advection = 0.42 + v * 0.345
      u.travel.value += dt * advection
      u.windHistory.value.set(angles)
      u.yaw.value=heading
      u.aligned.value=alignment
      u.sub.value=partial
      u.rot.value = rotation
      u.spin.value = T.MathUtils.smoothstep(rate, 0, 0.45)
      u.pitch.value = Math.min(0.82, rate / (0.63 * advection))
      u.speed.value = v
      u.intensity.value = strength
      u.size.value = T.MathUtils.clamp(height, 0.009, 0.025)
    },
  }
}
