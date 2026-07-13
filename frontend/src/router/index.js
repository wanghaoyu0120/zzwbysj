import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    // ========== 登录前流程（不需要鉴权）==========
    {
      path: '/',
      redirect: '/splash-video'
    },
    {
      path: '/splash-video',
      name: 'SplashVideo',
      component: () => import('../views/SplashVideo.vue'),
      meta: { title: '开场视频' }
    },
    {
      path: '/splash-logo',
      name: 'SplashLogo',
      component: () => import('../views/SplashLogo.vue'),
      meta: { title: '品牌展示' }
    },
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue'),
      meta: { title: '登录' }
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('../views/Register.vue'),
      meta: { title: '注册' }
    },

    // ========== 业务页面（需要登录）==========
    {
      path: '/main',
      component: () => import('../views/MainLayout.vue'),
      meta: { requireAuth: true },
      children: [
        { path: '', redirect: '/dashboard' },
        { path: '/dashboard', name: 'Dashboard', component: () => import('../views/Dashboard.vue') },
        // 模型处理与训练
        { path: '/annotation', name: 'Annotation', component: () => import('../views/Annotation.vue') },
        { path: '/dataset', name: 'Dataset', component: () => import('../views/Dataset.vue') },
        { path: '/train', name: 'Train', component: () => import('../views/Train.vue') },
        // 模型推理
        { path: '/detect/image', name: 'DetectImage', component: () => import('../views/DetectImage.vue') },
        { path: '/detect/realtime', name: 'DetectRealtime', component: () => import('../views/DetectRealtime.vue') },
        { path: '/video-source', name: 'VideoSource', component: () => import('../views/VideoSource.vue') },
        // 其他功能
        { path: '/history', name: 'History', component: () => import('../views/History.vue') },
        { path: '/alerts', name: 'Alerts', component: () => import('../views/Alerts.vue') },
        { path: '/model', name: 'ModelManage', component: () => import('../views/ModelManage.vue') },
        { path: '/ai-analysis', name: 'AIAnalysis', component: () => import('../views/AiAnalyze.vue') },
        { path: '/chat', name: 'Chat', component: () => import('../views/Chat.vue') },
        { path: '/user-manage', name: 'UserManage', component: () => import('../views/UserManage.vue') },
        { path: '/admin-user-manage', name: 'AdminUserManage', component: () => import('../views/AdminUserManage.vue') }
      ]
    }
  ]
})

// ========== 全局路由守卫 ==========
router.beforeEach((to, from, next) => {
  // 登录前流程：开场视频、品牌、登录、注册 → 放行
  if (['/splash-video', '/splash-logo', '/login', '/register'].includes(to.path)) {
    return next()
  }

  // 业务页面：检查登录态（仅检查sessionStorage，避免每次导航都调API导致登录循环）
  if (to.meta.requireAuth) {
    const userId = sessionStorage.getItem('user_id')
    if (userId) {
      return next()
    } else {
      return next('/login')
    }
  }
  next()
})

export default router