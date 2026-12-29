import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const tau = 2 * Math.PI
const material = (color: number, metalness = 0.12, roughness = 0.46) =>
  new T.MeshStandardMaterial({ color, metalness, roughness })

function part(
  parent: T.Object3D,
  shape: T.BufferGeometry,
  surface: T.Material,
  x = 0,
  y = 0,
  z = 0,
) {
  const o = new T.Mesh(shape, surface)
  o.position.set(x, y, z)
  parent.add(o)
  return o
}

// Profil bilah berubah dari pangkal bundar ke penampang pipih dengan puntiran.
function blade() {
  const stations = [
    // radius, chord, thickness, twist, sweep
    [0.21, 0.15, 0.15, 24, 0],
    [0.32, 0.15, 0.15, 24, 0],
    [0.42, 0.18, 0.14, 23, -0.01],
    [0.54, 0.25, 0.115, 21, -0.045],
    [0.72, 0.31, 0.092, 17, -0.067],
    [0.86, 0.32, 0.08, 14, -0.072],
    [1.1, 0.293, 0.068, 11, -0.059],
    [1.45, 0.25, 0.052, 8, -0.042],
    [1.9, 0.197, 0.04, 5, -0.02],
    [2.3, 0.15, 0.028, 3, 0.003],
    [2.54, 0.127, 0.023, 2, 0.016],
    [2.64, 0.115, 0.021, 1, 0.021],
    [2.72, 0.108, 0.02, 1, 0.025],
    [2.8, 0.098, 0.018, 0.5, 0.029],
    [2.94, 0.075, 0.016, 0, 0.036],
    [2.99, 0.048, 0.012, 0, 0.034],
    [3, 0.004, 0.003, 0, 0.025],
  ]
  const pos: number[] = [],
    tri: number[] = []
  const n = 36
  stations.forEach(([r, w, h, twist, offset], i) => {
    const a = (twist * Math.PI) / 180
    for (let j = 0; j < n; j++) {
      const u = Math.cos((j * tau) / n),
        v = Math.sin((j * tau) / n)
      const mix = Math.min(1, Math.max(0, (r - 0.32) / 0.5))
      const x = (u * w) / 2,
        z = h * (0.5 * v * (1 + 0.54 * u * mix) + 0.15 * mix * (1 - u * u))
      pos.push(
        offset + x * Math.cos(a) - z * Math.sin(a),
        r,
        z * Math.cos(a) + x * Math.sin(a),
      )
      if (i) {
        const b = (i - 1) * n + j,
          c = (i - 1) * n + ((j + 1) % n)
        tri.push(b, b + n, c, c, b + n, c + n)
      }
    }
  })
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(pos, 3))
  g.setIndex(tri)
  g.computeVertexNormals()
  // Peletakan pita persis di batas segmen menghindari warna yang membaur.
  for (let i = 1; i < stations.length; i++) {
    const r = stations[i][0]
    g.addGroup((i - 1) * n * 6, n * 6, r === 2.72 || r > 2.8 ? 1 : 0)
  }
  const white = material(0xf8fbff, 0.1, 0.34),
    red = material(0xed352a, 0.07, 0.42)
  return new T.Mesh(g, [white, red])
}

export function buildTurbine(scene: T.Scene) {
  const white = material(0xf3f7fe),
    paint = material(0xe7eef7),
    rim = material(0xa7bace, 0.27),
    dark = material(0x526479, 0.32)
  const red = material(0xe13e36)
  part(scene, new T.CylinderGeometry(0.136, 0.235, 3.85, 64), white, 0, 1.925)
  part(scene, new T.CylinderGeometry(0.26, 0.29, 0.07, 64), rim, 0, 0.035)
  part(scene, new T.CylinderGeometry(0.241, 0.25, 0.13, 64), paint, 0, 0.115)
  for (const y of [0.179, 1.32, 2.59, 3.62]) {
    part(
      scene,
      new T.CylinderGeometry(0.237 - 0.0255 * y, 0.237 - 0.0255 * y, 0.009, 64),
      rim,
      0,
      y,
    )
  }
  part(scene, new T.CylinderGeometry(0.176, 0.14, 0.078, 48), dark, 0, 3.655)
  const head = new T.Group()
  scene.add(head)
  head.position.y = 3.96
  const shell = part(
    head,
    new RoundedBoxGeometry(0.59, 0.54, 1.42, 5, 0.14),
    white,
    0,
    0,
    -0.235,
  )
  shell.rotation.x = -0.022
  part(
    head,
    new RoundedBoxGeometry(0.48, 0.055, 0.6, 2, 0.024),
    paint,
    0,
    0.282,
    -0.51,
  )
  for (const sign of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      part(
        head,
        new T.BoxGeometry(0.009, 0.104, 0.015),
        dark,
        sign * 0.295,
        0.035,
        -0.758 + i * 0.033,
      )
    }
    part(
      head,
      new T.BoxGeometry(0.01, 0.273, 0.009),
      rim,
      sign * 0.295,
      0,
      0.23,
    )
  }
  part(
    head,
    new T.CylinderGeometry(0.011, 0.014, 0.195, 10),
    dark,
    0,
    0.397,
    -0.671,
  )
  part(
    head,
    new T.CylinderGeometry(0.032, 0.032, 0.042, 16),
    red,
    0,
    0.504,
    -0.671,
  )
  part(
    head,
    new T.CylinderGeometry(0.008, 0.01, 0.15, 10),
    dark,
    0.123,
    0.38,
    -0.44,
  )
  const windMeter = new T.Group()
  windMeter.position.set(0.123, 0.46, -0.44)
  head.add(windMeter)
  for (let i = 0; i < 3; i++) {
    const arm = new T.Group()
    arm.rotation.y = (i * tau) / 3
    windMeter.add(arm)
    part(arm, new T.BoxGeometry(0.09, 0.008, 0.008), dark, 0.045)
    part(arm, new T.SphereGeometry(0.021, 10, 8), dark, 0.09)
  }
  const shaft = new T.Group()
  head.add(shaft)
  shaft.rotation.x = -0.075
  function axle(r: number, z: number, l: number, mat: T.Material) {
    part(shaft, new T.CylinderGeometry(r, r, l, 48), mat, 0, 0, z).rotation.x =
      Math.PI / 2
  }
  axle(0.234, 0.48, 0.15, rim)
  axle(0.215, 0.545, 0.055, dark)
  const rotor = new T.Group()
  shaft.add(rotor)
  rotor.position.z = 0.765
  rotor.rotation.z = 0.51
  const nose = new T.LatheGeometry(
    [
      [0.001, -0.214],
      [0.209, -0.214],
      [0.243, -0.151],
      [0.26, -0.038],
      [0.255, 0.056],
      [0.229, 0.158],
      [0.19, 0.245],
      [0.141, 0.301],
      [0.079, 0.338],
      [0.002, 0.353],
    ].map(([r, h]) => new T.Vector2(r, h)),
    64,
  )
  part(rotor, nose, white).rotation.x = Math.PI / 2
  const wing = blade()
  for (let i = 0; i < 3; i++) {
    const root = new T.Group()
    rotor.add(root)
    root.rotation.z = (i * tau) / 3
    root.add(i ? wing.clone() : wing)
    part(root, new T.CylinderGeometry(0.079, 0.09, 0.057, 32), paint, 0, 0.267)
    part(root, new T.CylinderGeometry(0.081, 0.081, 0.009, 32), rim, 0, 0.297)
  }
  return { head, rotor, windMeter }
}

function radialShadow(
  scene: T.Scene,
  rx: number,
  rz: number,
  strength: number,
) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 192
  const ctx = canvas.getContext('2d')!
  const gradient = ctx.createRadialGradient(96, 96, 0, 96, 96, 96)
  gradient.addColorStop(0, '#325d8a')
  gradient.addColorStop(0.38, 'rgba(65,102,148,.45)')
  gradient.addColorStop(1, 'rgba(65,102,148,0)')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 192, 192)
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  const shade = new T.MeshBasicMaterial({
    map,
    transparent: true,
    depthWrite: false,
    opacity: strength,
  })
  part(scene, new T.PlaneGeometry(rx, rz), shade, 0, 0.012).rotation.x =
    -Math.PI / 2
}
export function foundation(scene: T.Scene) {
  radialShadow(scene, 3.4, 3.4, 0.29)
  radialShadow(scene, 1.18, 1.18, 0.73)
  const lines: T.Vector3[] = []
  for (const r of [1.62, 2.12, 2.43]) {
    for (let i = 0; i < 160; i++)
      for (const j of [i, i + 1])
        lines.push(
          new T.Vector3(
            r * Math.sin((tau * j) / 160),
            0,
            r * Math.cos((tau * j) / 160),
          ),
        )
  }
  for (let i = 0; i < 120; i++)
    for (const r of [2.18, i % 5 === 0 ? 2.4 : 2.26])
      lines.push(
        new T.Vector3(
          r * Math.sin((tau * i) / 120),
          0,
          r * Math.cos((tau * i) / 120),
        ),
      )
  scene.add(
    new T.LineSegments(
      new T.BufferGeometry().setFromPoints(lines),
      new T.LineBasicMaterial({
        color: 0x5494c9,
        transparent: true,
        opacity: 0.34,
      }),
    ),
  )
  for (const [i, label] of ['U', 'T', 'S', 'B'].entries()) {
    const sheet = document.createElement('canvas')
    sheet.width = sheet.height = 96
    const ctx = sheet.getContext('2d')!
    ctx.fillStyle = '#527396'
    ctx.font = 'bold 68px sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(label, 48, 72)
    const map = new T.CanvasTexture(sheet)
    map.colorSpace = T.SRGBColorSpace
    const sprite = new T.Sprite(
      new T.SpriteMaterial({ map, transparent: true, depthWrite: false }),
    )
    sprite.position.set(
      Math.sin((i * tau) / 4) * 3.06,
      0,
      -Math.cos((i * tau) / 4) * 3.06,
    )
    sprite.scale.setScalar(0.275)
    scene.add(sprite)
  }
}

