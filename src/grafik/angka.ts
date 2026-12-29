export const fmt = (x: number, n = 2) =>
  x.toLocaleString('id-ID', {
    minimumFractionDigits: n,
    maximumFractionDigits: n,
  })
export const labels = (x: number) => fmt(x, 0)
