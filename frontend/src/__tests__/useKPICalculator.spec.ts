import { describe, it, expect } from 'vitest'
import {
  calculateDebtAssetRatio,
  calculateCurrentRatio,
  calculateROE,
  calculateWorkingCapital,
  getKPIStatus,
  calculateAllKPIs,
  formatCurrency,
  formatPercentage,
} from '@/composables/useKPICalculator'

describe('calculateDebtAssetRatio', () => {
  it('calculates debt-to-asset ratio correctly', () => {
    expect(calculateDebtAssetRatio(800000, 2000000)).toBe(40.0)
  })
  it('returns 0 when totalAssets is 0', () => {
    expect(calculateDebtAssetRatio(100, 0)).toBe(0)
  })
})

describe('calculateCurrentRatio', () => {
  it('calculates current ratio correctly', () => {
    expect(calculateCurrentRatio(1000000, 600000)).toBeCloseTo(1.67, 2)
  })
  it('returns 0 when currentLiabilities is 0', () => {
    expect(calculateCurrentRatio(1000000, 0)).toBe(0)
  })
})

describe('calculateROE', () => {
  it('calculates ROE correctly', () => {
    expect(calculateROE(120000, 1000000)).toBe(12.0)
  })
  it('returns 0 when averageEquity is 0', () => {
    expect(calculateROE(100000, 0)).toBe(0)
  })
})

describe('calculateWorkingCapital', () => {
  it('calculates working capital correctly', () => {
    expect(calculateWorkingCapital(1000000, 600000)).toBe(400000)
  })
  it('returns negative when liabilities exceed assets', () => {
    expect(calculateWorkingCapital(500000, 1000000)).toBe(-500000)
  })
})

describe('getKPIStatus', () => {
  it('returns normal/danger for higherIsBetter=true', () => {
    expect(getKPIStatus(2.0, 1.5, 1.0, true)).toBe('normal')
    expect(getKPIStatus(1.3, 1.5, 1.0, true)).toBe('warning')
    expect(getKPIStatus(0.8, 1.5, 1.0, true)).toBe('danger')
  })
  it('returns normal/danger for higherIsBetter=false (debt ratio)', () => {
    expect(getKPIStatus(80, 70, 85, false)).toBe('warning')
    expect(getKPIStatus(90, 70, 85, false)).toBe('danger')
    expect(getKPIStatus(60, 70, 85, false)).toBe('normal')
  })
})

describe('calculateAllKPIs', () => {
  it('calculates all KPIs correctly', () => {
    const result = calculateAllKPIs(2000000, 800000, 1200000, 1000000, 600000, 120000, 1100000)
    expect(result.debtAssetRatio).toBe(40.0)
    expect(result.currentRatio).toBeCloseTo(1.67, 2)
    expect(result.workingCapital).toBe(400000)
  })
})

describe('formatCurrency', () => {
  it('formats positive amounts', () => {
    expect(formatCurrency(1234567.89)).toBe('1,234,567.89')
  })
  it('shows dash for zero', () => {
    expect(formatCurrency(0)).toBe('-')
  })
  it('wraps negatives in parentheses', () => {
    expect(formatCurrency(-5000)).toBe('(5,000.00)')
  })
})

describe('formatPercentage', () => {
  it('formats percentage correctly', () => {
    expect(formatPercentage(42.5)).toBe('42.5%')
  })
})

// Date validation tests
describe('date validation', () => {
  function validatePeriodRange(start: string, end: string): boolean {
    if (!start || !end) return false
    return end >= start
  }

  it('allows valid period range', () => {
    expect(validatePeriodRange('2026-01', '2026-06')).toBe(true)
  })
  it('allows same month', () => {
    expect(validatePeriodRange('2026-06', '2026-06')).toBe(true)
  })
  it('rejects invalid period range', () => {
    expect(validatePeriodRange('2026-06', '2026-01')).toBe(false)
  })
  it('rejects empty periods', () => {
    expect(validatePeriodRange('', '2026-06')).toBe(false)
  })
})
