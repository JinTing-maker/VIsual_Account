<template>
  <div class="space-y-6">
    <!-- 财务全景可视化看板 -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <!-- 左侧:资产负债结构剖析 -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <h2 class="text-xl font-bold text-gray-800 mb-4">资产负债结构剖析</h2>
        <AssetStructureChart
          v-if="dashboardData"
          :asset-structure="dashboardData.assetStructure"
          :liability-equity-structure="dashboardData.liabilityEquityStructure"
        />
      </div>

      <!-- 右侧:期初期末趋势演变 -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <h2 class="text-xl font-bold text-gray-800 mb-4">期初期末趋势演变</h2>
        <TrendChart
          v-if="dashboardData"
          :trend-data="dashboardData.trendData"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import AssetStructureChart from './AssetStructureChart.vue'
import TrendChart from './TrendChart.vue'
import type { DashboardData } from '@/types/dashboard'

defineProps<{
  dashboardData: DashboardData | null
  balanceVerified: boolean
}>()
</script>