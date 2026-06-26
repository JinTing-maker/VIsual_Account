import type { EChartsOption } from 'echarts'
import type { TrendData } from '@/types/dashboard'

/**
 * 生成期初期末趋势图配置
 * 分组柱状图:对比核心类目的变动差额
 */
export function generateTrendChartOption(trendData: TrendData[]): EChartsOption {
  const categories = trendData.map(item => item.category)
  const openingAmounts = trendData.map(item => item.openingAmount)
  const closingAmounts = trendData.map(item => item.closingAmount)
  const changes = trendData.map(item => item.change)

  return {
    title: {
      text: '期初期末趋势演变',
      left: 'center',
      textStyle: {
        fontSize: 18,
        fontWeight: 'bold'
      }
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      },
      formatter: (params: any) => {
        const index = params[0].dataIndex
        const item = trendData[index]
        return `${item.category}<br/>
                期初余额: ¥${item.openingAmount.toLocaleString()}<br/>
                期末余额: ¥${item.closingAmount.toLocaleString()}<br/>
                变动差额: ¥${item.change.toLocaleString()}`
      }
    },
    legend: {
      data: ['期初余额', '期末余额', '变动差额'],
      bottom: 0
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '10%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: {
        interval: 0,
        rotate: 30
      }
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (value: number) => `¥${(value / 1000).toFixed(0)}K`
      }
    },
    series: [
      {
        name: '期初余额',
        type: 'bar',
        data: openingAmounts,
        itemStyle: {
          color: '#93C5FD'  // 浅蓝色
        }
      },
      {
        name: '期末余额',
        type: 'bar',
        data: closingAmounts,
        itemStyle: {
          color: '#3B82F6'  // 资产蓝色
        }
      },
      {
        name: '变动差额',
        type: 'bar',
        data: changes,
        itemStyle: {
          color: (params: any) => {
            // 增长为绿色,减少为红色
            return params.value >= 0 ? '#10B981' : '#EF4444'
          }
        },
        label: {
          show: true,
          position: 'top',
          formatter: (params: any) => {
            const sign = params.value >= 0 ? '+' : ''
            return `${sign}¥${params.value.toLocaleString()}`
          }
        }
      }
    ]
  }
}