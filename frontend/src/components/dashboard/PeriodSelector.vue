<template>
  <div class="bg-white rounded-lg shadow-md p-6 mb-6">
    <div class="flex items-center justify-between">
      <div class="flex items-center space-x-6">
        <div class="flex items-center space-x-3">
          <label class="text-gray-700 font-medium text-sm">开始期间:</label>
          <el-date-picker
            v-model="startPeriod"
            type="month"
            placeholder="选择开始期间"
            format="YYYY.MM"
            value-format="YYYY-MM"
            :clearable="false"
            class="w-150px"
          />
        </div>

        <div class="flex items-center space-x-3">
          <label class="text-gray-700 font-medium text-sm">结束期间:</label>
          <el-date-picker
            v-model="endPeriod"
            type="month"
            placeholder="选择结束期间"
            format="YYYY.MM"
            value-format="YYYY-MM"
            :clearable="false"
            class="w-150px"
          />
        </div>
      </div>

      <el-button
        type="primary"
        @click="handleQuery"
        :loading="loading"
        size="default"
      >
        {{ loading ? '查询中...' : '查询' }}
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'

defineProps<{
  loading?: boolean
}>()

const emit = defineEmits<{
  query: [startPeriod: string, endPeriod: string]
}>()

// 默认选择当前月份
const currentDate = new Date()
const currentMonth = `${currentDate.getFullYear()}-${String(currentDate.getMonth() + 1).padStart(2, '0')}`

const startPeriod = ref<string>(currentMonth)
const endPeriod = ref<string>(currentMonth)

// 当开始期间变更后晚于结束期间时，自动将结束期间同步为开始期间
watch(startPeriod, (newVal) => {
  if (newVal && endPeriod.value && newVal > endPeriod.value) {
    endPeriod.value = newVal
  }
})

// 当结束期间变更后早于开始期间时，自动将开始期间同步为结束期间
watch(endPeriod, (newVal) => {
  if (newVal && startPeriod.value && newVal < startPeriod.value) {
    startPeriod.value = newVal
  }
})

const handleQuery = () => {
  if (startPeriod.value && endPeriod.value) {
    emit('query', startPeriod.value, endPeriod.value)
  }
}
</script>

<style scoped>
.w-150px {
  width: 150px;
}
</style>