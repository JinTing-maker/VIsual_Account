import type { DashboardData } from '@/types/dashboard'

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