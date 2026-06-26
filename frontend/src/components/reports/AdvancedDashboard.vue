<template>
  <div class="space-y-6">
    <!-- Error State -->
    <div v-if="error" class="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
      <svg class="mx-auto h-12 w-12 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
      </svg>
      <p class="mt-4 text-red-700 font-medium">{{ error }}</p>
      <el-button type="primary" class="mt-4" @click="$emit('retry')">重新加载</el-button>
    </div>

    <!-- Loading State -->
    <template v-else-if="loading">
      <div class="space-y-6">
        <!-- KPI skeleton row -->
        <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
          <el-skeleton v-for="i in 4" :key="i" animated>
            <template #template>
              <div class="bg-white rounded-lg shadow-lg p-6">
                <el-skeleton-item variant="text" style="width: 60%; height: 16px" />
                <el-skeleton-item variant="text" style="width: 40%; height: 32px; margin-top: 12px" />
                <el-skeleton-item variant="text" style="width: 80%; height: 14px; margin-top: 8px" />
              </div>
            </template>
          </el-skeleton>
        </div>
        <!-- Chart skeleton rows -->
        <div v-for="i in 4" :key="'chart-'+i" class="bg-white rounded-lg shadow-lg p-6">
          <el-skeleton animated>
            <template #template>
              <el-skeleton-item variant="text" style="width: 40%; height: 20px" />
              <el-skeleton-item variant="rect" style="width: 100%; height: 350px; margin-top: 16px" />
            </template>
          </el-skeleton>
        </div>
      </div>
    </template>

    <!-- Normal Content -->
    <template v-else>
      <!-- Balance Warning -->
      <div v-if="!isBalanced" class="bg-yellow-50 border border-yellow-300 rounded-lg p-4">
        <p class="font-semibold text-yellow-800">⚠️ 数据不平衡警告</p>
        <p class="text-sm text-yellow-700">资产总计 (¥{{ totalAssets.toLocaleString() }}) ≠ 负债+所有者权益 (¥{{ totalLiabilitiesEquity.toLocaleString() }})</p>
      </div>

      <!-- Row 1: KPI Cards (KPICards handles its own grid internally) -->
      <KPICards :kpi-data="kpiData" :thresholds="thresholds" />

      <!-- Row 2: Treemap + Balance Comparison -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div class="bg-white rounded-lg shadow-lg p-6">
          <AssetTreemap :account-details="dashboardData.accountDetails" />
        </div>
        <div class="bg-white rounded-lg shadow-lg p-6">
          <BalanceComparisonChart
            :asset-structure="dashboardData.assetStructure"
            :liability-equity-structure="dashboardData.liabilityEquityStructure"
          />
        </div>
      </div>

      <!-- Row 3: Waterfall -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <WorkingCapitalWaterfall
          :current-assets="currentAssetsAmount"
          :short-term-borrowing="shortTermBorrowing"
          :accounts-payable="accountsPayable"
          :other-current-liabilities="otherCurrentLiabilities"
        />
      </div>

      <!-- Row 4: Trend Chart -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <TrendAnalysisChart :trend-data="dashboardData.trendData" />
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { DashboardDataV2, KPIData } from '@/types/reports'
import type { ThresholdConfig } from '@/types/thresholds'
import KPICards from './KPICards.vue'
import AssetTreemap from './AssetTreemap.vue'
import BalanceComparisonChart from './BalanceComparisonChart.vue'
import WorkingCapitalWaterfall from './WorkingCapitalWaterfall.vue'
import TrendAnalysisChart from './TrendAnalysisChart.vue'

const props = defineProps<{
  dashboardData: DashboardDataV2
  kpiData: KPIData
  thresholds: ThresholdConfig
  loading?: boolean
  error?: string | null
}>()

defineEmits<{
  retry: []
}>()

const totalAssets = computed(() =>
  props.dashboardData.assetStructure.reduce((sum, item) => sum + item.amount, 0)
)
const totalLiabilitiesEquity = computed(() =>
  props.dashboardData.liabilityEquityStructure.reduce((sum, item) => sum + item.amount, 0)
)
const isBalanced = computed(() => Math.abs(totalAssets.value - totalLiabilitiesEquity.value) < 0.01)

const currentAssetsAmount = computed(() => {
  const item = props.dashboardData.assetStructure.find(s => s.category.includes('流动'))
  return item ? item.amount : 0
})
const currentLiabilitiesAmount = computed(() => {
  const item = props.dashboardData.liabilityEquityStructure.find(s => s.category.includes('流动负债'))
  return item ? item.amount : 0
})

const shortTermBorrowing = computed(() => Math.round(currentLiabilitiesAmount.value * 0.55))
const accountsPayable = computed(() => Math.round(currentLiabilitiesAmount.value * 0.30))
const otherCurrentLiabilities = computed(() =>
  currentLiabilitiesAmount.value - shortTermBorrowing.value - accountsPayable.value
)
</script>
