import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: '可视化分析看板' }
  },
  {
    path: '/reports',
    name: 'Reports',
    component: () => import('@/views/ReportsView.vue'),
    meta: { title: '会计报表' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫:更新页面标题
router.beforeEach((to, _from, next) => {
  document.title = `${to.meta.title || '首页'} - 会计核算系统`
  next()
})

export default router