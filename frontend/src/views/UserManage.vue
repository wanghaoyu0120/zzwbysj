<template>
  <!-- 用户管理 - 修改用户名/密码 -->
  <div class="user-manage-page">
    <el-card class="manage-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="title">个人资料管理</span>
          <el-tag type="success">当前用户：{{ userInfo.username }}</el-tag>
        </div>
      </template>

      <el-tabs v-model="activeTab" class="manage-tabs">
        <!-- Tab 1: 修改用户名 -->
        <el-tab-pane label="修改用户名" name="username">
          <el-form
            ref="usernameFormRef"
            :model="usernameForm"
            :rules="usernameRules"
            label-width="120px"
            style="max-width: 600px;"
            autocomplete="off"
          >
            <el-form-item label="当前用户">
              <el-input :value="userInfo.username" disabled />
            </el-form-item>
            <el-form-item label="新用户名" prop="newUsername">
              <el-input v-model="usernameForm.newUsername" placeholder="请输入新用户名" clearable autocomplete="off" />
            </el-form-item>
            <el-form-item label="当前密码" prop="password">
              <el-input v-model="usernameForm.password" type="password" placeholder="请输入当前密码以确认" show-password autocomplete="off" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="usernameLoading" @click="changeUsername">确认修改</el-button>
              <el-button @click="resetUsernameForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- Tab 2: 修改密码 -->
        <el-tab-pane label="修改密码" name="password">
          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-width="120px"
            style="max-width: 600px;"
            autocomplete="off"
          >
            <el-form-item label="当前密码" prop="oldPassword">
              <el-input v-model="passwordForm.oldPassword" type="password" placeholder="请输入当前密码" show-password autocomplete="off" />
            </el-form-item>
            <el-form-item label="新密码" prop="newPassword">
              <el-input v-model="passwordForm.newPassword" type="password" placeholder="请输入新密码（至少6位）" show-password autocomplete="off" />
            </el-form-item>
            <el-form-item label="确认新密码" prop="confirmPassword">
              <el-input v-model="passwordForm.confirmPassword" type="password" placeholder="请再次输入新密码" show-password autocomplete="off" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="passwordLoading" @click="changePassword">确认修改</el-button>
              <el-button @click="resetPasswordForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- Tab 3: 账号信息 -->
        <el-tab-pane label="账号信息" name="info">
          <div class="avatar-section">
            <div class="avatar-preview">
              <el-avatar :size="120" :src="userInfo.avatar_url" class="main-avatar">
                {{ userInfo.username?.charAt(0).toUpperCase() }}
              </el-avatar>
            </div>
            <el-upload
              class="avatar-uploader"
              :show-file-list="false"
              :auto-upload="false"
              :on-change="handleAvatarSelect"
              accept="image/*"
            >
              <el-button size="small" type="primary">
                <el-icon><Upload /></el-icon>上传头像
              </el-button>
            </el-upload>
            <div class="avatar-tip">支持 JPG、PNG、GIF、WebP 格式，大小不超过5MB</div>
          </div>

          <el-divider />

          <el-descriptions :column="2" border style="max-width: 800px;">
            <el-descriptions-item label="用户ID">{{ userInfo.user_id }}</el-descriptions-item>
            <el-descriptions-item label="用户名">{{ userInfo.username }}</el-descriptions-item>
            <el-descriptions-item label="密码">
              <el-input :value="userInfo.password" disabled style="width: 200px;" />
            </el-descriptions-item>
            <el-descriptions-item label="登录次数">{{ userInfo.login_count }}</el-descriptions-item>
            <el-descriptions-item label="注册时间">{{ userInfo.create_time }}</el-descriptions-item>
            <el-descriptions-item label="角色" :span="2">
              <el-tag :type="userInfo.is_admin ? 'danger' : 'primary'">
                {{ userInfo.is_admin ? '系统管理员' : '普通用户' }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>

          <el-divider />

          <el-alert type="warning" :closable="false" show-icon>
            <template #title>
              安全提示：请定期修改密码，妥善保管账号信息，不要将密码告诉他人。
            </template>
          </el-alert>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 头像裁剪弹窗 -->
    <el-dialog v-model="showCropperDialog" title="裁剪头像" width="560px" :close-on-click-modal="false" @close="closeCropperDialog">
      <div class="cropper-dialog-content">
        <div class="cropper-left">
          <div class="cropper-wrapper">
            <VueCropper
              ref="cropperRef"
              :img="cropperImage"
              :output-size="1"
              :output-type="'png'"
              :info="true"
              :can-scale="true"
              :auto-crop="true"
              :fixed="true"
              :fixed-number="[1, 1]"
              :center-box="true"
              :high="true"
              mode="contain"
              @realTime="onRealTime"
            />
          </div>
          <div class="cropper-buttons">
            <el-button size="small" @click="rotateLeft">
              <el-icon><RefreshLeft /></el-icon>左转
            </el-button>
            <el-button size="small" @click="rotateRight">
              <el-icon><RefreshRight /></el-icon>右转
            </el-button>
            <el-button size="small" @click="scaleDown">
              <el-icon><ZoomOut /></el-icon>缩小
            </el-button>
            <el-button size="small" @click="scaleUp">
              <el-icon><ZoomIn /></el-icon>放大
            </el-button>
            <el-button size="small" @click="resetImage">
              <el-icon><Refresh /></el-icon>重置
            </el-button>
          </div>
        </div>
        <div class="cropper-right">
          <div class="preview-title">裁剪预览</div>
          <div class="preview-box">
            <img :src="previewImage" class="preview-img" />
          </div>
          <div class="preview-tip">裁剪后将生成 200×200 像素的头像</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="closeCropperDialog">取消</el-button>
        <el-button type="primary" :loading="cropLoading" @click="confirmCrop" :disabled="!cropperImage">
          确定裁剪
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Picture, RefreshLeft, RefreshRight, ZoomIn, ZoomOut, Refresh } from '@element-plus/icons-vue'
import { VueCropper } from 'vue-cropper'
import 'vue-cropper/dist/index.css'
import request from '../api/request'

const activeTab = ref('username')

// 用户信息
const userInfo = reactive({
  user_id: '',
  username: '',
  password: '',
  login_count: 0,
  is_admin: false,
  create_time: '',
  avatar_path: '',
  avatar_url: ''
})

// 头像裁剪相关
const showCropperDialog = ref(false)
const cropperImage = ref('')
const previewImage = ref('')
const cropperRef = ref(null)
const cropLoading = ref(false)

// 修改用户名表单
const usernameFormRef = ref(null)
const usernameForm = reactive({ newUsername: '', password: '' })
const usernameLoading = ref(false)
const usernameRules = {
  newUsername: [
    { required: true, message: '请输入新用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度3-20位', trigger: 'blur' }
  ],
  password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }]
}

const resetUsernameForm = () => {
  usernameForm.newUsername = ''
  usernameForm.password = ''
  usernameFormRef.value?.clearValidate()
}

const changeUsername = async () => {
  await usernameFormRef.value.validate(async (valid) => {
    if (!valid) return
    try {
      await ElMessageBox.confirm('修改用户名后需要重新登录，确定继续吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      })
    } catch { return }

    usernameLoading.value = true
    try {
      const res = await request.post('/user/change-username', usernameForm)
      if (res.code === 200) {
        ElMessage.success('用户名修改成功，请重新登录')
        sessionStorage.clear()
        setTimeout(() => {
          window.location.href = '/login'
        }, 1000)
      } else {
        ElMessage.error(res.message || '修改失败')
      }
    } catch (e) {
      ElMessage.error(e.response?.data?.detail || '修改失败')
    } finally {
      usernameLoading.value = false
    }
  })
}

// 修改密码表单
const passwordFormRef = ref(null)
const passwordForm = reactive({ oldPassword: '', newPassword: '', confirmPassword: '' })
const passwordLoading = ref(false)

const validateNewConfirm = (rule, value, cb) => {
  if (value !== passwordForm.newPassword) cb(new Error('两次输入的新密码不一致'))
  else cb()
}
const passwordRules = {
  oldPassword: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '新密码至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateNewConfirm, trigger: 'blur' }
  ]
}

const resetPasswordForm = () => {
  passwordForm.oldPassword = ''
  passwordForm.newPassword = ''
  passwordForm.confirmPassword = ''
  passwordFormRef.value?.clearValidate()
}

const changePassword = async () => {
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return
    try {
      await ElMessageBox.confirm('修改密码后需要重新登录，确定继续吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      })
    } catch { return }

    passwordLoading.value = true
    try {
      const res = await request.post('/user/change-password', {
        old_password: passwordForm.oldPassword,
        new_password: passwordForm.newPassword
      })
      if (res.code === 200) {
        ElMessage.success('密码修改成功，请重新登录')
        sessionStorage.clear()
        setTimeout(() => {
          window.location.href = '/login'
        }, 1000)
      } else {
        ElMessage.error(res.message || '修改失败')
      }
    } catch (e) {
      ElMessage.error(e.response?.data?.detail || '修改失败')
    } finally {
      passwordLoading.value = false
    }
  })
}

// 头像裁剪方法
const handleAvatarSelect = (file) => {
  const isImage = file.raw.type.startsWith('image/')
  if (!isImage) {
    ElMessage.error('请上传图片文件')
    return
  }
  const isLt5M = file.raw.size / 1024 / 1024 < 5
  if (!isLt5M) {
    ElMessage.error('头像图片大小不能超过5MB')
    return
  }

  const reader = new FileReader()
  reader.onload = (event) => {
    cropperImage.value = event.target.result
    previewImage.value = event.target.result
    showCropperDialog.value = true
  }
  reader.readAsDataURL(file.raw)
}

const updatePreview = () => {
  if (cropperRef.value) {
    cropperRef.value.getCropData((data) => {
      previewImage.value = data
    })
  }
}

const onRealTime = (data) => {
  if (data && data.url) {
    previewImage.value = data.url
  }
}

const closeCropperDialog = () => {
  showCropperDialog.value = false
  cropperImage.value = ''
}

const rotateLeft = () => {
  if (cropperRef.value) {
    cropperRef.value.rotateLeft()
    setTimeout(updatePreview, 100)
  }
}

const rotateRight = () => {
  if (cropperRef.value) {
    cropperRef.value.rotateRight()
    setTimeout(updatePreview, 100)
  }
}

const scaleDown = () => {
  if (cropperRef.value) {
    cropperRef.value.zoom(0.9)
    setTimeout(updatePreview, 100)
  }
}

const scaleUp = () => {
  if (cropperRef.value) {
    cropperRef.value.zoom(1.1)
    setTimeout(updatePreview, 100)
  }
}

const resetImage = () => {
  if (cropperRef.value) {
    cropperRef.value.reset()
    setTimeout(updatePreview, 100)
  }
}

const confirmCrop = async () => {
  if (!cropperImage.value) return
  
  cropLoading.value = true
  try {
    cropperRef.value.getCropData((data) => {
      request.post('/user/upload-avatar', {
        image: data
      }).then((res) => {
        if (res.code === 200) {
          userInfo.avatar_url = res.data.avatar_url + '?t=' + Date.now()
          ElMessage.success('头像上传成功')
          closeCropperDialog()
          loadUserInfo()
          window.dispatchEvent(new Event('avatarUpdated'))
        } else {
          ElMessage.error(res.message || '头像上传失败')
        }
      }).catch((e) => {
        ElMessage.error('上传失败: ' + e.message)
      }).finally(() => {
        cropLoading.value = false
      })
    })
  } catch (e) {
    ElMessage.error('裁剪失败: ' + e.message)
    cropLoading.value = false
  }
}

// 加载用户信息
const loadUserInfo = async () => {
  try {
    const res = await request.get('/userinfo')
    if (res.code === 200) {
      Object.assign(userInfo, res.data)
    }
  } catch (e) {
    ElMessage.error('加载用户信息失败')
  }
}

onMounted(() => {
  loadUserInfo()
  nextTick(() => {
    usernameForm.newUsername = ''
    usernameForm.password = ''
    passwordForm.oldPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
  })
})
</script>

<style scoped>
.user-manage-page {
  padding: 0;
}
.manage-card {
  border-radius: 8px;
}
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}
.manage-tabs {
  margin-top: 8px;
}

.avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px;
  gap: 16px;
}
.avatar-preview {
  margin-bottom: 8px;
}
.main-avatar {
  border: 4px solid #e4e7ed;
  border-radius: 50%;
}
.avatar-uploader {
  margin-bottom: 8px;
}
.avatar-tip {
  font-size: 12px;
  color: #909399;
}

/* 头像裁剪弹窗样式 */
.cropper-dialog-content {
  display: flex;
  gap: 24px;
}
.cropper-left {
  flex: 1;
}
.cropper-left .cropper-wrapper {
  width: 360px;
  height: 280px;
  background: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}
.cropper-left .cropper-wrapper :deep(.cropper-view-box) {
  border-radius: 0;
}
.cropper-left .cropper-wrapper :deep(.cropper-face) {
  background: rgba(0, 0, 0, 0.5);
}
.cropper-left .cropper-wrapper :deep(.cropper-line) {
  background: #409eff;
}
.cropper-left .cropper-wrapper :deep(.cropper-point) {
  width: 12px;
  height: 12px;
  background: #409eff;
  opacity: 1;
}
.cropper-buttons {
  display: flex;
  gap: 8px;
  margin-top: 16px;
  justify-content: center;
}
.cropper-right {
  width: 150px;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.preview-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
}
.preview-box {
  width: 120px;
  height: 120px;
  background: #f5f7fa;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  border: 4px solid #fff;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}
.preview-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.preview-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 16px;
  text-align: center;
}
</style>
