import type { DashboardData } from '@/types/dashboard'
import type { DashboardDataV2, AccountDetail } from '@/types/reports'

/**
 * 生成符合会计恒等式的 Mock Dashboard 数据
 * 资产总计 = 负债总计 + 所有者权益总计
 */
export function generateMockDashboardData(period: string): DashboardData {
  // 基础金额
  const currentAssets = 800000
  const nonCurrentAssets = 1200000
  const currentLiabilities = 400000
  const nonCurrentLiabilities = 300000
  const ownersEquity = 1300000

  // 资产总计 = 流动资产 + 非流动资产
  const totalAssets = currentAssets + nonCurrentAssets
  // 负债及权益总计 = 流动负债 + 非流动负债 + 所有者权益
  const totalLiabilitiesEquity = currentLiabilities + nonCurrentLiabilities + ownersEquity

  // 验证会计恒等式
  if (totalAssets !== totalLiabilitiesEquity) {
    console.error('会计恒等式验证失败:', {
      totalAssets,
      totalLiabilitiesEquity,
      difference: totalAssets - totalLiabilitiesEquity
    })
  }

  return {
    period,
    assetStructure: [
      {
        category: '流动资产',
        amount: currentAssets,
        percentage: (currentAssets / totalAssets * 100).toFixed(2) as unknown as number
      },
      {
        category: '非流动资产',
        amount: nonCurrentAssets,
        percentage: (nonCurrentAssets / totalAssets * 100).toFixed(2) as unknown as number
      }
    ],
    liabilityEquityStructure: [
      {
        category: '流动负债',
        amount: currentLiabilities,
        percentage: (currentLiabilities / totalLiabilitiesEquity * 100).toFixed(2) as unknown as number
      },
      {
        category: '非流动负债',
        amount: nonCurrentLiabilities,
        percentage: (nonCurrentLiabilities / totalLiabilitiesEquity * 100).toFixed(2) as unknown as number
      },
      {
        category: '所有者权益',
        amount: ownersEquity,
        percentage: (ownersEquity / totalLiabilitiesEquity * 100).toFixed(2) as unknown as number
      }
    ],
    trendData: [
      {
        category: '流动资产',
        openingAmount: 750000,
        closingAmount: currentAssets,
        change: currentAssets - 750000
      },
      {
        category: '非流动资产',
        openingAmount: 1150000,
        closingAmount: nonCurrentAssets,
        change: nonCurrentAssets - 1150000
      },
      {
        category: '流动负债',
        openingAmount: 380000,
        closingAmount: currentLiabilities,
        change: currentLiabilities - 380000
      },
      {
        category: '非流动负债',
        openingAmount: 280000,
        closingAmount: nonCurrentLiabilities,
        change: nonCurrentLiabilities - 280000
      },
      {
        category: '所有者权益',
        openingAmount: 1240000,
        closingAmount: ownersEquity,
        change: ownersEquity - 1240000
      }
    ],
    assetItems: [
      {
        accountCode: '1001',
        accountName: '流动资产',
        openingAmount: 750000,
        closingAmount: currentAssets,
        level: 1
      },
      {
        accountCode: '100101',
        accountName: '货币资金',
        openingAmount: 320000,
        closingAmount: 350000,
        level: 2
      },
      {
        accountCode: '100102',
        accountName: '应收账款',
        openingAmount: 180000,
        closingAmount: 200000,
        level: 2
      },
      {
        accountCode: '100103',
        accountName: '存货',
        openingAmount: 250000,
        closingAmount: 250000,
        level: 2
      },
      {
        accountCode: '2001',
        accountName: '非流动资产',
        openingAmount: 1150000,
        closingAmount: nonCurrentAssets,
        level: 1
      },
      {
        accountCode: '200101',
        accountName: '固定资产',
        openingAmount: 900000,
        closingAmount: 950000,
        level: 2
      },
      {
        accountCode: '200102',
        accountName: '无形资产',
        openingAmount: 250000,
        closingAmount: 250000,
        level: 2
      }
    ],
    liabilityEquityItems: [
      {
        accountCode: '3001',
        accountName: '流动负债',
        openingAmount: 380000,
        closingAmount: currentLiabilities,
        level: 1
      },
      {
        accountCode: '300101',
        accountName: '短期借款',
        openingAmount: 200000,
        closingAmount: 220000,
        level: 2
      },
      {
        accountCode: '300102',
        accountName: '应付账款',
        openingAmount: 180000,
        closingAmount: 180000,
        level: 2
      },
      {
        accountCode: '4001',
        accountName: '非流动负债',
        openingAmount: 280000,
        closingAmount: nonCurrentLiabilities,
        level: 1
      },
      {
        accountCode: '400101',
        accountName: '长期借款',
        openingAmount: 280000,
        closingAmount: 300000,
        level: 2
      },
      {
        accountCode: '5001',
        accountName: '所有者权益',
        openingAmount: 1240000,
        closingAmount: ownersEquity,
        level: 1
      },
      {
        accountCode: '500101',
        accountName: '实收资本',
        openingAmount: 1000000,
        closingAmount: 1000000,
        level: 2
      },
      {
        accountCode: '500102',
        accountName: '盈余公积',
        openingAmount: 150000,
        closingAmount: 160000,
        level: 2
      },
      {
        accountCode: '500103',
        accountName: '未分配利润',
        openingAmount: 90000,
        closingAmount: 140000,
        level: 2
      }
    ]
  }
}

/**
 * 生成增强版 Mock Dashboard 数据（V2），包含二级科目层级
 * 资产总计 = 负债总计 + 所有者权益总计
 */
export function generateMockDashboardDataV2(period: string): DashboardDataV2 {
  const accountDetails: Record<string, AccountDetail> = {
    '1001': { code: '1001', name: '库存现金', amount: 50000 },
    '1002': {
      code: '1002',
      name: '银行存款',
      amount: 450000,
      children: [
        { code: '100201', name: '工商银行', amount: 300000 },
        { code: '100202', name: '建设银行', amount: 150000 }
      ]
    },
    '1012': { code: '1012', name: '其他货币资金', amount: 50000 },
    '1122': {
      code: '1122',
      name: '应收账款',
      amount: 200000,
      children: [
        { code: '112201', name: '客户A', amount: 120000 },
        { code: '112202', name: '客户B', amount: 80000 }
      ]
    },
    '1401': {
      code: '1401',
      name: '存货',
      amount: 250000,
      children: [
        { code: '140101', name: '原材料', amount: 150000 },
        { code: '140102', name: '库存商品', amount: 100000 }
      ]
    },
    '1601': {
      code: '1601',
      name: '固定资产',
      amount: 950000,
      children: [
        { code: '160101', name: '房屋建筑物', amount: 700000 },
        { code: '160102', name: '机器设备', amount: 250000 }
      ]
    },
    '2001': { code: '2001', name: '短期借款', amount: 220000 },
    '2202': {
      code: '2202',
      name: '应付账款',
      amount: 180000,
      children: [
        { code: '220201', name: '供应商A', amount: 100000 },
        { code: '220202', name: '供应商B', amount: 80000 }
      ]
    },
    '4001': { code: '4001', name: '实收资本', amount: 1000000 },
    '4104': { code: '4104', name: '未分配利润', amount: 140000 }
  }

  const totalAssets = 2000000
  const totalLiabilities = 800000
  const totalEquity = 1200000

  return {
    period,
    assetStructure: [
      { category: '流动资产', amount: 1000000, percentage: 50.0 },
      { category: '非流动资产', amount: 1000000, percentage: 50.0 }
    ],
    liabilityEquityStructure: [
      { category: '流动负债', amount: 500000, percentage: 25.0 },
      { category: '非流动负债', amount: 300000, percentage: 15.0 },
      { category: '所有者权益', amount: 1200000, percentage: 60.0 }
    ],
    trendData: [
      { period: '2026-01', openingBalance: 1850000, closingBalance: 1870000 },
      { period: '2026-02', openingBalance: 1870000, closingBalance: 1900000 },
      { period: '2026-03', openingBalance: 1900000, closingBalance: 1920000 },
      { period: '2026-04', openingBalance: 1920000, closingBalance: 1950000 },
      { period: '2026-05', openingBalance: 1950000, closingBalance: 1980000 },
      { period: '2026-06', openingBalance: 1980000, closingBalance: totalAssets }
    ],
    accountDetails,
    totalAssets,
    totalLiabilities,
    totalEquity
  }
}