<template>
  <!-- 主布局 - 侧边栏 + 顶栏 + 内容区 -->
  <el-container class="main-layout">
    <!-- 侧边栏菜单 - 白色简约企业后台风格 -->
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="sidebar-logo">
        <el-icon :size="22" color="#303133"><Cpu /></el-icon>
        <span v-show="!isCollapse" class="logo-text">AI检测平台</span>
      </div>

      <div v-show="!isCollapse" class="sidebar-section-title">功能导航</div>

      <el-menu
        :default-active="currentRoute"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        class="sidebar-menu"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Monitor /></el-icon>
          <template #title>系统概览</template>
        </el-menu-item>

        <!-- 模型处理与训练下拉菜单 -->
        <el-sub-menu index="model-training">
          <template #title>
            <el-icon><Operation /></el-icon>
            <span>模型处理与训练</span>
          </template>
          <el-menu-item index="/annotation">
            <el-icon><Edit /></el-icon>
            <template #title>数据标注</template>
          </el-menu-item>
          <el-menu-item index="/dataset">
            <el-icon><FolderOpened /></el-icon>
            <template #title>数据集管理</template>
          </el-menu-item>
          <el-menu-item index="/train">
            <el-icon><Cpu /></el-icon>
            <template #title>模型训练</template>
          </el-menu-item>
          <el-menu-item index="/model">
            <el-icon><Box /></el-icon>
            <template #title>模型管理</template>
          </el-menu-item>
        </el-sub-menu>

        <!-- 模型推理下拉菜单 -->
        <el-sub-menu index="model-inference">
          <template #title>
            <el-icon><Promotion /></el-icon>
            <span>模型推理</span>
          </template>
          <el-menu-item index="/detect/image">
            <el-icon><Picture /></el-icon>
            <template #title>图片检测</template>
          </el-menu-item>
          <el-menu-item index="/detect/realtime">
            <el-icon><VideoCamera /></el-icon>
            <template #title>实时检测</template>
          </el-menu-item>
        </el-sub-menu>

        <!-- 运维管控下拉菜单 -->
        <el-sub-menu index="ops-control">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>运维管控</span>
          </template>
          <el-menu-item index="/video-source">
            <el-icon><Film /></el-icon>
            <template #title>视频流管理</template>
          </el-menu-item>
          <el-menu-item index="/history">
            <el-icon><Document /></el-icon>
            <template #title>检测记录</template>
          </el-menu-item>
          <el-menu-item index="/alerts">
            <el-icon><Bell /></el-icon>
            <template #title>预警信息</template>
          </el-menu-item>
        </el-sub-menu>

        <!-- 智能应用下拉菜单 -->
        <el-sub-menu index="smart-apps">
          <template #title>
            <el-icon><MagicStick /></el-icon>
            <span>智能应用</span>
          </template>
          <el-menu-item index="/ai-analysis">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>AI分析</template>
          </el-menu-item>
          <el-menu-item index="/chat">
            <el-icon><ChatDotRound /></el-icon>
            <template #title>AI智能问答</template>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="user-manage">
          <template #title>
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </template>
          <el-menu-item index="/user-manage">
            <el-icon><User /></el-icon>
            <template #title>个人资料管理</template>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/admin-user-manage">
            <span class="menu-icon">👥</span>
            <template #title>普通用户管理</template>
          </el-menu-item>
        </el-sub-menu>

        <!-- 退出登录按钮放在侧边栏底部 -->
        <div class="sidebar-bottom">
          <el-menu-item @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
            <template #title>退出登录</template>
          </el-menu-item>
        </div>
      </el-menu>
    </el-aside>

    <!-- 右侧主内容区 -->
    <el-container class="main-container">
      <!-- 顶部导航栏 -->
      <el-header class="top-header">
        <div class="header-left">
          <el-icon
            class="collapse-btn"
            @click="isCollapse = !isCollapse"
            :size="20"
          >
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <span class="page-title">{{ currentTitle }}</span>
        </div>

        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" :src="avatarUrl" style="background:#409eff;">
                {{ username.charAt(0).toUpperCase() }}
              </el-avatar>
              <span class="user-name">{{ username }}</span>
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-icon><User /></el-icon>当前用户: {{ username }}
                </el-dropdown-item>
                <el-dropdown-item divided command="userManage">
                  <el-icon><Setting /></el-icon>个人资料管理
                </el-dropdown-item>
                <el-dropdown-item v-if="isAdmin" divided command="adminUserManage">
                  <el-icon><Users /></el-icon>普通用户管理
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区域 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request'

const router = useRouter()
const route = useRoute()
const isCollapse = ref(false)

// 当前登录用户名
const username = computed(() => sessionStorage.getItem('username') || '用户')

// 用户头像URL
const avatarUrl = ref('')

// 是否是管理员
const isAdmin = ref(false)

// 当前路由路径（用于侧边栏高亮）
const currentRoute = computed(() => route.path)

// 页面标题映射
const titleMap = {
  '/dashboard': '系统概览',
  '/annotation': '数据标注',
  '/dataset': '数据集管理',
  '/train': '模型训练',
  '/detect/image': '图片检测',
  '/detect/realtime': '实时检测',
  '/video-source': '视频源管理',
  '/history': '检测记录',
  '/alerts': '预警信息',
  '/model': '模型管理',
  '/ai-analysis': 'AI分析',
  '/chat': 'AI智能问答',
  '/user-manage': '个人资料管理',
  '/admin-user-manage': '普通用户管理'
}
const currentTitle = computed(() => titleMap[route.path] || 'AI检测平台')

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await doLogout()
  } catch {
    // 用户取消
  }
}

// 加载用户信息判断是否管理员
const checkAdmin = async () => {
  try {
    const res = await request.get('/userinfo')
    if (res.code === 200) {
      isAdmin.value = res.data.username === 'admin'
      avatarUrl.value = res.data.avatar_url || ''
    }
  } catch {}
}

// 下拉菜单命令处理
const handleCommand = async (command) => {
  if (command === 'logout') {
    await handleLogout()
  } else if (command === 'userManage') {
    router.push('/user-manage')
  } else if (command === 'adminUserManage') {
    router.push('/admin-user-manage')
  }
}

// 执行退出
const doLogout = async () => {
  try {
    await request.post('/logout')
  } catch {}
  sessionStorage.clear()
  ElMessage.success('已退出登录')
  router.push('/login')
}

const handleAvatarUpdate = () => {
  checkAdmin()
}

onMounted(() => {
  checkAdmin()
  window.addEventListener('avatarUpdated', handleAvatarUpdate)
})

onUnmounted(() => {
  window.removeEventListener('avatarUpdated', handleAvatarUpdate)
})
</script>

<style scoped>
.main-layout {
  height: 100vh;
  width: 100%;
}

.sidebar {
  background: #fff;
  border-right: 1px solid #e6e6e6;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
}

.sidebar-logo {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 16px;
  border-bottom: 1px solid #e6e6e6;
}

.logo-text {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.sidebar-section-title {
  padding: 12px 20px;
  font-size: 12px;
  color: #909399;
  letter-spacing: 1px;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
}

.sidebar-menu:not(.el-menu--collapse) {
  width: 220px;
}

.sidebar-bottom {
  padding: 10px 0;
  border-top: 1px solid #e6e6e6;
}

.main-container {
  display: flex;
  flex-direction: column;
  background: #f0f2f5;
}

.top-header {
  height: 56px;
  background: #fff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.collapse-btn {
  cursor: pointer;
  color: #606266;
}

.collapse-btn:hover {
  color: #409eff;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}

.user-name {
  font-size: 14px;
  color: #606266;
}

.main-content {
  padding: 20px;
  flex: 1;
  overflow: auto;
}

/* Element Plus 子菜单样式调整 */
:deep(.el-sub-menu__title) {
  height: 48px;
  line-height: 48px;
}

:deep(.el-sub-menu .el-menu-item) {
  height: 44px;
  line-height: 44px;
  padding-left: 50px !important;
}

:deep(.el-sub-menu .el-menu-item .el-icon) {
  margin-right: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.menu-icon {
  margin-right: 10px;
  font-size: 18px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

/* 折叠状态下的子菜单 */
:deep(.el-menu--collapse .el-sub-menu__title) {
  height: 48px;
  line-height: 48px;
  padding: 0 20px !important;
}
</style>