<template>
  <div>
    <h3 class="text-lg font-semibold text-gray-800 mb-4">资产分布矩形树图</h3>
    <!-- Breadcrumb navigation -->
    <div v-if="breadcrumb.length > 0" class="flex items-center space-x-2 mb-4 text-sm">
      <button @click="goToLevel(-1)" class="text-blue-600 hover:text-blue-800 font-medium">资产</button>
      <template v-for="(item, index) in breadcrumb" :key="index">
        <span class="text-gray-400">></span>
        <button
          v-if="index < breadcrumb.length - 1"
          @click="goToLevel(index)"
          class="text-blue-600 hover:text-blue-800"
        >{{ item }}</button>
        <span v-else class="text-gray-700 font-medium">{{ item }}</span>
      </template>
    </div>
    <div ref="chartRef" style="height: 400px;"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import type { AccountDetail } from '@/types/reports'
import { generateTreemapOption } from '@/composables/useTreemapChart'

const props = defineProps<{
  accountDetails: Record<string, AccountDetail>
}>()

const chartRef = ref<HTMLElement | null>(null)
const breadcrumb = ref<string[]>([])
let chart: echarts.ECharts | null = null
let currentData: AccountDetail[] = []
let resizeTimer: ReturnType<typeof setTimeout> | null = null

function getCurrentData(): AccountDetail[] {
  if (breadcrumb.value.length === 0) {
    return Object.values(props.accountDetails)
  }
  // Walk the tree to current level
  let data = Object.values(props.accountDetails)
  for (const name of breadcrumb.value) {
    const found = data.find(d => d.name === name)
    if (found && found.children && found.children.length > 0) {
      data = found.children
    } else {
      break
    }
  }
  return data
}

function renderChart() {
  if (!chart) return
  currentData = getCurrentData()
  const option = generateTreemapOption(currentData)
  chart.setOption(option, true)
}

function handleChartClick(params: any) {
  const item = currentData.find(d => d.name === params.name)
  if (item && item.children && item.children.length > 0) {
    breadcrumb.value.push(params.name)
    renderChart()
  }
}

function goToLevel(index: number) {
  if (index < 0) {
    breadcrumb.value = []
  } else {
    breadcrumb.value = breadcrumb.value.slice(0, index + 1)
  }
  renderChart()
}

const handleResize = () => {
  if (resizeTimer) clearTimeout(resizeTimer)
  resizeTimer = setTimeout(() => chart?.resize(), 150)
}

onMounted(() => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value)
    chart.on('click', handleChartClick)
    renderChart()
    window.addEventListener('resize', handleResize)
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
})

watch(() => props.accountDetails, () => {
  breadcrumb.value = []
  renderChart()
}, { deep: true })
</script>
