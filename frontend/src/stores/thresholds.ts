import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { ThresholdConfig } from '@/types/thresholds'
import { DEFAULT_THRESHOLDS } from '@/types/thresholds'

export const useThresholdsStore = defineStore('thresholds', () => {
  const thresholds = ref<ThresholdConfig>({ ...DEFAULT_THRESHOLDS })
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchThresholds() {
    loading.value = true
    error.value = null
    try {
      const response = await fetch('/api/config/thresholds')
      if (response.ok) {
        const data = await response.json()
        thresholds.value = data
      }
    } catch (err) {
      console.warn('获取阈值配置失败，使用默认值')
      thresholds.value = { ...DEFAULT_THRESHOLDS }
    } finally {
      loading.value = false
    }
  }

  async function updateThresholds(config: ThresholdConfig) {
    loading.value = true
    error.value = null
    try {
      const response = await fetch('/api/config/thresholds', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      })
      if (response.ok) {
        thresholds.value = config
      } else {
        const err = await response.json()
        throw new Error(err.detail || '保存失败')
      }
    } catch (err) {
      error.value = err instanceof Error ? err.message : '保存失败'
      throw err
    } finally {
      loading.value = false
    }
  }

  return { thresholds, loading, error, fetchThresholds, updateThresholds }
})
