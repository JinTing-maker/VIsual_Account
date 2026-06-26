<template>
  <div class="bg-white rounded-lg shadow-lg overflow-hidden">
    <div class="grid grid-cols-2 gap-0">
      <!-- 左侧:资产 -->
      <div class="border-r border-gray-200">
        <table class="w-full">
          <thead class="bg-blue-600 text-white sticky top-0">
            <tr>
              <th class="px-4 py-3 text-left">科目编码</th>
              <th class="px-4 py-3 text-left">科目名称</th>
              <th class="px-4 py-3 text-right">期初余额</th>
              <th class="px-4 py-3 text-right">期末余额</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in assetItems"
              :key="item.accountCode"
              class="border-b border-gray-100 hover:bg-blue-50 transition-colors"
              :class="{ 'font-semibold bg-blue-100': item.level === 1 }"
            >
              <td class="px-4 py-2">{{ item.accountCode }}</td>
              <td class="px-4 py-2">{{ item.accountName }}</td>
              <td class="px-4 py-2 text-right">{{ formatAmount(item.openingAmount) }}</td>
              <td class="px-4 py-2 text-right">{{ formatAmount(item.closingAmount) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- 右侧:负债及权益 -->
      <div>
        <table class="w-full">
          <thead class="bg-red-600 text-white sticky top-0">
            <tr>
              <th class="px-4 py-3 text-left">科目编码</th>
              <th class="px-4 py-3 text-left">科目名称</th>
              <th class="px-4 py-3 text-right">期初余额</th>
              <th class="px-4 py-3 text-right">期末余额</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="item in liabilityEquityItems"
              :key="item.accountCode"
              class="border-b border-gray-100 hover:bg-red-50 transition-colors"
              :class="{ 'font-semibold bg-red-100': item.level === 1 }"
            >
              <td class="px-4 py-2">{{ item.accountCode }}</td>
              <td class="px-4 py-2">{{ item.accountName }}</td>
              <td class="px-4 py-2 text-right">{{ formatAmount(item.openingAmount) }}</td>
              <td class="px-4 py-2 text-right">{{ formatAmount(item.closingAmount) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { BalanceSheetItem } from '@/types/dashboard'
import { formatAmount } from '@/composables/useFormatAmount'

defineProps<{
  assetItems: BalanceSheetItem[]
  liabilityEquityItems: BalanceSheetItem[]
}>()
</script>