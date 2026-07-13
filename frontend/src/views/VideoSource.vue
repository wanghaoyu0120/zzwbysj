<template>
  <div class="video-source-page">
    <el-card>
      <template #header>
        <div class="header-row">
          <span class="title">视频源管理</span>
          <el-button type="primary" :icon="Plus" @click="showAddDialog = true">添加视频源</el-button>
        </div>
      </template>

      <el-table :data="sources" stripe border>
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="url" label="地址" show-overflow-tooltip />
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="row.type === 'rtsp' ? 'danger' : 'primary'">
              {{ row.type.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'online' ? 'success' : 'info'">
              {{ row.status === 'online' ? '在线' : '离线' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="createTime" label="添加时间" width="180" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="editSource(row)">编辑</el-button>
            <el-button link type="success" @click="testSource(row)">测试</el-button>
            <el-button link type="danger" @click="deleteSource(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="showAddDialog" title="添加视频源" width="500px">
      <el-form :model="newSource" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="newSource.name" placeholder="给视频源起个名字" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="newSource.type" style="width: 100%;">
            <el-option label="RTSP 实时流" value="rtsp" />
            <el-option label="HTTP/HLS" value="http" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="newSource.url" placeholder="rtsp://... 或 http://..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="addSource">添加</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showEditDialog" title="编辑视频源" width="500px">
      <el-form :model="editSourceForm" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="editSourceForm.name" placeholder="给视频源起个名字" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="editSourceForm.type" style="width: 100%;">
            <el-option label="RTSP 实时流" value="rtsp" />
            <el-option label="HTTP/HLS" value="http" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="editSourceForm.url" placeholder="rtsp://... 或 http://..." />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, ElLoading } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import request from '../api/request'

const showAddDialog = ref(false)
const showEditDialog = ref(false)
const sources = ref([])
const newSource = reactive({ name: '', type: 'rtsp', url: '' })
const editSourceForm = reactive({ id: '', name: '', type: 'rtsp', url: '' })

const loadSources = async () => {
  try {
    const res = await request.get('/video-source/list')
    if (res.success) {
      sources.value = res.data
    }
  } catch (error) {
    console.error('加载视频源失败:', error)
  }
}

const normalizeUrl = (url) => {
  if (!url) return url
  const lowerUrl = url.toLowerCase()
  if (!lowerUrl.startsWith('http://') && !lowerUrl.startsWith('https://') && !lowerUrl.startsWith('rtsp://')) {
    return 'http://' + url
  }
  return url
}

const addSource = async () => {
  if (!newSource.name || !newSource.url) {
    ElMessage.warning('请填写名称和地址')
    return
  }
  try {
    const res = await request.post('/video-source/add', {
      name: newSource.name,
      type: newSource.type,
      url: normalizeUrl(newSource.url)
    })
    if (res.success) {
      sources.value.unshift(res.data)
      ElMessage.success('视频源已添加')
      showAddDialog.value = false
      newSource.name = ''
      newSource.url = ''
    }
  } catch (error) {
    ElMessage.error('添加失败')
  }
}

const testSource = async (row) => {
  const loading = ElLoading.service({
    lock: true,
    text: `正在测试 ${row.name}...`,
    background: 'rgba(0, 0, 0, 0.7)'
  })
  try {
    const res = await request.post('/video-source/test', {
      id: row.id,
      url: normalizeUrl(row.url),
      type: row.type
    })
    if (res.success) {
      row.status = res.status
      if (res.status === 'online') {
        ElMessage.success(`${row.name} 连接成功`)
      } else {
        ElMessage.warning(`${row.name} 连接失败: ${res.message}`)
      }
    }
  } catch (error) {
    row.status = 'offline'
    ElMessage.error(`${row.name} 测试失败: ${error.message}`)
  } finally {
    loading.close()
  }
}

const deleteSource = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除视频源「${row.name}」吗？`, '提示', { type: 'warning' })
    await request.delete(`/video-source/${row.id}`)
    sources.value = sources.value.filter(s => s.id !== row.id)
    ElMessage.success('已删除')
  } catch {}
}

const editSource = (row) => {
  editSourceForm.id = row.id
  editSourceForm.name = row.name
  editSourceForm.type = row.type
  editSourceForm.url = row.url
  showEditDialog.value = true
}

const saveEdit = async () => {
  if (!editSourceForm.name || !editSourceForm.url) {
    ElMessage.warning('请填写名称和地址')
    return
  }
  try {
    const res = await request.put(`/video-source/${editSourceForm.id}`, {
      name: editSourceForm.name,
      type: editSourceForm.type,
      url: normalizeUrl(editSourceForm.url)
    })
    if (res.success) {
      const index = sources.value.findIndex(s => s.id === editSourceForm.id)
      if (index !== -1) {
        sources.value[index] = res.data
      }
      ElMessage.success('视频源已更新')
      showEditDialog.value = false
    }
  } catch (error) {
    ElMessage.error('更新失败')
  }
}

onMounted(() => {
  loadSources()
})
</script>

<style scoped>
.video-source-page { padding: 0; }
.header-row { display: flex; justify-content: space-between; align-items: center; }
.title { font-size: 18px; font-weight: 600; }
</style>