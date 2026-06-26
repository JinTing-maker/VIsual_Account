<template>
  <div>
    <h3 class="text-lg font-semibold text-gray-800 mb-4">资产负债对比</h3>
    <div ref="chartRef" style="height: 400px;"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import type { StructureItem } from '@/types/reports'
import { generateBalanceComparisonOption } from '@/composables/useBalanceComparisonChart'

const props = defineProps<{
  assetStructure: StructureItem[]
  liabilityEquityStructure: StructureItem[]
}>()

const chartRef = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let resizeTimer: ReturnType<typeof setTimeout> | null = null

function renderChart() {
  if (!chart) return

  const option = generateBalanceComparisonOption({
    leftSide: props.assetStructure.map(item => ({
      name: item.category,
      value: item.amount
    })),
    rightSide: props.liabilityEquityStructure.map(item => ({
      name: item.category,
      value: item.amount
    }))
  })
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

watch(() => [props.assetStructure, props.liabilityEquityStructure], () => {
  renderChart()
}, { deep: true })
</script>
