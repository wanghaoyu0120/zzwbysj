<template>
  <!--
    目标检测中心 - 三栏分类布局
    ┌─ 视频源管理 ─┬─ 目标检测 ──┬─ AI分析面板 ─┐
    │  绿色主题     │  蓝色主题    │  紫色主题     │
    └────────────┴────────────┴──────────────┘
  -->
  <div class="detect-layout">
    <!-- ========== ═══ 第一栏：视频源管理（左侧独立模块）═══ ========== -->
    <div class="module-card module-card-source">
      <div class="module-header module-header-source">
        <div class="module-header-icon"><el-icon><VideoCamera /></el-icon></div>
        <div class="module-header-text">
          <span class="module-title">视频源管理</span>
          <span class="module-subtitle">Video Source</span>
        </div>
        <el-button type="success" :icon="Plus" circle size="small" @click="showAddSourceDialog = true" />
      </div>
      <div class="module-body">
        <!-- 默认摄像头 -->
        <div class="source-item" :class="{ active: activeSource === 'camera' }"
          @click="activeSource = 'camera'">
          <div class="source-icon source-icon-default">
            <el-icon><Camera /></el-icon>
          </div>
          <div class="source-info">
            <span class="source-name">本地摄像头</span>
            <span class="source-desc">默认设备</span>
          </div>
          <el-tag size="small" effect="plain" round>默认</el-tag>
        </div>
        <!-- 自定义视频源 -->
        <div v-for="source in videoSources" :key="source.id"
          class="source-item" :class="{ active: activeSource === source.id }"
          @click="activeSource = source.id">
          <div class="source-icon source-icon-custom">
            <el-icon><Monitor /></el-icon>
          </div>
          <div class="source-info">
            <span class="source-name">{{ source.name }}</span>
            <span class="source-desc">{{ source.type.toUpperCase() }}</span>
          </div>
          <div class="source-actions">
            <el-button circle size="small" type="success" link @click.stop="playSource(source)">
              <el-icon><VideoPlay /></el-icon>
            </el-button>
            <el-button circle size="small" type="danger" link @click.stop="deleteSource(source.id)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </div>
        <el-empty v-if="videoSources.length === 0 && activeSource !== 'camera'"
          description="暂无额外视频源" :image-size="50" />
      </div>
      <div class="module-footer">
        <el-tag size="small" :type="cameraActive ? 'success' : 'info'" effect="dark" round>
          {{ cameraActive ? '● 摄像头运行中' : '○ 摄像头待机' }}
        </el-tag>
      </div>
    </div>

    <!-- ========== ═══ 第二栏：目标检测（中间核心模块）═══ ========== -->
    <div class="module-card module-card-detect">
      <div class="module-header module-header-detect">
        <div class="module-header-icon"><el-icon><Search /></el-icon></div>
        <div class="module-header-text">
          <span class="module-title">目标检测</span>
          <span class="module-subtitle">YOLO Object Detection</span>
        </div>
      </div>
      <div class="module-body" style="padding:0;">
        <el-tabs v-model="activeTab" type="border-card" class="detect-tabs">
          <!-- 1. 图片检测 -->
          <el-tab-pane name="image">
            <template #label><span><el-icon><Picture /></el-icon> 图片检测</span></template>
            <div class="detect-content">
              <!-- 模型选择 + 参数 -->
              <div class="detect-params">
                <el-select v-model="imgSelectedModel" placeholder="选择模型" size="default" style="width: 180px;">
                  <el-option v-for="m in modelList" :key="m.name" :label="String(m.display_name || m.name)" :value="m.name" />
                </el-select>
                <el-slider v-model="imgConfidence" :min="0" :max="1" :step="0.05" show-input style="width: 200px;" />
                <span class="conf-label">置信度</span>
              </div>

              <div class="upload-zone">
                <el-upload ref="imgUploadRef" drag action="" :auto-upload="false"
                  :limit="1" accept="image/*" :on-change="onImgChange"
                  :on-exceed="() => ElMessage.warning('只能上传一张图片')"
                  :file-list="imgFileList">
                  <el-icon class="el-icon--upload" :size="48"><UploadFilled /></el-icon>
                  <div class="el-upload__text">拖拽图片到此处，或<em>点击上传</em></div>
                  <template #tip><div class="el-upload__tip">支持 JPG / PNG / BMP 格式</div></template>
                </el-upload>
                <div class="upload-actions">
                  <el-button type="primary" :loading="imgLoading" @click="detectImage"
                    :icon="Search" :disabled="!imgFile" size="large">
                    {{ imgLoading ? '检测中...' : '开始检测' }}
                  </el-button>
                  <el-button @click="resetImage" :disabled="imgLoading" size="large">重置</el-button>
                </div>
              </div>

              <!-- 检测结果 -->
              <div class="result-zone" v-if="imgResult">
                <div class="compare-images">
                  <div class="compare-item">
                    <div class="compare-label">原图</div>
                    <el-image :src="imgResult.orig_url" fit="contain" class="detect-image"
                      :preview-src-list="[imgResult.orig_url]" />
                  </div>
                  <div class="compare-item">
                    <div class="compare-label">检测结果</div>
                    <el-image :src="imgResult.result_url" fit="contain" class="detect-image"
                      :preview-src-list="[imgResult.result_url]" />
                  </div>
                </div>
                <div class="result-detail">
                  <div class="result-header">
                    <el-tag type="danger" effect="dark" size="large">共 {{ imgResult.total }} 个目标</el-tag>
                    <el-tag v-if="imgResult.detect_content" type="success" effect="plain">
                      {{ imgResult.detect_content }}
                    </el-tag>
                    <el-button type="primary" size="small" :icon="Download" @click="downloadImageResult" style="margin-left: 10px">
                      下载检测结果
                    </el-button>
                  </div>
                  <el-table :data="imgResult.detections" border size="small" class="result-table"
                    :default-sort="{ prop: 'confidence', order: 'descending' }">
                    <el-table-column type="index" label="#" width="50" />
                    <el-table-column prop="class" label="目标类别" width="120" />
                    <el-table-column label="置信度" sortable>
                      <template #default="{ row }">
                        <el-progress :percentage="Math.round(row.confidence * 100)" :stroke-width="14"
                          :text-inside="true"
                          :color="row.confidence > 0.7 ? '#67c23a' : row.confidence > 0.4 ? '#e6a23c' : '#f56c6c'" />
                      </template>
                    </el-table-column>
                  </el-table>
                </div>

                <!-- ========== AI分析预览（检测区域下方）========== -->
                <div class="ai-quick-panel">
                  <div class="ai-quick-header">
                    <el-icon color="#722ed1"><ChatLineSquare /></el-icon>
                    <span>AI 快速分析</span>
                    <el-tag v-if="imgAiStatus === 'done'" type="success" size="small">完成</el-tag>
                    <el-tag v-else-if="imgAiStatus === 'loading'" type="warning" size="small">分析中</el-tag>
                    <el-button size="small" type="primary" plain style="margin-left: auto;"
                      :disabled="imgAiStatus === 'loading'" @click="triggerQuickAiAnalysis('image')">
                      {{ imgAiStatus === 'loading' ? '分析中...' : '重新分析' }}
                    </el-button>
                  </div>
                  <div class="ai-quick-body">
                    <div v-if="imgAiStatus === 'loading'" class="ai-loading">
                      <el-skeleton :rows="3" animated />
                    </div>
                    <div v-else-if="imgAiResult" class="ai-result" v-html="renderQuickAnalysis(imgAiResult)"></div>
                    <el-empty v-else description="检测完成后自动分析" :image-size="40" />
                  </div>
                </div>
              </div>

              <el-empty v-else-if="!imgLoading" description="上传图片进行YOLO目标检测" :image-size="80" />
            </div>
          </el-tab-pane>

          <!-- 2. 视频检测 -->
          <el-tab-pane name="video">
            <template #label><span><el-icon><VideoCamera /></el-icon> 视频检测</span></template>
            <div class="detect-content">
              <!-- 模型选择 + 参数 -->
              <div class="detect-params">
                <el-select v-model="videoSelectedModel" placeholder="选择模型" size="default" style="width: 180px;">
                  <el-option v-for="m in modelList" :key="m.name" :label="String(m.display_name || m.name)" :value="m.name" />
                </el-select>
                <el-slider v-model="videoConfidence" :min="0" :max="1" :step="0.05" show-input style="width: 200px;" />
                <span class="conf-label">置信度</span>
              </div>

              <div class="upload-zone">
                <el-upload ref="videoUploadRef" drag action="" :auto-upload="false"
                  :limit="1" accept="video/*" :on-change="onVideoChange"
                  :on-exceed="() => ElMessage.warning('只能上传一个视频')" :file-list="videoFileList">
                  <el-icon class="el-icon--upload" :size="48"><UploadFilled /></el-icon>
                  <div class="el-upload__text">拖拽视频到此处，或<em>点击上传</em></div>
                  <template #tip><div class="el-upload__tip">支持 MP4 / AVI 格式，建议30秒以内</div></template>
                </el-upload>
                <div class="upload-actions">
                  <el-button type="primary" :loading="videoLoading" @click="detectVideo"
                    :icon="VideoCamera" :disabled="!videoFile" size="large">
                    {{ videoLoading ? '检测中...' : '开始检测' }}
                  </el-button>
                  <el-button @click="resetVideo" :disabled="videoLoading" size="large">重置</el-button>
                </div>
              </div>

              <!-- 检测结果 -->
              <div class="result-zone" v-if="videoResult">
                <video :src="videoResult.result_url" controls class="result-video" preload="metadata"></video>
                <div class="result-header" style="margin-top:12px;">
                  <el-tag type="success" effect="dark">处理帧数: {{ videoResult.frames_processed }}</el-tag>
                  <el-tag type="warning" effect="dark">时长: {{ videoResult.duration }}</el-tag>
                  <el-tag type="danger" effect="dark">检测: {{ videoResult.total_detections }}次</el-tag>
                  <el-button type="primary" size="small" :icon="Download" @click="downloadVideoResult" style="margin-left: 10px">
                    下载检测视频
                  </el-button>
                </div>
                <div v-if="videoResult.detect_info" style="margin-top: 12px; padding: 10px; background: #f5f5f5; border-radius: 4px; font-size: 14px;">
                  <strong>检测信息：</strong>{{ videoResult.detect_info }}
                </div>

                <!-- ========== AI分析预览 ========== -->
                <div class="ai-quick-panel">
                  <div class="ai-quick-header">
                    <el-icon color="#722ed1"><ChatLineSquare /></el-icon>
                    <span>AI 快速分析</span>
                    <el-tag v-if="videoAiStatus === 'done'" type="success" size="small">完成</el-tag>
                    <el-tag v-else-if="videoAiStatus === 'loading'" type="warning" size="small">分析中</el-tag>
                    <el-button size="small" type="primary" plain style="margin-left: auto;"
                      :disabled="videoAiStatus === 'loading'" @click="triggerQuickAiAnalysis('video')">
                      {{ videoAiStatus === 'loading' ? '分析中...' : '重新分析' }}
                    </el-button>
                  </div>
                  <div class="ai-quick-body">
                    <div v-if="videoAiStatus === 'loading'" class="ai-loading">
                      <el-skeleton :rows="3" animated />
                    </div>
                    <div v-else-if="videoAiResult" class="ai-result" v-html="renderQuickAnalysis(videoAiResult)"></div>
                    <el-empty v-else description="检测完成后自动分析" :image-size="40" />
                  </div>
                </div>
              </div>

              <el-empty v-else-if="!videoLoading" description="上传视频进行目标检测" :image-size="80" />
            </div>
          </el-tab-pane>

          <!-- 3. 摄像头检测 -->
          <el-tab-pane name="camera">
            <template #label><span><el-icon><Camera /></el-icon> 实时检测</span></template>
            <div class="detect-content">
              <!-- 视频源选择按钮 -->
              <div class="video-source-btn">
                <el-button type="primary" @click="showVideoSourceDialog = true">
                  <el-icon><Monitor /></el-icon>
                  选择视频源
                </el-button>
                <span class="current-source">当前: {{ videoSourceLabels[videoSourceType] || '未选择' }}</span>
              </div>
              
              <!-- 模型选择 + 参数 -->
              <div class="detect-params">
                <el-select v-model="camSelectedModel" placeholder="选择模型" size="default" style="width: 180px;"
                  :disabled="cameraActive">
                  <el-option v-for="m in modelList" :key="m.name" :label="String(m.display_name || m.name)" :value="m.name" />
                </el-select>
                <el-slider v-model="camConfidence" :min="0" :max="1" :step="0.05" show-input style="width: 200px;"
                  :disabled="cameraActive" />
                <span class="conf-label">置信度</span>
              </div>

              <div class="camera-section">
                <div class="camera-preview">
                  <video ref="cameraVideoRef" autoplay playsinline style="display:none;"></video>
                  <canvas ref="cameraCanvasRef" class="camera-canvas"></canvas>
                  <div class="camera-status" v-if="!cameraActive">
                    <el-icon :size="48" color="#c0c4cc"><VideoCamera /></el-icon>
                    <p>点击下方按钮开启摄像头实时YOLO检测</p>
                  </div>
                  <div class="fps-display" v-if="cameraActive">FPS: {{ cameraFPS }}</div>
                </div>
                <div class="camera-controls">
                  <el-button type="success" :icon="VideoCamera" @click="startCamera"
                    :disabled="cameraActive" size="large" style="width:100%;margin-bottom:8px;">
                    开启摄像头
                  </el-button>
                  <el-button type="danger" :icon="VideoPause" @click="stopCamera"
                    :disabled="!cameraActive" size="large" style="width:100%;margin-bottom:8px;">
                    停止检测
                  </el-button>
                  <el-button type="primary" :icon="Camera" @click="captureSnapshot"
                    :disabled="!cameraActive" size="large" style="width:100%;margin-bottom:8px;">
                    截取快照分析
                  </el-button>
                  <el-upload
                    ref="realtimeVideoUploadRef"
                    action=""
                    :auto-upload="false"
                    :show-file-list="false"
                    accept="video/*"
                    :on-change="onRealtimeVideoChange"
                    style="width:100%"
                  >
                    <el-button type="warning" :icon="UploadFilled" size="large" style="width:100%;">
                      上传视频检测
                    </el-button>
                  </el-upload>
                </div>
              </div>

              <!-- 快照分析结果 -->
              <div class="result-zone" v-if="snapResult">
                <video v-if="snapResult.result_url" :src="snapResult.result_url" controls class="result-video" preload="metadata"></video>
                <div class="result-header">
                  <el-tag type="danger" effect="dark" size="large">共 {{ snapResult.total }} 个目标</el-tag>
                  <el-tag v-if="snapResult.frames_processed" type="success" effect="dark">处理 {{ snapResult.frames_processed }} 帧</el-tag>
                  <el-tag v-if="snapResult.duration" type="warning" effect="dark">时长: {{ snapResult.duration }}</el-tag>
                  <el-button type="primary" size="small" :icon="Download" @click="downloadSnapResult" style="margin-left: 10px">
                    下载检测视频
                  </el-button>
                  <el-button :icon="ChatLineSquare" size="small" type="primary" plain
                    @click="triggerAiAnalysisForSnap(snapResult)">
                    AI分析此结果
                  </el-button>
                </div>
                <div v-if="snapResult.detect_info" style="margin-top: 12px; padding: 10px; background: #f5f5f5; border-radius: 4px; font-size: 14px;">
                  <strong>检测信息：</strong>{{ snapResult.detect_info }}
                </div>
                
                <!-- 检测结果详情 -->
                <div class="result-detail" v-if="snapResult.detections && snapResult.detections.length > 0">
                  <el-table :data="snapResult.detections" border size="small" class="result-table"
                    :default-sort="{ prop: 'confidence', order: 'descending' }">
                    <el-table-column type="index" label="#" width="50" />
                    <el-table-column prop="class" label="目标类别" width="120" />
                    <el-table-column label="置信度" sortable>
                      <template #default="{ row }">
                        <el-progress :percentage="Math.round(row.confidence * 100)" :stroke-width="14"
                          :text-inside="true"
                          :color="row.confidence > 0.7 ? '#67c23a' : row.confidence > 0.4 ? '#e6a23c' : '#f56c6c'" />
                      </template>
                    </el-table-column>
                  </el-table>
                </div>
                
                <!-- 类别统计 -->
                <div v-if="snapResult.class_count" class="class-count-summary">
                  <el-tag v-for="(count, cls) in snapResult.class_count" :key="cls" type="info" effect="plain">
                    {{ cls }}: {{ count }}个
                  </el-tag>
                </div>

                <!-- ========== AI分析预览 ========== -->
                <div class="ai-quick-panel">
                  <div class="ai-quick-header">
                    <el-icon color="#722ed1"><ChatLineSquare /></el-icon>
                    <span>AI 快速分析</span>
                    <el-tag v-if="snapAiStatus === 'done'" type="success" size="small">完成</el-tag>
                    <el-tag v-else-if="snapAiStatus === 'loading'" type="warning" size="small">分析中</el-tag>
                    <el-button size="small" type="primary" plain style="margin-left: auto;"
                      :disabled="snapAiStatus === 'loading'" @click="triggerQuickAiAnalysis('snap')">
                      {{ snapAiStatus === 'loading' ? '分析中...' : '重新分析' }}
                    </el-button>
                  </div>
                  <div class="ai-quick-body">
                    <div v-if="snapAiStatus === 'loading'" class="ai-loading">
                      <el-skeleton :rows="3" animated />
                    </div>
                    <div v-else-if="snapAiResult" class="ai-result" v-html="renderQuickAnalysis(snapAiResult)"></div>
                    <el-empty v-else description="截取分析后自动分析" :image-size="40" />
                  </div>
                </div>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- ========== ═══ 第三栏：AI分析面板（右侧独立模块）═══ ========== -->
    <div class="module-card module-card-ai">
      <div class="module-header module-header-ai">
        <div class="module-header-icon"><el-icon><ChatLineSquare /></el-icon></div>
        <div class="module-header-text">
          <span class="module-title">AI 分析结论</span>
          <span class="module-subtitle">Intelligent Analysis</span>
        </div>
        <div class="module-header-tags">
          <el-tag v-if="aiAnalysisStatus === 'loading'" type="warning" effect="dark" size="small">分析中</el-tag>
          <el-tag v-else-if="aiAnalysisStatus === 'done'" type="success" effect="dark" size="small">完成</el-tag>
          <el-tag v-else-if="aiAnalysisStatus === 'error'" type="danger" effect="dark" size="small">失败</el-tag>
          <el-tag v-else type="info" effect="dark" size="small">待检测</el-tag>
        </div>
        <el-button :icon="Refresh" circle size="small" @click="triggerAiAnalysis()"
          :disabled="!lastDetectionData" />
      </div>
      <div class="module-body panel-content" ref="analysisContentRef">
        <!-- 未配配置 -->
        <div v-if="!aiConfigured" class="panel-empty">
          <el-result icon="warning" title="AI模型未配置" sub-title="请在右上角「AI配置」中完成配置">
            <template #extra>
              <el-button type="primary" size="small" @click="openAIConfig">去配置</el-button>
            </template>
          </el-result>
        </div>
        <!-- Demo模式提示 -->
        <div v-else-if="!demoMode && !aiValidated" class="panel-empty">
          <el-alert title="配置未校验" type="warning" :closable="false" show-icon
            description="请先在「AI配置」面板中点击「测试连接」或启用「演示模式」" />
        </div>
        <!-- Demo模式激活 -->
        <div v-else-if="demoMode && aiAnalysisStatus === 'idle'" class="panel-empty">
          <el-alert title="🎓 演示模式已启用" type="success" :closable="false" show-icon
            description="无需API Key即可体验AI分析功能，开始检测后自动分析" />
        </div>
        <!-- 加载 -->
        <div v-else-if="aiAnalysisStatus === 'loading'" class="panel-loading">
          <div v-if="demoMode" class="demo-animation">
            <div class="demo-animation-dot">🔍</div>
            <p>本地 AI 引擎分析中...</p>
          </div>
          <el-skeleton :rows="6" animated />
        </div>
        <!-- 分析结果 -->
        <div v-else-if="aiAnalysisResult" class="analysis-text">
          <div class="analysis-meta" v-if="lastDetectionData">
            <el-tag size="small" type="info" round>目标: {{ lastDetectionData.total }}个</el-tag>
            <el-tag size="small" type="info" round>{{ lastDetectionTime }}</el-tag>
            <el-tag v-if="demoMode" size="small" type="success" round>🎓 演示模式</el-tag>
          </div>
          <div class="analysis-divider"></div>
          <div class="analysis-body" v-html="renderedAnalysis"></div>
        </div>
        <!-- 空状态 -->
        <div v-else class="panel-empty">
          <el-empty description="等待检测数据传入..." :image-size="80" />
        </div>
        <!-- 错误信息 -->
        <div v-if="aiAnalysisError" class="analysis-error" style="margin-top:12px;">
          <el-alert :title="aiAnalysisError" type="error" :closable="true" show-icon
            @close="aiAnalysisError = ''" />
        </div>
      </div>
    </div>

    <!-- ========== 选择视频源弹窗 ========== -->
    <el-dialog v-model="showVideoSourceDialog" title="选择视频源" width="500px" destroy-on-close>
      <el-tabs v-model="videoSourceType" class="source-tabs">
        <el-tab-pane name="camera" label="摄像头">
          <div class="source-option">
            <div class="source-icon"><el-icon size="48"><Camera /></el-icon></div>
            <div class="source-info">
              <h4>本地摄像头</h4>
              <p>使用浏览器访问本地摄像头进行实时监控</p>
            </div>
          </div>
        </el-tab-pane>
        <el-tab-pane name="monitor" label="监控探头">
          <div class="source-option">
            <div class="source-icon"><el-icon size="48"><Monitor /></el-icon></div>
            <div class="source-info">
              <h4>网络监控探头</h4>
              <p>连接RTSP/RTMP网络视频流进行实时检测</p>
              <el-input v-model="monitorUrl" placeholder="rtsp://192.168.1.100:554/stream1" style="margin-top:10px" />
            </div>
          </div>
        </el-tab-pane>
        <el-tab-pane name="file" label="视频文件">
          <div class="source-option">
            <div class="source-icon"><el-icon size="48"><VideoPlay /></el-icon></div>
            <div class="source-info">
              <h4>上传视频文件</h4>
              <p>上传本地视频文件进行目标检测分析</p>
              <el-upload
                action=""
                :auto-upload="false"
                :show-file-list="false"
                accept="video/*"
                :on-change="onVideoSourceFileChange"
                style="margin-top:10px"
              >
                <el-button type="primary" size="small">
                  <el-icon><UploadFilled /></el-icon>
                  选择视频文件
                </el-button>
                <span v-if="videoSourceFile" style="margin-left:10px;color:#67c23a">{{ videoSourceFile.name }}</span>
              </el-upload>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="showVideoSourceDialog = false">取消</el-button>
        <el-button type="primary" @click="applyVideoSource">确认选择</el-button>
      </template>
    </el-dialog>

    <!-- ========== 添加视频源弹窗 ========== -->
    <el-dialog v-model="showAddSourceDialog" title="📹 添加视频源" width="500px" destroy-on-close>
      <el-form :model="newSourceForm" label-width="80px" :rules="sourceRules" ref="sourceFormRef">
        <el-form-item label="源名称" prop="name">
          <el-input v-model="newSourceForm.name" placeholder="例如：监控摄像头1" />
        </el-form-item>
        <el-form-item label="源类型" prop="type">
          <el-select v-model="newSourceForm.type" style="width:100%">
            <el-option label="RTSP 流（网络摄像头）" value="rtsp" />
            <el-option label="RTMP 流（直播推流）" value="rtmp" />
            <el-option label="HTTP/HTTPS 流" value="http" />
            <el-option label="本地文件" value="file" />
          </el-select>
        </el-form-item>
        <el-form-item label="连接地址" prop="url">
          <el-input v-model="newSourceForm.url"
            placeholder="rtsp://192.168.1.100:554/stream1" />
        </el-form-item>
        <el-form-item label=" ">
          <div style="font-size:12px;color:#909399;background:#f5f7fa;padding:8px 12px;border-radius:6px;width:100%;">
            <el-icon><InfoFilled /></el-icon>
            添加后可在左侧视频源列表中切换，摄像头模式将自动切换到对应源
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddSourceDialog = false">取消</el-button>
        <el-button type="primary" @click="addVideoSource" :icon="Plus">确认添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
/**
 * 目标检测中心 - 完整模块
 * 【布局】三栏独立卡片：视频源管理(绿) | 目标检测(蓝) | AI分析(紫)
 * 【功能】图片/视频/摄像头YOLO检测 + AI智能分析 + 视频源管理
 * 【Demo模式】无需API Key即可体验AI分析功能
 */
import { ref, computed, nextTick, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Search, VideoCamera, VideoPause, Picture, Camera,
  Plus, Delete, Monitor, VideoPlay, ChatLineSquare,
  Refresh, UploadFilled, InfoFilled, Download
} from '@element-plus/icons-vue'
import request from '../api/request'

// ========== 模型列表 ==========
const modelList = ref([])
const imgSelectedModel = ref('')
const videoSelectedModel = ref('')
const camSelectedModel = ref('')
const imgConfidence = ref(0.25)
const videoConfidence = ref(0.25)
const camConfidence = ref(0.25)

/** 加载模型列表 */
const loadModels = async () => {
  try {
    const res = await request.get('/detect/models')
    if (res.code === 200) {
      modelList.value = res.data.models || []
      const current = res.data.current || (modelList.value[0]?.name || 'ypbest.pt')
      imgSelectedModel.value = current
      videoSelectedModel.value = current
      camSelectedModel.value = current
    }
  } catch {
    modelList.value = [
      { name: 'ypbest.pt', display_name: '药片检测模型' },
      { name: 'yolov8n.pt', display_name: '通用目标检测 (Nano)' },
      { name: 'yolov8s.pt', display_name: '通用目标检测 (Small)' }
    ]
    imgSelectedModel.value = 'ypbest.pt'
    videoSelectedModel.value = 'ypbest.pt'
    camSelectedModel.value = 'ypbest.pt'
  }
}

// ========== 标签页切换 ==========
const activeTab = ref('image')

// ========== 左侧：视频源管理 ==========
const videoSources = ref([])
const activeSource = ref('camera')
const showAddSourceDialog = ref(false)
const sourceFormRef = ref(null)
const newSourceForm = ref({ name: '', type: 'rtsp', url: '' })
const sourceRules = {
  name: [{ required: true, message: '请输入视频源名称', trigger: 'blur' }],
  url: [{ required: true, message: '请输入连接地址', trigger: 'blur' }]
}

/** 添加视频源 */
const addVideoSource = () => {
  if (!newSourceForm.value.name || !newSourceForm.value.url) {
    ElMessage.warning('请填写完整信息')
    return
  }
  const newId = 'source_' + Date.now()
  videoSources.value.push({
    id: newId,
    name: newSourceForm.value.name,
    type: newSourceForm.value.type,
    url: newSourceForm.value.url
  })
  newSourceForm.value = { name: '', type: 'rtsp', url: '' }
  showAddSourceDialog.value = false
  ElMessage.success(`视频源「${newSourceForm.value.name}」添加成功`)
}

/** 播放/切换视频源 */
const playSource = (source) => {
  ElMessage.info(`切换到视频源: ${source.name}`)
  activeSource.value = source.id
}

/** 删除视频源 */
const deleteSource = (id) => {
  videoSources.value = videoSources.value.filter(s => s.id !== id)
  if (activeSource.value === id) activeSource.value = 'camera'
  ElMessage.success('视频源已删除')
}

// 从 localStorage 恢复视频源
onMounted(() => {
  try {
    const saved = localStorage.getItem('detect_video_sources')
    if (saved) videoSources.value = JSON.parse(saved)
  } catch {}
})
const saveSources = () => {
  localStorage.setItem('detect_video_sources', JSON.stringify(videoSources.value))
}
watch(videoSources, saveSources, { deep: true })

// ========== 图片检测 ==========
const imgUploadRef = ref(null)
const imgLoading = ref(false)
const imgFile = ref(null)
const imgFileList = ref([])
const imgResult = ref(null)
const imgAiStatus = ref('idle')  // idle | loading | done | error
const imgAiResult = ref('')

const onImgChange = (file) => { imgFile.value = file.raw; imgFileList.value = [file] }
const resetImage = () => {
  imgFile.value = null; imgFileList.value = []; imgResult.value = null
  imgAiResult.value = ''; imgAiStatus.value = 'idle'
  imgUploadRef.value?.clearFiles()
}

const detectImage = async () => {
  if (!imgFile.value) return ElMessage.warning('请先上传图片')
  imgLoading.value = true; imgResult.value = null
  imgAiResult.value = ''; imgAiStatus.value = 'idle'
  try {
    const formData = new FormData()
    formData.append('file', imgFile.value)
    formData.append('model_name', imgSelectedModel.value)
    formData.append('conf', imgConfidence.value.toString())
    const res = await request.post('/detect/image', formData, {
      timeout: 120000
    })
    if (res.code === 200) {
      imgResult.value = res.data
      ElMessage.success(`图片检测完成，发现 ${res.data.total} 个目标`)
      await triggerQuickAiAnalysis('image')
    }
  } catch (e) { ElMessage.error('图片检测失败') }
  finally { imgLoading.value = false }
}

// 下载图片检测结果
const downloadImageResult = () => {
  if (!imgResult.value?.result_url) {
    ElMessage.warning('没有可下载的检测结果')
    return
  }
  const link = document.createElement('a')
  link.href = imgResult.value.result_url
  link.download = 'detect_result_' + new Date().toISOString().slice(0,10) + '.jpg'
  link.click()
  ElMessage.success('开始下载检测结果图片')
}

// ========== 视频检测 ==========
const videoUploadRef = ref(null)
const videoLoading = ref(false)
const videoFile = ref(null)
const videoFileList = ref([])
const videoResult = ref(null)
const videoAiStatus = ref('idle')
const videoAiResult = ref('')

const onVideoChange = (file) => { videoFile.value = file.raw; videoFileList.value = [file] }
const resetVideo = () => {
  videoFile.value = null; videoFileList.value = []; videoResult.value = null
  videoAiResult.value = ''; videoAiStatus.value = 'idle'
  videoUploadRef.value?.clearFiles()
}

const detectVideo = async () => {
  if (!videoFile.value) return ElMessage.warning('请先上传视频')
  videoLoading.value = true; videoResult.value = null
  videoAiResult.value = ''; videoAiStatus.value = 'idle'
  try {
    const formData = new FormData()
    formData.append('file', videoFile.value)
    formData.append('model_name', videoSelectedModel.value)
    formData.append('conf', videoConfidence.value.toString())
    const res = await request.post('/detect/video', formData, {
      timeout: 300000
    })
    if (res.code === 200) {
      videoResult.value = res.data
      ElMessage.success('视频检测完成')
      await triggerQuickAiAnalysis('video')
    }
  } catch (e) { ElMessage.error('视频检测失败') }
  finally { videoLoading.value = false }
}

// 下载视频检测结果
const downloadVideoResult = () => {
  if (!videoResult.value?.result_url) {
    ElMessage.warning('没有可下载的检测结果')
    return
  }
  const link = document.createElement('a')
  link.href = videoResult.value.result_url
  link.download = 'detect_result_' + new Date().toISOString().slice(0,10) + '.mp4'
  link.click()
  ElMessage.success('开始下载检测视频')
}

// 下载实时视频检测结果
const downloadSnapResult = () => {
  if (!snapResult.value?.result_url) {
    ElMessage.warning('没有可下载的检测结果')
    return
  }
  const link = document.createElement('a')
  link.href = snapResult.value.result_url
  link.download = 'detect_result_' + new Date().toISOString().slice(0,10) + '.mp4'
  link.click()
  ElMessage.success('开始下载检测视频')
}

// ========== 摄像头实时检测 ==========
const cameraVideoRef = ref(null)
const cameraCanvasRef = ref(null)
const realtimeVideoUploadRef = ref(null)
const cameraActive = ref(false)
const cameraFPS = ref(0)
const realtimeVideoLoading = ref(false)
// 视频源选择
const showVideoSourceDialog = ref(false)
const videoSourceType = ref('camera')
const monitorUrl = ref('')
const videoSourceFile = ref(null)
const videoSourceLabels = { camera: '本地摄像头', monitor: '监控探头', file: '视频文件' }
let cameraStream = null
let frameTimer = null
let fpsCounter = 0
let fpsTimer = null
const snapResult = ref(null)
const snapAiStatus = ref('idle')
const snapAiResult = ref('')

// 视频源文件选择
const onVideoSourceFileChange = (file) => {
  videoSourceFile.value = file.raw
}

// 应用视频源选择
const applyVideoSource = () => {
  showVideoSourceDialog.value = false
  if (videoSourceType.value === 'camera') {
    ElMessage.success('已选择本地摄像头，点击开启摄像头按钮开始')
  } else if (videoSourceType.value === 'monitor') {
    if (!monitorUrl.value) {
      ElMessage.warning('请输入监控探头地址')
      return
    }
    ElMessage.info('监控探头连接功能需要后端支持RTSP流')
  } else if (videoSourceType.value === 'file') {
    if (videoSourceFile.value) {
      onRealtimeVideoChange({ raw: videoSourceFile.value })
    } else {
      ElMessage.warning('请选择视频文件')
    }
  }
}

// 实时检测页上传视频处理
const onRealtimeVideoChange = async (file) => {
  if (!file.raw) return
  
  if (cameraActive.value) {
    stopCamera()
  }
  
  realtimeVideoLoading.value = true
  snapResult.value = null
  snapAiResult.value = ''
  snapAiStatus.value = 'idle'
  
  try {
    const formData = new FormData()
    formData.append('file', file.raw)
    formData.append('model_name', camSelectedModel.value)
    formData.append('conf', camConfidence.value.toString())
    
    ElMessage.info('开始检测上传视频...')
    const response = await fetch('/api/detect/video', {
      method: 'POST',
      credentials: 'include',
      body: formData
    })
    const res = await response.json()
    
    if (res.code === 200) {
      const canvas = cameraCanvasRef.value
      const ctx = canvas.getContext('2d')
      canvas.width = 640
      canvas.height = 480
      
      const resultVideo = document.createElement('video')
      resultVideo.src = res.data.result_url
      resultVideo.loop = true
      resultVideo.muted = true
      resultVideo.play()
      
      resultVideo.onloadeddata = () => {
        canvas.width = resultVideo.videoWidth || 640
        canvas.height = resultVideo.videoHeight || 480
        
        const drawFrame = () => {
          ctx.drawImage(resultVideo, 0, 0, canvas.width, canvas.height)
          requestAnimationFrame(drawFrame)
        }
        drawFrame()
      }
      
      snapResult.value = {
        total: res.data.total_detections,
        detections: res.data.detections || [],
        class_count: res.data.class_count || {},
        result_url: res.data.result_url,
        duration: res.data.duration,
        frames_processed: res.data.frames_processed,
        detect_info: res.data.detect_info
      }
      
      ElMessage.success(`视频检测完成，共 ${res.data.total_detections} 次检测，处理 ${res.data.frames_processed} 帧`)
      await triggerQuickAiAnalysis('snap')
    }
  } catch (e) {
    ElMessage.error('视频检测失败: ' + e.message)
  } finally {
    realtimeVideoLoading.value = false
  }
}

const startCamera = async () => {
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' }
    })
    cameraVideoRef.value.srcObject = cameraStream
    await cameraVideoRef.value.play()
    cameraActive.value = true
    snapResult.value = null
    snapAiResult.value = ''
    snapAiStatus.value = 'idle'
    try { await request.post('/detect/camera/start') } catch {}
    const canvas = cameraCanvasRef.value
    canvas.width = cameraVideoRef.value.videoWidth || 640
    canvas.height = cameraVideoRef.value.videoHeight || 480
    fpsCounter = 0
    fpsTimer = setInterval(() => { cameraFPS.value = fpsCounter; fpsCounter = 0 }, 1000)
    frameTimer = setInterval(sendFrame, 300)
    ElMessage.success('摄像头已开启')
  } catch (e) { ElMessage.error('无法访问摄像头，请检查浏览器权限') }
}

const stopCamera = async () => {
  if (frameTimer) { clearInterval(frameTimer); frameTimer = null }
  if (fpsTimer) { clearInterval(fpsTimer); fpsTimer = null }
  if (cameraStream) { cameraStream.getTracks().forEach(t => t.stop()); cameraStream = null }
  cameraActive.value = false; cameraFPS.value = 0
  try { await request.post('/detect/camera/stop') } catch {}
}

const sendFrame = async () => {
  if (!cameraActive.value || !cameraVideoRef.value) return
  const video = cameraVideoRef.value; const canvas = cameraCanvasRef.value
  if (!canvas || video.readyState < 2) return
  const ctx = canvas.getContext('2d')
  canvas.width = video.videoWidth || 640; canvas.height = video.videoHeight || 480
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
  canvas.toBlob(async (blob) => {
    if (!blob) return
    try {
      const formData = new FormData()
      formData.append('file', blob, 'frame.jpg')
      formData.append('model_name', camSelectedModel.value)
      const response = await fetch('/api/detect/camera/frame', {
        method: 'POST', credentials: 'include', body: formData
      })
      if (response.ok) {
        const imgBlob = await response.blob()
        const url = URL.createObjectURL(imgBlob)
        const img = new Image()
        img.onload = () => { ctx.drawImage(img, 0, 0, canvas.width, canvas.height); URL.revokeObjectURL(url); fpsCounter++ }
        img.src = url
      }
    } catch {}
  }, 'image/jpeg', 0.8)
}

/** 截取快照分析 */
const captureSnapshot = async () => {
  if (!cameraActive.value) return
  const canvas = cameraCanvasRef.value; if (!canvas) return
  canvas.toBlob(async (blob) => {
    if (!blob) return
    try {
      const formData = new FormData()
      formData.append('file', blob, 'snapshot.jpg')
      formData.append('model_name', camSelectedModel.value)
      formData.append('conf', camConfidence.value.toString())
      const res = await request.post('/detect/image', formData, {
        timeout: 30000
      })
      if (res.code === 200) {
        snapResult.value = res.data
        ElMessage.success(`快照检测完成，发现 ${res.data.total} 个目标`)
        await triggerQuickAiAnalysis('snap')
      }
    } catch { ElMessage.error('快照分析失败') }
  }, 'image/jpeg', 0.9)
}

// ========== 快速AI分析（检测区域下方预览） ==========
/** 获取对应tab的检测数据 */
const getDetectionDataForTab = (tab) => {
  if (tab === 'image') return imgResult.value
  if (tab === 'video') return videoResult.value
  if (tab === 'snap') return snapResult.value
  return null
}

/** 渲染快速分析结果 */
const renderQuickAnalysis = (text) => {
  if (!text) return ''
  return text
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.*?)\*\*/g, '<strong style="color: #722ed1;">$1</strong>')
    .replace(/^(\d+\.\s)/gm, '<span style="font-weight: 700; color: #722ed1;">$1</span>')
}

/** 触发快速AI分析 */
const triggerQuickAiAnalysis = async (tab) => {
  const data = getDetectionDataForTab(tab)
  if (!data) { ElMessage.warning('没有检测数据可分析'); return }

  if (tab === 'image') imgAiStatus.value = 'loading'
  if (tab === 'video') videoAiStatus.value = 'loading'
  if (tab === 'snap') snapAiStatus.value = 'loading'

  try {
    const classes = data.detections?.map(d => d.class) || []
    const confidences = data.detections?.map(d => d.confidence * 100) || []
    const counts = data.class_count || {}
    let total = data.total || 0
    if (!total && data.detections) total = data.detections.length

    const res = await request.post('/detect/ai-analyze', {
      detection_data: { class: classes, confidence: confidences, counts, total },
      use_demo: demoMode.value
    }, { timeout: 120000 })

    if (res.code === 200) {
      if (tab === 'image') { imgAiResult.value = res.data.analysis; imgAiStatus.value = 'done' }
      if (tab === 'video') { videoAiResult.value = res.data.analysis; videoAiStatus.value = 'done' }
      if (tab === 'snap') { snapAiResult.value = res.data.analysis; snapAiStatus.value = 'done' }
    }
  } catch (e) {
    ElMessage.error('AI分析失败')
    if (tab === 'image') imgAiStatus.value = 'error'
    if (tab === 'video') videoAiStatus.value = 'error'
    if (tab === 'snap') snapAiStatus.value = 'error'
  }
}

const triggerAiAnalysisForSnap = async (data) => {
  snapResult.value = data
  await triggerQuickAiAnalysis('snap')
}

// ========== 右侧：AI分析面板 ==========
const aiConfigured = ref(false)
const aiValidated = ref(false)
const demoMode = ref(false)
const aiAnalysisStatus = ref('idle') // idle | loading | done | error
const aiAnalysisResult = ref('')
const aiAnalysisError = ref('')
const lastDetectionData = ref(null)
const lastDetectionTime = ref('')
const analysisContentRef = ref(null)

/** 渲染分析结果（Markdown 修饰文字） */
const renderedAnalysis = computed(() => {
  if (!aiAnalysisResult.value) return ''
  return aiAnalysisResult.value
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/^(\d+\.\s)/gm, '<span class="analysis-num">$1</span>')
})

/** 打开AI配置面板 */
const openAIConfig = () => {
  window.dispatchEvent(new CustomEvent('open-ai-config'))
}

/** 检查AI配置状态 */
const checkAiConfig = async () => {
  try {
    const res = await request.get('/ai-config/status')
    if (res.code === 200) {
      aiConfigured.value = res.data.configured
      aiValidated.value = res.data.validated
      demoMode.value = res.data.demo_mode || false
      return aiConfigured.value && (aiValidated.value || demoMode.value)
    }
  } catch {}
  return false
}

/** 触发AI分析 */
const triggerAiAnalysis = async () => {
  if (!lastDetectionData.value) {
    // 从当前tab获取数据
    const data = getDetectionDataForTab(activeTab.value)
    if (!data) { ElMessage.warning('没有检测数据可分析'); return }
    lastDetectionData.value = data
  }

  const configured = await checkAiConfig()
  if (!configured) {
    aiAnalysisError.value = 'AI模型未配置或未通过校验，请先在右上角「AI配置」中配置'
    aiAnalysisStatus.value = 'error'
    return
  }

  const data = lastDetectionData.value
  const classes = data.detections?.map(d => d.class) || []
  const confidences = data.detections?.map(d => d.confidence * 100) || []
  const counts = data.class_count || {}
  let total = data.total || 0
  if (!total && data.detections) total = data.detections.length

  lastDetectionTime.value = new Date().toLocaleTimeString()
  aiAnalysisStatus.value = 'loading'
  aiAnalysisResult.value = ''
  aiAnalysisError.value = ''

  try {
    const res = await request.post('/detect/ai-analyze', {
      detection_data: { class: classes, confidence: confidences, counts, total },
      use_demo: demoMode.value
    }, { timeout: 120000 })

    if (res.code === 200) {
      aiAnalysisResult.value = res.data.analysis
      aiAnalysisStatus.value = 'done'
      nextTick(() => analysisContentRef.value?.scrollTo({ top: 0, behavior: 'smooth' }))
    } else {
      const detail = res.error || res.detail || res.errors?.[0] || 'AI分析失败'
      aiAnalysisError.value = detail
      aiAnalysisStatus.value = 'error'
    }
  } catch (e) {
    aiAnalysisError.value = e?.response?.data?.error || e?.response?.data?.detail || 'AI分析请求失败'
    aiAnalysisStatus.value = 'error'
  }
}

// ========== 初始化 ==========
onMounted(() => {
  loadModels()
  checkAiConfig()
})
</script>

<style scoped>
/* =============================================
   三栏分类布局 - 每栏独立卡牌风格
   ============================================= */
.detect-layout {
  display: flex;
  height: calc(100vh - 140px);
  gap: 14px;
  padding: 4px;
}

/* ---------- 通用模块卡片 ---------- */
.module-card {
  background: #fff;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  border: 1px solid #e8ecf1;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  overflow: hidden;
  transition: box-shadow 0.3s;
}
.module-card:hover {
  box-shadow: 0 4px 16px rgba(0,0,0,0.06);
}

/* ---------- 模块头部 ---------- */
.module-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-bottom: 1px solid #f0f2f5;
  flex-shrink: 0;
}
.module-header-icon {
  width: 36px; height: 36px;
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  font-size: 18px; color: #fff;
}
.module-header-text {
  flex: 1;
}
.module-title {
  display: block;
  font-size: 15px; font-weight: 700;
  color: #1a1a2e; line-height: 1.3;
}
.module-subtitle {
  display: block;
  font-size: 11px;
  color: #909399; line-height: 1.2;
  text-transform: uppercase; letter-spacing: 0.5px;
}
.module-header-tags {
  display: flex; gap: 4px;
}

/* ---------- 模块主体 ---------- */
.module-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}
.module-footer {
  padding: 8px 16px;
  border-top: 1px solid #f0f2f5;
  display: flex;
  justify-content: center;
  flex-shrink: 0;
}

/* ========== 第一栏：视频源管理（绿色主题）========== */
.module-card-source {
  width: 260px; min-width: 260px;
  border-top: 3px solid #67c23a;
}
.module-header-source {
  background: linear-gradient(135deg, #f0f9eb 0%, #ffffff 100%);
}
.module-header-source .module-header-icon {
  background: linear-gradient(135deg, #67c23a, #85ce61);
}

/* ---------- 视频源列表 ---------- */
.source-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.25s;
  margin-bottom: 6px;
  border: 1px solid transparent;
}
.source-item:hover {
  background: #f0f9eb;
  border-color: #b3e19d;
}
.source-item.active {
  background: #e8f8e0;
  border-color: #67c23a;
  box-shadow: 0 0 0 1px #67c23a;
}
.source-icon {
  width: 32px; height: 32px;
  border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  font-size: 16px; color: #fff; flex-shrink: 0;
}
.source-icon-default { background: linear-gradient(135deg, #409eff, #79bbff); }
.source-icon-custom { background: linear-gradient(135deg, #67c23a, #95d475); }
.source-info {
  flex: 1; min-width: 0;
}
.source-name {
  display: block;
  font-size: 13px; font-weight: 600;
  color: #303133;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.source-desc {
  display: block;
  font-size: 11px; color: #909399;
}
.source-actions {
  display: none; gap: 2px;
}
.source-item:hover .source-actions {
  display: flex;
}

/* ========== 第二栏：目标检测（蓝色主题）========== */
.module-card-detect {
  flex: 1; min-width: 0;
  border-top: 3px solid #409eff;
}
.module-header-detect {
  background: linear-gradient(135deg, #ecf5ff 0%, #ffffff 100%);
}
.module-header-detect .module-header-icon {
  background: linear-gradient(135deg, #409eff, #79bbff);
}

/* ---------- 检测参数行 ---------- */
.detect-params {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 12px;
}
.conf-label {
  font-size: 12px;
  color: #909399;
}

/* ---------- 检测内容 ---------- */
.detect-tabs { border-radius: 0; height: 100%; }
.detect-content { padding: 16px; max-height: calc(100vh - 260px); overflow-y: auto; }
.upload-zone { text-align: center; padding: 8px 0; }
.upload-actions { display: flex; justify-content: center; gap: 12px; margin-top: 14px; }
.result-zone { margin-top: 16px; }
.compare-images { display: flex; gap: 14px; }
.compare-item { flex: 1; text-align: center; }
.compare-label { font-size: 13px; font-weight: 600; color: #606266; margin-bottom: 6px; }
.detect-image { width: 100%; height: 200px; border: 1px solid #ebeef5; border-radius: 8px; background: #fafafa; }
.result-header { display: flex; align-items: center; gap: 10px; margin-top: 12px; flex-wrap: wrap; }
.result-table { margin-top: 10px; }
.result-video { width: 100%; max-height: 340px; border-radius: 8px; }

/* ---------- AI快速分析预览 ---------- */
.ai-quick-panel {
  margin-top: 16px;
  border: 1px solid #e4e7ed;
  border-left: 4px solid #722ed1;
  border-radius: 8px;
  overflow: hidden;
}
.ai-quick-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  background: #f9f0ff;
  border-bottom: 1px solid #f0e6ff;
  font-size: 14px;
  font-weight: 600;
  color: #722ed1;
}
.ai-quick-body {
  padding: 12px 14px;
  min-height: 80px;
}
.ai-loading { padding: 8px 0; }
.ai-result {
  font-size: 13px;
  line-height: 1.7;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-word;
}

/* ---------- 摄像头 ---------- */
.video-source-btn { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.current-source { color: #909399; font-size: 13px; }
.source-tabs { margin-bottom: 20px; }
.source-option { display: flex; align-items: center; gap: 20px; padding: 20px; background: #f5f7fa; border-radius: 12px; }
.source-icon { width: 80px; height: 80px; background: #fff; border-radius: 12px; display: flex; align-items: center; justify-content: center; color: #409eff; }
.source-info h4 { margin: 0 0 8px 0; font-size: 16px; }
.source-info p { margin: 0; color: #909399; font-size: 14px; }
.camera-section { display: flex; gap: 16px; }
.camera-preview { flex: 1; position: relative; aspect-ratio: 4/3; background: #1a1a2e; border-radius: 10px; overflow: hidden; min-height: 320px; }
.camera-canvas { width: 100%; height: 100%; object-fit: contain; }
.camera-status { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; color: #909399; }
.camera-status p { font-size: 13px; margin-top: 8px; }
.fps-display { position: absolute; top: 8px; right: 8px; background: rgba(0,0,0,0.6); color: #67c23a; padding: 2px 10px; border-radius: 6px; font-size: 12px; }
.camera-controls { width: 200px; min-width: 200px; display: flex; flex-direction: column; gap: 8px; }

/* ========== 第三栏：AI分析面板（紫色主题）========== */
.module-card-ai {
  width: 360px; min-width: 360px;
  border-top: 3px solid #722ed1;
}
.module-header-ai {
  background: linear-gradient(135deg, #f9f0ff 0%, #ffffff 100%);
}
.module-header-ai .module-header-icon {
  background: linear-gradient(135deg, #722ed1, #b37feb);
}

/* ---------- 分析面板 ---------- */
.panel-content { overflow-y: auto; }
.panel-empty { display: flex; align-items: center; justify-content: center; min-height: 200px; }
.panel-loading { padding: 20px 0; }

/* ---------- 分析结果 ---------- */
.analysis-text { padding: 4px 0; }
.analysis-meta { display: flex; gap: 6px; flex-wrap: wrap; }
.analysis-divider { height: 1px; background: #f0f0f0; margin: 10px 0; }
.analysis-body { font-size: 14px; line-height: 1.8; color: #303133; white-space: pre-wrap; word-break: break-word; }
.analysis-body :deep(.analysis-num) { font-weight: 700; color: #722ed1; }

/* ---------- Demo动画 ---------- */
.demo-animation { text-align: center; padding: 20px; }
.demo-animation-dot { font-size: 32px; margin-bottom: 8px; animation: spin 1.5s ease-in-out infinite; }
.demo-animation p { font-size: 13px; color: #67c23a; font-weight: 600; }
@keyframes spin {
  0% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.2); opacity: 1; }
  100% { transform: scale(1); opacity: 0.6; }
}

/* ---------- 响应式 ---------- */
@media (max-width: 1200px) {
  .module-card-source { width: 220px; min-width: 220px; }
  .module-card-ai { width: 300px; min-width: 300px; }
}
@media (max-width: 900px) {
  .detect-layout { flex-direction: column; height: auto; }
  .module-card-source, .module-card-ai { width: 100%; min-width: 0; }
}
</style>
