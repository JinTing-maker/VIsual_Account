<template>
  <el-dialog
    :model-value="modelValue"
    @update:model-value="$emit('update:modelValue', $event)"
    title="预警阈值配置"
    width="500px"
    :close-on-click-modal="false"
  >
    <div class="space-y-6">
      <!-- 流动比率 -->
      <div>
        <h4 class="text-sm font-medium text-gray-700 mb-2">流动比率</h4>
        <div class="flex items-center space-x-4">
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">警告值</label>
            <el-input-number
              v-model="form.currentRatioWarning"
              :min="0"
              :max="10"
              :step="0.1"
              :precision="1"
              size="small"
              class="w-full"
            />
          </div>
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">危险值</label>
            <el-input-number
              v-model="form.currentRatioDanger"
              :min="0"
              :max="10"
              :step="0.1"
              :precision="1"
              size="small"
              class="w-full"
            />
          </div>
        </div>
        <p class="text-xs text-gray-400 mt-1">低于警告值显示黄色预警，低于危险值显示红色预警</p>
      </div>

      <!-- 资产负债率 -->
      <div>
        <h4 class="text-sm font-medium text-gray-700 mb-2">资产负债率（%）</h4>
        <div class="flex items-center space-x-4">
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">警告值</label>
            <el-input-number
              v-model="form.debtAssetRatioWarning"
              :min="0"
              :max="100"
              :step="1"
              size="small"
              class="w-full"
            />
          </div>
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">危险值</label>
            <el-input-number
              v-model="form.debtAssetRatioDanger"
              :min="0"
              :max="100"
              :step="1"
              size="small"
              class="w-full"
            />
          </div>
        </div>
        <p class="text-xs text-gray-400 mt-1">超过警告值显示黄色预警，超过危险值显示红色预警</p>
      </div>

      <!-- 净资产收益率 -->
      <div>
        <h4 class="text-sm font-medium text-gray-700 mb-2">净资产收益率（%）</h4>
        <div class="flex items-center space-x-4">
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">警告值</label>
            <el-input-number
              v-model="form.roeWarning"
              :min="-100"
              :max="100"
              :step="1"
              size="small"
              class="w-full"
            />
          </div>
          <div class="flex-1">
            <label class="block text-xs text-gray-500 mb-1">危险值</label>
            <el-input-number
              v-model="form.roeDanger"
              :min="-100"
              :max="100"
              :step="1"
              size="small"
              class="w-full"
            />
          </div>
        </div>
        <p class="text-xs text-gray-400 mt-1">低于警告值显示黄色预警，低于危险值显示红色预警</p>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-between">
        <el-button @click="handleReset">重置</el-button>
        <div class="flex space-x-3">
          <el-button @click="$emit('update:modelValue', false)">取消</el-button>
          <el-button type="primary" :loading="saving" @click="handleSave">
            {{ saving ? '保存中...' : '保存' }}
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useThresholdsStore } from '@/stores/thresholds'
import { DEFAULT_THRESHOLDS } from '@/types/thresholds'

defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  saved: []
}>()

const thresholdsStore = useThresholdsStore()
const saving = ref(false)

const form = reactive({ ...thresholdsStore.thresholds })

// 当对话框打开时，同步当前阈值到表单
watch(() => thresholdsStore.thresholds, (val) => {
  Object.assign(form, val)
}, { immediate: true })

const handleSave = async () => {
  saving.value = true
  try {
    await thresholdsStore.updateThresholds({ ...form })
    ElMessage.success('阈值配置保存成功')
    emit('saved')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    saving.value = false
  }
}

const handleReset = () => {
  Object.assign(form, { ...DEFAULT_THRESHOLDS })
  ElMessage.info('已恢复默认值，请点击保存确认修改')
}
</script>
