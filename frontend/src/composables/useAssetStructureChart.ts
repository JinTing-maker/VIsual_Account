import type { AssetStructure, LiabilityEquityStructure } from '@/types/dashboard'

/**
 * 生成资产负债结构图配置
 * 双层嵌套环形图:内环显示资产结构,外环显示负债权益结构
 */
export function generateAssetStructureChartOption(
  assetStructure: AssetStructure[],
  liabilityEquityStructure: LiabilityEquityStructure[]
): any {
  // 内环数据:资产结构
  const innerData = assetStructure.map(item => ({
    name: item.category,
    value: item.amount
  }))

  // 外环数据:负债权益结构
  const outerData = liabilityEquityStructure.map(item => ({
    name: item.category,
    value: item.amount
  }))

  // 计算总计
  const totalAssets = assetStructure.reduce((sum: number, item: AssetStructure) => sum + item.amount, 0)
  const totalLiabilitiesEquity = liabilityEquityStructure.reduce((sum: number, item: LiabilityEquityStructure) => sum + item.amount, 0)

  return {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#E5E7EB',
      borderWidth: 1,
      padding: [12, 16],
      textStyle: {
        color: '#374151',
        fontSize: 14
      },
      formatter: (params: any) => {
        const percentage = ((params.value / (params.seriesIndex === 0 ? totalAssets : totalLiabilitiesEquity)) * 100).toFixed(2)
        return `
          <div style="font-weight: 600; margin-bottom: 8px; font-size: 16px;">${params.name}</div>
          <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
            <span>金额:</span>
            <span style="font-weight: 600; color: #3B82F6;">¥${params.value.toLocaleString()}</span>
          </div>
          <div style="display: flex; justify-content: space-between;">
            <span>占比:</span>
            <span style="font-weight: 600; color: #10B981;">${percentage}%</span>
          </div>
        `
      }
    },
    legend: {
      orient: 'horizontal',
      bottom: 20,
      itemWidth: 12,
      itemHeight: 12,
      textStyle: {
        fontSize: 12,
        color: '#6B7280'
      },
      data: [...innerData.map(d => d.name), ...outerData.map(d => d.name)]
    },
    series: [
      {
        name: '资产',
        type: 'pie',
        radius: ['0%', '40%'],
        center: ['50%', '45%'],
        data: innerData,
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2,
          color: (params: any) => {
            return params.name === '流动资产' ? '#3B82F6' : '#60A5FA'
          }
        },
        label: {
          show: true,
          position: 'inside',
          formatter: '{b}\n{d}%',
          fontSize: 12,
          fontWeight: 'bold',
          color: '#fff'
        },
        emphasis: {
          scale: true,
          scaleSize: 15,
          itemStyle: {
            shadowBlur: 20,
            shadowOffsetX: 0,
            shadowOffsetY: 5,
            shadowColor: 'rgba(0, 0, 0, 0.3)',
            borderColor: '#fff',
            borderWidth: 3
          },
          label: {
            show: true,
            fontSize: 16,
            fontWeight: 'bold',
            color: '#fff'
          }
        },
        blur: {
          itemStyle: {
            opacity: 0.5
          }
        }
      },
      {
        name: '负债及权益',
        type: 'pie',
        radius: ['50%', '75%'],
        center: ['50%', '45%'],
        data: outerData,
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 6,
          borderColor: '#fff',
          borderWidth: 2,
          color: (params: any) => {
            if (params.name === '流动负债') return '#EF4444'
            if (params.name === '非流动负债') return '#F87171'
            // 支持两种准则:企业准则显示"所有者权益",非盈利组织显示"净资产"
            if (params.name === '所有者权益' || params.name === '净资产') return '#10B981'
            return '#6EE7B7'
          }
        },
        label: {
          show: true,
          position: 'outside',
          formatter: '{b}\n{d}%',
          fontSize: 12,
          fontWeight: '500',
          color: '#374151',
          lineHeight: 18
        },
        labelLine: {
          show: true,
          length: 15,
          length2: 10,
          smooth: true,
          lineStyle: {
            color: '#9CA3AF',
            width: 1
          }
        },
        emphasis: {
          scale: true,
          scaleSize: 12,
          itemStyle: {
            shadowBlur: 20,
            shadowOffsetX: 0,
            shadowOffsetY: 5,
            shadowColor: 'rgba(0, 0, 0, 0.3)',
            borderColor: '#fff',
            borderWidth: 3
          },
          label: {
            show: true,
            fontSize: 16,
            fontWeight: 'bold',
            color: '#1F2937',
            borderColor: '#E5E7EB',
            borderWidth: 1,
            backgroundColor: 'rgba(255, 255, 255, 0.9)',
            padding: [6, 10],
            borderRadius: 4
          },
          labelLine: {
            show: true,
            length: 20,
            length2: 15,
            lineStyle: {
              color: '#3B82F6',
              width: 2
            }
          }
        },
        blur: {
          itemStyle: {
            opacity: 0.5
          },
          labelLine: {
            lineStyle: {
              opacity: 0.3
            }
          }
        }
      }
    ]
  }
}