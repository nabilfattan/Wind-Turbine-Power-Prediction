import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  Compass, Maximize,
  Minimize,
  Pause,
  Play,
  RotateCcw,
  Wind,
  Plus,
  Minus,
} from 'lucide-react'
import { buatAdegan } from './scene'
import './turbin.css'

type Props = {
  kecepatan: number
  arah: number
  intensitas?: number
  fallback?: ReactNode
}

export function Turbin3D({ kecepatan, arah, intensitas = .75, fallback }: Props) {
  const root = useRef<HTMLDivElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const world = useRef<ReturnType<typeof buatAdegan> | null>(null)
  const [lebar, setLebar] = useState(false)
  const [gagal, setGagal] = useState(false)
  const [aliran, setAliran] = useState(true)
  const [jeda, setJeda] = useState(
    () => window.matchMedia('(prefers-reduced-motion: reduce)').matches,
  )
  const initial = useRef({ kecepatan, arah, jeda, aliran, lebar, intensitas })
  useEffect(() => {
    const node = canvas.current
    if (!node || gagal) return
    try {
      const view = buatAdegan(node, initial.current, () => setGagal(true))
      world.current = view
      return () => {
        world.current = null
        view.dispose()
      }
    } catch (error) {
      console.warn('Tampilan 3D tidak tersedia', error)
      const id = requestAnimationFrame(() => setGagal(true))
      return () => cancelAnimationFrame(id)
    }
  }, [gagal])
  useEffect(() => {
    world.current?.update({ kecepatan, arah, jeda, aliran, lebar, intensitas })
  }, [kecepatan, arah, jeda, aliran, lebar, intensitas])
  useEffect(() => {
    const sync = () =>
      setLebar(document.fullscreenElement === root.current && !!root.current)
    const escape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setLebar(false)
    }
    document.addEventListener('fullscreenchange', sync)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('fullscreenchange', sync)
      document.removeEventListener('keydown', escape)
    }
  }, [])
  async function layar() {
    if (lebar) {
      if (
        document.fullscreenElement === root.current &&
        document.fullscreenElement
      )
        await document.exitFullscreen()
      setLebar(false)
    } else {
      try {
        await root.current!.requestFullscreen()
      } catch {
        setLebar(true)
      }
    }
  }
  if (gagal)
    return (
      fallback ?? (
        <p>
          Peramban ini belum mendukung tampilan 3D. Prediksi tetap bisa
          digunakan.
        </p>
      )
    )
  const tombol = (
    name: string,
    icon: ReactNode,
    klik: () => void,
    aktif?: boolean,
  ) => (
    <button
      type="button"
      title={name}
      aria-label={name}
      aria-pressed={aktif}
      onClick={klik}
    >
      {icon}
    </button>
  )
  return (
    <div ref={root} className={'wt3' + (lebar ? ' wt3-wide' : '')}>
      <canvas
        ref={canvas}
        role="img"
        aria-label={`Ilustrasi turbin. Angin dari ${arah} derajat, ${kecepatan} meter per detik. Seret untuk memutar tampilan.`}
      />
      <div className="wt3-tools">
        {tombol('Aliran angin', <Wind />, () => setAliran((v) => !v), aliran)}
        {tombol(
          jeda ? 'Putar animasi' : 'Jeda animasi',
          jeda ? <Play /> : <Pause />,
          () => setJeda((v) => !v),
        )}
      </div>
      <div className="wt3-tools wt3-side">
        <button type="button" title="Dari atas · utara di atas" aria-label="Dari atas" onClick={()=>world.current?.atas()}><Compass/></button>
        <button
          type="button"
          title="Perbesar"
          aria-label="Perbesar"
          onClick={() => world.current?.zoom(1.15)}
        >
          <Plus />
        </button>
        <button
          type="button"
          title="Perkecil"
          aria-label="Perkecil"
          onClick={() => world.current?.zoom(1 / 1.15)}
        >
          <Minus />
        </button>
        <button
          type="button"
          title="Atur ulang kamera"
          aria-label="Atur ulang kamera"
          onClick={() => world.current?.updateView()}
        >
          <RotateCcw />
        </button>
        <button
          type="button"
          title={lebar ? 'Keluar layar penuh' : 'Layar penuh'}
          aria-label={lebar ? 'Keluar layar penuh' : 'Layar penuh'}
          onClick={() => void layar()}
        >
          {lebar ? <Minimize /> : <Maximize />}
        </button>
      </div>
    </div>
  )
}
