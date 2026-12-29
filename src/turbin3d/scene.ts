import {panduan} from './panah'
import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { buatAliran } from './aliran'
import { buildTurbine, foundation } from './model'

export type Kondisi = {
  kecepatan: number
  arah: number
  aliran: boolean
  jeda: boolean
  lebar: boolean
  intensitas?: number
}
const rotorRate = (v: number) =>
  v < 3 ? 0 : Math.min(1.54, 0.4 + 0.113 * (v - 3))
const radians = T.MathUtils.degToRad
const bearing = (a: number) => Math.PI - radians(a)
export function buatAdegan(
  canvas: HTMLCanvasElement,
  start: Kondisi,
  hilang: () => void,
) {
  const renderer = new T.WebGLRenderer({
    canvas,
    alpha: true,
    antialias: true,
    powerPreference: 'low-power',
  })
  const scene = new T.Scene()
  const camera = new T.OrthographicCamera(-5, 5, 4, -4, 0.1, 80)
  const controls = new OrbitControls(camera, canvas)
  controls.enablePan = false
  controls.enableDamping = true
  controls.dampingFactor = 0.12
  controls.rotateSpeed = 0.59
  controls.minZoom = 0.72
  controls.maxZoom = 3.5
  controls.minPolarAngle = .035
  controls.maxPolarAngle = Math.PI / 2 - 0.063
  const hemi = new T.HemisphereLight(0xf6fbff, 0x8aadd3, 1.21)
  const key = new T.DirectionalLight(0xfffcf4, 2.17)
  key.position.set(3, 7, -6)
  const edge = new T.DirectionalLight(0xc2e2ff, 1.04)
  edge.position.set(-4, 2, 3)
  scene.add(hemi, key, edge)
  const { head, rotor, windMeter } = buildTurbine(scene)
  const udara=new T.Group()
  udara.position.y=head.position.y
  scene.add(udara)
  const guide=panduan(scene)
  const flow=buatAliran(udara)
  let direction=bearing(start.arah)
  const angles=new Float32Array(32).fill(direction)
  let timing=0
  const gap=(a:number,b:number)=>Math.atan2(Math.sin(a-b),Math.cos(a-b))
  foundation(scene)
  let state = start,
    yaw = bearing(start.arah),
    omega = rotorRate(start.kecepatan)
  head.rotation.y = yaw
  let raf = 0,
    last = 0,
    visible = true,
    disposed = false,
    dirty = true
  function run() {
    if (!disposed && !document.hidden && visible && !raf)
      raf = requestAnimationFrame(frame)
  }
  function invalidate() {
    dirty = true
    run()
  }
  function updateView() {
    const angle = bearing(start.arah) + 0.68
    controls.target.set(0, 3.3, 0)
    camera.position.set(15 * Math.sin(angle), 7.12, 15 * Math.cos(angle))
    camera.zoom = 1
    camera.updateProjectionMatrix()
    controls.update()
    invalidate()
  }
  function atas(){
    controls.target.set(0,3.3,0)
    camera.position.set(0,18.3,.56)
    camera.zoom=1
    camera.updateProjectionMatrix()
    controls.update()
    invalidate()
  }
  function zoom(k: number) {
    camera.zoom = T.MathUtils.clamp(camera.zoom * k, 0.72, 3.5)
    camera.updateProjectionMatrix()
    invalidate()
  }
  function resize() {
    const w = canvas.clientWidth,
      h = canvas.clientHeight
    if (!w || !h) return
    const aspect = w / h,
      s = Math.max(4.13, 4.05 / aspect)
    camera.left = -s * aspect
    camera.right = s * aspect
    camera.top = s
    camera.bottom = -s
    camera.updateProjectionMatrix()
    renderer.setPixelRatio(
      Math.min(
        Math.max(1.55, window.devicePixelRatio || 1),
        2,
        Math.sqrt(3300000 / (w * h)),
      ),
    )
    renderer.setSize(w, h, false)
    invalidate()
  }
  function frame(now: number) {
    raf = 0
    if (!visible || document.hidden || disposed) return
    const dt = last ? Math.min(0.065, (now - last) / 1000) : 0.016
    last = now
    const to = bearing(state.arah)
    // Aliran bergerak melintasi bidang turbin lebih dahulu. Yaw merespons
    // arah di ketinggian rotor dengan laju terbatas dan mengikuti busur pendek.
    const delta=gap(to,direction)
    const moving=!state.jeda&&(Math.abs(delta)>.0001 || Math.abs(gap(to,yaw))>.0001)
    if(state.jeda){
      direction+=delta
      angles.fill(direction)
      yaw=direction
    }else{
      direction+=T.MathUtils.clamp(delta*(1-Math.exp(-10*dt)),-dt*6,dt*6)
      timing+=dt
      while(timing>=.033){
        angles.copyWithin(1,0,31)
        timing-=.033
      }
      angles[0]=direction
      const diff=gap(angles[10],yaw)
      yaw+=T.MathUtils.clamp(diff*(1-Math.exp(-3.75*dt)),-dt*1.07,dt*1.07)
    }
    head.rotation.y = yaw
    // Hanya ilustrasi. Jarak waktu antarframe dipakai agar putaran tidak bergantung FPS.
    const speed = state.kecepatan
    const align=Math.max(0,Math.cos(gap(angles[10],yaw)))
    const target = rotorRate(speed)*Math.sqrt(align)
    const wind = state.aliran && speed > 0 && state.intensitas !== 0
    const spinning = !state.jeda && (target > 0 || omega > 0.001 || wind)
    if (!state.jeda) {
      omega = T.MathUtils.damp(omega, target, 2.25, dt)
      rotor.rotation.z = (rotor.rotation.z - omega * dt) % (2 * Math.PI)
      windMeter.rotation.y =
        (windMeter.rotation.y + speed * 0.58 * dt) % (2 * Math.PI)
    }
    guide(direction,state.jeda?0:dt,speed,wind)
    flow.update(
      state.jeda ? 0 : dt,
      speed,
      rotor.rotation.z,
      omega,
      wind,
      (camera.top - camera.bottom) /
        Math.max(1, canvas.clientHeight) /
        Math.sqrt(camera.zoom),
      state.intensitas,
      angles,
      yaw,
      align,
      timing/.033,
    )
    controls.update()
    if (dirty || spinning || moving) {
      renderer.render(scene, camera)
      dirty = false
    }
    if (spinning || moving) run()
  }
  function update(next: Kondisi) {
    state = next
    controls.enableZoom = next.lebar
    invalidate()
  }
  const resizer = new ResizeObserver(resize)
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting
    last = 0
    if (visible) invalidate()
  })
  const change = () => {
    last = 0
    invalidate()
  }
  controls.addEventListener('change', invalidate)
  resizer.observe(canvas)
  observer.observe(canvas)
  document.addEventListener('visibilitychange', change)
  canvas.addEventListener('webglcontextlost', hilang)
  updateView()
  resize()
  update(start)
  function dispose() {
    disposed = true
    cancelAnimationFrame(raf)
    resizer.disconnect()
    observer.disconnect()
    document.removeEventListener('visibilitychange', change)
    canvas.removeEventListener('webglcontextlost', hilang)
    controls.removeEventListener('change', invalidate)
    controls.dispose()
    const materials = new Set<T.Material>(),
      geos = new Set<T.BufferGeometry>()
    scene.traverse((o) => {
      if (o instanceof T.Mesh || o instanceof T.Line || o instanceof T.Sprite) {
        if (!(o instanceof T.Sprite)) geos.add(o.geometry)
        for (const m of Array.isArray(o.material) ? o.material : [o.material])
          materials.add(m)
      }
    })
    geos.forEach((g) => g.dispose())
    materials.forEach((m) => {
      if ('map' in m && m.map instanceof T.Texture) m.map.dispose()
      m.dispose()
    })
    renderer.dispose()
  }
  return { update, updateView, atas, zoom, dispose }
}
