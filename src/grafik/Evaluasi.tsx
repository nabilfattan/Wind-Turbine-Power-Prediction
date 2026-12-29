import { useState } from 'react'
import { ArrowUpRight } from 'lucide-react'
import { Chart } from './Chart'
import test from './uji-5f.json'
import { fmt, labels } from './angka'
const region = test.filter(([s]) => s >= 8 && s < 12)
const other = test.filter(([s]) => s < 8 || s >= 12)
function scores(rows: number[][]) {
  const n = rows.length,
    mean = rows.reduce((a, d) => a + d[1], 0) / n
  let sq = 0,
    abs = 0,
    tot = 0
  for (const [, y, p] of rows) {
    sq += (y - p) ** 2
    abs += Math.abs(y - p)
    tot += (y - mean) ** 2
  }
  return {
    rmse: fmt(Math.sqrt(sq / n)),
    mae: fmt(abs / n),
    r: fmt(1 - sq / tot, 4),
  }
}
const full = scores(test),
  reg = scores(region),
  outside = scores(other)
export default function Evaluasi({ repo }: { repo: string }) {
  const [focus, set] = useState(false)
  const rows = focus ? region : test,
    stat = focus ? reg : full
  return (
    <main className="wt6-evaluation wt6-wrap">
      <div className="wt6-row wt6-evhead">
        <div>
          <h1>Evaluasi Model</h1>
          <p>
            Random Forest · {labels(rows.length)} data uji ·{' '}
            {focus ? '8 hingga kurang dari 12 m/s' : 'Kondisi operasi normal'}
          </p>
        </div>
        <div className="wt6-seg">
          <button
            type="button"
            aria-pressed={!focus}
            onClick={() => set(false)}
          >
            Semua data uji
          </button>
          <button type="button" aria-pressed={focus} onClick={() => set(true)}>
            8–12 m/s
          </button>
        </div>
      </div>
      <section className="wt6-stats" aria-live="polite">
        <div>
          <b>RMSE</b>
          <strong>
            {stat.rmse} <span>kW</span>
          </strong>
          <p>
            Kesalahan besar lebih memengaruhi nilai ini. Semakin kecil nilainya,
            semakin baik.
          </p>
        </div>
        <div>
          <b>MAE</b>
          <strong>
            {stat.mae} <span>kW</span>
          </strong>
          <p>
            Rata-rata selisih antara prediksi dan pengukuran, tanpa melihat
            tanda positif atau negatif.
          </p>
        </div>
        <div>
          <b>R²</b>
          <strong>{stat.r}</strong>
          <p>
            Menunjukkan seberapa baik model menjelaskan variasi daya. Nilai
            mendekati 1 berarti lebih baik.
          </p>
        </div>
      </section>
      <div className="wt6-diagrams">
        <section>
          <h2>Daya terukur dan hasil prediksi</h2>
          <Chart points={rows} kind="actual" focus={focus} />
          <p>
            Setiap titik mewakili satu pengamatan. Semakin dekat ke garis
            diagonal, semakin kecil selisihnya. Titik di atas garis berarti
            prediksi terlalu tinggi.
          </p>
        </section>
        <section>
          <h2>Residual dan kecepatan angin</h2>
          <Chart points={rows} kind="residual" focus={focus} />
          <p>
            Residual adalah daya terukur dikurangi prediksi. Titik di atas nol
            berarti model memprediksi terlalu rendah. Titik di bawah nol berarti
            sebaliknya.
          </p>
        </section>
      </div>
      <aside>
        Untuk {labels(region.length)} pengamatan pada 8 hingga kurang dari 12
        m/s, RMSE mencapai <b>{reg.rmse} kW</b>. Di luar rentang ini, RMSE
        sebesar <b>{outside.rmse} kW</b>.
      </aside>
      <details>
        <summary>Contoh perhitungan residual dan batas penggunaan</summary>
        <p>
          Jika daya terukur 2.300 kW dan prediksi 2.200 kW, residualnya +100 kW.
          Model memperkirakan daya 100 kW terlalu rendah.
        </p>
        <p>
          Evaluasi ini memakai {labels(test.length)} dari 6.866 data uji setelah
          penyaringan. Model memperkirakan daya potensial saat turbin beroperasi
          normal. Hasil ini tidak mewakili semua kondisi gangguan atau
          perawatan. Rentang 8–12 m/s mencakup 8 m/s dan mengecualikan 12 m/s.
        </p>
        <a
          href={repo + '/tree/development/research'}
          target="_blank"
          rel="noopener noreferrer"
        >
          Lihat riset di GitHub <ArrowUpRight size={18} />
        </a>
      </details>
    </main>
  )
}
