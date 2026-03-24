<script setup lang="ts">
defineProps<{
  title: string
  description: string
  columns: string[]
  rows: Array<string[]>
}>()
</script>

<template>
  <section class="panel table-card">
    <div class="section-head">
      <h2>{{ title }}</h2>
      <p>{{ description }}</p>
    </div>

    <div class="table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th v-for="column in columns" :key="column">
              {{ column }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, rowIndex) in rows" :key="rowIndex">
            <td v-for="(cell, cellIndex) in row" :key="`${rowIndex}-${cellIndex}`">
              {{ cell }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
