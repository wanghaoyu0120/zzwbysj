<template>
  <div class="admin-user-manage-page">
    <el-card class="manage-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span class="title">普通用户管理</span>
          <div class="header-actions">
            <el-button type="success" @click="showCreateUser">
              <el-icon><Plus /></el-icon>添加普通用户
            </el-button>
            <el-tag type="danger">管理员视图</el-tag>
          </div>
        </div>
      </template>

      <el-table :data="userList" border style="width: 100%;" :loading="loading">
        <el-table-column prop="id" label="用户ID" width="80" />
        <el-table-column prop="username" label="登录账号" min-width="150" />
        <el-table-column prop="password" label="密码" min-width="150">
          <template #default="scope">
            <el-input :value="scope.row.password" disabled />
          </template>
        </el-table-column>
        <el-table-column prop="login_status" label="登录状态" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.login_status ? 'success' : 'info'">
              {{ scope.row.login_status ? '在线' : '离线' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="login_count" label="登录次数" width="100" />
        <el-table-column prop="is_admin" label="角色" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.is_admin ? 'danger' : 'primary'">
              {{ scope.row.is_admin ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="create_time" label="注册时间" min-width="180" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="scope">
            <el-button
              v-if="!scope.row.is_admin"
              type="primary"
              size="small"
              @click="showChangePassword(scope.row)"
            >
              修改密码
            </el-button>
            <el-button
              v-if="!scope.row.is_admin"
              type="danger"
              size="small"
              @click="deleteUser(scope.row)"
            >
              删除用户
            </el-button>
            <span v-else class="text-muted">管理员</span>
          </template>
        </el-table-column>
      </el-table>

      <div v-if="userList.length === 0 && !loading" class="empty-state">
        <el-empty description="暂无用户数据" />
      </div>
    </el-card>

    <!-- 修改密码弹窗 -->
    <el-dialog
      v-model="passwordDialogVisible"
      title="修改用户密码"
      width="400px"
      :close-on-click-modal="false"
    >
      <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-width="100px">
        <el-form-item label="用户账号">
          <el-input :value="selectedUser?.username" disabled />
        </el-form-item>
        <el-form-item label="新密码" prop="newPassword">
          <el-input v-model="passwordForm.newPassword" type="password" placeholder="请输入新密码（至少6位）" show-password />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input v-model="passwordForm.confirmPassword" type="password" placeholder="请再次输入新密码" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="passwordLoading" @click="changeUserPassword">确认修改</el-button>
      </template>
    </el-dialog>

    <!-- 添加用户弹窗 -->
    <el-dialog
      v-model="createDialogVisible"
      title="添加普通用户"
      width="400px"
      :close-on-click-modal="false"
    >
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="100px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="createForm.username" placeholder="请输入用户名（2-20位）" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="createForm.password" type="password" placeholder="请输入密码（至少6位）" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input v-model="createForm.confirmPassword" type="password" placeholder="请再次输入密码" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="createLoading" @click="createUser">确认添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import request from '../api/request'

const loading = ref(false)
const userList = ref([])

const passwordDialogVisible = ref(false)
const passwordFormRef = ref(null)
const passwordLoading = ref(false)
const selectedUser = reactive({ id: null, username: '' })
const passwordForm = reactive({ newPassword: '', confirmPassword: '' })

const validateNewConfirm = (rule, value, cb) => {
  if (value !== passwordForm.newPassword) cb(new Error('两次输入的新密码不一致'))
  else cb()
}
const passwordRules = {
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '新密码至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { validator: validateNewConfirm, trigger: 'blur' }
  ]
}

const createDialogVisible = ref(false)
const createFormRef = ref(null)
const createLoading = ref(false)
const createForm = reactive({ username: '', password: '', confirmPassword: '' })

const validateCreateConfirm = (rule, value, cb) => {
  if (value !== createForm.password) cb(new Error('两次输入的密码不一致'))
  else cb()
}
const createRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 2, max: 20, message: '用户名长度2-20位', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateCreateConfirm, trigger: 'blur' }
  ]
}

const loadUserList = async () => {
  loading.value = true
  try {
    const res = await request.get('/admin/users')
    if (res.code === 200) {
      userList.value = res.data.users
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '加载用户列表失败')
  } finally {
    loading.value = false
  }
}

const showChangePassword = (user) => {
  selectedUser.id = user.id
  selectedUser.username = user.username
  passwordForm.newPassword = ''
  passwordForm.confirmPassword = ''
  passwordDialogVisible.value = true
}

const changeUserPassword = async () => {
  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return

    try {
      await ElMessageBox.confirm('确定修改该用户的密码吗？', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      })
    } catch { return }

    passwordLoading.value = true
    try {
      const res = await request.post('/admin/users/change-password', {
        user_id: selectedUser.id,
        new_password: passwordForm.newPassword
      })
      if (res.code === 200) {
        ElMessage.success(res.message)
        passwordDialogVisible.value = false
        loadUserList()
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

const deleteUser = async (user) => {
  try {
    await ElMessageBox.confirm(`确定删除用户 "${user.username}" 吗？删除后该用户将无法登录系统。`, '提示', {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger'
    })
  } catch { return }

  try {
    const res = await request.delete(`/admin/users/${user.id}`)
    if (res.code === 200) {
      ElMessage.success(res.message)
      loadUserList()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '删除失败')
  }
}

const showCreateUser = () => {
  createForm.username = ''
  createForm.password = ''
  createForm.confirmPassword = ''
  createDialogVisible.value = true
}

const createUser = async () => {
  await createFormRef.value.validate(async (valid) => {
    if (!valid) return

    createLoading.value = true
    try {
      const res = await request.post('/admin/users', {
        username: createForm.username,
        password: createForm.password
      })
      if (res.code === 200) {
        ElMessage.success(res.message)
        createDialogVisible.value = false
        loadUserList()
      } else {
        ElMessage.error(res.message || '创建失败')
      }
    } catch (e) {
      ElMessage.error(e.response?.data?.detail || '创建失败')
    } finally {
      createLoading.value = false
    }
  })
}

onMounted(() => {
  loadUserList()
})
</script>

<style scoped>
.admin-user-manage-page {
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
.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}
.empty-state {
  padding: 40px 0;
}
.text-muted {
  color: #909399;
  font-size: 14px;
}
</style>
