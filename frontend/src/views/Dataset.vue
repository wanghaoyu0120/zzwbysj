<template>
  <div class="dataset-page">
    <!-- 上传区域 -->
    <div class="upload-section">
      <div 
        class="upload-zone"
        :class="{ 'drag-over': isDragging }"
        @drop.prevent="handleDrop"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @click="triggerUpload"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <p class="upload-text">
          将ZIP文件拖到此处，或<span class="upload-link">点击上传</span>
        </p>
        <p class="upload-tip">支持YOLO格式的数据集ZIP文件，自动解析图片和标注数</p>
        <input 
          ref="fileInput"
          type="file"
          accept=".zip"
          style="display: none"
          @change="handleFileSelect"
        />
      </div>
      <!-- 上传进度 -->
      <div v-if="uploadProgress > 0" class="upload-progress">
        <el-progress 
          :percentage="uploadProgress" 
          :status="uploadStatus"
          :stroke-width="6"
        />
        <p class="progress-text">
          <el-icon v-if="uploadStatus === 'success'" class="success-icon"><SuccessFilled /></el-icon>
          {{ uploadStatus === 'success' ? `上传完成 - 发现 ${uploadResult.images} 张图片，${uploadResult.labels} 个标注` : `正在上传解析... ${uploadProgress}%` }}
        </p>
      </div>
    </div>

    <!-- 数据集列表 -->
    <div class="dataset-list-section">
      <div class="section-header">
        <h3 class="section-title">数据集列表</h3>
        <div class="header-actions">
          <el-button 
            v-if="selectedDatasets.length > 0"
            type="danger"
            plain
            @click="batchDelete"
          >
            <el-icon><Delete /></el-icon>
            批量删除 ({{ selectedDatasets.length }})
          </el-button>
          <el-button class="refresh-btn" @click="loadDatasets" :loading="loading">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </div>
      
      <el-table 
        :data="datasets" 
        style="width: 100%"
        v-loading="loading"
        stripe
        border
        @selection-change="handleSelectionChange"
        ref="tableRef"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column prop="id" label="ID" width="180" show-overflow-tooltip />
        <el-table-column prop="name" label="名称" min-width="150">
          <template #default="{ row }">
            <el-tag type="info" effect="plain">{{ row.name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="图片数" width="80" align="center">
          <template #default="{ row }">
            <el-tag type="success" effect="plain" size="small">{{ row.image_count || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="标注数" width="80" align="center">
          <template #default="{ row }">
            <el-tag type="warning" effect="plain" size="small">{{ row.label_count || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="classes_count" label="类别数" width="100" align="center">
          <template #default="{ row }">
            <el-tag type="primary" effect="plain" size="small">{{ row.classes_count || row.classes?.length || 0 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="size" label="大小" width="120" align="center">
          <template #default="{ row }">
            {{ formatSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column prop="create_time" label="创建时间" width="180" align="center" />
        <el-table-column label="操作" width="180" align="center">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="viewDataset(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button size="small" type="danger" @click="deleteDataset(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 批量删除结果弹窗 -->
      <el-dialog v-model="batchResultVisible" title="批量删除结果" width="400px">
        <div class="batch-result">
          <el-result 
            :icon="batchResult.success > 0 ? 'success' : 'warning'"
            :title="`成功删除 ${batchResult.success} 个，失败 ${batchResult.failed} 个`"
          />
          <div v-if="batchResult.failedList?.length" class="failed-list">
            <p class="failed-title">失败原因：</p>
            <el-tag v-for="(item, idx) in batchResult.failedList" :key="idx" type="danger" size="small" style="margin: 4px">
              {{ item }}
            </el-tag>
          </div>
        </div>
      </el-dialog>
    </div>

    <!-- 数据统计卡片 -->
    <div class="stats-section">
      <div class="stat-card">
        <el-icon class="stat-icon folder-icon"><Folder /></el-icon>
        <div class="stat-content">
          <p class="stat-number">{{ stats.total_datasets }}</p>
          <p class="stat-label">总数据集</p>
        </div>
      </div>
      <div class="stat-card">
        <el-icon class="stat-icon image-icon"><Picture /></el-icon>
        <div class="stat-content">
          <p class="stat-number">{{ stats.total_images }}</p>
          <p class="stat-label">总图片数</p>
        </div>
      </div>
      <div class="stat-card">
        <el-icon class="stat-icon label-icon"><Document /></el-icon>
        <div class="stat-content">
          <p class="stat-number">{{ stats.total_labels }}</p>
          <p class="stat-label">总标注数</p>
        </div>
      </div>
      <div class="stat-card">
        <el-icon class="stat-icon size-icon"><Files /></el-icon>
        <div class="stat-content">
          <p class="stat-number">{{ formatSize(stats.total_size) }}</p>
          <p class="stat-label">总大小</p>
        </div>
      </div>
    </div>

    <!-- 数据集详情弹窗 -->
    <el-dialog 
      v-model="detailVisible"
      title="数据集详情"
      width="850px"
      destroy-on-close
      class="dataset-detail-dialog"
    >
      <div v-if="currentDataset" class="dataset-detail">
        <!-- 基本信息卡片 -->
        <el-card shadow="never" class="detail-info-card">
          <div class="detail-metrics-grid">
            <div class="metric-card">
              <el-icon class="metric-icon"><Folder /></el-icon>
              <div>
                <p class="metric-label">数据集名称</p>
                <p class="metric-value">{{ currentDataset.name }}</p>
              </div>
            </div>
            <div class="metric-card">
              <el-icon class="metric-icon" style="color:#67c23a"><Picture /></el-icon>
              <div>
                <p class="metric-label">图片数量</p>
                <p class="metric-value">{{ currentDataset.image_count }}</p>
              </div>
            </div>
            <div class="metric-card">
              <el-icon class="metric-icon" style="color:#e6a23c"><Document /></el-icon>
              <div>
                <p class="metric-label">标注数量</p>
                <p class="metric-value">{{ currentDataset.label_count }}</p>
              </div>
            </div>
            <div class="metric-card">
              <el-icon class="metric-icon" style="color:#409eff"><Files /></el-icon>
              <div>
                <p class="metric-label">文件大小</p>
                <p class="metric-value">{{ formatSize(currentDataset.size) }}</p>
              </div>
            </div>
            <div class="metric-card">
              <el-icon class="metric-icon"><Clock /></el-icon>
              <div>
                <p class="metric-label">创建时间</p>
                <p class="metric-value">{{ currentDataset.create_time }}</p>
              </div>
            </div>
            <div class="metric-card">
              <el-icon class="metric-icon" style="color:#f56c6c"><CollectionTag /></el-icon>
              <div>
                <p class="metric-label">类别数量</p>
                <p class="metric-value">{{ currentDataset.classes?.length || 0 }}</p>
              </div>
            </div>
          </div>
        </el-card>

        <!-- 标注类别 -->
        <el-card shadow="never" class="detail-section" v-if="currentDataset.classes?.length">
          <template #header>
            <span><el-icon style="vertical-align:middle"><CollectionTag /></el-icon> 标注类别 ({{ currentDataset.classes.length }})</span>
          </template>
          <div class="detail-tags">
            <el-tag 
              v-for="(cls, index) in currentDataset.classes" 
              :key="index"
              :type="['primary','success','warning','danger','info'][index % 5]"
              effect="plain"
              size="large"
            >
              {{ cls }}
            </el-tag>
          </div>
        </el-card>

        <!-- 图片预览 -->
        <el-card shadow="never" class="detail-section" v-if="currentDataset.images?.length">
          <template #header>
            <span><el-icon style="vertical-align:middle"><Picture /></el-icon> 图片预览（前12张）</span>
          </template>
          <div class="image-grid">
            <div 
              v-for="(img, index) in currentDataset.images.slice(0, 12)" 
              :key="index"
              class="image-item"
              @click="previewImage(img)"
            >
              <el-image 
                :src="img.label_count > 0 ? `/api/dataset/image-with-labels/${currentDataset.id}/${encodeURIComponent(img.name)}` : img.url" 
                :alt="img.name"
                fit="cover"
                style="width:100%;height:110px"
                lazy
              >
                <template #error>
                  <div class="image-error"><el-icon><Picture /></el-icon></div>
                </template>
              </el-image>
              <div class="image-info">
                <p class="image-name">{{ img.name }}</p>
                <el-tag v-if="img.label_count" size="small" type="warning" effect="plain">{{ img.label_count }}标注</el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </el-dialog>

    <!-- 图片预览弹窗 -->
    <el-dialog 
      v-model="previewVisible"
      title="图片预览"
      width="600px"
      destroy-on-close
    >
      <div v-if="previewImageData" class="preview-content">
        <el-image 
          :src="previewImageData.label_count > 0 ? `/api/dataset/image-with-labels/${previewImageData.datasetId}/${encodeURIComponent(previewImageData.name)}` : previewImageData.url" 
          style="width:100%"
          fit="contain"
        >
          <template #error>
            <div class="image-error" style="height:300px;display:flex;align-items:center;justify-content:center">
              <el-icon size="48"><Picture /></el-icon>
              <p>图片加载失败</p>
            </div>
          </template>
        </el-image>
        <div class="preview-info">
          <p><el-icon><Document /></el-icon> {{ previewImageData.name }}</p>
          <p><el-icon><CollectionTag /></el-icon> 标注：{{ previewImageData.labels?.length || previewImageData.label_count || 0 }}</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  UploadFilled, Refresh, View, Folder, Picture, Document, Files, Delete, SuccessFilled
} from '@element-plus/icons-vue'
import request from '../api/request'

// 上传相关
const fileInput = ref(null)
const isDragging = ref(false)
const uploadProgress = ref(0)
const uploadStatus = ref('')
const uploadResult = ref({ images: 0, labels: 0 })

// 数据集列表
const datasets = ref([])
const loading = ref(false)
const tableRef = ref(null)
const selectedDatasets = ref([])

// 批量删除结果
const batchResultVisible = ref(false)
const batchResult = ref({ success: 0, failed: 0, failedList: [] })

// 详情弹窗
const detailVisible = ref(false)
const currentDataset = ref(null)
const previewVisible = ref(false)
const previewImageData = ref(null)

// 统计数据
const stats = computed(() => {
  const total = datasets.value.reduce((acc, ds) => {
    acc.total_datasets += 1
    acc.total_images += ds.image_count || 0
    acc.total_labels += ds.label_count || 0
    acc.total_size += ds.size || 0
    return acc
  }, { total_datasets: 0, total_images: 0, total_labels: 0, total_size: 0 })
  return total
})

// 格式化大小
const formatSize = (bytes) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let size = bytes
  let unitIndex = 0
  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024
    unitIndex++
  }
  return `${size.toFixed(2)} ${units[unitIndex]}`
}

// 触发上传
const triggerUpload = () => {
  fileInput.value?.click()
}

// 处理文件选择
const handleFileSelect = async (e) => {
  const file = e.target.files[0]
  if (file) {
    await uploadFile(file)
  }
}

// 处理拖拽上传
const handleDrop = async (e) => {
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file && file.name.endsWith('.zip')) {
    await uploadFile(file)
  } else {
    ElMessage.warning('请上传ZIP格式的文件')
  }
}

// 上传文件
const uploadFile = async (file) => {
  if (file.size > 200 * 1024 * 1024) {
    ElMessage.warning('文件大小不能超过200MB')
    return
  }

  uploadProgress.value = 0
  uploadStatus.value = ''
  uploadResult.value = { images: 0, labels: 0 }

  try {
    const formData = new FormData()
    formData.append('file', file)

    // 模拟进度
    uploadProgress.value = 10
    
    const res = await request.post('/dataset/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        uploadProgress.value = Math.round((progressEvent.loaded / progressEvent.total) * 100)
      }
    })

    if (res.success) {
      uploadStatus.value = 'success'
      uploadProgress.value = 100
      uploadResult.value = {
        images: res.image_count || 0,
        labels: res.label_count || 0
      }
      ElMessage.success(`数据集上传成功，发现 ${res.image_count} 张图片，${res.label_count} 个标注`)
      loadDatasets()
      
      setTimeout(() => {
        uploadProgress.value = 0
        uploadStatus.value = ''
        uploadResult.value = { images: 0, labels: 0 }
      }, 5000)
    } else {
      uploadStatus.value = 'exception'
      ElMessage.error(res.message || '上传失败')
    }
  } catch (error) {
    uploadStatus.value = 'exception'
    ElMessage.error('上传失败: ' + error.message)
  }

  // 清空input
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

// 加载数据集列表
const loadDatasets = async () => {
  loading.value = true
  try {
    const res = await request.get('/dataset/list')
    if (res.success) {
      datasets.value = res.datasets || []
    }
  } catch (error) {
    ElMessage.error('加载失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// 处理选择变化
const handleSelectionChange = (selection) => {
  selectedDatasets.value = selection
}

// 批量删除
const batchDelete = async () => {
  if (selectedDatasets.value.length === 0) return
  
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedDatasets.value.length} 个数据集吗？删除后无法恢复`,
      '批量删除确认',
      { type: 'warning' }
    )
    
    const ids = selectedDatasets.value.map(ds => ds.id)
    const res = await request.post('/dataset/batch-delete', { ids })
    
    if (res.success) {
      batchResult.value = {
        success: res.success_count || ids.length,
        failed: res.failed_count || 0,
        failedList: res.failed_list || []
      }
      batchResultVisible.value = true
      
      // 清空选择
      tableRef.value?.clearSelection()
      selectedDatasets.value = []
      
      loadDatasets()
    } else {
      ElMessage.error(res.message || '批量删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('批量删除失败')
    }
  }
}

// 查看数据集
const viewDataset = async (row) => {
  try {
    const res = await request.get(`/dataset/${row.id}`)
    if (res.success) {
      currentDataset.value = res.dataset
      detailVisible.value = true
    }
  } catch (error) {
    ElMessage.error('获取详情失败')
  }
}

// 删除数据集
const deleteDataset = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该数据集吗？删除后无法恢复', '删除确认', {
      type: 'warning'
    })
    const res = await request.delete(`/dataset/${row.id}`)
    if (res.success) {
      ElMessage.success('删除成功')
      loadDatasets()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 预览图片
const previewImage = (img) => {
  previewImageData.value = {
    ...img,
    datasetId: currentDataset.value?.id
  }
  previewVisible.value = true
}

onMounted(() => {
  loadDatasets()
})
</script>

<style scoped>
.dataset-page {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

/* 上传区域 */
.upload-section {
  margin-bottom: 20px;
}

.upload-zone {
  background: #fff;
  border: 2px dashed #409eff;
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.upload-zone.drag-over {
  background: #ecf5ff;
  border-color: #67c23a;
}

.upload-icon {
  font-size: 48px;
  color: #c0c4cc;
  margin-bottom: 10px;
}

.upload-text {
  color: #606266;
  font-size: 14px;
  margin-bottom: 8px;
}

.upload-link {
  color: #409eff;
  cursor: pointer;
}

.upload-tip {
  color: #909399;
  font-size: 12px;
}

.upload-progress {
  margin-top: 10px;
}

.progress-text {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
}

/* 数据集列表 */
.dataset-list-section {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.refresh-btn {
  background: #fff;
  border: 1px solid #dcdfe6;
  color: #606266;
}

.refresh-btn:hover {
  color: #409eff;
  border-color: #c6e2ff;
}

.count-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.count-separator {
  color: #909399;
  font-weight: 500;
}

/* 批量删除结果 */
.batch-result {
  padding: 20px;
}

.failed-list {
  margin-top: 16px;
  padding: 12px;
  background: #fef0f0;
  border-radius: 4px;
}

.failed-title {
  font-size: 13px;
  color: #f56c6c;
  margin-bottom: 8px;
}

/* 统计卡片 */
.stats-section {
  display: flex;
  gap: 20px;
}

.stat-card {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  font-size: 36px;
  padding: 10px;
  border-radius: 8px;
}

.folder-icon {
  color: #409eff;
  background: #ecf5ff;
}

.image-icon {
  color: #67c23a;
  background: #f0f9eb;
}

.label-icon {
  color: #e6a23c;
  background: #fdf6ec;
}

.size-icon {
  color: #909399;
  background: #f4f4f5;
}

.stat-content {
  flex: 1;
}

.stat-number {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

/* 详情弹窗 */
.dataset-detail {
  padding: 10px 0;
}

.detail-info-card {
  margin-bottom: 16px;
  border-radius: 8px;
}

.detail-metrics-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.metric-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: #fafafa;
  border-radius: 8px;
}

.metric-icon {
  font-size: 24px;
  color: #409eff;
}

.metric-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.metric-value {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.detail-section {
  margin-bottom: 16px;
  border-radius: 8px;
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 8px 0;
}

.image-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.image-item {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 10px;
  text-align: center;
  cursor: pointer;
  transition: transform 0.2s;
}

.image-item:hover {
  transform: translateY(-2px);
}

.image-info {
  margin-top: 8px;
}

.image-name {
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.preview-content {
  text-align: center;
}

.preview-info {
  margin-top: 16px;
  text-align: left;
}
</style>