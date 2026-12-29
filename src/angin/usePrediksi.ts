import { useEffect, useState } from 'react'
import { awal, prediksi, type Parameter, type Hasil } from './prediksi'

export function usePrediksi() {
  const [parameter, setParameter] = useState(awal)
  const [hasil, setHasil] = useState<Hasil | null>(null)
  const [memuat, setMemuat] = useState(true)
  const [galat, setGalat] = useState('')

  function hitung(p: Parameter) {
    setMemuat(true)
    setGalat('')
    // Buat permintaan baru juga saat mencoba ulang parameter yang sama.
    setParameter({ ...p })
  }

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    prediksi(parameter, signal)
      .then((baru) => {
        if (!signal.aborted) setHasil(baru)
      })
      .catch(() => {
        if (!signal.aborted) setGalat('Data prediksi gagal dimuat. Coba lagi.')
      })
      .finally(() => {
        if (!signal.aborted) setMemuat(false)
      })
    return () => controller.abort()
  }, [parameter])

  return { hasil, memuat, galat, hitung }
}
