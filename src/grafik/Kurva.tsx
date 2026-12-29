import { useState } from 'react'
import { Chart } from './Chart'
import type { Hasil } from '../angin/prediksi'
export function Kurva({ hasil: h }: { hasil: Hasil }) {
  const [focus, set] = useState(false)
  const off = focus && (h.kecepatan < 8 || h.kecepatan > 12)
  return (
    <section className="wt6-power">
      <div className="wt6-row">
        <h2>
          Kurva daya <small>(kW)</small>
        </h2>
        <div className="wt6-keys">
          {off ? (
            <span>Titik prediksi di luar rentang</span>
          ) : (
            <>
              <span className="wt6-lineKey">Estimasi model</span>
              <span className="wt6-pointKey">Prediksi</span>
            </>
          )}
          <button
            type="button"
            aria-pressed={focus}
            onClick={() => set(!focus)}
          >
            {focus ? 'Lihat 0–25 m/s' : 'Fokus 8–12 m/s'}
          </button>
        </div>
      </div>
      <Chart kind="curve" h={h} focus={focus} />
    </section>
  )
}
