<template>
  <el-dialog
    v-model="visible"
    title="选择视频源"
    width="600px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <el-tabs v-model="activeTab" class="source-tabs">
      <el-tab-pane label="摄像头" name="camera">
        <div class="source-option">
          <div class="source-icon">
            <el-icon size="48"><VideoCamera /></el-icon>
          </div>
          <div class="source-info">
            <h4>本地摄像头</h4>
            <p>使用浏览器访问本地摄像头进行实时监控</p>
          </div>
          <el-button type="primary" @click="selectCamera">
            <el-icon><Check /></el-icon>
            选择
          </el-button>
        </div>
      </el-tab-pane>

      <el-tab-pane label="监控探头" name="rtsp">
        <div class="source-list">
          <div class="select-all-row">
            <el-checkbox v-model="selectAll" @change="handleSelectAll">全选</el-checkbox>
            <el-button type="primary" size="small" :disabled="selectedSources.length === 0" @click="confirmSelect">
              <el-icon><Check /></el-icon>
              确认选择 ({{ selectedSources.length }})
            </el-button>
          </div>
          <el-divider />
          <div v-if="videoSources.length === 0" class="empty-state">
            <el-icon size="48" color="#909399"><Monitor /></el-icon>
            <p>暂无监控探头，请先在视频源管理中添加</p>
          </div>
          <div
            v-for="source in videoSources"
            :key="source.id"
            class="source-item"
            :class="{ selected: isSelected(source.id) }"
            @click="toggleSelect(source)"
          >
            <el-checkbox v-model="source.checked" />
            <div class="source-item-info">
              <div class="source-item-name">{{ source.name }}</div>
              <div class="source-item-url">{{ source.url }}</div>
            </div>
            <el-tag :type="source.status === 'online' ? 'success' : 'info'" size="small">
              {{ source.status === 'online' ? '在线' : '离线' }}
            </el-tag>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="视频文件" name="file">
        <div class="source-option">
          <div class="source-icon">
            <el-icon size="48"><Film /></el-icon>
          </div>
          <div class="source-info">
            <h4>本地视频文件</h4>
            <p>上传本地视频文件进行分析检测</p>
          </div>
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :show-file-list="false"
            accept=".mp4,.avi,.webm,.mov,.mkv"
            :on-change="handleVideoChange"
          >
            <el-button type="primary">
              <el-icon><Upload /></el-icon>
              上传视频
            </el-button>
          </el-upload>
          <div v-if="selectedVideo" class="selected-video">
            <el-icon><Film /></el-icon>
            <span>{{ selectedVideo.name }}</span>
            <el-button type="success" size="small" @click="selectVideoFile">
              <el-icon><Check /></el-icon>
              确认
            </el-button>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { VideoCamera, Monitor, Film, Upload, Check } from '@element-plus/icons-vue'
import request from '../api/request'

const visible = defineModel('visible', { type: Boolean, default: false })

const emit = defineEmits(['close', 'select'])

const activeTab = ref('camera')
const rtspUrl = ref('')
const selectedVideo = ref(null)
const uploadRef = ref(null)
const videoSources = ref([])
const selectedSources = ref([])

const selectAll = computed({
  get: () => videoSources.value.length > 0 && videoSources.value.every(s => s.checked),
  set: (val) => {
    videoSources.value.forEach(s => { s.checked = val })
  }
})

const loadVideoSources = async () => {
  try {
    const res = await request.get('/video-source/list')
    if (res.success) {
      videoSources.value = res.data.map(s => ({ ...s, checked: false }))
    }
  } catch {
    videoSources.value = []
  }
}

const isSelected = (id) => selectedSources.value.some(s => s.id === id)

const toggleSelect = (source) => {
  source.checked = !source.checked
  if (source.checked) {
    selectedSources.value.push(source)
  } else {
    selectedSources.value = selectedSources.value.filter(s => s.id !== source.id)
  }
}

const handleSelectAll = (val) => {
  selectedSources.value = val ? [...videoSources.value] : []
}

const normalizeUrl = (url) => {
  if (!url) return url
  const lowerUrl = url.toLowerCase()
  if (!lowerUrl.startsWith('http://') && !lowerUrl.startsWith('https://') && !lowerUrl.startsWith('rtsp://')) {
    return 'http://' + url
  }
  return url
}

const confirmSelect = () => {
  if (selectedSources.value.length > 0) {
    const normalizedSources = selectedSources.value.map(s => ({
      ...s,
      url: normalizeUrl(s.url)
    }))
    emit('select', { type: 'multi', sources: normalizedSources })
    handleClose()
  }
}

const selectCamera = () => {
  emit('select', { type: 'camera' })
  handleClose()
}

const handleVideoChange = (file) => {
  selectedVideo.value = file
}

const selectVideoFile = () => {
  if (selectedVideo.value) {
    emit('select', { type: 'file', file: selectedVideo.value.raw, name: selectedVideo.value.name })
    handleClose()
  }
}

const handleClose = () => {
  visible.value = false
  emit('close')
  activeTab.value = 'camera'
  rtspUrl.value = ''
  selectedVideo.value = null
  selectedSources.value = []
  videoSources.value = []
}

onMounted(() => {
  if (visible.value && activeTab.value === 'rtsp') {
    loadVideoSources()
  }
})

watch(activeTab, (newVal) => {
  if (newVal === 'rtsp') {
    loadVideoSources()
  }
})

watch(visible, (val) => {
  if (val && activeTab.value === 'rtsp') {
    loadVideoSources()
  }
})
</script>

<style scoped>
.source-tabs {
  margin-bottom: 20px;
}

.source-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px;
  background: #f5f7fa;
  border-radius: 8px;
  text-align: center;
}

.source-icon {
  color: #409eff;
  margin-bottom: 16px;
}

.source-info h4 {
  margin: 0 0 8px 0;
  font-size: 16px;
  color: #303133;
}

.source-info p {
  margin: 0 0 16px 0;
  font-size: 14px;
  color: #909399;
}

.selected-video {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 16px;
  background: #e8f4ff;
  border-radius: 4px;
  color: #409eff;
}

.selected-video span {
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.source-list {
  max-height: 350px;
  overflow-y: auto;
}

.select-all-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  color: #909399;
}

.empty-state p {
  margin-top: 12px;
}

.source-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  margin-bottom: 8px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.source-item:hover {
  background: #e8f4ff;
}

.source-item.selected {
  background: #e8f4ff;
  border: 2px solid #409eff;
}

.source-item-info {
  flex: 1;
  min-width: 0;
}

.source-item-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.source-item-url {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>