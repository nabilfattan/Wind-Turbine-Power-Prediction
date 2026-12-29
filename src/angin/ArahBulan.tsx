import { useRef, type PointerEvent } from 'react'
import { bacaAngka, bulanIndonesia, namaArah } from './prediksi'
import './arah.css'
type Props = {
  arah: string
  bulan: number
  onArah: (nilai: string) => void
  onBulan: (nilai: number) => void
}

export function ArahBulan({ arah, bulan, onArah, onBulan }: Props) {
  const pointer = useRef<number | null>(null)
  const nilai = bacaAngka(arah, 'arah')
  const sudut = nilai ?? 0
  function tentukan(e: PointerEvent<HTMLDivElement>) {
    const r = e.currentTarget.getBoundingClientRect()
    const x = e.clientX - r.left - r.width / 2,
      y = e.clientY - r.top - r.height / 2
    if (Math.hypot(x, y) < r.width * 0.08) return
    onArah(
      String((Math.round((Math.atan2(x, -y) * 180) / Math.PI) + 360) % 360),
    )
  }
  return (
    <div className="wt-control">
      <label htmlFor="wt-direction">Arah angin</label>
      <div className="wt-pair">
        <div
          className="wt-rose"
          role="slider"
          tabIndex={0}
          aria-label="Arah asal angin"
          aria-valuemin={0}
          aria-valuemax={360}
          aria-valuenow={sudut}
          aria-valuetext={
            nilai === null ? 'Pilih arah' : sudut + '° dari ' + namaArah(sudut)
          }
          onPointerDown={(e) => {
            if (!e.isPrimary || e.button !== 0) return
            pointer.current = e.pointerId
            e.currentTarget.setPointerCapture(e.pointerId)
            tentukan(e)
          }}
          onPointerMove={(e) => {
            if (pointer.current === e.pointerId) tentukan(e)
          }}
          onLostPointerCapture={() => {
            pointer.current = null
          }}
          onKeyDown={(e) => {
            const langkah = e.shiftKey ? 15 : 1
            const aksi: Record<string, number> = {
              ArrowRight: (sudut + langkah) % 360,
              ArrowUp: (sudut + langkah) % 360,
              ArrowLeft: (sudut - langkah + 360) % 360,
              ArrowDown: (sudut - langkah + 360) % 360,
              Home: 0,
              End: 360,
            }
            if (Object.hasOwn(aksi, e.key)) {
              e.preventDefault()
              onArah(String(aksi[e.key]))
            }
          }}
        >
          <svg viewBox="0 0 100 100" aria-hidden="true">
            <circle cx="50" cy="50" r="33" fill="#f9fcff" stroke="#91a6bd" />
            <path d="M50 17V83M17 50H83" stroke="#c0cede" />
            {Array.from({ length: 24 }, (_, i) => (
              <path
                key={i}
                transform={`rotate(${15 * i} 50 50)`}
                d="M50 18v3"
                stroke="#8aa3bc"
              />
            ))}
            <g
              textAnchor="middle"
              fill="#14233b"
              fontSize="13"
              fontWeight="600"
            >
              <text x="50" y="13">
                U
              </text>
              <text x="92" y="55">
                T
              </text>
              <text x="50" y="97">
                S
              </text>
              <text x="8" y="55">
                B
              </text>
            </g>
            {nilai !== null && (
              <g
                transform={`rotate(${sudut} 50 50)`}
                fill="var(--blue,#075eef)"
              >
                <path d="M50 19L43 34H48V50H52V34H57Z" />
                <circle cx="50" cy="50" r="3.5" />
              </g>
            )}
          </svg>
        </div>
        <div>
          <div className="wt-number">
            <input
              id="wt-direction"
              autoComplete="off"
              inputMode="numeric"
              value={arah}
              onChange={(e) => onArah(e.target.value)}
              aria-invalid={nilai === null}
              aria-describedby="wt-help"
            />
            <span aria-hidden="true">°</span>
          </div>
          <div id="wt-help">
            {nilai === null ? 'Isi 0–360° (bulat)' : namaArah(nilai)}
          </div>
        </div>
      </div>
      <label htmlFor="wt-month">Bulan</label>
      <select
        id="wt-month"
        value={bulan}
        onChange={(e) => onBulan(Number(e.target.value))}
      >
        {bulanIndonesia.map((nama, i) => (
          <option key={nama} value={i + 1}>
            {nama}
          </option>
        ))}
      </select>
    </div>
  )
}
