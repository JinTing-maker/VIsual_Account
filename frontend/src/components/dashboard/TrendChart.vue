<template>
  <div ref="chartContainer" class="w-full h-500px"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import { generateTrendChartOption } from '@/composables/useTrendChart'
import type { TrendData } from '@/types/dashboard'

const props = defineProps<{
  trendData: TrendData[]
}>()

const chartContainer = ref<HTMLDivElement>()
let chartInstance: echarts.ECharts | null = null

// 初始化图表
const initChart = () => {
  if (!chartContainer.value) return

  chartInstance = echarts.init(chartContainer.value)
  const option = generateTrendChartOption(props.trendData)
  chartInstance.setOption(option)
}

// 更新图表数据
const updateChart = () => {
  if (!chartInstance) return

  const option = generateTrendChartOption(props.trendData)
  chartInstance.setOption(option)
}

// 监听数据变化
watch(() => props.trendData, updateChart, { deep: true })

// 监听窗口大小变化
const handleResize = () => {
  if (chartInstance) {
    chartInstance.resize()
  }
}

onMounted(() => {
  initChart()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.h-500px {
  height: 500px;
}
</style>