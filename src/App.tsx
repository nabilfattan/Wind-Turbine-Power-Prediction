import { lazy, Suspense, useState } from 'react'
import { ArrowRight, ArrowUpRight, Info } from 'lucide-react'
import { Kurva } from './Kurva'
import { Turbin } from './Turbin'
import { ArahBulan } from './angin/ArahBulan'
import { awal, bacaAngka, bulanIndonesia, namaArah, type Hasil } from './angin/prediksi'
import { usePrediksi } from './angin/usePrediksi'
import './App.css'

const Turbin3D = lazy(async () => {
  const { Turbin3D } = await import('./turbin3d/Turbin3D')
  return { default: Turbin3D }
})

const repo = 'https://github.com/nabilfattan/Wind-Turbine-Power-Prediction'
const angka = new Intl.NumberFormat('id-ID', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

function Evaluasi() {
  return (
    <main className="evaluation wrap">
      <h1>Evaluasi Model</h1>
      <p>Random Forest · 6.594 data uji · Kondisi operasi normal</p>
      <section className="summary">
        <div>
          RMSE<strong>98,05 kW</strong>
        </div>
        <div>
          <h2>Apa arti angka ini?</h2>
          <p>
            RMSE merangkum besar kesalahan prediksi pada seluruh data uji.
            Kesalahan yang besar lebih memengaruhi nilainya.
          </p>
        </div>
      </section>
      <div className="explain">
        <section>
          <h2>Daya terukur dan hasil prediksi</h2>
          <p>
            Daya terukur adalah daya yang dihasilkan turbin. Model memperkirakan
            daya berdasarkan kecepatan angin, arah angin, dan bulan.
            Semakin kecil selisih keduanya, semakin akurat prediksinya.
          </p>
          <h3>Batas penggunaan</h3>
          <p>
            Model memperkirakan daya saat turbin beroperasi normal. Gangguan,
            perawatan, atau pembatasan daya dapat membuat hasil aktual berbeda.
          </p>
        </section>
        <section>
          <h2>Residual dan kecepatan angin</h2>
          <p>
            Residual adalah daya terukur dikurangi hasil prediksi. Jika nilainya
            positif, prediksi terlalu rendah. Jika negatif, prediksi terlalu
            tinggi.
          </p>
          <h3>Contoh perhitungan</h3>
          <p>
            Misalnya, turbin menghasilkan 2.300 kW dan model memperkirakan 2.200
            kW. Residualnya +100 kW. Artinya, prediksi kurang 100 kW dari daya
            yang terukur.
          </p>
        </section>
      </div>
      <aside className="insight">
        <Info />
        <p>
          Pada kecepatan angin 8–12 m/s, kesalahan prediksi cenderung lebih besar.
        </p>
        <a
          href={repo + '/tree/development/research'}
          target="_blank"
          rel="noopener noreferrer"
        >
          Lihat riset di GitHub <ArrowUpRight size={19} />
        </a>
      </aside>
    </main>
  )
}

function PanelHasil({ hasil }: { hasil: Hasil }) {
  return (
    <>
      <div className="value">
        {angka.format(hasil.daya)} <span>kW</span>
      </div>
      <div className="track">
        <div style={{ width: Math.min(100, hasil.persen) + '%' }} />
      </div>
      <p>{angka.format(hasil.persen)}% dari daya nominal</p>
      <dl>
        <div>
          <dt>Kecepatan</dt>
          <dd>{hasil.kecepatan.toLocaleString('id-ID')} m/s</dd>
        </div>
        <div>
          <dt>Daya nominal</dt>
          <dd>3.600 kW</dd>
        </div>
        <div>
          <dt>Model</dt>
          <dd>Random Forest</dd>
        </div>
      </dl>
    </>
  )
}

function useInputAngin(jenis: 'kecepatan' | 'arah') {
  const [input, setInput] = useState({
    teks: String(awal[jenis]),
    nilai: awal[jenis],
    valid: true,
  })

  function ubah(teks: string) {
    const nilai = bacaAngka(teks, jenis)
    // Selama teks belum valid, turbin tetap memakai nilai terakhir bidang ini.
    setInput((lama) => ({
      teks,
      nilai: nilai ?? lama.nilai,
      valid: nilai !== null,
    }))
  }

  return { ...input, ubah }
}

function App() {
  const [evaluation, setEvaluation] = useState(false)
  const kecepatan = useInputAngin('kecepatan')
  const arah = useInputAngin('arah')
  const [bulan, setBulan] = useState(awal.bulan)
  const { hasil, memuat, galat, hitung } = usePrediksi()
  const valid = kecepatan.valid && arah.valid
  const derajat = arah.nilai % 360
  const berubah = hasil && (
    !valid ||
    kecepatan.nilai !== hasil.kecepatan ||
    derajat !== hasil.arah ||
    bulan !== hasil.bulan
  )

  function aturUlang() {
    kecepatan.ubah(String(awal.kecepatan))
    arah.ubah(String(awal.arah))
    setBulan(awal.bulan)
    hitung(awal)
  }

  return (
    <>
      <header>
        <div className="wrap bar">
          <div className="brand">Prediksi Daya Turbin Angin</div>
          <nav aria-label="Menu utama">
            <button
              aria-pressed={!evaluation}
              onClick={() => setEvaluation(false)}
            >
              Prediksi
            </button>
            <button
              aria-pressed={evaluation}
              onClick={() => setEvaluation(true)}
            >
              Evaluasi Model
            </button>
            <a href={repo} target="_blank" rel="noopener noreferrer">
              <svg aria-hidden="true" width="28" height="28">
                <use href="/icons.svg#github-icon" />
              </svg>
              GitHub <ArrowUpRight size={16} />
            </a>
          </nav>
        </div>
      </header>
      {evaluation ? (
        <Evaluasi />
      ) : (
        <main className="wrap">
          <div className="dashboard">
            <form
              onSubmit={(e) => {
                e.preventDefault()
                if (!memuat && valid) {
                  hitung({ kecepatan: kecepatan.nilai, arah: derajat, bulan })
                }
              }}
            >
              <div className="row">
                <h1>Parameter masukan</h1>
                <button className="reset" type="button" onClick={aturUlang}>
                  Atur ulang
                </button>
              </div>
              <label htmlFor="speed">Kecepatan angin</label>
              <div className="field">
                <input
                  id="speed"
                  inputMode="decimal"
                  autoComplete="off"
                  value={kecepatan.teks}
                  onChange={(e) => kecepatan.ubah(e.target.value)}
                  aria-invalid={!kecepatan.valid}
                  aria-describedby={!kecepatan.valid ? 'error' : undefined}
                />
                <span>m/s</span>
              </div>
              <input
                aria-label="Geser kecepatan angin"
                type="range"
                min={0}
                max={25}
                step={0.1}
                value={kecepatan.nilai}
                style={
                  { '--filled': (kecepatan.nilai / 25) * 100 + '%' } as React.CSSProperties
                }
                aria-valuetext={kecepatan.nilai.toLocaleString('id-ID') + ' m/s'}
                onChange={(e) =>
                  kecepatan.ubah(Number(e.target.value).toLocaleString('id-ID'))
                }
              />
              {!kecepatan.valid && (
                <small id="error" role="alert">
                  Masukkan 0–25 m/s, maksimal 1 desimal.
                </small>
              )}
              <ArahBulan
                arah={arah.teks}
                bulan={bulan}
                onArah={arah.ubah}
                onBulan={setBulan}
              />
              <button className="predict" disabled={memuat || !valid}>
                {memuat ? 'Memuat…' : galat ? 'Coba lagi' : 'Prediksi daya'}
                <ArrowRight size={19} />
              </button>
            </form>
            <div className="turbine-slot">
              <Suspense fallback={null}>
                <Turbin3D
                  kecepatan={kecepatan.nilai}
                  arah={derajat}
                  intensitas={0.75}
                  fallback={<Turbin speed={kecepatan.nilai} />}
                />
              </Suspense>
            </div>
            <section className="result" aria-live="polite">
              <h2>Hasil prediksi</h2>
              {hasil && <PanelHasil hasil={hasil} />}
              <div className="note">
                <Info size={20} />
                <div>
                  {hasil && (
                    <p>
                      {bulanIndonesia[hasil.bulan - 1]} · {namaArah(hasil.arah)} ({hasil.arah}°) · Operasi normal
                    </p>
                  )}
                  {memuat ? (
                    <p>Memuat data prediksi…</p>
                  ) : galat ? (
                    <p role="alert">{galat}</p>
                  ) : berubah ? (
                    <p className="pending">Hasil prediksi belum diperbarui.</p>
                  ) : (
                    <p>Pratinjau dari hasil model yang sudah dihitung.</p>
                  )}
                </div>
              </div>
            </section>
          </div>
          {hasil && <Kurva hasil={hasil} />}
        </main>
      )}
    </>
  )
}

export default App
