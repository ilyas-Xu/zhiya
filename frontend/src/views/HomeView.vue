<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import BaseStatusBanner from '../components/BaseStatusBanner.vue'
import { ApiError, getHealth } from '../lib/api'

const loading = ref(true)
const errorMessage = ref('')
const healthStatus = ref({
  status: 'loading',
  app_name: 'zhiya-backend',
  app_version: '0.2.0',
  environment: 'dev',
})

const cards = [
  {
    title: '学生端',
    path: '/student',
    desc: '简历上传占位、画像确认表单占位、匹配任务状态和报告草稿入口统一按新契约组织。',
  },
  {
    title: '管理端',
    path: '/admin',
    desc: '岗位类别、导入批次、人工复核和任务概览页面骨架全部按统一响应结构对齐。',
  },
]

const healthBanner = computed(() => {
  if (errorMessage.value) {
    return {
      title: '后端连通性待验证',
      description: errorMessage.value,
      tone: 'warning' as const,
    }
  }

  return {
    title: `后端状态：${healthStatus.value.status}`,
    description: `${healthStatus.value.app_name} ${healthStatus.value.app_version} / ${healthStatus.value.environment}`,
    tone: 'success' as const,
  }
})

onMounted(async () => {
  try {
    healthStatus.value = await getHealth()
  } catch (error) {
    errorMessage.value =
      error instanceof ApiError
        ? `${error.message}${error.traceId ? `（trace_id: ${error.traceId}）` : ''}`
        : '未连接到后端，请确认 /api/v1/health 可访问。'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section class="hero">
    <p class="eyebrow">Unified Baseline</p>
    <h1>项目底座已切换为单一契约源</h1>
    <p class="subtitle">
      需求基线固定为 `docs/需求文档`，所有 JSON 和接口细节固定为 `docs/API接口清单`。当前页面用于承接联调、任务轮询和后续业务模块接入。
    </p>
  </section>

  <BaseStatusBanner
    class="section-gap"
    :title="healthBanner.title"
    :description="loading ? '正在探测后端健康状态。' : healthBanner.description"
    :tone="healthBanner.tone"
  />

  <section class="grid section-gap">
    <RouterLink
      v-for="card in cards"
      :key="card.path"
      :to="card.path"
      class="card"
    >
      <h2>{{ card.title }}</h2>
      <p>{{ card.desc }}</p>
      <span>进入模块</span>
    </RouterLink>
  </section>
</template>
