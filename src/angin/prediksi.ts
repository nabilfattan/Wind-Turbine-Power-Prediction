export const bulanIndonesia = [
  'Januari',
  'Februari',
  'Maret',
  'April',
  'Mei',
  'Juni',
  'Juli',
  'Agustus',
  'September',
  'Oktober',
  'November',
  'Desember',
]
const mataAngin = [
  'Utara',
  'Timur laut',
  'Timur',
  'Tenggara',
  'Selatan',
  'Barat daya',
  'Barat',
  'Barat laut',
]
export function namaArah(derajat: number) {
  return mataAngin[Math.round(derajat / 45) % 8]
}
export type Parameter = { kecepatan: number; arah: number; bulan: number }
export type Hasil = Parameter & {
  kurva: number[]
  indeks: number
  daya: number
  persen: number
}
export const awal: Parameter = { kecepatan: 10, arah: 90, bulan: 5 }
export function bacaAngka(
  s: string,
  jenis: 'arah' | 'kecepatan',
): number | null {
  const teks = s.trim()
  const arah = jenis === 'arah'
  if (!(arah ? /^\d{1,3}$/ : /^\d{1,2}([,.]\d)?$/).test(teks)) return null
  const x = Number(teks.replace(',', '.'))
  return x <= (arah ? 360 : 25) ? x : null
}
// Hanya simpan respons bulan terakhir. Data diakses jika tombol prediksi ditekan.
let cache: { bulan: number; data: DataView } | undefined
async function dataBulan(bulan: number, signal?: AbortSignal) {
  if (cache?.bulan === bulan) return cache.data
  const res = await fetch(
    import.meta.env.BASE_URL + 'pratinjau-5f/' + bulan + '.bin?v=6e2',
    { signal },
  )
  if (!res.ok) throw Error('Gagal memuat data bulan ini. Coba lagi.')
  const buf = await res.arrayBuffer()
  if (buf.byteLength !== 360 * 251 * 8)
    throw Error('Data pratinjau tidak lengkap.')
  const data = new DataView(buf)
  cache = { bulan, data }
  return data
}
export async function prediksi(
  p: Parameter,
  signal?: AbortSignal,
): Promise<Hasil> {
  const { kecepatan, bulan } = p
  if (!Number.isInteger(bulan) || bulan < 1 || bulan > 12)
    throw Error('Pilih bulan yang valid.')
  if (!Number.isInteger(p.arah) || p.arah < 0 || p.arah > 360)
    throw Error('Gunakan arah bulat 0–360°.')
  if (!Number.isInteger(kecepatan * 10) || kecepatan < 0 || kecepatan > 25)
    throw Error('Masukkan 0–25 m/s dengan maksimal satu angka desimal.')
  const arah = p.arah % 360
  signal?.throwIfAborted()
  const data = await dataBulan(bulan, signal)
  signal?.throwIfAborted()
  const kurva = Array.from({ length: 251 }, (_, i) =>
    data.getFloat64((arah * 251 + i) * 8, true),
  )
  if (!kurva.every(Number.isFinite)) throw Error('Data kurva tidak valid.')
  const indeks = Math.round(kecepatan * 10)
  const daya = kurva[indeks]
  return {
    kecepatan,
    arah,
    bulan,
    kurva,
    indeks,
    daya,
    persen: (daya / 3600) * 100,
  }
}
