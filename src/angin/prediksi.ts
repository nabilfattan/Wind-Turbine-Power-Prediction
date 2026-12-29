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
  const indeks = Math.round(kecepatan * 10)
  const controller = new AbortController()
  const abort = () => controller.abort()
  signal?.throwIfAborted()
  signal?.addEventListener('abort', abort, { once: true })
  const timer = setTimeout(abort, 15000)
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kecepatan, arah, bulan }),
      signal: controller.signal,
    })
    if (
      !response.ok ||
      !response.headers.get('content-type')?.includes('application/json')
    )
      throw Error('Layanan prediksi belum tersedia.')
    const data: Partial<Hasil> | null = await response.json()
    signal?.throwIfAborted()
    if (
      !data ||
      data.bulan !== bulan ||
      data.kecepatan !== kecepatan ||
      data.arah !== arah ||
      data.indeks !== indeks ||
      !Array.isArray(data.kurva) ||
      data.kurva.length !== 251 ||
      !data.kurva.every(Number.isFinite) ||
      data.daya !== data.kurva[indeks] ||
      typeof data.persen !== 'number' ||
      !Number.isFinite(data.persen) ||
      Math.abs(data.persen - (data.kurva[indeks] / 3600) * 100) > 1e-8
    )
      throw Error('Hasil prediksi tidak valid.')
    return {
      kecepatan,
      arah,
      bulan,
      indeks,
      kurva: data.kurva,
      daya: data.kurva[indeks],
      persen: data.persen,
    }
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', abort)
  }
}
