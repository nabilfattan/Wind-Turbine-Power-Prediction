import { useEffect, useRef } from 'react'
import * as ec from 'echarts/core'
import { LineChart, ScatterChart } from 'echarts/charts'
import {
  GridComponent,
  MarkLineComponent,
  MarkAreaComponent,
  MarkPointComponent,
  TooltipComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { fmt, labels } from './angka'
import './grafik.css'
import { bulanIndonesia, type Hasil } from '../angin/prediksi'
ec.use([
  LineChart,
  ScatterChart,
  GridComponent,
  MarkLineComponent,
  MarkAreaComponent,
  MarkPointComponent,
  TooltipComponent,
  CanvasRenderer,
])
const blue = '#0962ec'
const axis = {
  type: 'value',
  nameLocation: 'middle',
  nameGap: 29,
  axisTick: { show: false },
  axisLine: { show: false },
  axisLabel: { formatter: labels, fontSize: 11, hideOverlap: true },
  splitLine: { lineStyle: { type: 'dashed', color: '#d3dfef' } },
}
const tip = {
  confine: true,
  transitionDuration: 0,
  borderWidth: 1,
  borderColor: '#bed2eb',
  textStyle: { color: '#152440', fontSize: 13 },
  backgroundColor: 'rgba(255,255,255,.98)',
}
const base = {
  animation: false,
  textStyle: { color: '#344864', fontFamily: 'Segoe UI, Arial, sans-serif' },
}
const types = {
  curve: 'Kurva daya terhadap kecepatan angin',
  actual: 'Perbandingan daya terukur dan prediksi',
  residual: 'Residual menurut kecepatan angin',
}
export function Chart({
  kind,
  focus,
  h,
  points,
}: {
  kind: keyof typeof types
  focus: boolean
  h?: Hasil
  points?: number[][]
}) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = ref.current!
    const chart = ec.init(el, undefined, {
      devicePixelRatio: Math.min(window.devicePixelRatio || 1, 2),
    })
    function draw() {
      const tiny = el.clientWidth < 490
      const grid = {
        left: tiny ? 60 : 65,
        right: 20,
        bottom: 45,
        top: 15,
        outerBoundsMode: 'none',
      }
      const xAxis = {
        ...axis,
        name: 'Kecepatan angin (m/s)',
        min: focus ? 8 : 0,
        max: focus ? 12 : 25,
        interval: focus ? 1 : 5,
      }
      const energy = {
        ...axis,
        min: 0,
        max: 3800,
        interval: tiny ? 1200 : 600,
        nameGap: tiny ? 43 : 48,
        axisLabel: { ...axis.axisLabel, showMaxLabel: false },
      }
      if (h) {
        const inside = !focus || (h.kecepatan >= 8 && h.kecepatan <= 12)
        const coord = [h.kecepatan, h.daya]
        const xx = (h.kecepatan - xAxis.min) / (xAxis.max - xAxis.min)
        chart.setOption(
          {
            ...base,
            grid: { ...grid, left: 48, top: 10, bottom: 42 },
            xAxis,
            yAxis: { ...energy, interval: el.clientHeight < 205 ? 1200 : 600 },
            tooltip: {
              ...tip,
              trigger: 'axis',
              axisPointer: {
                type: 'cross',
                snap: true,
                label: { show: false },
              },
              formatter: (ps: { value: number[] }[]) => {
                const [v, p] = ps[0].value
                return (
                  '<b>' +
                  fmt(v, 1) +
                  ' m/s</b><br>Daya ' +
                  fmt(p) +
                  ' kW<br>' +
                  fmt(p / 36) +
                  '% dari daya nominal'
                )
              },
            },
            series: [
              {
                type: 'line',
                data: h.kurva.map((p, i) => [i / 10, p]),
                showSymbol: false,
                symbol: 'circle',
                symbolSize: 7,
                lineStyle: { width: 2.6, color: blue },
                itemStyle: { color: blue },
                markLine: inside
                  ? {
                      silent: true,
                      symbol: 'none',
                      label: { show: false },
                      lineStyle: { type: 'dashed', color: '#5987bc' },
                      data: [[{ coord: [h.kecepatan, 0] }, { coord }]],
                    }
                  : undefined,
                markPoint: inside
                  ? {
                      silent: true,
                      symbol: 'circle',
                      symbolSize: 12,
                      itemStyle: {
                        color: 'white',
                        borderColor: blue,
                        borderWidth: 3,
                      },
                      data: [{ coord }],
                      label: {
                        show: true,
                        formatter: fmt(h.daya) + ' kW',
                        position: h.daya > 2150 ? 'bottom' : 'top',
                        distance: 9,
                        offset: [xx < 0.2 ? 45 : xx > 0.8 ? -45 : 0, 0],
                        padding: [4, 6],
                        borderRadius: 4,
                        color: '#102748',
                        fontWeight: 700,
                        backgroundColor: '#fff',
                        borderColor: '#adc4e0',
                        borderWidth: 1,
                      },
                    }
                  : undefined,
              },
            ],
          },
          true,
        )
      } else {
        const left = kind === 'actual',
          rows = points ?? []
        const dots = rows.map(([s, y, p], i) =>
          left ? [y, p, i] : [s, y - p, i],
        )
        const guide = left
          ? [{ coord: [0, 0] }, { coord: [3800, 3800] }]
          : [{ coord: [xAxis.min, 0] }, { coord: [xAxis.max, 0] }]
        chart.setOption(
          {
            ...base,
            grid,
            xAxis: left
              ? { ...energy, name: 'Daya terukur (kW)', nameGap: 28 }
              : xAxis,
            yAxis: left
              ? { ...energy, name: 'Prediksi (kW)' }
              : {
                  ...axis,
                  min: -800,
                  max: 800,
                  interval: 400,
                  name: 'Residual (kW)',
                  nameGap: tiny ? 39 : 44,
                },
            tooltip: {
              ...tip,
              trigger: 'item',
              formatter: (item: { value: number[] }) => {
                const [s, y, p, m] = rows[item.value[2]]
                return (
                  '<b>' +
                  bulanIndonesia[m - 1] +
                  ' · ' +
                  fmt(s) +
                  ' m/s</b><br>Terukur ' +
                  fmt(y) +
                  ' kW<br>Prediksi ' +
                  fmt(p) +
                  ' kW<br>Residual ' +
                  (y > p ? '+' : '') +
                  fmt(y - p) +
                  ' kW'
                )
              },
            },
            series: [
              {
                type: 'scatter',
                progressive: 0,
                data: dots,
                symbolSize: focus ? 4.8 : 3.8,
                itemStyle: { color: blue, opacity: focus ? 0.48 : 0.32 },
                emphasis: {
                  scale: 2,
                  itemStyle: { color: '#0a2c77', opacity: 1 },
                },
                markLine: {
                  silent: true,
                  symbol: 'none',
                  label: { show: false },
                  lineStyle: { type: 'dashed', width: 1.5, color: '#183858' },
                  data: [guide],
                },
                markArea:
                  !left && !focus
                    ? {
                        silent: true,
                        itemStyle: { color: 'rgba(57,140,252,.10)' },
                        data: [[{ xAxis: 8 }, { xAxis: 12 }]],
                      }
                    : undefined,
              },
            ],
          },
          true,
        )
      }
    }
    draw()
    let frame = 0
    const ob = new ResizeObserver(() => {
      if (
        !el.clientWidth ||
        !el.clientHeight ||
        (chart.getWidth() === el.clientWidth &&
          chart.getHeight() === el.clientHeight)
      )
        return
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        chart.resize()
        draw()
      })
    })
    ob.observe(el)
    return () => {
      ob.disconnect()
      cancelAnimationFrame(frame)
      chart.dispose()
    }
  }, [kind, focus, h, points])
  return (
    <div
      className={'wt6-plot wt6-' + kind}
      ref={ref}
      role="img"
      aria-label={
        h
          ? `${types[kind]}. Pada ${fmt(h.kecepatan, 1)} m/s, daya ${fmt(h.daya)} kW.`
          : types[kind]
      }
    />
  )
}
