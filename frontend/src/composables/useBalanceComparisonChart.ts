import type { EChartsOption } from 'echarts'

interface ComparisonData {
  leftSide: { name: string; value: number }[]
  rightSide: { name: string; value: number }[]
}

export function generateBalanceComparisonOption(data: ComparisonData): EChartsOption {
  const maxVal = Math.max(
    ...data.leftSide.map(d => d.value),
    ...data.rightSide.map(d => d.value)
  )

  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const val = Math.abs(params[0]?.value ?? 0)
        return `${params[0]?.name}<br/>金额: ¥${val.toLocaleString()}`
      }
    },
    // 顶部标题：左侧"资产"，右侧"负债与所有者权益"
    graphic: [
      {
        type: 'text',
        left: '22.5%',
        top: 8,
        style: {
          text: '资  产',
          fontSize: 14,
          fontWeight: 'bold',
          fill: '#3B82F6',
          textAlign: 'center',
        }
      },
      {
        type: 'text',
        left: '77.5%',
        top: 8,
        style: {
          text: '负债与所有者权益',
          fontSize: 14,
          fontWeight: 'bold',
          fill: '#10B981',
          textAlign: 'center',
        }
      }
    ],
    // 左侧: 资产 (5%-42%)，中间留白 (42%-58%)，右侧: 负债权益 (58%-95%)
    grid: [
      { left: '3%', width: '36%', top: 45, bottom: 20 },
      { left: '61%', width: '36%', top: 45, bottom: 20 }
    ],
    xAxis: [
      {
        type: 'value',
        inverse: true,
        gridIndex: 0,
        max: maxVal * 1.15,
        axisLabel: {
          formatter: (v: number) => `¥${(Math.abs(v) / 10000).toFixed(0)}万`,
          fontSize: 10,
        },
        splitLine: { show: false },
        axisLine: { show: true, lineStyle: { color: '#3B82F6' } },
      },
      {
        type: 'value',
        gridIndex: 1,
        max: maxVal * 1.15,
        axisLabel: {
          formatter: (v: number) => `¥${(v / 10000).toFixed(0)}万`,
          fontSize: 10,
        },
        splitLine: { show: false },
        axisLine: { show: true, lineStyle: { color: '#10B981' } },
      }
    ],
    yAxis: [
      {
        type: 'category',
        gridIndex: 0,
        data: data.leftSide.map(d => d.name),
        position: 'left',
        inverse: true,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: {
          fontSize: 12,
          color: '#374151',
          margin: 8,
          width: 80,
          overflow: 'truncate',
        },
        offset: 0,
      },
      {
        type: 'category',
        gridIndex: 1,
        data: data.rightSide.map(d => d.name),
        position: 'right',
        inverse: true,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: {
          fontSize: 12,
          color: '#374151',
          margin: 8,
          width: 80,
          overflow: 'truncate',
        },
        offset: 0,
      }
    ],
    series: [
      {
        type: 'bar',
        xAxisIndex: 0,
        yAxisIndex: 0,
        data: data.leftSide.map(d => ({ value: -d.value, name: d.name })),
        itemStyle: {
          color: '#3B82F6',
          borderRadius: [4, 0, 0, 4],
        },
        label: {
          show: true,
          position: 'inside',
          fontSize: 10,
          formatter: (p: any) => `¥${(Math.abs(p.value) / 10000).toFixed(0)}万`,
        },
        barMaxWidth: 36,
      },
      {
        type: 'bar',
        xAxisIndex: 1,
        yAxisIndex: 1,
        data: data.rightSide.map(d => ({ value: d.value, name: d.name })),
        itemStyle: {
          color: '#10B981',
          borderRadius: [0, 4, 4, 0],
        },
        label: {
          show: true,
          position: 'inside',
          fontSize: 10,
          formatter: (p: any) => `¥${(p.value / 10000).toFixed(0)}万`,
        },
        barMaxWidth: 36,
      }
    ]
  }
}
