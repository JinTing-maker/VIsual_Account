<template>
  <div>
    <h3 class="text-lg font-semibold text-gray-800 mb-4">期初期末多维趋势</h3>
    <div ref="chartRef" style="height: 400px;"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import type { TrendDataPoint } from '@/types/reports'

const props = defineProps<{
  trendData: TrendDataPoint[]
}>()

const chartRef = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let resizeTimer: ReturnType<typeof setTimeout> | null = null

function renderChart() {
  if (!chart || !props.trendData.length) return

  const option: echarts.EChartsOption = {
    title: {
      text: '期初期末多维趋势',
      left: 'center',
      textStyle: { fontSize: 16, fontWeight: 'bold' }
    },
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const period = params[0]?.axisValue ?? ''
        let html = `<div style="font-weight:bold;margin-bottom:4px">${period}</div>`
        params.forEach((p: any) => {
          if (p.seriesName === '变动率') {
            html += `<div>${p.marker} ${p.seriesName}: ${p.value}%</div>`
          } else {
            html += `<div>${p.marker} ${p.seriesName}: ¥${(p.value ?? 0).toLocaleString()}</div>`
          }
        })
        return html
      }
    },
    legend: {
      data: ['期初余额', '期末余额', '变动率'],
      bottom: 0
    },
    grid: { left: '3%', right: '4%', bottom: '12%', top: '40px', containLabel: true },
    xAxis: {
      type: 'category',
      data: props.trendData.map(d => d.period),
      axisLabel: { rotate: 30 }
    },
    yAxis: [
      {
        type: 'value',
        name: '金额 (万元)',
        axisLabel: { formatter: (v: number) => (v / 10000).toFixed(0) + '万' }
      },
      {
        type: 'value',
        name: '变动率 (%)',
        axisLabel: { formatter: (v: number) => v + '%' }
      }
    ],
    series: [
      {
        name: '期初余额',
        type: 'bar',
        data: props.trendData.map(d => d.openingBalance),
        itemStyle: { color: '#93C5FD', borderRadius: [4, 4, 0, 0] }
      },
      {
        name: '期末余额',
        type: 'bar',
        data: props.trendData.map(d => d.closingBalance),
        itemStyle: { color: '#3B82F6', borderRadius: [4, 4, 0, 0] }
      },
      {
        name: '变动率',
        type: 'line',
        yAxisIndex: 1,
        data: props.trendData.map(d => {
          if (d.openingBalance === 0) return 0
          return +((d.closingBalance - d.openingBalance) / d.openingBalance * 100).toFixed(1)
        }),
        itemStyle: { color: '#EF4444' },
        lineStyle: { type: 'dashed', width: 2 },
        symbol: 'circle',
        symbolSize: 8
      }
    ]
  }

  chart.setOption(option, true)
}

const handleResize = () => {
  if (resizeTimer) clearTimeout(resizeTimer)
  resizeTimer = setTimeout(() => chart?.resize(), 150)
}

onMounted(() => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value)
    renderChart()
    window.addEventListener('resize', handleResize)
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
})

watch(() => props.trendData, () => renderChart(), { deep: true })
</script>
