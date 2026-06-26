<template>
  <div>
    <h3 class="text-lg font-semibold text-gray-800 mb-4">营运资金瀑布图</h3>
    <div ref="chartRef" style="height: 450px;"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import { generateWaterfallOption, type WaterfallItem } from '@/composables/useWaterfallChart'

const props = defineProps<{
  currentAssets: number
  shortTermBorrowing: number
  accountsPayable: number
  otherCurrentLiabilities: number
}>()

const chartRef = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let resizeTimer: ReturnType<typeof setTimeout> | null = null

const waterfallItems = computed<WaterfallItem[]>(() => [
  { name: '流动资产(+)', value: props.currentAssets },
  { name: '短期借款(-)', value: -props.shortTermBorrowing },
  { name: '应付账款(-)', value: -props.accountsPayable },
  { name: '其他流动负债(-)', value: -props.otherCurrentLiabilities },
  { name: '净营运资金', value: props.currentAssets - props.shortTermBorrowing - props.accountsPayable - props.otherCurrentLiabilities }
])

function renderChart() {
  if (!chart) return
  const option = generateWaterfallOption(waterfallItems.value)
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

watch(() => [props.currentAssets, props.shortTermBorrowing, props.accountsPayable, props.otherCurrentLiabilities], () => {
  renderChart()
}, { deep: true })
</script>
