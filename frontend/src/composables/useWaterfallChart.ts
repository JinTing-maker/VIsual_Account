import type { EChartsOption } from 'echarts'

export interface WaterfallItem {
  name: string
  value: number
}

export function generateWaterfallOption(items: WaterfallItem[]): EChartsOption {
  let runningTotal = 0
  const baseData: any[] = []
  const barData: any[] = []

  items.forEach((item, index) => {
    const isTotal = index === items.length - 1
    const color = isTotal ? '#3B82F6' : (item.value >= 0 ? '#10B981' : '#EF4444')

    if (isTotal) {
      baseData.push({ name: item.name, value: 0, itemStyle: { color: 'transparent' } })
      barData.push({ name: item.name, value: runningTotal + item.value, itemStyle: { color } })
    } else {
      baseData.push({ name: item.name, value: runningTotal, itemStyle: { color: 'transparent' } })
      barData.push({ name: item.name, value: item.value, itemStyle: { color } })
      runningTotal += item.value
    }
  })

  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const val = params[1]?.value ?? 0
        const base = params[0]?.value ?? 0
        const diff = val - base
        const sign = diff >= 0 ? '+' : ''
        return `${params[0]?.name}<br/>${sign}¥${Math.abs(diff).toLocaleString()}`
      }
    },
    xAxis: { type: 'category', data: items.map(i => i.name), axisLabel: { rotate: 30, fontSize: 11 } },
    yAxis: { type: 'value', axisLabel: { formatter: (v: number) => `¥${(v / 10000).toFixed(0)}万` } },
    series: [
      { type: 'bar', stack: 'waterfall', data: baseData, barGap: 0, barWidth: '40%', emphasis: { itemStyle: { color: 'transparent' } } },
      { type: 'bar', stack: 'waterfall', data: barData, barWidth: '40%', label: { show: true, position: 'top', formatter: (p: any) => { const diff = p.value - (baseData[p.dataIndex]?.value ?? 0); const sign = diff >= 0 ? '+' : ''; return `${sign}¥${(Math.abs(diff) / 10000).toFixed(0)}万` } } }
    ]
  }
}
