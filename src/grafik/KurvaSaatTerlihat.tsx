import './menunggu.css'
import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import type { Hasil } from '../angin/prediksi'

const Kurva = lazy(() =>
  import('./Kurva').then(({ Kurva }) => ({ default: Kurva })),
)

export function KurvaSaatTerlihat({ hasil }: { hasil: Hasil }) {
  const slot = useRef<HTMLDivElement>(null)
  const [siap, setSiap] = useState(
    () => typeof IntersectionObserver === 'undefined',
  )
  useEffect(() => {
    const node = slot.current
    if (!node || siap) return
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          observer.disconnect()
          setSiap(true)
        }
      },
      { rootMargin: '160px 0px' },
    )
    observer.observe(node)
    return () => observer.disconnect()
  }, [siap])

  const tunggu = (
    <div ref={slot} role="status" className="wt6-menunggu">
      Memuat kurva…
    </div>
  )
  return siap ? (
    <Suspense fallback={tunggu}>
      <Kurva hasil={hasil} />
    </Suspense>
  ) : tunggu
}
