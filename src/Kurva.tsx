import { memo, useEffect, useRef, useState } from 'react'
import type { Hasil } from './angin/prediksi'

export const Kurva = memo(function Kurva({ hasil }: { hasil: Hasil }) {
  const { kurva, indeks: index, daya, kecepatan } = hasil
  const el = useRef<SVGSVGElement>(null)
  const [{ width, height }, setSize] = useState({ width: 900, height: 234 })
  useEffect(() => {
    const observer = new ResizeObserver(([{ contentRect }]) => {
      setSize({ width: contentRect.width, height: contentRect.height })
    })
    observer.observe(el.current!)
    return () => observer.disconnect()
  }, [])
  const compact = width < 600
  const top = 15
  const plotHeight = height - top - 55 // Sisakan ruang untuk angka dan judul sumbu X.
  const left = compact ? 50 : Math.max(80, width * 0.065)
  const x = (i: number) => left + ((width - left - 16) * i) / 250
  const batas = Math.max(3600, Math.ceil(Math.max(...kurva) / 100) * 100)
  const y = (p: number) => top + plotHeight * (1 - p / batas)
  const label =
    daya.toLocaleString('id-ID', {
      maximumFractionDigits: 2,
      minimumFractionDigits: 2,
    }) + ' kW'
  const half = compact ? 51 : 64
  const distance = Math.min(44, plotHeight / 2 - 14)
  const below = y(daya) < top + distance + 14
  const offset = below || x(index) - left < half * 2 ? half + 12 : -half - 12
  const tx = Math.min(width - half - 1, Math.max(left + half, x(index) + offset))
  const ty = y(daya) + (below ? distance : -distance)
  return (
    <section className="curve">
      <div className="row">
        <h2>Kurva daya{compact && ' (kW)'}</h2>
        <div className="legend">
          Estimasi model <span>Prediksi</span>
        </div>
      </div>
      <svg
        ref={el}
        role="img"
        aria-label={`Kurva daya terhadap kecepatan angin. Pada ${kecepatan.toLocaleString('id-ID')} m/s, daya ${label}.`}
      >
        {(compact || plotHeight < 108
          ? [0, 1200, 2400, 3600]
          : [0, 600, 1200, 1800, 2400, 3000, 3600]
        ).map((p) => (
          <g key={p}>
            <line x1={x(0)} x2={x(250)} y1={y(p)} y2={y(p)} />
            <text x={left - 10} y={y(p) + 5} textAnchor="end">
              {p.toLocaleString('id-ID')}
            </text>
          </g>
        ))}
        {[0, 5, 10, 15, 20, 25].map((v) => (
          <g key={v}>
            <line x1={x(v * 10)} x2={x(v * 10)} y1={top} y2={y(0)} />
            <text x={x(v * 10)} y={y(0) + 23}>
              {v}
            </text>
          </g>
        ))}
        <path d={`M${left} ${top} V${y(0)} H${x(250)}`} />
        {!compact && (
          <text transform={`translate(21 ${top + plotHeight / 2}) rotate(-90)`}>
            Daya (kW)
          </text>
        )}
        <text x={x(125)} y={height - 8}>
          Kecepatan angin (m/s)
        </text>
        <polyline
          points={kurva.map((p, i) => x(i) + ',' + y(p)).join(' ')}
          fill="none"
          stroke="var(--blue)"
          strokeLinejoin="round"
          strokeWidth={2.5}
        />
        <line
          className="guide"
          x1={x(index)}
          x2={x(index)}
          y1={y(0)}
          y2={y(daya)}
        />
        <path d={`M${x(index)} ${y(daya)} L${tx} ${ty}`} />
        <circle
          cx={x(index)}
          cy={y(daya)}
          r="6"
          fill="white"
          stroke="var(--blue)"
          strokeWidth="3"
        />
        <rect
          x={tx - half}
          y={ty - 14}
          width={half * 2}
          height="28"
          rx="1"
          fill="white"
          stroke="#65758a"
        />
        <text x={tx} y={ty + 5} fontWeight="700">
          {label}
        </text>
      </svg>
    </section>
  )
})
