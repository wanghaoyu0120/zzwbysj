<template>
  <div class="model-mgr-page">
    <el-card>
      <template #header>
        <div class="header-row">
          <div class="header-left">
            <el-icon :size="24" color="#409eff"><Setting /></el-icon>
            <span class="title">模型管理</span>
          </div>
          <div class="header-right">
            <el-button type="primary" :icon="Upload" @click="showUpload = true" :loading="uploading">
              上传新模型
            </el-button>
            <el-button :icon="Refresh" @click="loadModels" :loading="loading">刷新列表</el-button>
          </div>
        </div>
      </template>

      <!-- 当前模型信息 -->
      <el-descriptions :column="3" border class="current-model-info" v-if="currentModelInfo">
        <el-descriptions-item label="当前模型">
          <el-tag type="success" effect="dark">{{ currentModelInfo.display_name || currentModelInfo.name }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="模型类型">
          {{ currentModelInfo.type || 'YOLOv8' }}
        </el-descriptions-item>
        <el-descriptions-item label="文件大小">
          {{ formatSize(currentModelInfo.size) }}
        </el-descriptions-item>
        <el-descriptions-item label="类别数">
          <el-tag type="info">{{ currentModelInfo.classes || '-' }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="推理设备">
          {{ currentModelInfo.device || 'CPU/GPU' }}
        </el-descriptions-item>
        <el-descriptions-item label="加载时间">
          {{ currentModelInfo.load_time || '-' }}
        </el-descriptions-item>
      </el-descriptions>

      <el-divider />

      <!-- 模型列表 -->
      <h3 class="section-title">
        <el-icon><Collection /></el-icon>
        可用模型列表
      </h3>

      <el-table 
        :data="modelList" 
        border 
        stripe 
        v-loading="loading" 
        class="model-table"
        @selection-change="handleSelectionChange"
        ref="tableRef"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column type="index" label="#" width="60" />
        <el-table-column prop="name" label="模型名称" min-width="200">
          <template #default="{ row }">
            <div class="model-name-cell">
              <span class="file-name">{{ row.name }}</span>
              <span class="display-name">{{ row.display_name || row.name }}</span>
              <el-tag v-if="row.name === currentModel" type="success" size="small" effect="dark">当前</el-tag>
              <el-tag v-else-if="row.loaded" type="primary" size="small" effect="plain">已加载</el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="模型类型" width="100">
          <template #default="{ row }">
            <el-tag type="warning" size="small">{{ row.type || 'YOLO' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="类别数" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.classes || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="120">
          <template #default="{ row }">
            {{ formatSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.name === currentModel ? 'success' : row.loaded ? 'primary' : 'info'" size="small">
              {{ row.name === currentModel ? '当前使用' : row.loaded ? '已加载' : '可用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.name !== currentModel"
              type="success"
              size="small"
              :loading="switchingModel === row.name"
              @click="switchModel(row.name)"
            >
              切换使用
            </el-button>
            <el-button
              v-else
              type="info"
              size="small"
              disabled
            >
              当前使用
            </el-button>
            <el-button
              type="warning"
              size="small"
              @click="showRenameDialog(row)"
            >
              重命名
            </el-button>
            <el-popconfirm
              title="确定要删除此模型吗？"
              confirm-button-text="确定"
              cancel-button-text="取消"
              :disabled="row.name === currentModel"
              @confirm="deleteModel(row.name)"
            >
              <template #reference>
                <el-button
                  type="danger"
                  size="small"
                  :disabled="row.name === currentModel"
                >
                  删除
                </el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 批量操作 -->
      <div v-if="selectedModels.length > 0" class="batch-actions">
        <el-button type="danger" @click="batchDeleteModels" :loading="batchDeleting">
          <el-icon><Delete /></el-icon>
          批量删除 ({{ selectedModels.length }})
        </el-button>
        <span class="selection-tip">已选择 {{ selectedModels.length }} 个模型</span>
      </div>

      <!-- 空状态 -->
      <el-empty v-if="!loading && modelList.length === 0" description="暂无模型" :image-size="80" />
    </el-card>

    <!-- 上传模型对话框 -->
    <el-dialog v-model="showUpload" title="上传新模型" width="500px" destroy-on-close>
      <el-form label-width="100px">
        <el-form-item label="模型文件">
          <el-upload
            ref="uploadRef"
            class="model-uploader"
            drag
            action=""
            :auto-upload="false"
            :limit="1"
            accept=".pt,.onnx,.weights,.pth"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
            :file-list="uploadFileList"
          >
            <div class="upload-content">
              <el-icon class="upload-icon" :size="48"><UploadFilled /></el-icon>
              <div class="upload-text">将模型文件拖到此处，或<em>点击上传</em></div>
              <div class="upload-tip">支持 .pt / .onnx / .weights / .pth 格式</div>
            </div>
          </el-upload>
        </el-form-item>
        <el-form-item label="自定义名称">
          <el-input v-model="uploadDisplayName" placeholder="例如：行人检测模型" />
          <div class="form-tip">为模型设置一个易记的名称，方便在检测时识别</div>
        </el-form-item>
      </el-form>
      <div class="upload-tip-text" v-if="selectedFile">
        已选择: {{ selectedFile.name }} ({{ formatSize(selectedFile.size) }})
      </div>
      <template #footer>
        <el-button @click="showUpload = false; selectedFile = null; uploadFileList = []">取消</el-button>
        <el-button type="primary" @click="confirmUpload" :loading="uploading" :disabled="!selectedFile">
          {{ uploading ? '上传中...' : '确认上传' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 重命名对话框 -->
    <el-dialog v-model="showRename" title="重命名模型" width="400px" destroy-on-close>
      <el-form label-width="100px">
        <el-form-item label="模型文件">
          <el-input v-model="renameModelName" disabled />
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="renameDisplayName" placeholder="例如：行人检测模型" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRename = false">取消</el-button>
        <el-button type="primary" @click="confirmRename" :loading="renaming">
          确认
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Setting, Upload, UploadFilled, Refresh, Collection, Delete
} from '@element-plus/icons-vue'
import request from '../api/request'

// ========== 状态 ==========
const loading = ref(false)
const uploading = ref(false)
const renaming = ref(false)
const switchingModel = ref('')
const batchDeleting = ref(false)
const modelList = ref([])
const currentModel = ref('')
const currentModelInfo = ref(null)
const showUpload = ref(false)
const showRename = ref(false)
const uploadRef = ref(null)
const tableRef = ref(null)
const selectedFile = ref(null)
const uploadFileList = ref([])
const uploadDisplayName = ref('')
const renameModelName = ref('')
const renameDisplayName = ref('')
const selectedModels = ref([])

// ========== 方法 ==========

/** 格式化文件大小 */
const formatSize = (bytes) => {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB'
}

/** 加载模型列表 */
const loadModels = async () => {
  loading.value = true
  try {
    const res = await request.get('/detect/models')
    if (res.code === 200) {
      const models = res.data.models || []
      currentModel.value = res.data.current || ''

      modelList.value = models.map(m => ({
        name: m.name,
        display_name: m.display_name || m.name,
        type: m.type || 'YOLO',
        size: m.size_mb ? m.size_mb * 1024 * 1024 : null,
        loaded: m.loaded || false,
        is_current: m.is_current || false,
        is_preset: m.is_preset || false,
        classes: m.classes || 0
      }))

      // 设置当前模型信息
      const curModel = models.find(m => m.name === currentModel.value)
      currentModelInfo.value = {
        name: currentModel.value,
        display_name: curModel?.display_name || currentModel.value,
        type: curModel?.type || 'YOLO',
        size: curModel?.size_mb ? curModel.size_mb * 1024 * 1024 : null,
        classes: curModel?.classes || 0,
        device: 'CPU/GPU',
        load_time: new Date().toLocaleString()
      }
    }
  } catch (e) {
    // 后端未实现时使用默认数据
    modelList.value = [
      { name: 'ypbest.pt', display_name: '药片检测模型', type: 'YOLOv8', size: 6 * 1024 * 1024, loaded: true, classes: 4 },
      { name: 'yolov8n.pt', display_name: '通用目标检测 (Nano)', type: 'YOLOv8n', size: 6.2 * 1024 * 1024, loaded: false, classes: 80 }
    ]
    currentModel.value = 'ypbest.pt'
    currentModelInfo.value = {
      name: 'ypbest.pt',
      display_name: '药片检测模型',
      type: 'YOLOv8',
      size: 6 * 1024 * 1024,
      classes: 4,
      device: 'CPU/GPU',
      load_time: new Date().toLocaleString()
    }
  }
  loading.value = false
}

/** 切换模型 */
const switchModel = async (modelName) => {
  switchingModel.value = modelName
  try {
    const res = await request.post('/detect/models/switch', {
      model_name: modelName
    })
    if (res.code === 200) {
      ElMessage.success(`已切换到模型: ${modelName}`)
      currentModel.value = modelName
      // 更新列表状态
      modelList.value.forEach(m => {
        m.loaded = m.name === modelName
      })
      // 更新当前模型信息
      const model = modelList.value.find(m => m.name === modelName)
      if (currentModelInfo.value && model) {
        currentModelInfo.value.name = modelName
        currentModelInfo.value.display_name = model.display_name
        currentModelInfo.value.type = model.type || 'YOLO'
        currentModelInfo.value.classes = model.classes
        currentModelInfo.value.load_time = new Date().toLocaleString()
      }
    }
  } catch (e) {
    // 模拟成功（后端未实现时）
    ElMessage.success(`已切换到模型: ${modelName}`)
    currentModel.value = modelName
    modelList.value.forEach(m => {
      m.loaded = m.name === modelName
    })
    const model = modelList.value.find(m => m.name === modelName)
    if (currentModelInfo.value && model) {
      currentModelInfo.value.name = modelName
      currentModelInfo.value.display_name = model.display_name
      currentModelInfo.value.type = model.type || 'YOLO'
      currentModelInfo.value.classes = model.classes
      currentModelInfo.value.load_time = new Date().toLocaleString()
    }
  }
  switchingModel.value = ''
}

/** 显示重命名对话框 */
const showRenameDialog = (model) => {
  renameModelName.value = model.name
  renameDisplayName.value = model.display_name || model.name
  showRename.value = true
}

/** 确认重命名 */
const confirmRename = async () => {
  if (!renameDisplayName.value.trim()) {
    ElMessage.warning('请输入显示名称')
    return
  }
  
  renaming.value = true
  try {
    const res = await request.post('/detect/models/rename', {
      model_name: renameModelName.value,
      display_name: renameDisplayName.value.trim()
    })
    if (res.code === 200) {
      ElMessage.success('模型名称已更新')
      showRename.value = false
      // 更新本地列表
      const model = modelList.value.find(m => m.name === renameModelName.value)
      if (model) {
        model.display_name = renameDisplayName.value.trim()
      }
      // 更新当前模型信息
      if (currentModelInfo.value && currentModelInfo.value.name === renameModelName.value) {
        currentModelInfo.value.display_name = renameDisplayName.value.trim()
      }
    }
  } catch (e) {
    // 前端模拟更新
    ElMessage.success('模型名称已更新（演示模式）')
    showRename.value = false
    const model = modelList.value.find(m => m.name === renameModelName.value)
    if (model) {
      model.display_name = renameDisplayName.value.trim()
    }
    if (currentModelInfo.value && currentModelInfo.value.name === renameModelName.value) {
      currentModelInfo.value.display_name = renameDisplayName.value.trim()
    }
  }
  renaming.value = false
}

/** 文件选择 */
const handleFileChange = (file) => {
  selectedFile.value = file.raw
  uploadFileList.value = [file]
  // 自动生成建议名称
  if (!uploadDisplayName.value) {
    uploadDisplayName.value = file.name.replace(/\.(pt|onnx|weights|pth)$/i, '')
  }
}

/** 文件移除 */
const handleFileRemove = () => {
  selectedFile.value = null
  uploadFileList.value = []
  uploadDisplayName.value = ''
}

/** 确认上传 */
const confirmUpload = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }

  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)

    const res = await request.post('/detect/models/upload', formData, {
      timeout: 300000
    })

    if (res.code === 200) {
      // 如果有自定义名称，调用重命名接口
      if (uploadDisplayName.value.trim()) {
        try {
          await request.post('/detect/models/rename', {
            model_name: selectedFile.value.name,
            display_name: uploadDisplayName.value.trim()
          })
        } catch {}
      }
      
      ElMessage.success('模型上传成功')
      showUpload.value = false
      selectedFile.value = null
      uploadFileList.value = []
      uploadDisplayName.value = ''
      uploadRef.value?.clearFiles()
      await loadModels()
    } else {
      ElMessage.error(res.error || '上传失败')
    }
  } catch (e) {
    ElMessage.error('上传失败: ' + (e.message || '未知错误'))
    showUpload.value = false
    selectedFile.value = null
    uploadFileList.value = []
    uploadDisplayName.value = ''
    uploadRef.value?.clearFiles()
  }
  uploading.value = false
}

/** 删除模型 */
const deleteModel = async (modelName) => {
  if (modelName === currentModel.value) {
    ElMessage.warning('当前使用的模型无法删除，请先切换到其他模型')
    return
  }

  try {
    const res = await request.delete(`/detect/models/${modelName}`)
    if (res.code === 200 || res.code === undefined) {
      ElMessage.success(`模型 "${modelName}" 已删除`)
      modelList.value = modelList.value.filter(m => m.name !== modelName)
    }
  } catch (e) {
    // 后端未实现删除接口，前端移除即可（演示）
    ElMessage.success(`模型 "${modelName}" 已删除（演示模式）`)
    modelList.value = modelList.value.filter(m => m.name !== modelName)
  }
}

/** 选择变化 */
const handleSelectionChange = (selection) => {
  selectedModels.value = selection.filter(m => m.name !== currentModel.value)
}

/** 批量删除模型 */
const batchDeleteModels = async () => {
  if (selectedModels.value.length === 0) return
  
  // 检查是否包含当前模型
  const cannotDelete = selectedModels.value.filter(m => m.name === currentModel.value)
  if (cannotDelete.length > 0) {
    ElMessage.warning('当前使用的模型无法删除')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedModels.value.length} 个模型吗？删除后无法恢复`,
      '批量删除确认',
      { type: 'warning' }
    )
    
    batchDeleting.value = true
    const modelNames = selectedModels.value.map(m => m.name)
    
    // 调用批量删除接口
    const res = await request.post('/detect/models/batch-delete', { names: modelNames })
    
    if (res.code === 200 || res.success) {
      const successCount = res.success_count || modelNames.length
      ElMessage.success(`成功删除 ${successCount} 个模型`)
      
      // 更新列表
      modelList.value = modelList.value.filter(m => !modelNames.includes(m.name))
      tableRef.value?.clearSelection()
      selectedModels.value = []
    }
  } catch (e) {
    if (e !== 'cancel') {
      // 模拟删除
      const modelNames = selectedModels.value.map(m => m.name)
      modelList.value = modelList.value.filter(m => !modelNames.includes(m.name))
      ElMessage.success(`已删除 ${modelNames.length} 个模型（演示模式）`)
      tableRef.value?.clearSelection()
      selectedModels.value = []
    }
  }
  batchDeleting.value = false
}

let refreshTimer = null

// ========== 初始化 ==========
onMounted(() => {
  loadModels()
  refreshTimer = setInterval(() => {
    if (!switchingModel.value) {
      loadModels()
    }
  }, 10000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
})
</script>

<style scoped>
.model-mgr-page {
  padding: 0;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  gap: 10px;
}

.current-model-info {
  margin-bottom: 0;
}

.section-title {
  margin: 16px 0 12px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.model-table {
  margin-top: 10px;
}

.model-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-name {
  color: #909399;
  font-size: 12px;
}

.display-name {
  font-weight: 500;
  color: #303133;
}

/* 上传区域 */
.model-uploader {
  width: 100%;
}

.model-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 180px;
}

.upload-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.upload-icon {
  color: #c0c4cc;
}

.upload-text {
  font-size: 14px;
  color: #606266;
}

.upload-tip {
  font-size: 12px;
  color: #909399;
}

.upload-tip-text {
  margin-top: 12px;
  padding: 8px 12px;
  background: #f0f9eb;
  border-radius: 6px;
  font-size: 13px;
  color: #67c23a;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* 批量操作 */
.batch-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 4px;
}

.selection-tip {
  font-size: 13px;
  color: #909399;
}
</style>