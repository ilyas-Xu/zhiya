<script setup lang="ts">
import { storeToRefs } from 'pinia'

import { useAppStore } from './stores/app'

const appStore = useAppStore()
const { projectName, projectSubtitle } = storeToRefs(appStore)
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand-block">
        <p class="eyebrow">zhiya scaffold</p>
        <h1>{{ projectName }}</h1>
        <p class="subtitle compact">{{ projectSubtitle }}</p>
      </div>

      <nav class="nav">
        <RouterLink to="/">首页</RouterLink>
        <RouterLink to="/student">学生端</RouterLink>
        <RouterLink to="/admin">管理端</RouterLink>
      </nav>
    </header>

    <main class="content">
      <RouterView />
    </main>
  </div>
</template>
