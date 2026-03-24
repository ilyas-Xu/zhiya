<script setup lang="ts">
defineProps<{
  eyebrow: string
  title: string
  description: string
  items: Array<{
    label: string
    value: string
    help?: string
  }>
}>()
</script>

<template>
  <section class="panel form-card">
    <p class="eyebrow">{{ eyebrow }}</p>
    <div class="section-head">
      <h2>{{ title }}</h2>
      <p>{{ description }}</p>
    </div>

    <div class="fake-form">
      <label v-for="item in items" :key="item.label" class="fake-field">
        <span>{{ item.label }}</span>
        <input :value="item.value" disabled />
        <small v-if="item.help">{{ item.help }}</small>
      </label>
    </div>
  </section>
</template>
