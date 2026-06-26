/**
 * 金额格式化工具函数
 * 将数字格式化为会计金额格式,支持千分位分隔
 */

export function formatAmount(amount: number): string {
  // 处理负数
  const isNegative = amount < 0
  const absAmount = Math.abs(amount)

  // 千分位分隔
  const formatted = absAmount.toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })

  return isNegative ? `-${formatted}` : formatted
}

/**
 * 计算百分比
 */
export function calculatePercentage(amount: number, total: number): string {
  if (total === 0) return '0.00'
  const percentage = (amount / total) * 100
  return percentage.toFixed(2)
}