import * as T from 'three'

// Penanda radial pada lingkaran kompas. Anak panah menunjuk ke arah aliran.
export function panduan(scene:T.Scene){
 const penunjuk=new T.Group()
 scene.add(penunjuk)
 const biru=new T.MeshBasicMaterial({color:0x0867e9,transparent:true,opacity:.94,depthWrite:false,side:T.DoubleSide})
 const ring = new T.Mesh(new T.RingGeometry(2.27,2.43,48,1,Math.PI/2-.28,.56),biru)
 ring.rotation.x=Math.PI/2
 ring.position.y=.043
 penunjuk.add(ring)
 const shape=new T.Shape()
 shape.moveTo(0,-.16);shape.lineTo(.20,.086);shape.lineTo(.20,.18)
 shape.lineTo(0,-.028);shape.lineTo(-.20,.18);shape.lineTo(-.20,.086);shape.closePath()
 const chevron=new T.ShapeGeometry(shape)
 const marks=[1.92,1.5,1.08,-1.08,-1.5,-1.92].map(z=>{
  const t=new T.Mesh(chevron,biru.clone())
  t.rotation.x=Math.PI/2;t.position.set(0,.04,z);penunjuk.add(t)
  return t
 })
 let phase=0
 return (angle:number,dt:number,speed:number,enabled:boolean)=>{
  penunjuk.visible=enabled
  penunjuk.rotation.y=angle
  phase=(phase+dt*(1.8+.25*speed))%(2*Math.PI)
  marks.forEach((v,i)=>v.material.opacity=(i>2?.62:1)*(.58+.37*Math.cos(phase-i*1.3)))
 }
}
