<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string
    description: string
    tone?: 'info' | 'success' | 'warning' | 'danger'
  }>(),
  {
    tone: 'info',
  },
)
</script>

<template>
  <section class="status-banner" :data-tone="tone">
    <div class="status-dot" />
    <div>
      <h3>{{ title }}</h3>
      <p>{{ description }}</p>
    </div>
  </section>
</template>
