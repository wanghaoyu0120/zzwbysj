<template>
  <div class="realtime-page">
    <el-card class="main-card">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-button type="primary" size="small" @click="openSourceModal" :disabled="cameraActive">
              <el-icon><Picture /></el-icon>选择视频源
            </el-button>
            <el-icon :size="24" color="#67c23a"><VideoCamera /></el-icon>
            <span class="title">实时检测</span>
            <el-tag v-if="currentSourceType" size="small" type="info">{{ sourceTypeLabel }}</el-tag>
            <el-tag v-if="activeSources.length > 1" size="small" type="warning">
              {{ activeSources.length }} 路画面
            </el-tag>
          </div>
          <div class="header-right">
            <div class="layout-switch" v-if="activeSources.length > 1">
              <el-button
                type="text"
                :class="{ active: gridLayout === '2x2' }"
                @click="gridLayout = '2x2'"
              >
                <el-icon><Grid /></el-icon>四宫格
              </el-button>
              <el-button
                type="text"
                :class="{ active: gridLayout === '3x3' }"
                @click="gridLayout = '3x3'"
              >
                <el-icon><Grid /></el-icon>九宫格
              </el-button>
            </div>
            <el-tag :type="cameraActive ? 'success' : 'info'" effect="dark">
              {{ cameraActive ? '● 运行中' : '○ 已停止' }}
            </el-tag>
          </div>
        </div>
      </template>

      <div class="realtime-workspace" :class="{ 'full-screen': zoomedSource }">
        <div class="left-panel" :class="{ 'zoomed': zoomedSource }">
          <div v-if="activeSources.length === 0" class="video-container single">
            <div class="video-placeholder">
              <el-icon :size="64" color="#909399"><VideoCamera /></el-icon>
              <p>摄像头未开启</p>
              <el-button type="primary" @click="openSourceModal">
                <el-icon><VideoPlay /></el-icon>选择视频源
              </el-button>
            </div>
          </div>

          <div v-else-if="activeSources.length === 1" class="video-container single">
            <video :ref="getVideoRef(activeSources[0].id)" class="camera-video" autoplay playsinline muted></video>
            <canvas :ref="getCanvasRef(activeSources[0].id)" class="detect-canvas"></canvas>
            <div class="fps-badge">FPS: {{ getSourceStats(activeSources[0].id)?.fps || 0 }}</div>
            <div class="source-name-badge">{{ activeSources[0].name }}</div>
          </div>

          <div v-else class="video-grid" :class="`grid-${gridLayout}`">
            <div
              v-for="(source, index) in activeSources"
              :key="source.id"
              class="video-cell"
              :class="{ 
                zoomed: zoomedSource?.id === source.id, 
                selected: selectedSource?.id === source.id,
                dragging: dragState.dragging && dragState.sourceId === source.id,
                'drop-target': dragState.dragging && dragState.targetIndex === index && dragState.sourceId !== source.id
              }"
              @click="handleVideoClick(source)"
              @mousedown="handleDragStart($event, source, index)"
            >
              <video :ref="getVideoRef(source.id)" class="camera-video" autoplay playsinline muted></video>
              <canvas :ref="getCanvasRef(source.id)" class="detect-canvas"></canvas>
              <div class="cell-overlay">
                <div class="cell-info">
                  <span class="cell-name">{{ source.name }}</span>
                  <span class="cell-fps">FPS: {{ getSourceStats(source.id)?.fps || 0 }}</span>
                </div>
                <div class="cell-actions">
                  <el-button
                    type="primary"
                    size="small"
                    @click.stop="toggleZoom(source)"
                    :icon="zoomedSource?.id === source.id ? 'Expand' : FullScreen"
                  >
                    {{ zoomedSource?.id === source.id ? '退出' : '放大' }}
                  </el-button>
                  <el-button
                    type="danger"
                    size="small"
                    @click.stop="removeSource(source)"
                    icon="Delete"
                    :disabled="activeSources.length <= 1"
                  >
                    删除
                  </el-button>
                </div>
              </div>
              <div class="cell-corner" @click.stop="toggleSelect(source)">
                <el-icon v-if="selectedSource?.id === source.id" color="#409eff"><CircleCheck /></el-icon>
                <el-icon v-else color="#909399"><CircleClose /></el-icon>
              </div>
            </div>
          </div>

          <div v-if="zoomedSource" class="zoomed-panel">
            <video :ref="getVideoRef(zoomedSource.id)" class="camera-video zoomed" autoplay playsinline muted></video>
            <canvas :ref="getCanvasRef(zoomedSource.id)" class="detect-canvas zoomed"></canvas>
            <div class="zoomed-header">
              <span>{{ zoomedSource.name }}</span>
              <el-button type="danger" size="small" @click="toggleZoom(zoomedSource)">
                <el-icon><FullScreen /></el-icon>退出全屏
              </el-button>
            </div>
            <div class="fps-badge">FPS: {{ getSourceStats(zoomedSource.id)?.fps || 0 }}</div>
          </div>

          <div class="control-panel">
            <el-form label-position="top" size="default">
              <el-form-item label="检测模型">
                <el-select v-model="selectedModel" placeholder="请选择模型" style="width: 100%"
                  :disabled="cameraActive" :loading="modelsLoading">
                  <el-option v-for="model in modelList" :key="model.name" :label="model.display_name || model.name" :value="model.name" />
                </el-select>
              </el-form-item>
              <el-form-item label="置信度阈值">
                <el-slider v-model="confidence" :min="0" :max="1" :step="0.05" show-input
                  :disabled="cameraActive" />
              </el-form-item>
            </el-form>

            <div class="control-buttons">
              <el-button type="success" :icon="VideoPlay" @click="startAllSources"
                :disabled="cameraActive" size="large" style="width: 100%;">
                {{ cameraActive ? '运行中...' : '开启检测' }}
              </el-button>
              <el-button type="danger" :icon="VideoPause" @click="stopAllSources"
                :disabled="!cameraActive" size="large" style="width: 100%;">
                停止检测
              </el-button>
              <el-button type="primary" :icon="Camera" @click="captureAndAnalyze"
                :disabled="!cameraActive || !selectedSource" size="large" style="width: 100%;">
                截取分析
              </el-button>
            </div>
          </div>
        </div>

        <div class="right-panel" v-if="selectedSource">
          <div class="panel-header">
            <span class="panel-title">
              <el-icon color="#409eff"><Monitor /></el-icon>
              {{ selectedSource.name }} - 检测状态
            </span>
            <el-button type="text" size="small" @click="selectedSource = null">
              <el-icon><Close /></el-icon>关闭
            </el-button>
          </div>

          <div class="stats-section">
            <h4 class="section-title">检测统计</h4>
            <div class="stats-grid">
              <div class="stat-card">
                <div class="stat-icon" style="background: #ecf5ff;">
                  <el-icon color="#409eff" :size="24"><Refresh /></el-icon>
                </div>
                <div class="stat-info">
                  <div class="stat-value">{{ getSourceStats(selectedSource.id)?.frameCount || 0 }}</div>
                  <div class="stat-label">处理帧数</div>
                </div>
              </div>
              <div class="stat-card">
                <div class="stat-icon" style="background: #fdf6ec;">
                  <el-icon color="#e6a23c" :size="24"><Warning /></el-icon>
                </div>
                <div class="stat-info">
                  <div class="stat-value">{{ getSourceStats(selectedSource.id)?.totalDetections || 0 }}</div>
                  <div class="stat-label">检出目标</div>
                </div>
              </div>
              <div class="stat-card">
                <div class="stat-icon" style="background: #f0f9eb;">
                  <el-icon color="#67c23a" :size="24"><Timer /></el-icon>
                </div>
                <div class="stat-info">
                  <div class="stat-value">{{ getSourceStats(selectedSource.id)?.runtime || 0 }}s</div>
                  <div class="stat-label">运行时长</div>
                </div>
              </div>
              <div class="stat-card">
                <div class="stat-icon" style="background: #f9f0ff;">
                  <el-icon color="#722ed1" :size="24"><ChatLineSquare /></el-icon>
                </div>
                <div class="stat-info">
                  <div class="stat-value">{{ getSourceStats(selectedSource.id)?.lastClassCount || 0 }}</div>
                  <div class="stat-label">当前类别</div>
                </div>
              </div>
            </div>
          </div>

          <div class="detections-section" v-if="(selectedSourceDetections || []).length > 0">
            <h4 class="section-title">最近检测</h4>
            <div class="detection-tags">
              <el-tag
                v-for="(item, index) in selectedSourceDetections"
                :key="index"
                type="info"
                effect="plain"
                size="small"
              >
                {{ item.class }} ({{ (item.confidence * 100).toFixed(0) }}%)
              </el-tag>
            </div>
          </div>

          <div class="ai-analysis-panel">
            <div class="ai-panel-header">
              <div class="ai-panel-title">
                <el-icon color="#722ed1"><ChatLineSquare /></el-icon>
                <span>AI 分析结论</span>
              </div>
              <el-button size="small" type="primary" plain
                :loading="aiAnalyzing"
                :disabled="!currentDetectionData"
                @click="triggerAiAnalysis">
                <el-icon v-if="!aiAnalyzing"><MagicStick /></el-icon>
                {{ aiAnalyzing ? '分析中...' : '分析当前帧' }}
              </el-button>
            </div>

            <div class="ai-panel-body">
              <div v-if="!aiConfigured" class="ai-empty">
                <el-alert
                  title="AI模型未配置"
                  type="warning"
                  :closable="false"
                  description="请在右上角「AI配置」中完成配置"
                  show-icon
                />
              </div>

              <div v-else-if="!currentDetectionData && !aiAnalyzing" class="ai-empty">
                <el-empty description="开启检测后，点击「分析当前帧」获取AI分析" :image-size="60" />
              </div>

              <div v-else-if="aiAnalyzing" class="ai-loading">
                <el-skeleton :rows="4" animated />
              </div>

              <div v-else-if="aiAnalysisResult" class="ai-result">
                <div class="ai-result-meta" v-if="lastAnalysisTime">
                  <el-tag size="small" type="info">{{ lastAnalysisTime }}</el-tag>
                  <el-tag size="small" type="info">目标: {{ currentDetectionData?.total || 0 }}个</el-tag>
                </div>
                <div class="ai-result-content" v-html="renderedAnalysis"></div>
              </div>

              <div v-if="aiError" class="ai-error">
                <el-alert :title="aiError" type="error" :closable="true" @close="aiError = ''" show-icon />
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <VideoSourceModal
      v-model="showSourceModal"
      @close="showSourceModal = false"
      @select="handleSourceSelect"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  VideoCamera, VideoPlay, VideoPause, Camera,
  Refresh, Warning, Timer, ChatLineSquare, MagicStick, Picture,
  Grid, FullScreen, CircleCheck, CircleClose, Close, Monitor, Delete
} from '@element-plus/icons-vue'
import request from '../api/request'
import VideoSourceModal from '../components/VideoSourceModal.vue'
import Hls from 'hls.js'

const showSourceModal = ref(false)
const currentSourceType = ref('')
const activeSources = ref([])
const selectedSource = ref(null)
const zoomedSource = ref(null)
const gridLayout = ref('2x2')
const selectedModel = ref('')
const modelList = ref([])
const modelsLoading = ref(false)
const confidence = ref(0.25)

const videoRefs = ref({})
const canvasRefs = ref({})
const recordCanvasRefs = ref({})
const sourceStats = ref({})
const sourceDetections = ref({})
const sourceStreams = ref({})
const sourceTimers = ref({})
const hlsInstances = ref({})

const cameraActive = ref(false)
const isRecording = ref(false)
const mediaRecorders = ref({})
const recordedBlobs = ref({})
const recordingStartTimes = ref({})

const dragState = ref({
  dragging: false,
  sourceIndex: -1,
  sourceId: null,
  startX: 0,
  startY: 0,
  targetIndex: -1
})

const currentDetectionData = ref(null)
const aiConfigured = ref(false)
const aiAnalyzing = ref(false)
const aiAnalysisResult = ref('')
const aiError = ref('')
const lastAnalysisTime = ref('')

const selectedSourceDetections = computed(() => {
  if (!selectedSource.value) return []
  return sourceDetections.value[selectedSource.value.id] || []
})

const getVideoRef = (id) => {
  return (el) => {
    if (el) videoRefs.value[id] = el
  }
}

const getCanvasRef = (id) => {
  return (el) => {
    if (el) canvasRefs.value[id] = el
  }
}

const getSourceStats = (id) => {
  return sourceStats.value[id] || {
    frameCount: 0,
    totalDetections: 0,
    runtime: 0,
    fps: 0,
    lastClassCount: 0,
    avgConfidence: 0,
    classCounts: {}
  }
}

const formatAnalysisToText = (analysis) => {
  if (!analysis) return ''
  if (typeof analysis === 'string') return analysis
  
  let text = ''
  
  if (analysis.summary) {
    text += `## 📊 分析摘要\n`
    text += `- 检测目标总数: ${analysis.summary.total_detections}\n`
    text += `- 类别数量: ${analysis.summary.class_count}\n`
    const conf = analysis.summary.avg_confidence
    const displayConf = conf > 1 ? conf : conf * 100
    text += `- 平均置信度: ${displayConf.toFixed(1)}%\n`
    text += `- 场景分析: ${analysis.summary.scene}\n`
    if (analysis.summary.scene_detail) {
      text += `- ${analysis.summary.scene_detail}\n`
    }
  }
  
  if (analysis.risk_assessment) {
    text += `\n## 🎯 风险评估\n`
    const riskLabels = { high: '高危', medium: '中危', low: '低危' }
    text += `- 风险等级: **${riskLabels[analysis.risk_assessment.risk_level] || analysis.risk_assessment.risk_level}**\n`
    text += `- 高置信度目标: ${analysis.risk_assessment.high_conf_count}\n`
    text += `- 中置信度目标: ${analysis.risk_assessment.mid_conf_count}\n`
    text += `- 低置信度目标: ${analysis.risk_assessment.low_conf_count}\n`
  }
  
  if (analysis.class_distribution && analysis.class_distribution.length > 0) {
    text += `\n## 🏷️ 类别分布\n`
    for (const item of analysis.class_distribution) {
      const levelLabels = { high: '重点关注', medium: '常规检测', low: '低频目标' }
      text += `- ${item.name}: ${item.count}个 (${levelLabels[item.level] || item.level})\n`
    }
  }
  
  if (analysis.anomalies && analysis.anomalies.length > 0) {
    text += `\n## ⚠️ 异常检测\n`
    for (const anomaly of analysis.anomalies) {
      text += `- ${anomaly}\n`
    }
  }
  
  if (analysis.recommendations && analysis.recommendations.length > 0) {
    text += `\n## 💡 处理建议\n`
    for (const rec of analysis.recommendations) {
      text += `- ${rec}\n`
    }
  }
  
  return text || JSON.stringify(analysis)
}

const renderedAnalysis = computed(() => {
  if (!aiAnalysisResult.value) return ''
  return String(aiAnalysisResult.value)
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.*?)\*\*/g, '<strong style="color: #722ed1;">$1</strong>')
    .replace(/^(\d+\.\s)/gm, '<span style="font-weight: 700; color: #722ed1;">$1</span>')
})

const sourceTypeLabel = computed(() => {
  const labels = {
    'camera': '本地摄像头',
    'rtsp': '监控探头',
    'file': '视频文件',
    'multi': '多路监控',
    'single-rtsp': '监控探头'
  }
  return labels[currentSourceType.value] || ''
})

const loadModels = async () => {
  modelsLoading.value = true
  try {
    const res = await request.get('/detect/models')
    if (res.code === 200) {
      modelList.value = res.data.models || []
      selectedModel.value = res.data.current || modelList.value[0]?.name || 'ypbest.pt'
    }
  } catch {
    modelList.value = [
      { name: 'ypbest.pt', display_name: '药片检测', classes: 1 },
      { name: 'yolov8n.pt', display_name: '通用检测(nano)', classes: 80 }
    ]
    selectedModel.value = 'ypbest.pt'
  }
  modelsLoading.value = false
}

const checkAiConfig = async () => {
  try {
    const res = await request.get('/ai-config/status')
    if (res.code === 200) {
      aiConfigured.value = res.data.configured
    }
  } catch {
    aiConfigured.value = false
  }
}

const handleSourceSelect = async (source) => {
  stopAllSources()
  
  if (source.type === 'multi' && source.sources) {
    activeSources.value = source.sources.map(s => ({
      id: s.id,
      name: s.name,
      url: s.url,
      type: s.type
    }))
    currentSourceType.value = activeSources.value.length === 1 ? 'single-rtsp' : 'multi'
    gridLayout.value = activeSources.value.length <= 4 ? '2x2' : '3x3'
    if (activeSources.value.length === 1) {
      selectedSource.value = activeSources.value[0]
    } else {
      selectedSource.value = null
    }
    await startAllSources()
  } else {
    activeSources.value = [{
      id: source.type === 'camera' ? 'camera' : Date.now(),
      name: source.name || source.url || '摄像头',
      url: source.url || '',
      type: source.type,
      file: source.file
    }]
    currentSourceType.value = source.type
    selectedSource.value = activeSources.value[0]
    await startAllSources()
  }
}

const handleDragStart = (e, source, index) => {
  if (currentSourceType.value !== 'multi') return
  
  dragState.value = {
    dragging: true,
    sourceIndex: index,
    sourceId: source.id,
    startX: e.clientX,
    startY: e.clientY,
    targetIndex: -1
  }
  
  document.addEventListener('mousemove', handleDragMove)
  document.addEventListener('mouseup', handleDragEnd)
}

const handleDragMove = (e) => {
  if (!dragState.value.dragging) return
  
  const cells = document.querySelectorAll('.video-cell')
  let targetIndex = -1
  
  cells.forEach((cell, index) => {
    const rect = cell.getBoundingClientRect()
    if (
      e.clientX >= rect.left &&
      e.clientX <= rect.right &&
      e.clientY >= rect.top &&
      e.clientY <= rect.bottom
    ) {
      targetIndex = index
    }
  })
  
  dragState.value.targetIndex = targetIndex
}

const handleDragEnd = () => {
  if (!dragState.value.dragging) return
  
  const { sourceIndex, targetIndex } = dragState.value
  
  if (targetIndex !== -1 && targetIndex !== sourceIndex) {
    const newSources = [...activeSources.value]
    const temp = newSources[sourceIndex]
    newSources[sourceIndex] = newSources[targetIndex]
    newSources[targetIndex] = temp
    activeSources.value = newSources
    
    ElMessage.success('视频位置已交换')
  }
  
  dragState.value = {
    dragging: false,
    sourceIndex: -1,
    sourceId: null,
    startX: 0,
    startY: 0,
    targetIndex: -1
  }
  
  document.removeEventListener('mousemove', handleDragMove)
  document.removeEventListener('mouseup', handleDragEnd)
}

const removeSource = async (source) => {
  if (activeSources.value.length <= 1) {
    ElMessage.warning('至少保留一个视频源')
    return
  }
  
  const remainingSources = activeSources.value.filter(s => s.id !== source.id)
  
  stopAllSources()
  
  activeSources.value = remainingSources
  
  if (activeSources.value.length <= 4) {
    gridLayout.value = '2x2'
  }
  
  if (activeSources.value.length === 1) {
    selectedSource.value = activeSources.value[0]
  }
  
  await nextTick()
  
  await startAllSources()
  
  ElMessage.success(`已删除视频源: ${source.name}`)
}

const startAllSources = async () => {
  cameraActive.value = true
  
  for (const source of activeSources.value) {
    sourceStats.value[source.id] = {
      frameCount: 0,
      totalDetections: 0,
      runtime: 0,
      fps: 0,
      fpsCounter: 0,
      lastClassCount: 0,
      avgConfidence: 0,
      classCounts: {},
      inDetection: false
    }
    sourceDetections.value[source.id] = []
  }
  
  await nextTick()
  
  for (const source of activeSources.value) {
    if (source.type === 'camera') {
      await startCameraSource(source)
    } else if (source.type === 'rtsp' || source.type === 'http') {
      await startIpCamSource(source)
    } else if (source.type === 'file') {
      await startVideoFileSource(source)
    }
  }
  
  isRecording.value = true
  startRecording()
  
  ElMessage.success(`已开启 ${activeSources.value.length} 路视频检测`)
}

const captureTimers = ref({})

const startRecording = () => {
  const sourcesToRecord = (currentSourceType.value === 'multi' && selectedSource.value)
    ? activeSources.value.filter(s => s.id === selectedSource.value.id)
    : activeSources.value
  
  for (const source of sourcesToRecord) {
    const video = videoRefs.value[source.id]
    if (!video) continue
    
    const recordCanvas = document.createElement('canvas')
    recordCanvas.width = video.videoWidth || 640
    recordCanvas.height = video.videoHeight || 480
    recordCanvasRefs.value[source.id] = recordCanvas
    
    const canvasStream = recordCanvas.captureStream(15)
    if (!canvasStream) {
      console.error(`[录制] ${source.name} canvas.captureStream失败`)
      continue
    }
    
    let mimeType = 'video/webm;codecs=h264'
    if (!MediaRecorder.isTypeSupported(mimeType)) {
      mimeType = 'video/webm'
    }
    
    const recorder = new MediaRecorder(canvasStream, {
      mimeType: mimeType
    })
    
    recordedBlobs.value[source.id] = []
    recordingStartTimes.value[source.id] = Date.now()
    
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        if (!recordedBlobs.value[source.id]) {
          recordedBlobs.value[source.id] = []
        }
        recordedBlobs.value[source.id].push(event.data)
      }
    }
    
    recorder.start(500)
    mediaRecorders.value[source.id] = recorder
    
    const ctx = recordCanvas.getContext('2d')
    captureTimers.value[source.id] = setInterval(() => {
      const v = videoRefs.value[source.id]
      if (v && !v.paused && !v.ended && v.readyState >= 2) {
        ctx.drawImage(v, 0, 0, recordCanvas.width, recordCanvas.height)
      }
    }, 66)
    
    console.log(`[录制] ${source.name} 开始录制，canvas: ${recordCanvas.width}x${recordCanvas.height}`)
  }
  
  if (sourcesToRecord.length > 0) {
    console.log(`[录制] 开始录制 ${sourcesToRecord.length} 个视频源`)
  }
}

const stopRecordingAndSave = async () => {
  isRecording.value = false
  
  const sourcesToSave = currentSourceType.value === 'multi' && selectedSource.value
    ? activeSources.value.filter(s => s.id === selectedSource.value.id && !s.file)
    : activeSources.value.filter(s => !s.file)
  
  for (const source of sourcesToSave) {
    const recorder = mediaRecorders.value[source.id]
    const captureTimer = captureTimers.value[source.id]
    
    if (captureTimer) {
      clearInterval(captureTimer)
      delete captureTimers.value[source.id]
    }
    
    if (!recorder) continue
    
    recorder.stop()
    
    await new Promise(resolve => {
      const checkInterval = setInterval(() => {
        if (recorder.state === 'inactive') {
          clearInterval(checkInterval)
          resolve()
        }
      }, 100)
      setTimeout(() => {
        clearInterval(checkInterval)
        resolve()
      }, 5000)
    })
    
    const blobs = recordedBlobs.value[source.id]
    if (!blobs || blobs.length === 0) {
      console.warn(`[录制] ${source.name} 没有录制到数据`)
      delete mediaRecorders.value[source.id]
      delete recordedBlobs.value[source.id]
      continue
    }
    
    const blob = new Blob(blobs, { type: 'video/webm' })
    const file = new File([blob], `camera_${Date.now()}.webm`, { type: 'video/webm' })
    
    const stats = sourceStats.value[source.id] || {}
    const startTime = recordingStartTimes.value[source.id]
    const recordingDuration = startTime ? Math.floor((Date.now() - startTime) / 1000) : (stats.runtime || 0)
    
    console.log(`[监控探头保存] ${source.name}, classCounts:`, stats.classCounts || {})
    
    const formData = new FormData()
    formData.append('file', file)
    formData.append('model_name', selectedModel.value)
    formData.append('conf', String(confidence.value))
    formData.append('frames', String(stats.frameCount || 0))
    formData.append('detections', String(stats.totalDetections || 0))
    formData.append('runtime', String(recordingDuration))
    formData.append('avg_confidence', String(stats.avgConfidence || 0))
    formData.append('class_count', JSON.stringify(stats.classCounts || {}))
    
    try {
      const res = await request.post('/detect/camera/video-save', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      if (res.code === 200) {
        ElMessage.success(`检测记录已保存: ${source.name}`)
      }
    } catch (e) {
      console.error(`[检测] 保存记录失败: ${e.message}`)
    }
    
    delete mediaRecorders.value[source.id]
    delete recordedBlobs.value[source.id]
  }
  
  for (const source of activeSources.value) {
    if (!sourcesToSave.find(s => s.id === source.id)) {
      if (mediaRecorders.value[source.id]) {
        mediaRecorders.value[source.id].stop()
        delete mediaRecorders.value[source.id]
      }
      if (captureTimers.value[source.id]) {
        clearInterval(captureTimers.value[source.id])
        delete captureTimers.value[source.id]
      }
      delete recordedBlobs.value[source.id]
    }
  }
  captureTimers.value = {}
}

const stopAllSources = async () => {
  cameraActive.value = false
  
  for (const source of activeSources.value) {
    const timers = sourceTimers.value[source.id] || {}
    if (timers.frameTimer) { clearInterval(timers.frameTimer) }
    if (timers.fpsTimer) { clearInterval(timers.fpsTimer) }
    if (timers.runtimeTimer) { clearInterval(timers.runtimeTimer) }
  }
  
  sourceTimers.value = {}
  
  await stopRecordingAndSave()
  
  for (const source of activeSources.value) {
    const stream = sourceStreams.value[source.id]
    if (stream && !source.file) {
      stream.getTracks().forEach(t => t.stop())
      delete sourceStreams.value[source.id]
    }
    
    const hls = hlsInstances.value[source.id]
    if (hls) {
      hls.destroy()
      delete hlsInstances.value[source.id]
    }
    
    const video = videoRefs.value[source.id]
    if (video) {
      video.pause()
      if (!source.file) {
        video.src = ''
        video.srcObject = null
      }
    }
    
    const recorder = mediaRecorders.value[source.id]
    if (recorder) {
      recorder.stop()
      delete mediaRecorders.value[source.id]
    }
    delete recordedBlobs.value[source.id]
  }
  
  sourceStreams.value = {}
  mediaRecorders.value = {}
  recordedBlobs.value = {}
  recordingStartTimes.value = {}
  captureTimers.value = {}
  zoomedSource.value = null
  
  try {
    await request.post('/detect/camera/stop')
  } catch {}
  
  ElMessage.info('检测已停止')
}

const startCameraSource = async (source) => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' }
    })
    sourceStreams.value[source.id] = stream
    
    const video = videoRefs.value[source.id]
    if (video) {
      video.srcObject = stream
      await video.play()
      
      const canvas = canvasRefs.value[source.id]
      if (canvas) {
        canvas.width = video.videoWidth || 640
        canvas.height = video.videoHeight || 480
      }
    }
    
    startDetectionLoop(source)
  } catch (e) {
    ElMessage.error(`无法访问摄像头 ${source.name}: ${e.message}`)
  }
}

const startIpCamSource = async (source) => {
  const video = videoRefs.value[source.id]
  if (!video) {
    console.error(`[监控探头] 找不到视频元素，源ID: ${source.id}`)
    return
  }
  
  try {
    if (Hls.isSupported() && (source.url.includes('.m3u8') || source.type === 'http')) {
      let proxyUrl = ''
      
      try {
        const streamUrl = source.url.includes('.m3u8') 
          ? source.url 
          : `${source.url.replace(/\/$/, '')}/stream.m3u8`
        
        const parsedUrl = new URL(streamUrl)
        const pathPart = parsedUrl.pathname.substring(1) + parsedUrl.search
        proxyUrl = `/api/video-source/proxy/${source.id}/${pathPart}`
      } catch (urlError) {
        console.error(`[监控探头] URL解析失败: ${urlError.message}`)
        ElMessage.error(`监控探头 ${source.name} 地址格式错误`)
        return
      }
      
      console.log(`[监控探头] ${source.name} 使用代理地址: ${proxyUrl}`)
      
      try {
        const hls = new Hls({
          enableWorker: true,
          maxBufferLength: 3,
          manifestLoadingTimeout: 10000,
          levelLoadingTimeout: 10000,
          fragmentLoadingTimeout: 10000,
          startPosition: -1,
          liveSyncDuration: 3,
          liveMaxLatencyDuration: 10,
          liveDurationInfinity: true,
          forceKeyFrameOnDiscontinuity: true
        })
        hlsInstances.value[source.id] = hls
        
        hls.loadSource(proxyUrl)
        hls.attachMedia(video)
        
        hls.on(Hls.Events.MANIFEST_PARSED, async () => {
          console.log(`[监控探头] ${source.name} 清单解析完成`)
          try {
            await video.play()
            console.log(`[监控探头] ${source.name} 播放开始`)
          } catch (playError) {
            console.error(`[监控探头] ${source.name} 播放失败: ${playError.message}`)
          }
        })
        
        hls.on(Hls.Events.LEVEL_LOADED, () => {
          console.log(`[监控探头] ${source.name} 级别加载完成`)
        })
        
        hls.on(Hls.Events.FRAG_LOADED, () => {
          console.log(`[监控探头] ${source.name} 片段加载完成`)
        })
        
        hls.on(Hls.Events.ERROR, (event, data) => {
          console.error(`[监控探头] ${source.name} HLS错误: ${data.type}, 严重: ${data.fatal}`)
          if (data.fatal) {
            ElMessage.error(`监控探头 ${source.name} 连接失败: ${data.details}`)
            if (data.type === Hls.ErrorTypes.MEDIA_ERROR) {
              hls.recoverMediaError()
            } else if (data.type === Hls.ErrorTypes.NETWORK_ERROR) {
              hls.startLoad()
            } else {
              hls.destroy()
              delete hlsInstances.value[source.id]
            }
          }
        })
      } catch (hlsError) {
        console.error(`[监控探头] ${source.name} HLS初始化失败: ${hlsError.message}`)
        ElMessage.error(`监控探头 ${source.name} 初始化失败`)
        return
      }
    } else {
      video.src = source.url
      await video.play()
    }
    
    await new Promise((resolve, reject) => {
      if (video.readyState >= 1) {
        resolve()
      } else {
        video.onloadedmetadata = () => resolve()
        video.onerror = () => reject(new Error('视频加载失败'))
        setTimeout(() => reject(new Error('视频加载超时')), 10000)
      }
    })
    
    const canvas = canvasRefs.value[source.id]
    if (canvas) {
      canvas.width = video.videoWidth || 640
      canvas.height = video.videoHeight || 480
    }
    
    startDetectionLoop(source)
  } catch (e) {
    console.error(`[监控探头] ${source.name} 启动失败: ${e.message}`)
    ElMessage.error(`无法连接监控探头 ${source.name}: ${e.message}`)
  }
}

const startVideoFileSource = async (source) => {
  const video = videoRefs.value[source.id]
  if (!video || !source.file) return
  
  const videoUrl = URL.createObjectURL(source.file)
  video.srcObject = null
  video.src = videoUrl
  video.loop = false
  video.muted = true
  
  try {
    await video.play()
    
    await new Promise(resolve => {
      if (video.readyState >= 1) resolve()
      else video.onloadedmetadata = resolve
    })
    
    const canvas = canvasRefs.value[source.id]
    if (canvas) {
      canvas.width = video.videoWidth || 640
      canvas.height = video.videoHeight || 480
    }
    
    video.onended = async () => {
      const timers = sourceTimers.value[source.id] || {}
      if (timers.frameTimer) { clearInterval(timers.frameTimer) }
      if (timers.fpsTimer) { clearInterval(timers.fpsTimer) }
      if (timers.runtimeTimer) { clearInterval(timers.runtimeTimer) }
      
      cameraActive.value = false
      
      const stats = sourceStats.value[source.id] || {}
      
      const formData = new FormData()
      formData.append('file', source.file)
      formData.append('model_name', selectedModel.value)
      formData.append('conf', String(confidence.value))
      formData.append('frontend_frames', String(stats.frameCount || 0))
      formData.append('frontend_objects', String(stats.totalDetections || 0))
      formData.append('frontend_avg_confidence', String(stats.avgConfidence || 0))
      formData.append('frontend_class_count', JSON.stringify(stats.classCounts || {}))
      
      try {
        const res = await request.post('/detect/video', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        if (res.code === 200) {
          ElMessage.success(`视频 ${source.name} 检测完成，记录已保存`)
        }
      } catch (e) {
        console.error(`[检测] 保存视频检测记录失败: ${e.message}`)
        ElMessage.error(`视频 ${source.name} 检测记录保存失败`)
      }
    }
    
    startDetectionLoop(source)
  } catch (e) {
    ElMessage.error(`视频播放失败: ${e.message}`)
  }
}

const startDetectionLoop = (source) => {
  const stats = sourceStats.value[source.id]
  
  const fpsTimer = setInterval(() => {
    stats.fps = stats.fpsCounter
    stats.fpsCounter = 0
  }, 1000)
  
  const runtimeTimer = setInterval(() => {
    stats.runtime++
  }, 1000)
  
  const frameTimer = setInterval(() => {
    sendFrame(source)
  }, 500)
  
  sourceTimers.value[source.id] = { frameTimer, fpsTimer, runtimeTimer }
}

const sendFrame = async (source) => {
  if (!cameraActive.value) return
  
  const video = videoRefs.value[source.id]
  const canvas = canvasRefs.value[source.id]
  const stats = sourceStats.value[source.id]
  
  if (!video || !canvas || video.readyState < 2) return
  
  if (stats.inDetection) return
  stats.inDetection = true
  
  const ctx = canvas.getContext('2d')
  canvas.width = video.videoWidth || 640
  canvas.height = video.videoHeight || 480
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
  
  canvas.toBlob(async (blob) => {
    if (!blob) {
      stats.inDetection = false
      return
    }
    
    try {
      const formData = new FormData()
      formData.append('file', blob, 'frame.jpg')
      formData.append('model_name', selectedModel.value)
      
      const response = await fetch('/api/detect/camera/frame', {
        method: 'POST',
        credentials: 'include',
        body: formData
      })
      
      const result = await response.json()
      
      if (result.code === 429) {
        console.log(`[监控探头] ${source.name} 请求限流，跳过此帧`)
        return
      }
      
      if (result.code === 200) {
          const data = result.data
          
          const img = new Image()
          img.onload = () => {
            ctx.clearRect(0, 0, canvas.width, canvas.height)
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
            stats.fpsCounter++
          }
          img.src = data.image
          
          stats.frameCount++
          stats.totalDetections += data.total || 0
          
          if (data.detections && data.detections.length > 0) {
            const confSum = data.detections.reduce((sum, d) => sum + d.confidence, 0)
            stats.avgConfidence = (stats.avgConfidence * (stats.frameCount - 1) + confSum / data.detections.length) / stats.frameCount
          }
          
          if (data.class_count) {
            for (const [cls, count] of Object.entries(data.class_count)) {
              stats.classCounts[cls] = (stats.classCounts[cls] || 0) + count
            }
          }
          
          if (data.detections && data.detections.length > 0) {
            sourceDetections.value[source.id] = [...data.detections.slice(-10), ...(sourceDetections.value[source.id] || [])].slice(0, 10)
          }
          
          if (selectedSource.value?.id === source.id) {
            currentDetectionData.value = {
              total: data.total,
              detections: data.detections,
              class_count: data.class_count,
              avg_confidence: data.avg_confidence
            }
            stats.lastClassCount = Object.keys(data.class_count || {}).length
          }
        }
    } catch (e) {
      console.error(`帧检测失败 (${source.name}):`, e)
    } finally {
      stats.inDetection = false
    }
  }, 'image/jpeg', 0.7)
}

const handleVideoClick = (source) => {
  if (!selectedSource.value || selectedSource.value.id !== source.id) {
    selectedSource.value = source
  }
}

const toggleSelect = (source) => {
  if (selectedSource.value?.id === source.id) {
    selectedSource.value = null
  } else {
    selectedSource.value = source
  }
}

const toggleZoom = (source) => {
  if (zoomedSource.value?.id === source.id) {
    zoomedSource.value = null
  } else {
    zoomedSource.value = source
  }
}

const captureAndAnalyze = async () => {
  if (!cameraActive.value || !selectedSource.value) {
    ElMessage.warning('请先选择一个视频源')
    return
  }
  
  const source = selectedSource.value
  const video = videoRefs.value[source.id]
  const canvas = canvasRefs.value[source.id]
  
  if (!video || !canvas) return
  
  const ctx = canvas.getContext('2d')
  
  canvas.toBlob(async (blob) => {
    if (!blob) return
    
    try {
      const formData = new FormData()
      formData.append('file', blob, 'snapshot.jpg')
      formData.append('model_name', selectedModel.value)
      
      const res = await request.post('/detect/image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 30000
      })
      
      if (res.code === 200) {
        const stats = sourceStats.value[source.id]
        stats.frameCount++
        stats.totalDetections += res.data.total || 0
        
        currentDetectionData.value = res.data
        stats.lastClassCount = res.data.detections?.length || 0
        
        if (res.data.detections?.length > 0) {
          sourceDetections.value[source.id] = res.data.detections.slice(-10)
        }
        
        ElMessage.success(`截取分析完成，发现 ${res.data.total} 个目标`)
        
        await triggerAiAnalysis()
      }
    } catch (e) {
      ElMessage.error('截取分析失败')
    }
  }, 'image/jpeg', 0.9)
}

const triggerAiAnalysis = async () => {
  if (!currentDetectionData.value) {
    ElMessage.warning('暂无检测数据可分析')
    return
  }
  
  aiAnalyzing.value = true
  aiError.value = ''
  
  try {
    const res = await request.post('/detect/ai-analyze', {
      detection_data: {
        class: currentDetectionData.value.detections?.map(d => d.class) || [],
        confidence: currentDetectionData.value.detections?.map(d => d.confidence * 100) || [],
        counts: currentDetectionData.value.class_count || {},
        total: currentDetectionData.value.total || 0
      },
      use_demo: false
    }, { timeout: 120000 })
    
    if (res.code === 200) {
      const analysis = res.data.analysis
      aiAnalysisResult.value = formatAnalysisToText(analysis)
      lastAnalysisTime.value = new Date().toLocaleTimeString()
    } else {
      aiError.value = res.error || 'AI分析失败'
    }
  } catch (e) {
    aiError.value = e?.response?.data?.error || 'AI分析请求失败'
  } finally {
    aiAnalyzing.value = false
  }
}

const openSourceModal = () => {
  showSourceModal.value = true
}

watch(selectedSource, (newSource, oldSource) => {
  if (currentSourceType.value === 'multi' && cameraActive.value && isRecording.value) {
    if (oldSource) {
      const recorder = mediaRecorders.value[oldSource.id]
      if (recorder) {
        recorder.stop()
        delete mediaRecorders.value[oldSource.id]
        delete recordedBlobs.value[oldSource.id]
        delete recordingStartTimes.value[oldSource.id]
      }
      if (captureTimers.value[oldSource.id]) {
        clearInterval(captureTimers.value[oldSource.id])
        delete captureTimers.value[oldSource.id]
      }
    }
    if (newSource) {
      const video = videoRefs.value[newSource.id]
      if (video) {
        let stream = video.srcObject
        
        if (!stream && video.captureStream) {
          try {
            stream = video.captureStream(15)
          } catch (e) {
            console.warn(`[录制] ${newSource.name} captureStream失败，使用canvas方案`)
          }
        }
        
        if (!stream) {
          const canvas = canvasRefs.value[newSource.id]
          if (canvas) {
            stream = canvas.captureStream(15)
          }
        }
        
        if (stream) {
          let mimeType = 'video/webm;codecs=h264'
          if (!MediaRecorder.isTypeSupported(mimeType)) {
            mimeType = 'video/webm'
          }
          
          const recorder = new MediaRecorder(stream, {
            mimeType: mimeType
          })
          recordedBlobs.value[newSource.id] = []
          recordingStartTimes.value[newSource.id] = Date.now()
          recorder.ondataavailable = (event) => {
            if (event.data && event.data.size > 0) {
              recordedBlobs.value[newSource.id].push(event.data)
            }
          }
          recorder.start(1000)
          mediaRecorders.value[newSource.id] = recorder
          
          const ctx = canvasRefs.value[newSource.id]?.getContext('2d')
          if (ctx) {
            captureTimers.value[newSource.id] = setInterval(() => {
              const v = videoRefs.value[newSource.id]
              const c = canvasRefs.value[newSource.id]
              if (v && c && !v.paused && !v.ended) {
                ctx.drawImage(v, 0, 0, c.width, c.height)
              }
            }, 66)
          }
        }
      }
    }
  }
})

onMounted(() => {
  loadModels()
  checkAiConfig()
})

onUnmounted(() => {
  stopAllSources()
})
</script>

<style scoped>
.realtime-page {
  padding: 0;
}

.main-card {
  height: calc(100vh - 140px);
  overflow: hidden;
}

.card-header {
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

.layout-switch {
  display: flex;
  gap: 8px;
  margin-right: 12px;
}

.layout-switch .el-button {
  padding: 4px 12px;
}

.layout-switch .el-button.active {
  color: #409eff;
  font-weight: 600;
}

.realtime-workspace {
  display: flex;
  gap: 20px;
  height: calc(100vh - 260px);
  overflow: hidden;
}

.realtime-workspace.full-screen .left-panel {
  width: 100%;
  min-width: 100%;
}

.realtime-workspace.full-screen .right-panel {
  display: none;
}

.left-panel {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.left-panel.zoomed {
  flex-direction: row;
}

.video-container {
  position: relative;
  width: 100%;
  background: #1a1a2e;
  border-radius: 10px;
  overflow: hidden;
}

.video-container.single {
  height: 420px;
}

.camera-video {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: none;
}

.camera-video.zoomed {
  display: block;
}

.detect-canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.detect-canvas.zoomed {
  position: static;
  width: 100%;
  height: 100%;
}

.video-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
  gap: 16px;
}

.fps-badge {
  position: absolute;
  top: 10px;
  right: 10px;
  background: rgba(0, 0, 0, 0.6);
  color: #67c23a;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  z-index: 10;
}

.source-name-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 4px 12px;
  border-radius: 6px;
  font-size: 12px;
  z-index: 10;
}

.video-grid {
  display: grid;
  gap: 8px;
  flex: 1;
  min-height: 300px;
  background: #1a1a2e;
  padding: 8px;
  border-radius: 10px;
}

.video-grid.grid-2x2 {
  grid-template-columns: repeat(2, 1fr);
  grid-template-rows: repeat(2, 1fr);
}

.video-grid.grid-3x3 {
  grid-template-columns: repeat(3, 1fr);
  grid-template-rows: repeat(3, 1fr);
}

.video-cell {
  position: relative;
  background: #0d0d1a;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  border: 2px solid transparent;
}

.video-cell:hover {
  border-color: #409eff;
}

.video-cell.selected {
  border-color: #409eff;
  box-shadow: 0 0 10px rgba(64, 158, 255, 0.5);
}

.video-cell.zoomed {
  border-color: #67c23a;
}

.video-cell.dragging {
  opacity: 0.5;
  cursor: grabbing;
}

.video-cell.drop-target {
  border-color: #67c23a;
  box-shadow: inset 0 0 20px rgba(103, 194, 58, 0.5);
  background: rgba(103, 194, 58, 0.1);
}

.cell-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 8px;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  display: flex;
  justify-content: space-between;
  align-items: center;
  opacity: 0;
  transition: opacity 0.3s;
}

.video-cell:hover .cell-overlay {
  opacity: 1;
}

.cell-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cell-name {
  font-size: 12px;
  color: #fff;
  font-weight: 500;
}

.cell-fps {
  font-size: 11px;
  color: #67c23a;
}

.cell-actions {
  display: flex;
  gap: 4px;
}

.cell-corner {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 10;
}

.zoomed-panel {
  position: fixed;
  top: 80px;
  left: 220px;
  right: 20px;
  bottom: 20px;
  background: #1a1a2e;
  border-radius: 10px;
  z-index: 100;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.zoomed-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.5);
  color: #fff;
  font-weight: 600;
}

.control-panel {
  background: #f5f7fa;
  border-radius: 10px;
  padding: 16px;
  flex-shrink: 0;
}

.control-buttons {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 16px;
}

.control-buttons :deep(.el-button) {
  width: 100% !important;
  padding-left: 12px !important;
  padding-right: 12px !important;
  margin: 0 !important;
  box-sizing: border-box !important;
  justify-content: center;
  border-radius: 6px;
}

.right-panel {
  width: 400px;
  min-width: 400px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.section-title {
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.stats-section {
  background: #fff;
  border-radius: 10px;
  padding: 16px;
  border: 1px solid #ebeef5;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #fafafa;
  border-radius: 8px;
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.detections-section {
  background: #fff;
  border-radius: 10px;
  padding: 16px;
  border: 1px solid #ebeef5;
}

.detection-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.ai-analysis-panel {
  background: #fff;
  border-radius: 10px;
  border: 1px solid #ebeef5;
  border-left: 4px solid #722ed1;
  overflow: hidden;
  flex: 1;
  min-height: 200px;
  display: flex;
  flex-direction: column;
}

.ai-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f9f0ff;
  border-bottom: 1px solid #f0e6ff;
}

.ai-panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #722ed1;
}

.ai-panel-body {
  padding: 16px;
  flex: 1;
  overflow-y: auto;
}

.ai-empty,
.ai-loading {
  padding: 10px 0;
}

.ai-result {
  padding: 0;
}

.ai-result-meta {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.ai-result-content {
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-word;
}

.ai-error {
  margin-top: 12px;
}
</style>