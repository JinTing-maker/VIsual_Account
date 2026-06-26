<template>
  <div id="app" class="min-h-screen bg-gray-100">
    <!-- 全局错误提示 -->
    <ErrorToast v-if="globalError" :message="globalError" @close="globalError = null" />

    <!-- 路由视图 -->
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { ref, onErrorCaptured } from 'vue'
import ErrorToast from '@/components/common/ErrorToast.vue'

// 全局错误处理
const globalError = ref<string | null>(null)

onErrorCaptured((error) => {
  console.error('全局错误:', error)
  globalError.value = error.message
  return false  // 阻止错误继续传播
})
</script>