<template>
  <div class="train-page">
    <div class="train-container">
      <div class="left-section">
        <div class="config-section">
          <div class="section-header">
            <h3 class="section-title">训练配置</h3>
            <el-button type="primary" text @click="showPresetDialog">
              <el-icon><Setting /></el-icon>
              加载预设
            </el-button>
          </div>
          
          <el-form :model="trainConfig" label-width="100px" class="config-form">
            <div class="form-row">
              <div class="form-col">
                <el-form-item label="数据集路径">
                  <el-input v-model="trainConfig.dataset_path" placeholder="请选择数据集">
                    <template #append>
                      <el-button @click="showDatasetDialog">选择</el-button>
                    </template>
                  </el-input>
                </el-form-item>
                
                <el-form-item label="训练轮数">
                  <el-input-number v-model="trainConfig.epochs" :min="1" :max="1000" />
                </el-form-item>
                
                <el-form-item label="图片尺寸">
                  <el-select v-model="trainConfig.image_size" placeholder="选择图片尺寸">
                    <el-option label="320x320" :value="320" />
                    <el-option label="416x416" :value="416" />
                    <el-option label="512x512" :value="512" />
                    <el-option label="640x640" :value="640" />
                  </el-select>
                </el-form-item>
                
                <el-form-item label="设备">
                  <el-select v-model="trainConfig.device" placeholder="选择设备">
                    <el-option label="CPU" value="cpu" />
                    <el-option label="GPU" value="0" />
                  </el-select>
                </el-form-item>
                
                <el-form-item label="训练类别">
                  <div class="classes-section">
                    <el-select 
                      v-model="trainConfig.classes" 
                      multiple 
                      collapse-tags 
                      collapse-tags-tooltip
                      placeholder="从数据集类别中选择"
                      style="width: 100%"
                    >
                      <el-option-group v-if="availableClasses.length > 0" label="数据集检测类别">
                        <el-option 
                          v-for="cls in availableClasses" 
                          :key="cls" 
                          :label="cls" 
                          :value="cls" 
                        />
                      </el-option-group>
                    </el-select>
                    <div class="classes-actions">
                      <el-button size="small" type="primary" text @click="selectAllClasses">全选</el-button>
                      <el-button size="small" type="info" text @click="clearClasses">清空</el-button>
                    </div>
                  </div>
                </el-form-item>
              </div>
              
              <div class="form-col">
                <el-form-item label="预训练模型">
                  <el-select v-model="trainConfig.pretrained_model" placeholder="选择预训练模型">
                    <el-option 
                      v-for="model in pretrainedModels" 
                      :key="model.name" 
                      :label="model.display_name" 
                      :value="model.name" 
                    />
                  </el-select>
                </el-form-item>
                
                <el-form-item label="批次大小">
                  <el-input-number v-model="trainConfig.batch_size" :min="1" :max="64" />
                </el-form-item>
                
                <el-form-item label="学习率">
                  <div class="lr-input">
                    <el-input-number v-model="trainConfig.learning_rate" :min="0.0001" :max="0.1" :step="0.001" :precision="4" />
                    <el-button type="primary" text @click="showLrSuggestions">建议参数</el-button>
                  </div>
                </el-form-item>
                
                <el-form-item label="项目名称">
                  <el-input v-model="trainConfig.project_name" placeholder="输入项目名称" />
                </el-form-item>
              </div>
            </div>
            
            <div class="form-actions">
              <el-button type="primary" @click="startTraining" :loading="trainingLoading">
                <el-icon><VideoPlay /></el-icon>
                开始训练
              </el-button>
              <el-button @click="resetConfig">
                <el-icon><RefreshRight /></el-icon>
                重置配置
              </el-button>
            </div>
          </el-form>
        </div>
        
        <div class="tips-section">
          <h3 class="section-title">训练效果优化建议</h3>
          <div class="preset-info">
            <p class="preset-label">预设参数适用场景</p>
            <div class="preset-cards">
              <div class="preset-card" v-for="(preset, index) in presetSuggestions" :key="index">
                <div class="preset-header">{{ preset.name }}</div>
                <div class="preset-content">
                  <p><strong>适用场景：</strong>{{ preset.scene }}</p>
                  <p><strong>特点：</strong>{{ preset.feature }}</p>
                  <p><strong>样本建议：</strong>{{ preset.sample }}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <div class="right-section">
        <div class="status-section">
          <div class="section-header">
            <h3 class="section-title">训练状态</h3>
            <div class="header-actions">
              <el-button type="danger" size="small" plain @click="clearAllTasks" v-if="trainingTasks.length">
                <el-icon><Delete /></el-icon>
                清空
              </el-button>
              <el-button circle size="small" @click="refreshTrainingStatus" :loading="statusLoading">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>
          
          <div class="training-tasks" v-if="trainingTasks.length">
            <div class="task-card" v-for="task in trainingTasks" :key="task.id">
              <div class="task-header">
                <span class="task-name">{{ task.name }}</span>
                <el-tag :type="getTaskTagType(task.status)" size="small">
                  {{ getTaskStatusLabel(task.status) }}
                </el-tag>
              </div>
              <div class="task-progress-container">
                <el-progress 
                  :percentage="task.progress" 
                  :status="task.status === 'completed' ? 'success' : task.status === 'failed' ? 'exception' : ''"
                  :stroke-width="12"
                />
                <div class="progress-text">
                  <span class="epoch-progress">{{ task.current_epoch || 0 }}/{{ task.total_epochs || 0 }}</span>
                  <span class="iter-progress">{{ task.progress.toFixed(1) }}%</span>
                </div>
              </div>
              <p class="task-message">{{ task.message }}</p>
              <div class="task-info" v-if="task.status === 'running'">
                <span class="info-item">
                  <el-icon><Clock /></el-icon>
                  {{ task.start_time || '正在启动...' }}
                </span>
              </div>
              <div class="task-actions">
                <el-button size="small" plain @click="viewTaskDetail(task)">
                  <el-icon><Document /></el-icon>
                  详情
                </el-button>
                <el-button 
                  size="small" 
                  type="success" 
                  plain 
                  @click="downloadModel(task)"
                  v-if="task.status === 'completed'"
                >
                  <el-icon><Download /></el-icon>
                  下载
                </el-button>
                <el-button 
                  size="small" 
                  type="danger" 
                  plain 
                  @click="stopTask(task)"
                  v-if="task.status === 'running'"
                >
                  <el-icon><VideoPause /></el-icon>
                  停止
                </el-button>
                <el-button 
                  size="small" 
                  type="info" 
                  plain 
                  @click="deleteTask(task)"
                  v-if="task.status !== 'running'"
                >
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无训练任务" :image-size="60" />
        </div>
        
        <div class="resource-section">
          <h3 class="section-title">系统资源</h3>
          <div class="resource-item">
            <span class="resource-label">CPU使用率</span>
            <el-progress :percentage="systemResource.cpu" :stroke-width="12" color="#409eff" />
          </div>
          <div class="resource-item">
            <span class="resource-label">内存使用率</span>
            <el-progress :percentage="systemResource.memory" :stroke-width="12" color="#67c23a" />
          </div>
          <div class="resource-item">
            <span class="resource-label">GPU使用率</span>
            <el-progress :percentage="systemResource.gpu" :stroke-width="12" color="#e6a23c" />
          </div>
        </div>
      </div>
    </div>
    
    <el-dialog v-model="datasetDialogVisible" title="选择数据集" width="600px">
      <el-table 
        :data="availableDatasets" 
        highlight-current-row 
        @current-change="selectDataset"
        v-loading="datasetLoading"
      >
        <el-table-column prop="id" label="ID" width="180" show-overflow-tooltip />
        <el-table-column prop="name" label="名称" min-width="120" />
        <el-table-column prop="image_count" label="图片数" width="80" align="center" />
        <el-table-column prop="label_count" label="标注数" width="80" align="center" />
        <el-table-column prop="size" label="大小" width="100">
          <template #default="{ row }">
            {{ formatSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column prop="create_time" label="创建时间" width="150" />
      </el-table>
      <template #footer>
        <el-button @click="datasetDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmDatasetSelection">确定</el-button>
      </template>
    </el-dialog>
    
    <el-dialog v-model="presetDialogVisible" title="加载预设参数" width="500px">
      <div class="preset-list">
        <div 
          class="preset-item" 
          v-for="(preset, index) in presets" 
          :key="index"
          @click="applyPreset(preset)"
        >
          <el-icon class="preset-icon"><Operation /></el-icon>
          <div class="preset-info">
            <span class="preset-name">{{ preset.name }}</span>
            <span class="preset-desc">{{ preset.description }}</span>
          </div>
        </div>
      </div>
    </el-dialog>
    
    <el-dialog v-model="lrDialogVisible" title="学习率建议" width="400px">
      <div class="lr-suggestions">
        <div 
          class="lr-item" 
          v-for="(lr, index) in lrSuggestions" 
          :key="index"
          @click="applyLr(lr.value)"
        >
          <span class="lr-value">{{ lr.value }}</span>
          <span class="lr-scene">{{ lr.scene }}</span>
        </div>
      </div>
    </el-dialog>
    
    <el-dialog v-model="detailDialogVisible" title="训练详情" width="800px">
      <div v-if="currentTask" class="task-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="任务名称">{{ currentTask.name }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="getTaskTagType(currentTask.status)">
              {{ getTaskStatusLabel(currentTask.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="数据集">{{ currentTask.config?.dataset_path || '-' }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ currentTask.config?.pretrained_model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="训练轮数">{{ currentTask.config?.epochs || '-' }}</el-descriptions-item>
          <el-descriptions-item label="批次大小">{{ currentTask.config?.batch_size || '-' }}</el-descriptions-item>
          <el-descriptions-item label="图片尺寸">{{ currentTask.config?.image_size || '-' }}</el-descriptions-item>
          <el-descriptions-item label="学习率">{{ currentTask.config?.learning_rate || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备">{{ currentTask.config?.device || '-' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ currentTask.create_time || '-' }}</el-descriptions-item>
          <el-descriptions-item label="开始时间">{{ currentTask.start_time || '-' }}</el-descriptions-item>
          <el-descriptions-item label="结束时间">{{ currentTask.end_time || '-' }}</el-descriptions-item>
        </el-descriptions>
        
        <div v-if="currentTask.status === 'completed'" class="download-section">
          <h4>训练成果</h4>
          <div class="download-buttons">
            <el-button type="success" @click="downloadModel(currentTask)">
              <el-icon><Download /></el-icon>
              下载最佳模型 (best.pt)
            </el-button>
          </div>
        </div>
        
        <div class="training-log" v-if="currentTask.logs?.length">
          <h4>训练日志</h4>
          <div class="log-content">
            <p v-for="(log, index) in currentTask.logs" :key="index">{{ log }}</p>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Setting, VideoPlay, RefreshRight, Refresh, Document, VideoPause, Operation, Download, Delete, Clock
} from '@element-plus/icons-vue'
import request from '../api/request'

const trainConfig = ref({
  dataset_id: '',
  dataset_path: '',
  pretrained_model: 'yolov8n.pt',
  epochs: 10,
  batch_size: 8,
  image_size: 320,
  learning_rate: 0.01,
  device: 'cpu',
  project_name: '',
  classes: []
})

const availableClasses = ref([])
const pretrainedModels = ref([])

const trainingTasks = ref([])
const trainingLoading = ref(false)
const statusLoading = ref(false)

const systemResource = ref({
  cpu: 0,
  memory: 0,
  gpu: 0
})

const datasetDialogVisible = ref(false)
const availableDatasets = ref([])
const selectedDataset = ref(null)
const datasetLoading = ref(false)

const presetDialogVisible = ref(false)
const lrDialogVisible = ref(false)
const presets = ref([])

const detailDialogVisible = ref(false)
const currentTask = ref(null)
let detailRefreshTimer = null

const presetSuggestions = ref([
  { name: '快速训练', scene: '快速验证模型效果', feature: '快速验证、适合小数据集', sample: '建议10-50张' },
  { name: '小数据集', scene: '样本量少于300张', feature: '防止过拟合', sample: '建议50-300张' },
  { name: '通用检测', scene: '多类别通用检测', feature: '均衡配置', sample: '建议300-1000张' },
  { name: '高精度模式', scene: '追求最高精度', feature: '小批量、更多轮次', sample: '建议500张以上' }
])

const lrSuggestions = ref([
  { value: 0.01, scene: '标准训练，适合大多数场景' },
  { value: 0.001, scene: '精细训练，追求高精度' },
  { value: 0.0001, scene: '微调已有模型' },
  { value: 0.005, scene: '中等学习率，平衡速度和精度' }
])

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

const getTaskTagType = (status) => {
  const types = { running: 'primary', completed: 'success', failed: 'danger', paused: 'warning', stopped: 'info' }
  return types[status] || 'info'
}

const getTaskStatusLabel = (status) => {
  const labels = { running: '运行中', completed: '已完成', failed: '失败', paused: '已暂停', stopped: '已停止' }
  return labels[status] || status
}

const loadModels = async () => {
  try {
    const res = await request.get('/train/models')
    if (res.success) {
      pretrainedModels.value = res.models || []
    }
  } catch (error) {
    console.error('加载模型列表失败', error)
  }
}

const loadPresets = async () => {
  try {
    const res = await request.get('/train/presets')
    if (res.success) {
      presets.value = res.presets || []
    }
  } catch (error) {
    console.error('加载预设失败', error)
  }
}

const showDatasetDialog = async () => {
  datasetDialogVisible.value = true
  datasetLoading.value = true
  try {
    const res = await request.get('/dataset/list')
    if (res.success) {
      availableDatasets.value = res.datasets || []
    }
  } catch (error) {
    ElMessage.error('加载数据集失败')
  } finally {
    datasetLoading.value = false
  }
}

const selectDataset = (row) => {
  selectedDataset.value = row
}

const confirmDatasetSelection = async () => {
  if (selectedDataset.value) {
    trainConfig.value.dataset_id = selectedDataset.value.id || ''
    trainConfig.value.dataset_path = selectedDataset.value.path || selectedDataset.value.name
    trainConfig.value.classes = selectedDataset.value.classes || []
    
    try {
      const res = await request.get(`/train/dataset/${selectedDataset.value.id}/classes`)
      if (res.success && res.classes) {
        availableClasses.value = res.classes
        trainConfig.value.classes = res.classes.slice(0)
      } else {
        availableClasses.value = selectedDataset.value.classes || []
      }
    } catch (error) {
      availableClasses.value = selectedDataset.value.classes || []
    }
    
    datasetDialogVisible.value = false
    ElMessage.success('已选择数据集: ' + selectedDataset.value.name + '，检测到 ' + availableClasses.value.length + ' 个类别')
  }
}

const showPresetDialog = () => {
  presetDialogVisible.value = true
}

const applyPreset = (preset) => {
  trainConfig.value.learning_rate = preset.learning_rate
  trainConfig.value.epochs = preset.epochs
  trainConfig.value.batch_size = preset.batch_size
  trainConfig.value.image_size = preset.image_size
  presetDialogVisible.value = false
  ElMessage.success('已加载预设: ' + preset.name)
}

const showLrSuggestions = () => {
  lrDialogVisible.value = true
}

const applyLr = (lr) => {
  trainConfig.value.learning_rate = lr
  lrDialogVisible.value = false
  ElMessage.success('已设置学习率: ' + lr)
}

const selectAllClasses = () => {
  trainConfig.value.classes = [...availableClasses.value]
  ElMessage.success('已选择全部类别')
}

const clearClasses = () => {
  trainConfig.value.classes = []
  ElMessage.success('已清空类别选择')
}

const startTraining = async () => {
  if (!trainConfig.value.dataset_path) {
    ElMessage.warning('请先选择数据集')
    return
  }
  if (!trainConfig.value.project_name) {
    ElMessage.warning('请输入项目名称')
    return
  }

  trainingLoading.value = true
  try {
    const res = await request.post('/train/start', trainConfig.value)
    if (res.success) {
      ElMessage.success('训练任务已启动')
      refreshTrainingStatus()
    } else {
      ElMessage.error(res.message || '创建失败')
    }
  } catch (error) {
    ElMessage.error('创建训练任务失败: ' + (error.message || '未知错误'))
  } finally {
    trainingLoading.value = false
  }
}

const resetConfig = () => {
  trainConfig.value = {
    dataset_id: '',
    dataset_path: '',
    pretrained_model: 'yolov8n.pt',
    epochs: 10,
    batch_size: 8,
    image_size: 320,
    learning_rate: 0.01,
    device: 'cpu',
    project_name: '',
    classes: []
  }
  availableClasses.value = []
  ElMessage.success('配置已重置')
}

const refreshTrainingStatus = async () => {
  statusLoading.value = true
  try {
    const res = await request.get('/train/status')
    if (res.success) {
      trainingTasks.value = res.tasks || []
      systemResource.value = res.resource || { cpu: 0, memory: 0, gpu: 0 }
    }
  } catch (error) {
    console.error('刷新状态失败', error)
  } finally {
    statusLoading.value = false
  }
}

const viewTaskDetail = async (task) => {
  try {
    const res = await request.get(`/train/status/${task.id}`)
    if (res.success) {
      currentTask.value = res.task
      currentTask.value.logs = res.logs || []
      detailDialogVisible.value = true
      
      if (detailRefreshTimer) {
        clearInterval(detailRefreshTimer)
      }
      
      detailRefreshTimer = setInterval(async () => {
        if (!detailDialogVisible.value) {
          clearInterval(detailRefreshTimer)
          detailRefreshTimer = null
          return
        }
        
        try {
          const updateRes = await request.get(`/train/status/${task.id}`)
          if (updateRes.success) {
            currentTask.value = updateRes.task
            currentTask.value.logs = updateRes.logs || []
            
            if (currentTask.value.status !== 'running') {
              clearInterval(detailRefreshTimer)
              detailRefreshTimer = null
            }
          }
        } catch (error) {
          console.error('刷新训练详情失败', error)
        }
      }, 3000)
    }
  } catch (error) {
    ElMessage.error('获取详情失败')
  }
}

const stopTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要停止该训练任务吗？', '停止训练', { type: 'warning' })
    const res = await request.post(`/train/stop/${task.id}`)
    if (res.success) {
      ElMessage.success('任务已停止')
      refreshTrainingStatus()
    } else {
      ElMessage.error(res.message || '停止失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('停止任务失败')
    }
  }
}

const deleteTask = async (task) => {
  try {
    await ElMessageBox.confirm('确定要删除该训练任务记录吗？', '删除任务', { type: 'warning' })
    const res = await request.delete(`/train/delete/${task.id}`)
    if (res.success) {
      ElMessage.success('任务已删除')
      refreshTrainingStatus()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除任务失败')
    }
  }
}

const clearAllTasks = async () => {
  try {
    await ElMessageBox.confirm('确定要清空所有训练任务记录吗？正在运行的任务将被停止。', '清空任务', { type: 'warning' })
    
    const res = await request.delete('/train/clear-all')
    if (res.success) {
      trainingTasks.value = []
      ElMessage.success('所有任务已清空')
    } else {
      ElMessage.error(res.message || '清空任务失败')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('清空任务失败')
    }
  }
}

const downloadModel = async (task) => {
  try {
    const res = await request.get(`/train/results/${task.id}`)
    if (res.success && res.results && res.results.weights && res.results.weights.length > 0) {
      const weights = res.results.weights
      const bestWeight = weights.find(w => w.name === 'best.pt') || weights[0]
      if (bestWeight) {
        const link = document.createElement('a')
        link.href = bestWeight.url
        link.download = `${task.name}_best.pt`
        link.click()
        ElMessage.success('开始下载模型')
      } else {
        ElMessage.warning('没有找到可下载的模型文件')
      }
    } else if (task.results && task.results.model_name) {
      const link = document.createElement('a')
      link.href = `/api/train/download-weights/${task.results.model_name}`
      link.download = task.results.model_name
      link.click()
      ElMessage.success('开始下载模型')
    } else {
      ElMessage.warning('训练结果尚未生成')
    }
  } catch (error) {
    ElMessage.error('获取训练结果失败: ' + (error.message || '未知错误'))
  }
}

let refreshTimer = null
onMounted(() => {
  loadModels()
  loadPresets()
  refreshTrainingStatus()
  refreshTimer = setInterval(refreshTrainingStatus, 3000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
  if (detailRefreshTimer) {
    clearInterval(detailRefreshTimer)
  }
})
</script>

<style scoped>
.train-page {
  padding: 20px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

.train-container {
  display: flex;
  gap: 20px;
  max-width: 1400px;
}

.left-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.right-section {
  width: 350px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.config-section,
.status-section,
.resource-section,
.tips-section {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.config-form {
  margin-top: 10px;
}

.form-row {
  display: flex;
  gap: 20px;
}

.form-col {
  flex: 1;
}

.lr-input {
  display: flex;
  align-items: center;
  gap: 8px;
}

.lr-input .el-input-number {
  flex: 1;
}

.classes-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.classes-actions {
  display: flex;
  gap: 8px;
}

.form-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-start;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.preset-info {
  margin-top: 10px;
}

.preset-label {
  font-size: 14px;
  color: #606266;
  margin-bottom: 12px;
}

.preset-cards {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.preset-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px;
  border-top: 3px solid #409eff;
}

.preset-header {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.preset-content p {
  font-size: 12px;
  color: #606266;
  margin-bottom: 4px;
  line-height: 1.5;
}

.training-tasks {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.task-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px;
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.task-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.task-progress-container {
  display: flex;
  align-items: center;
  gap: 10px;
}

.progress-text {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  min-width: 80px;
}

.epoch-progress {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.iter-progress {
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
}

.task-message {
  font-size: 13px;
  color: #606266;
  margin: 8px 0;
  line-height: 1.5;
}

.task-info {
  display: flex;
  gap: 16px;
  margin-bottom: 8px;
}

.info-item {
  font-size: 12px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
}

.task-actions {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.resource-item {
  margin-bottom: 16px;
}

.resource-label {
  display: block;
  font-size: 14px;
  color: #606266;
  margin-bottom: 8px;
}

.preset-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.preset-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.preset-item:hover {
  background: #f5f7fa;
  border-color: #409eff;
}

.preset-icon {
  font-size: 20px;
  color: #409eff;
}

.preset-info {
  flex: 1;
}

.preset-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.preset-desc {
  font-size: 12px;
  color: #909399;
  display: block;
}

.lr-suggestions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.lr-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  cursor: pointer;
}

.lr-item:hover {
  background: #f5f7fa;
}

.lr-value {
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
}

.lr-scene {
  font-size: 12px;
  color: #909399;
}

.task-detail {
  padding: 10px 0;
}

.download-section {
  margin-top: 20px;
  padding: 15px;
  background: #f0f9eb;
  border-radius: 8px;
}

.download-section h4 {
  font-size: 14px;
  font-weight: 600;
  color: #67c23a;
  margin-bottom: 12px;
}

.download-buttons {
  display: flex;
  gap: 10px;
}

.training-log {
  margin-top: 20px;
}

.training-log h4 {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.log-content {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px;
  max-height: 300px;
  overflow-y: auto;
  font-family: monospace;
  font-size: 12px;
}

.log-content p {
  margin-bottom: 4px;
  color: #606266;
}
</style>
