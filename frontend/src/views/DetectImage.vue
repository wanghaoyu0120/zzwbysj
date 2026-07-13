<template>
  <div class="detect-image-page">
    <el-card class="main-card">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-icon :size="24" color="#409eff"><Picture /></el-icon>
            <span class="title">图片检测</span>
          </div>
          <el-tag type="info" effect="plain">YOLO 目标检测</el-tag>
        </div>
      </template>

      <div class="detect-workspace">
        <!-- ========== 左侧：上传与参数配置 ========== -->
        <div class="left-panel">
          <el-form label-position="top" size="large">
            <!-- 模型选择 -->
            <el-form-item label="检测模型">
              <el-select v-model="selectedModel" placeholder="请选择模型" style="width: 100%"
                :loading="modelsLoading">
                <el-option v-for="model in modelList" :key="model.name" :label="model.display_name || model.name" :value="model.name" />
              </el-select>
            </el-form-item>

            <!-- 置信度阈值 -->
            <el-form-item label="置信度阈值">
              <div class="confidence-control">
                <el-slider v-model="confidence" :min="0" :max="1" :step="0.05" show-input />
              </div>
            </el-form-item>

            <!-- 图片上传 -->
            <el-form-item label="上传图片">
              <el-upload
                ref="uploadRef"
                class="image-uploader"
                drag
                action=""
                :auto-upload="false"
                :limit="1"
                accept="image/*"
                :on-change="onFileChange"
                :on-remove="onFileRemove"
                :file-list="fileList"
                list-type="picture"
              >
                <div class="upload-content">
                  <el-icon class="upload-icon" :size="40"><UploadFilled /></el-icon>
                  <div class="upload-text">
                    <span class="primary-text">拖拽图片到此处</span>
                    <span class="secondary-text">或点击选择文件</span>
                  </div>
                  <div class="upload-tip">支持 JPG / PNG / BMP 格式</div>
                </div>
              </el-upload>
            </el-form-item>
          </el-form>

          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button
              type="primary"
              :loading="detecting"
              :disabled="!selectedFile"
              size="large"
              @click="startDetect"
              style="flex: 1;"
            >
              <el-icon v-if="!detecting"><Search /></el-icon>
              {{ detecting ? '检测中...' : '开始检测' }}
            </el-button>
            <el-button size="large" :disabled="detecting || !selectedFile" @click="resetAll">
              重置
            </el-button>
          </div>
        </div>

        <!-- ========== 右侧：检测结果 ========== -->
        <div class="right-panel">
          <!-- 未检测状态 -->
          <div v-if="!detectionResult && !detecting" class="empty-state">
            <el-icon :size="80" color="#dcdfe6"><Picture /></el-icon>
            <p>上传图片后点击"开始检测"</p>
          </div>

          <!-- 检测中状态 -->
          <div v-else-if="detecting" class="loading-state">
            <el-icon class="loading-icon" :size="48" color="#409eff"><Loading /></el-icon>
            <p>AI 正在分析图片...</p>
          </div>

          <!-- 检测结果 -->
          <div v-else-if="detectionResult" class="result-area">
            <!-- 图片对比 -->
            <div class="compare-section">
              <div class="compare-item">
                <div class="compare-label">原图</div>
                <el-image
                  :src="detectionResult.orig_url"
                  :preview-src-list="[detectionResult.orig_url]"
                  fit="contain"
                  class="compare-image"
                />
              </div>
              <div class="compare-item">
                <div class="compare-label">检测结果</div>
                <el-image
                  :src="detectionResult.result_url"
                  :preview-src-list="[detectionResult.result_url]"
                  fit="contain"
                  class="compare-image"
                />
              </div>
            </div>

            <!-- 检测统计 -->
            <div class="stats-bar">
              <el-tag type="danger" size="large" effect="dark">
                共 {{ detectionResult.total }} 个目标
              </el-tag>
              <el-tag v-if="detectionResult.detect_content" type="success" size="large" effect="plain">
                内容: {{ detectionResult.detect_content }}
              </el-tag>
            </div>

            <!-- 检测明细表格 -->
            <div class="detection-table" v-if="detectionResult.detections?.length > 0">
              <h4 class="table-title">检测明细</h4>
              <el-table :data="detectionResult.detections" border stripe size="small" max-height="200">
                <el-table-column type="index" label="#" width="50" />
                <el-table-column prop="class" label="目标类别" width="120">
                  <template #default="{ row }">
                    <el-tag type="info" effect="plain">{{ row.class }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="置信度" sortable>
                  <template #default="{ row }">
                    <div class="confidence-cell">
                      <el-progress
                        :percentage="Math.round(row.confidence * 100)"
                        :stroke-width="12"
                        :text-inside="true"
                        :color="getConfidenceColor(row.confidence)"
                      />
                      <span class="confidence-value">{{ (row.confidence * 100).toFixed(1) }}%</span>
                    </div>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <!-- ========== AI分析面板 ========== -->
            <div class="ai-analysis-panel">
              <div class="ai-panel-header">
                <div class="ai-panel-title">
                  <el-icon color="#722ed1"><ChatLineSquare /></el-icon>
                  <span>AI 智能分析</span>
                </div>
                <el-button
                  size="small"
                  type="primary"
                  plain
                  :loading="aiAnalyzing"
                  @click="triggerAiAnalysis"
                >
                  <el-icon v-if="!aiAnalyzing"><Refresh /></el-icon>
                  {{ aiAnalyzing ? '分析中...' : '重新分析' }}
                </el-button>
              </div>

              <div class="ai-panel-body">
                <!-- 未配置提示 -->
                <div v-if="!aiConfigured" class="ai-empty">
                  <el-alert
                    title="AI模型未配置"
                    type="warning"
                    :closable="false"
                    description="请在右上角「AI配置」中完成配置后使用分析功能"
                    show-icon
                  />
                </div>

                <!-- 分析中 -->
                <div v-else-if="aiAnalyzing" class="ai-loading">
                  <el-skeleton :rows="4" animated />
                </div>

                <!-- 分析结果 -->
                <div v-else-if="aiAnalysisResult" class="ai-result">
                  <div class="ai-result-content" v-html="renderedAnalysis"></div>
                </div>

                <!-- 等待分析 -->
                <div v-else class="ai-empty">
                  <el-empty description="点击「重新分析」按钮获取AI分析结果" :image-size="60" />
                </div>

                <!-- 错误信息 -->
                <div v-if="aiError" class="ai-error">
                  <el-alert :title="aiError" type="error" :closable="true" @close="aiError = ''" show-icon />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Picture, UploadFilled, Search, Loading,
  ChatLineSquare, Refresh
} from '@element-plus/icons-vue'
import request from '../api/request'

// ========== 状态 ==========
const uploadRef = ref(null)
const selectedFile = ref(null)
const fileList = ref([])
const selectedModel = ref('')
const modelList = ref([])
const modelsLoading = ref(false)
const confidence = ref(0.25)
const detecting = ref(false)
const detectionResult = ref(null)

// AI 分析相关
const aiConfigured = ref(false)
const aiAnalyzing = ref(false)
const aiAnalysisResult = ref('')
const aiError = ref('')

// ========== 计算属性 ==========
const renderedAnalysis = computed(() => {
  if (!aiAnalysisResult.value) return ''
  return aiAnalysisResult.value
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.*?)\*\*/g, '<strong style="color: #722ed1;">$1</strong>')
    .replace(/^(\d+\.\s)/gm, '<span style="font-weight: 700; color: #722ed1;">$1</span>')
})

// ========== 方法 ==========

/** 获取置信度进度条颜色 */
const getConfidenceColor = (conf) => {
  if (conf > 0.7) return '#67c23a'
  if (conf > 0.4) return '#e6a23c'
  return '#f56c6c'
}

/** 加载模型列表 */
const loadModels = async () => {
  modelsLoading.value = true
  try {
    const res = await request.get('/detect/models')
    if (res.code === 200) {
      modelList.value = res.data.models || []
      selectedModel.value = res.data.current || modelList.value[0]?.name || 'ypbest.pt'
    }
  } catch (e) {
    // 后端未实现时使用默认模型（对象数组格式）
    modelList.value = [
      { name: 'ypbest.pt', display_name: '药片检测', classes: 1 },
      { name: 'yolov8n.pt', display_name: '通用检测(nano)', classes: 80 },
      { name: 'yolov8s.pt', display_name: '通用检测(small)', classes: 80 }
    ]
    selectedModel.value = 'ypbest.pt'
  }
  modelsLoading.value = false
}

/** 检查AI配置状态 */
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

/** 文件变化 */
const onFileChange = (file) => {
  selectedFile.value = file.raw
  fileList.value = [file]
}

/** 文件移除 */
const onFileRemove = () => {
  selectedFile.value = null
  fileList.value = []
}

/** 开始检测 */
const startDetect = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  if (!selectedModel.value) {
    ElMessage.warning('请先选择检测模型')
    return
  }

  detecting.value = true
  detectionResult.value = null
  aiAnalysisResult.value = ''
  aiError.value = ''

  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    formData.append('model_name', selectedModel.value)
    formData.append('conf', confidence.value.toString())

    const res = await request.post('/detect/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000
    })

    console.log('检测响应:', res)

    if (res.code === 200) {
      detectionResult.value = res.data
      console.log('检测结果已设置:', detectionResult.value)
      ElMessage.success(`检测完成，发现 ${res.data.total} 个目标`)
      // 自动触发AI分析
      await triggerAiAnalysis()
    } else {
      ElMessage.error(res.message || '检测失败')
    }
  } catch (e) {
    console.error('图片检测错误:', e)
    ElMessage.error('图片检测失败: ' + (e.message || '未知错误'))
  } finally {
    detecting.value = false
  }
}

/** 将AI分析结果转换为文本 */
const formatAnalysisToText = (analysis) => {
  if (!analysis) return ''
  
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
  
  return text
}

/** 触发AI分析 */
const triggerAiAnalysis = async () => {
  if (!detectionResult.value) return

  aiAnalyzing.value = true
  aiError.value = ''

  try {
    const res = await request.post('/detect/ai-analyze', {
      detection_data: {
        class: detectionResult.value.detections?.map(d => d.class) || [],
        confidence: detectionResult.value.detections?.map(d => d.confidence * 100) || [],
        counts: detectionResult.value.class_count || {},
        total: detectionResult.value.total || 0
      },
      use_demo: false
    }, { timeout: 120000 })

    if (res.code === 200) {
      const analysis = res.data.analysis
      if (typeof analysis === 'object') {
        aiAnalysisResult.value = formatAnalysisToText(analysis)
      } else {
        aiAnalysisResult.value = String(analysis)
      }
    } else {
      aiError.value = res.error || 'AI分析失败'
    }
  } catch (e) {
    aiError.value = e?.response?.data?.error || 'AI分析请求失败'
  } finally {
    aiAnalyzing.value = false
  }
}

/** 重置 */
const resetAll = () => {
  selectedFile.value = null
  fileList.value = []
  detectionResult.value = null
  aiAnalysisResult.value = ''
  aiError.value = ''
  uploadRef.value?.clearFiles()
}

// ========== 初始化 ==========
onMounted(() => {
  loadModels()
  checkAiConfig()
})
</script>

<style scoped>
.detect-image-page {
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

.detect-workspace {
  display: flex;
  gap: 20px;
  height: calc(100vh - 260px);
  overflow: hidden;
}

/* ========== 左侧面板 ========== */
.left-panel {
  width: 320px;
  min-width: 320px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.confidence-control {
  width: 100%;
}

.image-uploader {
  width: 100%;
}

.image-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.upload-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.upload-icon {
  color: #c0c4cc;
}

.upload-text {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.primary-text {
  font-size: 14px;
  color: #606266;
}

.secondary-text {
  font-size: 12px;
  color: #909399;
}

.upload-tip {
  font-size: 12px;
  color: #c0c4cc;
}

.action-buttons {
  display: flex;
  gap: 10px;
  margin-top: auto;
}

/* ========== 右侧面板 ========== */
.right-panel {
  flex: 1;
  min-width: 0;
  overflow-y: auto;
}

.empty-state,
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
  gap: 16px;
}

.loading-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* ========== 结果区域 ========== */
.result-area {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.compare-section {
  display: flex;
  gap: 16px;
}

.compare-item {
  flex: 1;
  text-align: center;
}

.compare-label {
  font-size: 14px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.compare-image {
  width: 100%;
  height: 280px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fafafa;
}

.stats-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.detection-table {
  background: #fff;
}

.table-title {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.confidence-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.confidence-value {
  font-size: 12px;
  color: #606266;
  min-width: 45px;
}

/* ========== AI分析面板 ========== */
.ai-analysis-panel {
  border: 1px solid #e4e7ed;
  border-left: 4px solid #722ed1;
  border-radius: 8px;
  overflow: hidden;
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
  min-height: 120px;
}

.ai-empty,
.ai-loading {
  padding: 10px 0;
}

.ai-result {
  padding: 0;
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
