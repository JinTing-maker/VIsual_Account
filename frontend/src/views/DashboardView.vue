<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 页面标题 -->
    <header class="bg-white shadow-md">
      <div class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        <h1 class="text-3xl font-bold text-gray-900">可视化分析看板</h1>
        <p class="mt-2 text-sm text-gray-600">会计核算系统 - 财务全景可视化</p>
      </div>
    </header>

    <main class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
      <!-- 期间选择器 -->
      <PeriodSelector
        :loading="loading"
        @query="handleQuery"
      />

      <!-- Dashboard 内容 -->
      <AdvancedDashboard
        :dashboard-data="dashboardDataV2"
        :kpi-data="kpiData"
        :thresholds="thresholds"
        :loading="loading"
        :error="dashboardStore.error"
        @retry="retryLastQuery"
      />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useDashboardStore } from '@/stores/dashboard'
import { useThresholdsStore } from '@/stores/thresholds'
import { calculateAllKPIs } from '@/composables/useKPICalculator'
import { generateMockDashboardDataV2 } from '@/services/mockDataService'
import type { DashboardDataV2, KPIData } from '@/types/reports'
import type { ThresholdConfig } from '@/types/thresholds'
import PeriodSelector from '@/components/dashboard/PeriodSelector.vue'
import AdvancedDashboard from '@/components/reports/AdvancedDashboard.vue'

const dashboardStore = useDashboardStore()
const thresholdsStore = useThresholdsStore()

// 记录最后一次查询参数，用于重试
const lastStartPeriod = ref<string>('')
const lastEndPeriod = ref<string>('')

const loading = computed(() => dashboardStore.loading)

// 转换 store 数据为 DashboardDataV2 格式
const dashboardDataV2 = computed<DashboardDataV2>(() => {
  const data = dashboardStore.dashboardData
  if (!data) {
    return generateMockDashboardDataV2(lastEndPeriod.value || '2026-06')
  }
  return {
    period: data.period,
    assetStructure: data.assetStructure,
    liabilityEquityStructure: data.liabilityEquityStructure,
    trendData: data.trendData.map(t => ({
      period: t.category,
      openingBalance: t.openingAmount,
      closingBalance: t.closingAmount,
    })),
    accountDetails: (data as any).accountDetails || {},
    totalAssets: data.assetStructure.reduce((sum, item) => sum + item.amount, 0),
    totalLiabilities: data.liabilityEquityStructure
      .filter(item => item.category.includes('负债'))
      .reduce((sum, item) => sum + item.amount, 0),
    totalEquity: data.liabilityEquityStructure
      .filter(item => !item.category.includes('负债'))
      .reduce((sum, item) => sum + item.amount, 0),
  }
})

// KPI 数据
const kpiData = computed<KPIData>(() => {
  const d = dashboardDataV2.value
  const currentAssets = d.assetStructure.find(s => s.category.includes('流动'))?.amount ?? 0
  const currentLiabilities = d.liabilityEquityStructure.find(s => s.category.includes('流动负债'))?.amount ?? 0
  return calculateAllKPIs(
    d.totalAssets,
    d.totalLiabilities,
    d.totalEquity,
    currentAssets,
    currentLiabilities,
    0,
    d.totalEquity * 0.9,
  )
})

// 阈值配置
const thresholds = computed<ThresholdConfig>(() => thresholdsStore.thresholds)

// 处理查询
const handleQuery = async (startPeriod: string, endPeriod: string) => {
  lastStartPeriod.value = startPeriod
  lastEndPeriod.value = endPeriod
  await dashboardStore.loadDashboardData(startPeriod, endPeriod)
}

// 重试上次查询
const retryLastQuery = () => {
  if (lastStartPeriod.value && lastEndPeriod.value) {
    handleQuery(lastStartPeriod.value, lastEndPeriod.value)
  }
}
</script>
