<script setup lang="ts">
import BaseDataTable from '../components/BaseDataTable.vue'
import BaseStatusBanner from '../components/BaseStatusBanner.vue'
import TaskStatusCard from '../components/TaskStatusCard.vue'

const categoryColumns = ['类别编码', '类别名称', '父类', '状态']
const categoryRows = [
  ['DEV_BACKEND', '后端开发', 'DEV', '启用'],
  ['DATA_ANALYST', '数据分析', 'DATA', '启用'],
]

const reviewColumns = ['记录 ID', '岗位名称', '公司', '解析状态', '复核状态']
const reviewRows = [
  ['90001', '后端开发工程师', '某科技公司', 'failed', 'pending'],
  ['90002', '数据分析师', '某互联网公司', 'parsed', 'revised_approved'],
]
</script>

<template>
  <div class="stack">
    <BaseStatusBanner
      title="管理端页面骨架已对齐"
      description="管理端统一只传 `X-Mock-Admin-Id`，岗位导入、复核和任务概览共用统一响应结构。"
      tone="info"
    />

    <div class="dual-grid">
      <TaskStatusCard
        title="岗位导入批次状态占位"
        description="导入、解析、画像构建和图谱重建都统一落到任务查询接口。"
        :task-id="7002"
        status="retrying"
        trace-id="trace_admin_import_001"
      />
      <TaskStatusCard
        title="任务状态概览占位"
        description="前端 API 层已预留轮询辅助能力，后续模块直接接入即可。"
        :task-id="7201"
        status="success"
        trace-id="trace_admin_graph_001"
      />
    </div>

    <BaseDataTable
      title="岗位类别管理占位"
      description="表格字段与 `GET /api/v1/admin/job-categories` 返回结构一致。"
      :columns="categoryColumns"
      :rows="categoryRows"
    />

    <BaseDataTable
      title="人工复核队列占位"
      description="复核状态固定使用 pending/approved/rejected/revised_approved。"
      :columns="reviewColumns"
      :rows="reviewRows"
    />
  </div>
</template>
