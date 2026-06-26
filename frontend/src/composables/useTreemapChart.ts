import type { EChartsOption } from 'echarts'
import type { AccountDetail } from '@/types/reports'

export function generateTreemapOption(data: AccountDetail[]): EChartsOption {
  const treeData = data.map(item => {
    const node: any = {
      name: item.name,
      value: item.amount,
    }
    // 只有存在子节点时才添加 children，避免 ECharts 渲染空灰色方块
    if (item.children && item.children.length > 0) {
      node.children = item.children.map(child => ({ name: child.name, value: child.amount }))
    }
    return node
  })

  return {
    tooltip: {
      formatter: (params: any) => {
        const pct = params.value ? ((params.value / 2000000) * 100).toFixed(1) : 0
        return `${params.name}<br/>金额: ¥${params.value?.toLocaleString() ?? 0}<br/>占比: ${pct}%`
      }
    },
    visualMap: {
      show: false,
      min: 0,
      max: 1000000,
      inRange: { color: ['#93C5FD', '#3B82F6', '#1E40AF'] }
    },
    series: [{
      type: 'treemap',
      data: treeData,
      roam: false,
      nodeClick: 'link',
      breadcrumb: { show: true, height: 30 },
      label: { show: true, formatter: '{b}\n¥{c}' },
      levels: [
        { itemStyle: { borderColor: '#fff', borderWidth: 2, gapWidth: 2 } },
        { colorSaturation: [0.3, 0.6] }
      ]
    }] as any
  }
}
