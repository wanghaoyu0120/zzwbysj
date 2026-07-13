<template>
  <!-- 登录页 - 图4风格：背景图 + 左右分栏 -->
  <div class="login-page">
    <!-- 左侧：图片背景 -->
    <div class="left-section">
      <img :src="bgImage" class="bg-image" alt="背景" />
      <div class="left-overlay">
        <div class="brand-block">
          <h1 class="brand-title">AI 智能检测</h1>
          <div class="brand-divider"></div>
          <p class="brand-subtitle">基于大模型与YOLO多介质检测平台</p>
        </div>
      </div>
    </div>

    <!-- 右侧：登录表单 -->
    <div class="right-section">
      <div class="form-wrap">
        <div class="form-header">
          <h2 class="form-title">账号登录</h2>
          <p class="form-tip">欢迎回来，请输入您的账号信息</p>
        </div>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          size="large"
          @submit.prevent
        >
          <el-form-item prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              :prefix-icon="User"
              clearable
            />
          </el-form-item>

          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              :prefix-icon="Lock"
              show-password
              @keyup.enter="onLogin"
            />
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-btn"
            @click="onLogin"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>

          <div class="form-footer">
            <span class="link" @click="goRegister">还没有账号？立即注册</span>
          </div>
        </el-form>

        <div class="tips">
          <el-alert type="info" :closable="false" show-icon>
            <template #title>默认账号：admin / admin123</template>
          </el-alert>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import request from '../api/request'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

// 图4 - 登录注册背景
const bgImage = '/static/images/login_bg.jpg'

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const onLogin = async () => {
  if (loading.value) return
  if (!formRef.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    const res = await request.post('/login', form)
    if (res.code === 200) {
      sessionStorage.setItem('user_id', res.data.user_id)
      sessionStorage.setItem('username', res.data.username)
      ElMessage.success(`欢迎回来，${res.data.username}`)
      router.push('/dashboard')
    } else {
      ElMessage.error(res.message || '登录失败')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}

const goRegister = () => {
  router.push('/register')
}
</script>

<style scoped>
.login-page {
  position: fixed;
  inset: 0;
  display: flex;
  overflow: hidden;
  background: #000;
}

/* 左侧 - 图片背景 */
.left-section {
  flex: 1.1;
  position: relative;
  overflow: hidden;
}
.bg-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.left-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, rgba(10,10,30,0.3) 0%, rgba(50,20,80,0.5) 100%);
}
.brand-block {
  text-align: center;
  color: #fff;
  padding: 40px;
}
.brand-title {
  font-size: 56px;
  font-weight: 700;
  letter-spacing: 8px;
  margin: 0 0 16px 0;
  text-shadow: 0 0 20px rgba(255,215,0,0.6), 0 4px 16px rgba(0,0,0,0.6);
  background: linear-gradient(180deg, #fff 0%, #d4af37 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
.brand-divider {
  width: 80px;
  height: 2px;
  background: linear-gradient(90deg, transparent, #ffd700, transparent);
  margin: 0 auto 16px;
}
.brand-subtitle {
  font-size: 16px;
  letter-spacing: 3px;
  margin: 0;
  opacity: 0.85;
}

/* 右侧 - 登录表单 */
.right-section {
  flex: 0.9;
  background: #0f0f1e;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  position: relative;
}
.right-section::before {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse at top right, rgba(180,100,255,0.15), transparent 60%),
              radial-gradient(ellipse at bottom left, rgba(80,180,255,0.1), transparent 60%);
  pointer-events: none;
}

.form-wrap {
  width: 100%;
  max-width: 400px;
  position: relative;
  z-index: 1;
}

.form-header {
  text-align: center;
  margin-bottom: 40px;
}
.form-title {
  font-size: 30px;
  font-weight: 600;
  color: #fff;
  margin: 0 0 8px 0;
  letter-spacing: 2px;
}
.form-tip {
  font-size: 14px;
  color: rgba(255,255,255,0.5);
  margin: 0;
}

/* 表单元素暗色主题 */
:deep(.el-input__wrapper) {
  background: rgba(255,255,255,0.05) !important;
  box-shadow: inset 0 0 0 1px rgba(255,255,255,0.15) !important;
  border-radius: 8px !important;
  padding: 4px 12px !important;
}
:deep(.el-input__wrapper:hover) {
  box-shadow: inset 0 0 0 1px rgba(180,100,255,0.5) !important;
}
:deep(.el-input.is-focus .el-input__wrapper) {
  box-shadow: inset 0 0 0 1px #b464ff !important;
}
:deep(.el-input__inner) {
  color: #fff !important;
}
:deep(.el-input__inner::placeholder) {
  color: rgba(255,255,255,0.35) !important;
}
:deep(.el-input__prefix-inner) {
  color: rgba(255,255,255,0.5) !important;
}

.login-btn {
  width: 100%;
  height: 46px;
  font-size: 16px;
  letter-spacing: 8px;
  background: linear-gradient(135deg, #b464ff 0%, #50b4ff 100%) !important;
  border: none !important;
  margin-top: 8px;
  box-shadow: 0 4px 16px rgba(180,100,255,0.3) !important;
}
.login-btn:hover {
  opacity: 0.92;
  transform: translateY(-1px);
  transition: all 0.3s;
}

.form-footer {
  text-align: center;
  margin-top: 18px;
}
.link {
  color: rgba(180,100,255,0.9);
  font-size: 14px;
  cursor: pointer;
  transition: color 0.3s;
}
.link:hover {
  color: #b464ff;
}

.tips {
  margin-top: 32px;
}
:deep(.el-alert) {
  background: rgba(180,100,255,0.08) !important;
  border: 1px solid rgba(180,100,255,0.2) !important;
}
:deep(.el-alert__title) {
  color: rgba(255,255,255,0.7) !important;
}
:deep(.el-alert__icon) {
  color: #b464ff !important;
}

/* 响应式 */
@media (max-width: 768px) {
  .login-page { flex-direction: column; }
  .left-section { height: 30vh; flex: none; }
  .right-section { flex: 1; }
  .brand-title { font-size: 36px; }
}
</style>
