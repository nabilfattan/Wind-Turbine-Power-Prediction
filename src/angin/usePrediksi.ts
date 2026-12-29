import { useCallback, useEffect, useRef, useState } from 'react'
import { awal, prediksi, type Parameter, type Hasil } from './prediksi'
export function usePrediksi() {
  const [hasil, setHasil] = useState<Hasil | null>(null)
  const [memuat, setMemuat] = useState(true)
  const [galat, setGalat] = useState('')
  const aktif = useRef<AbortController | null>(null)
  const minta = useCallback(async (p: Parameter) => {
    aktif.current?.abort()
    const controller = new AbortController()
    aktif.current = controller
    try {
      const baru = await prediksi(p, controller.signal)
      if (!controller.signal.aborted) setHasil(baru)
    } catch {
      if (!controller.signal.aborted)
        setGalat('Layanan prediksi belum tersedia. Coba lagi sebentar.')
    } finally {
      if (!controller.signal.aborted) setMemuat(false)
    }
  }, [])
  const hitung = useCallback(
    (p: Parameter) => {
      setMemuat(true)
      setGalat('')
      return minta(p)
    },
    [minta],
  )
  useEffect(() => {
    // Meminta prediksi untuk kondisi awal ketika aplikasi dibuka.
    // Lewati efek awal yang langsung dibersihkan React StrictMode.
    let mounted = true
    queueMicrotask(() => {
      if (mounted && !aktif.current) void minta(awal)
    })
    return () => {
      mounted = false
      aktif.current?.abort()
      aktif.current = null
    }
  }, [minta])
  const pesan = galat && hasil
    ? galat + ' Angka dan kurva masih menunjukkan hasil terakhir yang berhasil.'
    : galat
  return { hasil, memuat, galat: pesan, hitung }
}
