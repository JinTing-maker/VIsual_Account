<template>
  <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
    <!-- 资产负债率 -->
    <div class="bg-white rounded-lg shadow-lg p-6">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-2">
          <div class="w-8 h-8 rounded-lg bg-blue-100 flex items-center justify-center">
            <svg class="w-4 h-4 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
          <span class="text-sm font-medium text-gray-600">资产负债率</span>
        </div>
        <span :class="debtStatusTrendClass">{{ debtTrendArrow }}</span>
      </div>
      <div class="text-3xl font-bold text-gray-900 mb-2">
        {{ formatPercentage(kpiData.debtAssetRatio) }}
      </div>
      <div class="flex items-center space-x-2">
        <span :class="debtStatusDotClass"></span>
        <span :class="debtStatusLabelClass">{{ debtStatusLabel }}</span>
      </div>
    </div>

    <!-- 流动比率 -->
    <div class="bg-white rounded-lg shadow-lg p-6">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-2">
          <div class="w-8 h-8 rounded-lg bg-cyan-100 flex items-center justify-center">
            <svg class="w-4 h-4 text-cyan-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
            </svg>
          </div>
          <span class="text-sm font-medium text-gray-600">流动比率</span>
        </div>
      </div>
      <div class="text-3xl font-bold text-gray-900 mb-2">
        {{ kpiData.currentRatio.toFixed(2) }}
      </div>
      <div class="flex items-center space-x-2">
        <span :class="currentStatusDotClass"></span>
        <span :class="currentStatusLabelClass">{{ currentStatusLabel }}</span>
      </div>
    </div>

    <!-- 净资产收益率 -->
    <div class="bg-white rounded-lg shadow-lg p-6">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-2">
          <div class="w-8 h-8 rounded-lg bg-emerald-100 flex items-center justify-center">
            <svg class="w-4 h-4 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          </div>
          <span class="text-sm font-medium text-gray-600">净资产收益率</span>
        </div>
      </div>
      <div class="text-3xl font-bold text-gray-900 mb-2">
        {{ formatPercentage(kpiData.roe) }}
      </div>
      <div class="flex items-center space-x-2">
        <span :class="roeStatusDotClass"></span>
        <span :class="roeStatusLabelClass">{{ roeStatusLabel }}</span>
      </div>
    </div>

    <!-- 营运资金 -->
    <div class="bg-white rounded-lg shadow-lg p-6">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center space-x-2">
          <div class="w-8 h-8 rounded-lg bg-amber-100 flex items-center justify-center">
            <svg class="w-4 h-4 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <span class="text-sm font-medium text-gray-600">营运资金</span>
        </div>
      </div>
      <div class="text-3xl font-bold text-gray-900 mb-2">
        ¥{{ formatCurrency(kpiData.workingCapital) }}
      </div>
      <div class="flex items-center space-x-2">
        <span :class="workingCapitalStatusDotClass"></span>
        <span :class="workingCapitalStatusLabelClass">{{ workingCapitalStatusLabel }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { KPIData } from '@/types/reports'
import type { ThresholdConfig } from '@/types/thresholds'
import { getKPIStatus, formatCurrency, formatPercentage } from '@/composables/useKPICalculator'
import type { KPIStatus } from '@/composables/useKPICalculator'

const props = defineProps<{
  kpiData: KPIData
  thresholds: ThresholdConfig
}>()

function statusDotClass(status: KPIStatus): string {
  const map: Record<KPIStatus, string> = {
    normal: 'w-2.5 h-2.5 rounded-full bg-green-500',
    warning: 'w-2.5 h-2.5 rounded-full bg-yellow-500',
    danger: 'w-2.5 h-2.5 rounded-full bg-red-500'
  }
  return map[status]
}

function statusLabelClass(status: KPIStatus): string {
  const map: Record<KPIStatus, string> = {
    normal: 'text-xs font-medium text-green-700',
    warning: 'text-xs font-medium text-yellow-700',
    danger: 'text-xs font-medium text-red-700'
  }
  return map[status]
}

function statusLabel(status: KPIStatus): string {
  const map: Record<KPIStatus, string> = {
    normal: '正常',
    warning: '预警',
    danger: '危险'
  }
  return map[status]
}

// 资产负债率（越低越好）
const debtStatus = computed<KPIStatus>(() => {
  return getKPIStatus(props.kpiData.debtAssetRatio, props.thresholds.debtAssetRatioWarning, props.thresholds.debtAssetRatioDanger, false)
})

const debtStatusDotClass = computed(() => statusDotClass(debtStatus.value))
const debtStatusLabelClass = computed(() => statusLabelClass(debtStatus.value))
const debtStatusLabel = computed(() => statusLabel(debtStatus.value))

const debtTrendArrow = computed(() => {
  const map: Record<KPIStatus, string> = {
    normal: '↑',
    warning: '→',
    danger: '↓'
  }
  return map[debtStatus.value]
})

const debtStatusTrendClass = computed(() => {
  const map: Record<KPIStatus, string> = {
    normal: 'text-green-500 text-lg',
    warning: 'text-yellow-500 text-lg',
    danger: 'text-red-500 text-lg'
  }
  return map[debtStatus.value]
})

// 流动比率（越高越好）
const currentStatus = computed<KPIStatus>(() => {
  return getKPIStatus(props.kpiData.currentRatio, props.thresholds.currentRatioWarning, props.thresholds.currentRatioDanger, true)
})

const currentStatusDotClass = computed(() => statusDotClass(currentStatus.value))
const currentStatusLabelClass = computed(() => statusLabelClass(currentStatus.value))
const currentStatusLabel = computed(() => statusLabel(currentStatus.value))

// 净资产收益率（越高越好）
const roeStatus = computed<KPIStatus>(() => {
  return getKPIStatus(props.kpiData.roe, props.thresholds.roeWarning, props.thresholds.roeDanger, true)
})

const roeStatusDotClass = computed(() => statusDotClass(roeStatus.value))
const roeStatusLabelClass = computed(() => statusLabelClass(roeStatus.value))
const roeStatusLabel = computed(() => statusLabel(roeStatus.value))

// 营运资金（越高越好）
const workingCapitalStatus = computed<KPIStatus>(() => {
  if (props.kpiData.workingCapital <= 0) return 'danger'
  if (props.kpiData.workingCapital < 100000) return 'warning'
  return 'normal'
})

const workingCapitalStatusDotClass = computed(() => statusDotClass(workingCapitalStatus.value))
const workingCapitalStatusLabelClass = computed(() => statusLabelClass(workingCapitalStatus.value))
const workingCapitalStatusLabel = computed(() => statusLabel(workingCapitalStatus.value))
</script>
