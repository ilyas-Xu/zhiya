import { createRouter, createWebHistory } from 'vue-router'

import AdminView from '../views/AdminView.vue'
import HomeView from '../views/HomeView.vue'
import StudentView from '../views/StudentView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/student', name: 'student', component: StudentView },
    { path: '/admin', name: 'admin', component: AdminView },
  ],
})

export default router

