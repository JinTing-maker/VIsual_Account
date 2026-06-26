import type { KPIData } from '@/types/reports'

export function calculateDebtAssetRatio(totalLiabilities: number, totalAssets: number): number {
  if (totalAssets === 0) return 0
  return +(totalLiabilities / totalAssets * 100).toFixed(1)
}

export function calculateCurrentRatio(currentAssets: number, currentLiabilities: number): number {
  if (currentLiabilities === 0) return 0
  return +(currentAssets / currentLiabilities).toFixed(2)
}

export function calculateROE(netProfit: number, averageEquity: number): number {
  if (averageEquity === 0) return 0
  return +(netProfit / averageEquity * 100).toFixed(1)
}

export function calculateWorkingCapital(currentAssets: number, currentLiabilities: number): number {
  return currentAssets - currentLiabilities
}

export type KPIStatus = 'normal' | 'warning' | 'danger'

export function getKPIStatus(value: number, warning: number, danger: number, higherIsBetter: boolean = true): KPIStatus {
  if (higherIsBetter) {
    if (value <= danger) return 'danger'
    if (value <= warning) return 'warning'
    return 'normal'
  } else {
    if (value >= danger) return 'danger'
    if (value >= warning) return 'warning'
    return 'normal'
  }
}

export function calculateAllKPIs(
  totalAssets: number,
  totalLiabilities: number,
  totalEquity: number,
  currentAssets: number,
  currentLiabilities: number,
  netProfit: number,
  prevEquity: number
): KPIData {
  const averageEquity = (totalEquity + prevEquity) / 2
  return {
    debtAssetRatio: calculateDebtAssetRatio(totalLiabilities, totalAssets),
    currentRatio: calculateCurrentRatio(currentAssets, currentLiabilities),
    roe: calculateROE(netProfit, averageEquity),
    workingCapital: calculateWorkingCapital(currentAssets, currentLiabilities),
  }
}

export function formatCurrency(amount: number): string {
  if (amount === 0) return '-'
  const abs = Math.abs(amount).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return amount < 0 ? `(${abs})` : abs
}

export function formatPercentage(value: number): string {
  return `${value.toFixed(1)}%`
}
