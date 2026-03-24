<script setup lang="ts">
import type { TaskStatus } from '../lib/api'

defineProps<{
  title: string
  description: string
  taskId: number
  status: TaskStatus
  traceId: string
}>()
</script>

<template>
  <section class="task-card">
    <div class="task-card__head">
      <div>
        <p class="eyebrow">Task</p>
        <h3>{{ title }}</h3>
      </div>
      <span class="status-pill" :data-status="status">{{ status }}</span>
    </div>
    <p class="task-card__desc">{{ description }}</p>
    <dl class="task-meta">
      <div>
        <dt>任务 ID</dt>
        <dd>#{{ taskId }}</dd>
      </div>
      <div>
        <dt>Trace ID</dt>
        <dd>{{ traceId }}</dd>
      </div>
    </dl>
  </section>
</template>
