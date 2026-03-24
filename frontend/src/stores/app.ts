import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    projectName: '知涯',
    projectSubtitle: '大学生职业规划智能体项目底座',
    apiBaseUrl: import.meta.env.VITE_API_BASE_URL ?? '待开发者本地配置',
    mockStudentId: import.meta.env.VITE_MOCK_STUDENT_ID ?? '10001',
    mockAdminId: import.meta.env.VITE_MOCK_ADMIN_ID ?? '90001',
  }),
})
