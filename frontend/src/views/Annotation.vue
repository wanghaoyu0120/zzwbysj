<template>
  <div class="annotation-page">
    <!-- 顶部工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <!-- 上传按钮 -->
        <el-button type="primary" @click="triggerImageUpload">
          <el-icon><Upload /></el-icon>
          上传图片
        </el-button>
        <el-button type="success" @click="triggerVideoUpload">
          <el-icon><VideoCamera /></el-icon>
          上传视频
        </el-button>
        <input type="file" ref="imageInput" accept="image/*" multiple @change="handleImageUpload" style="display:none" />
        <input type="file" ref="videoInput" accept="video/*" @change="handleVideoUpload" style="display:none" />

        <!-- 撤销/重做 -->
        <el-button-group>
          <el-button :disabled="historyIndex <= 0" @click="undo">
            <el-icon><Back /></el-icon>
            撤销
          </el-button>
          <el-button :disabled="historyIndex >= history.length - 1" @click="redo">
            <el-icon><Right /></el-icon>
            重做
          </el-button>
        </el-button-group>

        <!-- AI辅助标注 -->
        <el-button type="primary" @click="showAIDialog = true">
          <el-icon><MagicStick /></el-icon>
          AI辅助标注
        </el-button>

        <!-- 数据增强 -->
        <el-button type="warning" @click="showAugmentDialog = true">
          <el-icon><Operation /></el-icon>
          数据增强
        </el-button>

        <!-- 保存/清除 -->
        <el-button @click="saveAnnotations">
          <el-icon><DocumentChecked /></el-icon>
          保存标注
        </el-button>
        <el-button type="danger" @click="clearAnnotations">
          <el-icon><Delete /></el-icon>
          清除标注
        </el-button>

        <!-- 导出 -->
        <el-button @click="exportDataset">
          <el-icon><Download /></el-icon>
          导出数据集
        </el-button>
      </div>

      <div class="toolbar-right">
        <!-- 标注类型选择 -->
        <el-select v-model="annotationType" style="width: 120px" placeholder="标注类型">
          <el-option label="矩形框" value="rect" />
          <el-option label="多边形" value="polygon" />
        </el-select>

        <!-- 类别选择 -->
        <el-select v-model="currentCategory" style="width: 160px" placeholder="请先添加类别" :disabled="categories.length === 0">
          <el-option 
            v-for="cat in categories" 
            :key="cat.id" 
            :label="cat.name" 
            :value="cat.id"
          >
            <span style="display:flex;align-items:center;gap:8px">
              <span :style="{ width: '12px', height: '12px', borderRadius: '2px', backgroundColor: cat.color }"></span>
              {{ cat.name }}
            </span>
          </el-option>
        </el-select>

        <!-- 编辑类别 -->
        <el-button @click="showCategoryDialog = true">
          <el-icon><Edit /></el-icon>
          编辑类别
        </el-button>

        <!-- 图片页码 -->
        <span class="image-count">{{ currentImageIndex + 1 }}/{{ images.length || 1 }}</span>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 左侧图片列表 -->
      <div class="image-list">
        <div class="list-header">
          <span>图片列表({{ images.length }})</span>
        </div>
        <div class="list-content">
          <div 
            v-for="(img, index) in images" 
            :key="img.id"
            class="image-card"
            :class="{ active: index === currentImageIndex }"
            @click="selectImage(index)"
          >
            <img :src="img.url" alt="缩略图" />
            <div class="image-info">
              <span class="image-name">{{ img.name }}</span>
              <span class="annotation-count">{{ img.annotations?.length || 0 }} 标注</span>
            </div>
            <el-button 
              class="close-btn" 
              size="small" 
              circle
              @click.stop="removeImage(index)"
            >
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </div>
      </div>

      <!-- 中间标注画布 -->
      <div class="canvas-wrapper" ref="canvasWrapper">
        <div v-if="!currentImage" class="empty-state">
          <el-icon size="48"><Picture /></el-icon>
          <p>请上传图片开始标注</p>
        </div>
        <div v-else class="canvas-container" ref="canvasContainer">
          <!-- 多边形绘制提示 -->
          <div v-if="annotationType === 'polygon' && drawPoints.length > 0" class="polygon-hint">
            <span class="hint-text">已添加 {{ drawPoints.length }} 个点</span>
            <el-button size="small" type="success" @click="finishPolygon" :disabled="drawPoints.length < 3">
              <el-icon><Check /></el-icon> 完成
            </el-button>
            <el-button size="small" type="danger" @click="cancelDraw">
              <el-icon><Close /></el-icon> 取消
            </el-button>
          </div>
          <img 
            :src="currentImage.url" 
            ref="imageElement"
            @load="onImageLoad"
            class="annotation-image"
            draggable="false"
          />
          <!-- 标注框层 -->
          <div class="annotations-layer" ref="annotationsLayer">
            <div 
              v-for="(ann, index) in currentAnnotations"
              :key="index"
              class="annotation-box"
              :class="{ selected: selectedAnnotation === index }"
              :style="getAnnotationStyle(ann)"
              @click.stop="selectAnnotation(index)"
              @mousedown="onAnnotationMouseDown($event, index)"
            >
              <div class="annotation-label" :style="{ backgroundColor: getCategoryColor(ann.categoryId) }">
                {{ getCategoryName(ann.categoryId) }}
              </div>
              <!-- 8个控制点 -->
              <div 
                v-if="selectedAnnotation === index && ann.type === 'rect'"
                v-for="handle in ['tl', 'tr', 'bl', 'br', 't', 'b', 'l', 'r']"
                :key="handle"
                class="resize-handle"
                :class="handle"
                @mousedown.stop="onResizeHandleMouseDown($event, index, handle)"
              ></div>
              <!-- 删除按钮 -->
              <el-button 
                v-if="selectedAnnotation === index"
                class="delete-btn"
                size="small"
                circle
                type="danger"
                @click.stop="deleteAnnotation(index)"
              >
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>
          <!-- 绘制层（Canvas） -->
          <canvas 
            ref="drawCanvas"
            class="draw-canvas"
            @mousedown="startDraw"
            @mousemove="onDraw"
            @mouseup="endDraw"
            @click="handleCanvasClick"
            @dblclick="handleCanvasDblClick"
            @contextmenu.prevent="handleCanvasRightClick"
          ></canvas>
        </div>
      </div>

      <!-- 右侧标注列表 -->
      <div class="annotation-panel">
        <div class="panel-header">
          <span>标注列表</span>
        </div>
        <div class="panel-content">
          <div 
            v-for="(ann, index) in currentAnnotations"
            :key="index"
            class="annotation-item"
            :class="{ selected: selectedAnnotation === index }"
            @click="selectAnnotation(index)"
          >
            <div class="item-color" :style="{ backgroundColor: getCategoryColor(ann.categoryId) }"></div>
            <div class="item-info">
              <span class="item-category">{{ getCategoryName(ann.categoryId) }}</span>
              <span class="item-type">{{ ann.type === 'rect' ? '矩形' : '多边形' }}</span>
            </div>
            <el-button 
              size="small"
              type="danger"
              circle
              @click.stop="deleteAnnotation(index)"
            >
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
          <div v-if="currentAnnotations.length === 0" class="empty-annotations">
            暂无标注
          </div>
        </div>
        <!-- 快捷键提示 -->
        <div class="shortcut-section">
          <div class="shortcut-title">快捷键</div>
          <div class="shortcut-list">
            <div class="shortcut-item"><kbd>Ctrl+Z</kbd> 撤销</div>
            <div class="shortcut-item"><kbd>Ctrl+Y</kbd> 重做</div>
            <div class="shortcut-item"><kbd>Ctrl+S</kbd> 保存</div>
            <div class="shortcut-item"><kbd>Ctrl+A</kbd> 上一张</div>
            <div class="shortcut-item"><kbd>Ctrl+D</kbd> 下一张</div>
            <div class="shortcut-item"><kbd>Esc</kbd> 取消绘制</div>
            <div class="shortcut-item"><kbd>Delete</kbd> 删除选中</div>
            <div class="shortcut-item"><kbd>Enter</kbd> 完成多边形</div>
            <div class="shortcut-item"><kbd>双击</kbd> 完成多边形</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 类别管理弹窗 -->
    <el-dialog v-model="showCategoryDialog" title="类别管理" width="500px">
      <div class="category-manager">
        <div class="category-list">
          <div v-for="cat in categories" :key="cat.id" class="category-item">
            <el-color-picker v-model="cat.color" size="small" />
            <el-input v-model="cat.name" size="small" style="width: 150px" />
            <el-button type="danger" size="small" @click="removeCategory(cat.id)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </div>
        <div class="add-category">
          <el-input v-model="newCategoryName" placeholder="新类别名称" size="small" style="width: 150px" />
          <el-button type="primary" size="small" @click="addCategory">添加</el-button>
        </div>
      </div>
    </el-dialog>

    <!-- AI辅助标注弹窗 -->
    <el-dialog v-model="showAIDialog" title="AI辅助标注" width="520px" destroy-on-close>
      <el-form label-width="100px" label-position="top">
        <el-form-item label="选择模型">
          <el-select v-model="aiModel" placeholder="选择检测模型" style="width: 100%" @change="loadModelClasses">
            <el-option-group label="系统预设模型">
              <el-option label="YOLO11n (快速-通用)" value="yolo11n.pt" />
              <el-option label="YOLO11s (标准-通用)" value="yolo11s.pt" />
              <el-option label="YOLO8n (快速-通用)" value="yolov8n.pt" />
              <el-option label="YOLO8s (标准-通用)" value="yolov8s.pt" />
            </el-option-group>
            <el-option-group label="自定义模型">
              <el-option v-for="m in customModels" :key="m.name" :label="m.display_name || m.name" :value="m.name">
                <span>{{ m.display_name || m.name }}</span>
                <span style="color:#909399;font-size:12px;margin-left:8px">{{ m.classes || '?' }}类</span>
              </el-option>
            </el-option-group>
          </el-select>
          <div style="margin-top:8px;font-size:12px;color:#909399">
            预设模型可检测80个通用类别；自定义模型检测训练时定义的类别
          </div>
        </el-form-item>
        <el-form-item label="置信度阈值">
          <el-slider 
            v-model="aiConfidence" 
            :min="0.1" 
            :max="0.9" 
            :step="0.05"
            :format-tooltip="val => `${(val * 100).toFixed(0)}%`"
          />
          <div style="font-size:12px;color:#909399">建议：0.3-0.5 可检测更多目标，0.6-0.8 更精准</div>
        </el-form-item>
        <el-form-item label="标注模式">
          <el-radio-group v-model="aiMode">
            <el-radio value="replace">替换现有标注</el-radio>
            <el-radio value="append">追加到现有标注</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="选择检测类别">
          <el-select 
            v-model="aiSelectedClasses" 
            multiple 
            placeholder="选择要标注的类别（可多选）" 
            style="width: 100%"
            v-if="modelClasses.length > 0"
          >
            <el-option
              v-for="cls in modelClasses"
              :key="cls"
              :label="cls"
              :value="cls"
            />
          </el-select>
          <div v-else style="color:#909399;font-size:12px">
            请先选择模型，将自动加载可检测类别
          </div>
          <div style="margin-top:8px;font-size:12px;color:#909399">
            已选 {{ aiSelectedClasses.length }} 个类别，不选则检测全部类别
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAIDialog = false">取消</el-button>
        <el-button type="primary" @click="runAIDetection" :loading="aiLoading">
          开始检测
        </el-button>
      </template>
    </el-dialog>

    <!-- 数据增强弹窗 -->
    <el-dialog v-model="showAugmentDialog" title="数据增强" width="720px" destroy-on-close>
      <div class="augment-dialog-content">
        <!-- 左侧选项区域 -->
        <div class="augment-options-panel">
          <div class="augment-group">
            <div class="augment-group-title">
              <el-icon><Operation /></el-icon>
              几何变换
            </div>
            <div class="augment-items">
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.horizontalFlip">
                  <span class="item-label">水平翻转</span>
                  <span class="item-desc">左右镜像翻转</span>
                </el-checkbox>
              </div>
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.verticalFlip">
                  <span class="item-label">垂直翻转</span>
                  <span class="item-desc">上下镜像翻转</span>
                </el-checkbox>
              </div>
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.rotation">
                  <span class="item-label">随机旋转</span>
                  <span class="item-desc">±{{augmentOptions.rotationRange}}°范围</span>
                </el-checkbox>
                <el-slider 
                  v-if="augmentOptions.rotation"
                  v-model="augmentOptions.rotationRange" 
                  :min="5" :max="45"
                  :format-tooltip="val => `±${val}°`"
                  class="item-slider"
                />
              </div>
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.scale">
                  <span class="item-label">随机缩放</span>
                  <span class="item-desc">{{augmentOptions.scaleRange}}%范围</span>
                </el-checkbox>
                <el-slider 
                  v-if="augmentOptions.scale"
                  v-model="augmentOptions.scaleRange" 
                  :min="80" :max="120"
                  :format-tooltip="val => `${val}%`"
                  class="item-slider"
                />
              </div>
            </div>
          </div>
          
          <div class="augment-group">
            <div class="augment-group-title">
              <el-icon><Sunny /></el-icon>
              色彩调整
            </div>
            <div class="augment-items">
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.brightness">
                  <span class="item-label">亮度调整</span>
                  <span class="item-desc">{{augmentOptions.brightnessValue > 0 ? '+' : ''}}{{augmentOptions.brightnessValue}}%</span>
                </el-checkbox>
                <el-slider 
                  v-if="augmentOptions.brightness"
                  v-model="augmentOptions.brightnessValue" 
                  :min="-30" :max="30"
                  class="item-slider"
                />
              </div>
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.contrast">
                  <span class="item-label">对比度调整</span>
                  <span class="item-desc">{{augmentOptions.contrastValue > 0 ? '+' : ''}}{{augmentOptions.contrastValue}}%</span>
                </el-checkbox>
                <el-slider 
                  v-if="augmentOptions.contrast"
                  v-model="augmentOptions.contrastValue" 
                  :min="-30" :max="30"
                  class="item-slider"
                />
              </div>
              <div class="augment-item">
                <el-checkbox v-model="augmentOptions.saturation">
                  <span class="item-label">饱和度调整</span>
                  <span class="item-desc">{{augmentOptions.saturationValue > 0 ? '+' : ''}}{{augmentOptions.saturationValue}}%</span>
                </el-checkbox>
                <el-slider 
                  v-if="augmentOptions.saturation"
                  v-model="augmentOptions.saturationValue" 
                  :min="-30" :max="30"
                  class="item-slider"
                />
              </div>
            </div>
          </div>
        </div>
        
        <!-- 右侧设置区域 -->
        <div class="augment-settings-panel">
          <div class="setting-card">
            <div class="setting-title">生成设置</div>
            <div class="setting-row">
              <span class="setting-label">生成数量</span>
              <el-input-number v-model="augmentOptions.count" :min="1" :max="20" size="small" />
            </div>
            <div class="setting-hint">
              每张图片将生成 {{augmentOptions.count}} 张增强版本
            </div>
          </div>
          
          <div class="setting-card preview-card">
            <div class="setting-title">已选增强</div>
            <div class="selected-options">
              <template v-if="selectedAugmentCount > 0">
                <el-tag v-if="augmentOptions.horizontalFlip" size="small" type="primary">水平翻转</el-tag>
                <el-tag v-if="augmentOptions.verticalFlip" size="small" type="primary">垂直翻转</el-tag>
                <el-tag v-if="augmentOptions.rotation" size="small" type="success">旋转±{{augmentOptions.rotationRange}}°</el-tag>
                <el-tag v-if="augmentOptions.scale" size="small" type="success">缩放{{augmentOptions.scaleRange}}%</el-tag>
                <el-tag v-if="augmentOptions.brightness" size="small" type="warning">亮度{{augmentOptions.brightnessValue}}%</el-tag>
                <el-tag v-if="augmentOptions.contrast" size="small" type="warning">对比度{{augmentOptions.contrastValue}}%</el-tag>
                <el-tag v-if="augmentOptions.saturation" size="small" type="warning">饱和度{{augmentOptions.saturationValue}}%</el-tag>
              </template>
              <span v-else class="no-options">请选择增强方式</span>
            </div>
          </div>
          
          <div class="setting-card">
            <div class="setting-title">效果预览</div>
            <div class="preview-area" v-if="currentImage">
              <img :src="currentImage.url" class="preview-img" />
              <div class="preview-label">原图</div>
            </div>
            <div class="preview-placeholder" v-else>
              <el-icon size="32"><Picture /></el-icon>
              <span>请先上传图片</span>
            </div>
          </div>
        </div>
      </div>
      
      <template #footer>
        <div class="dialog-footer-info">
          <span class="footer-tip">
            <el-icon><InfoFilled /></el-icon>
            增强后的图片将自动添加到图片列表
          </span>
        </div>
        <el-button @click="showAugmentDialog = false">取消</el-button>
        <el-button type="warning" @click="applyAugment" :loading="augmentLoading" :disabled="selectedAugmentCount === 0">
          应用增强
        </el-button>
      </template>
    </el-dialog>

    <!-- 视频拆帧弹窗 -->
    <el-dialog v-model="showFrameDialog" title="视频拆帧" width="400px">
      <el-form label-width="80px">
        <el-form-item label="拆帧模式">
          <el-radio-group v-model="frameMode">
            <el-radio value="fps">按帧率</el-radio>
            <el-radio value="total">按总帧数</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="frameMode === 'fps'" label="每秒帧数">
          <el-input-number v-model="frameFps" :min="1" :max="30" />
        </el-form-item>
        <el-form-item v-if="frameMode === 'total'" label="总帧数">
          <el-input-number v-model="frameTotal" :min="1" :max="100" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showFrameDialog = false">取消</el-button>
        <el-button type="primary" @click="extractFrames" :loading="frameLoading">
          开始拆帧
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Upload, VideoCamera, Back, Right, MagicStick, Operation, 
  DocumentChecked, Delete, Download, Edit, Close, Picture,
  Sunny, InfoFilled, Check
} from '@element-plus/icons-vue'
import request from '@/api/request'

// ========== 图片管理 ==========
const images = ref([])
const currentImageIndex = ref(0)
const currentImage = computed(() => images.value[currentImageIndex.value] || null)

const imageInput = ref(null)
const videoInput = ref(null)
const imageElement = ref(null)
const canvasContainer = ref(null)
const canvasWrapper = ref(null)
const annotationsLayer = ref(null)
const drawCanvas = ref(null)

const imageWidth = ref(0)
const imageHeight = ref(0)

const triggerImageUpload = () => {
  imageInput.value?.click()
}

const triggerVideoUpload = () => {
  videoInput.value?.click()
}

const handleImageUpload = async (e) => {
  const files = e.target.files
  if (!files || files.length === 0) return
  
  const uploadPromises = []
  for (let i = 0; i < files.length; i++) {
    const file = files[i]
    const formData = new FormData()
    formData.append('image', file)
    
    uploadPromises.push(request.post('/annotation/upload-image', formData))
  }
  
  try {
    const results = await Promise.all(uploadPromises)
    let successCount = 0
    results.forEach((res, index) => {
      if (res.success) {
        images.value.push({
          id: res.id,
          name: res.filename || files[index].name,
          url: res.url,
          annotations: []
        })
        successCount++
      }
    })
    currentImageIndex.value = images.value.length - 1
    ElMessage.success(`成功上传 ${successCount} 张图片`)
  } catch (err) {
    ElMessage.error('上传失败: ' + err.message)
  }
  e.target.value = ''
}

const handleVideoUpload = (e) => {
  const file = e.target.files[0]
  if (!file) return
  pendingVideo.value = file
  showFrameDialog.value = true
  e.target.value = ''
}

const selectImage = (index) => {
  if (index >= 0 && index < images.value.length) {
    currentImageIndex.value = index
    selectedAnnotation.value = -1
  }
}

const prevImage = () => {
  if (images.value.length <= 1) return
  currentImageIndex.value = currentImageIndex.value <= 0 ? images.value.length - 1 : currentImageIndex.value - 1
  selectedAnnotation.value = -1
}

const nextImage = () => {
  if (images.value.length <= 1) return
  currentImageIndex.value = currentImageIndex.value >= images.value.length - 1 ? 0 : currentImageIndex.value + 1
  selectedAnnotation.value = -1
}

const removeImage = async (index) => {
  try {
    await ElMessageBox.confirm('确定删除这张图片？', '提示', { type: 'warning' })
    images.value.splice(index, 1)
    if (currentImageIndex.value >= images.value.length) {
      currentImageIndex.value = Math.max(0, images.value.length - 1)
    }
    ElMessage.success('图片已删除')
  } catch {}
}

const onImageLoad = () => {
  if (imageElement.value) {
    imageWidth.value = imageElement.value.naturalWidth
    imageHeight.value = imageElement.value.naturalHeight
    
    // 设置Canvas尺寸
    nextTick(() => {
      if (drawCanvas.value && canvasContainer.value) {
        const rect = canvasContainer.value.getBoundingClientRect()
        drawCanvas.value.width = rect.width
        drawCanvas.value.height = rect.height
      }
    })
  }
}

// ========== 标注数据 ==========
const currentAnnotations = computed(() => {
  if (!currentImage.value) return []
  return currentImage.value.annotations || []
})

const selectedAnnotation = ref(-1)

// ========== 类别管理 ==========
const categories = ref([])
const currentCategory = ref(null)
const showCategoryDialog = ref(false)
const newCategoryName = ref('')

const getCategoryName = (id) => {
  return categories.value.find(c => c.id === id)?.name || '未知'
}

const getCategoryColor = (id) => {
  return categories.value.find(c => c.id === id)?.color || '#409eff'
}

const colorPalette = [
  '#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#909399', 
  '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7', 
  '#dfe6e9', '#fd79a8', '#a29bfe', '#00b894', '#e17055',
  '#6c5ce7', '#fdcb6e', '#e84393', '#0984e3', '#00cec9'
]

const getRandomColor = () => {
  return colorPalette[Math.floor(Math.random() * colorPalette.length)]
}

const addCategory = () => {
  if (!newCategoryName.value.trim()) {
    ElMessage.warning('请输入类别名称')
    return
  }
  const newId = Math.max(...categories.value.map(c => c.id), -1) + 1
  const categoryName = newCategoryName.value.trim()
  const nameWithIndex = /^\d+:/.test(categoryName) ? categoryName : `${newId}:${categoryName}`
  categories.value.push({
    id: newId,
    name: nameWithIndex,
    color: getRandomColor()
  })
  newCategoryName.value = ''
  currentCategory.value = newId
  ElMessage.success('类别已添加')
}

const removeCategory = (id) => {
  const index = categories.value.findIndex(c => c.id === id)
  if (index > -1) {
    categories.value.splice(index, 1)
    if (currentCategory.value === id) {
      currentCategory.value = categories.value.length > 0 ? categories.value[0].id : null
    }
    ElMessage.success('类别已删除')
  }
}

// ========== 标注绘制 ==========
const annotationType = ref('rect')
const isDrawing = ref(false)
const drawPoints = ref([])
const startPoint = ref({ x: 0, y: 0 })
const currentRect = ref(null)

const getRelativeCoords = (e) => {
  const rect = canvasContainer.value?.getBoundingClientRect()
  if (!rect) return { x: 0, y: 0 }
  return {
    x: e.clientX - rect.left,
    y: e.clientY - rect.top
  }
}

const getAbsoluteCoords = (relativeX, relativeY) => {
  const rect = canvasContainer.value?.getBoundingClientRect()
  if (!rect || !imageWidth.value) return { x: 0, y: 0 }
  const scaleX = imageWidth.value / rect.width
  const scaleY = imageHeight.value / rect.height
  return {
    x: relativeX * scaleX,
    y: relativeY * scaleY
  }
}

const startDraw = (e) => {
  if (!currentImage.value) return
  if (currentCategory.value === null) {
    ElMessage.warning('请先选择类别')
    return
  }
  
  // 取消任何正在进行的拖拽或缩放
  if (isDragging.value) {
    onAnnotationDragEnd()
  }
  if (isResizing.value) {
    onAnnotationResizeEnd()
  }
  
  // 取消选中状态
  selectedAnnotation.value = -1
  
  if (annotationType.value === 'rect') {
    isDrawing.value = true
    const coords = getRelativeCoords(e)
    startPoint.value = coords
    currentRect.value = { x: coords.x, y: coords.y, width: 0, height: 0 }
  }
}

const onDraw = (e) => {
  const coords = getRelativeCoords(e)
  
  // 矩形绘制
  if (isDrawing.value && annotationType.value === 'rect') {
    const width = coords.x - startPoint.value.x
    const height = coords.y - startPoint.value.y
    
    currentRect.value = {
      x: width < 0 ? coords.x : startPoint.value.x,
      y: height < 0 ? coords.y : startPoint.value.y,
      width: Math.abs(width),
      height: Math.abs(height)
    }
    
    // 绘制临时矩形
    drawTempRect()
  }
  
  // 多边形预览线
  if (annotationType.value === 'polygon' && drawPoints.value.length > 0) {
    previewPoint.value = coords
    drawPolygonPoints()
  }
}

const drawTempRect = () => {
  if (!drawCanvas.value || !currentRect.value || currentCategory.value === null) return
  const ctx = drawCanvas.value.getContext('2d')
  ctx.clearRect(0, 0, drawCanvas.value.width, drawCanvas.value.height)
  
  ctx.strokeStyle = getCategoryColor(currentCategory.value)
  ctx.lineWidth = 2
  ctx.strokeRect(currentRect.value.x, currentRect.value.y, currentRect.value.width, currentRect.value.height)
  
  ctx.fillStyle = getCategoryColor(currentCategory.value) + '30'
  ctx.fillRect(currentRect.value.x, currentRect.value.y, currentRect.value.width, currentRect.value.height)
}

const endDraw = (e) => {
  if (!isDrawing.value || annotationType.value !== 'rect') return
  
  // 添加矩形标注
  if (currentRect.value && currentRect.value.width > 5 && currentRect.value.height > 5) {
    const absCoords = getAbsoluteCoords(currentRect.value.x, currentRect.value.y)
    const absWidth = currentRect.value.width * (imageWidth.value / canvasContainer.value.getBoundingClientRect().width)
    const absHeight = currentRect.value.height * (imageHeight.value / canvasContainer.value.getBoundingClientRect().height)
    
    const newAnnotation = {
      type: 'rect',
      categoryId: currentCategory.value,
      x: absCoords.x,
      y: absCoords.y,
      width: absWidth,
      height: absHeight
    }
    
    images.value[currentImageIndex.value].annotations.push(newAnnotation)
    pushHistory()
    ElMessage.success('标注已添加')
  }
  
  // 清除绘制状态
  isDrawing.value = false
  currentRect.value = null
  if (drawCanvas.value) {
    const ctx = drawCanvas.value.getContext('2d')
    ctx.clearRect(0, 0, drawCanvas.value.width, drawCanvas.value.height)
  }
}

const handleCanvasClick = (e) => {
  if (!currentImage.value) return
  if (currentCategory.value === null) {
    ElMessage.warning('请先选择类别')
    return
  }
  
  if (annotationType.value === 'polygon') {
    const coords = getRelativeCoords(e)
    drawPoints.value.push(coords)
    
    // 绘制多边形点
    drawPolygonPoints()
  }
}

// 双击完成多边形
const handleCanvasDblClick = (e) => {
  if (!currentImage.value || annotationType.value !== 'polygon') return
  if (drawPoints.value.length >= 3) {
    finishPolygon()
  }
}

// 右键点击完成多边形
const handleCanvasRightClick = (e) => {
  if (!currentImage.value || annotationType.value !== 'polygon') return
  if (drawPoints.value.length >= 3) {
    finishPolygon()
  }
}

// 鼠标移动时绘制预览线
const previewPoint = ref(null)

const drawPolygonPoints = () => {
  if (!drawCanvas.value || currentCategory.value === null) return
  const ctx = drawCanvas.value.getContext('2d')
  ctx.clearRect(0, 0, drawCanvas.value.width, drawCanvas.value.height)
  
  const color = getCategoryColor(currentCategory.value)
  ctx.strokeStyle = color
  ctx.lineWidth = 2
  ctx.fillStyle = color
  
  // 绘制已有点
  drawPoints.value.forEach((point, index) => {
    ctx.beginPath()
    ctx.arc(point.x, point.y, 5, 0, Math.PI * 2)
    ctx.fill()
    // 第一个点用特殊颜色标记
    if (index === 0) {
      ctx.beginPath()
      ctx.arc(point.x, point.y, 8, 0, Math.PI * 2)
      ctx.strokeStyle = '#fff'
      ctx.lineWidth = 2
      ctx.stroke()
      ctx.beginPath()
      ctx.arc(point.x, point.y, 5, 0, Math.PI * 2)
      ctx.fillStyle = color
      ctx.fill()
    }
  })
  
  // 绘制连线
  if (drawPoints.value.length > 1) {
    ctx.beginPath()
    ctx.moveTo(drawPoints.value[0].x, drawPoints.value[0].y)
    drawPoints.value.slice(1).forEach(point => {
      ctx.lineTo(point.x, point.y)
    })
    ctx.stroke()
  }
  
  // 绘制预览线（从最后一个点到鼠标位置）
  if (previewPoint.value && drawPoints.value.length > 0) {
    const lastPoint = drawPoints.value[drawPoints.value.length - 1]
    ctx.setLineDash([5, 5]) // 虚线
    ctx.beginPath()
    ctx.moveTo(lastPoint.x, lastPoint.y)
    ctx.lineTo(previewPoint.value.x, previewPoint.value.y)
    ctx.strokeStyle = color + '80' // 半透明
    ctx.stroke()
    ctx.setLineDash([]) // 恢复实线
  }
}

const finishPolygon = () => {
  if (drawPoints.value.length < 3) {
    ElMessage.warning('多边形至少需要3个点')
    return
  }
  
  // 计算绝对坐标
  const absPoints = drawPoints.value.map(p => getAbsoluteCoords(p.x, p.y))
  
  const newAnnotation = {
    type: 'polygon',
    categoryId: currentCategory.value,
    points: absPoints
  }
  
  images.value[currentImageIndex.value].annotations.push(newAnnotation)
  pushHistory()
  ElMessage.success('多边形标注已添加')
  
  // 清除绘制状态
  drawPoints.value = []
  previewPoint.value = null
  if (drawCanvas.value) {
    const ctx = drawCanvas.value.getContext('2d')
    ctx.clearRect(0, 0, drawCanvas.value.width, drawCanvas.value.height)
  }
}

const cancelDraw = () => {
  drawPoints.value = []
  previewPoint.value = null
  isDrawing.value = false
  currentRect.value = null
  if (drawCanvas.value) {
    const ctx = drawCanvas.value.getContext('2d')
    ctx.clearRect(0, 0, drawCanvas.value.width, drawCanvas.value.height)
  }
}

// ========== 矩形拖拽和缩放 ==========
const isDragging = ref(false)
const isResizing = ref(false)
const dragStartPoint = ref(null)
const dragStartRect = ref(null)
const resizeHandle = ref(null)

const onAnnotationMouseDown = (e, index) => {
  const ann = images.value[currentImageIndex.value].annotations[index]
  if (ann.type !== 'rect') return
  
  selectedAnnotation.value = index
  
  isDragging.value = true
  const relative = getRelativeCoords(e)
  dragStartPoint.value = getAbsoluteCoords(relative.x, relative.y)
  dragStartRect.value = { ...ann }
  
  document.addEventListener('mousemove', onAnnotationDrag)
  document.addEventListener('mouseup', onAnnotationDragEnd)
}

const onAnnotationDrag = (e) => {
  if (!isDragging.value || !dragStartPoint.value || !dragStartRect.value) return
  
  const relativeCoords = getRelativeCoords(e)
  const coords = getAbsoluteCoords(relativeCoords.x, relativeCoords.y)
  const dx = coords.x - dragStartPoint.value.x
  const dy = coords.y - dragStartPoint.value.y
  
  const anns = images.value[currentImageIndex.value].annotations
  const ann = anns[selectedAnnotation.value]
  anns[selectedAnnotation.value] = {
    ...ann,
    x: Math.max(0, dragStartRect.value.x + dx),
    y: Math.max(0, dragStartRect.value.y + dy)
  }
}

const onAnnotationDragEnd = () => {
  isDragging.value = false
  dragStartPoint.value = null
  dragStartRect.value = null
  document.removeEventListener('mousemove', onAnnotationDrag)
  document.removeEventListener('mouseup', onAnnotationDragEnd)
  pushHistory()
}

const onResizeHandleMouseDown = (e, index, handle) => {
  const ann = images.value[currentImageIndex.value].annotations[index]
  if (ann.type !== 'rect') return
  
  isResizing.value = true
  resizeHandle.value = handle
  const relative = getRelativeCoords(e)
  dragStartPoint.value = getAbsoluteCoords(relative.x, relative.y)
  dragStartRect.value = { ...ann }
  
  document.addEventListener('mousemove', onAnnotationResize)
  document.addEventListener('mouseup', onAnnotationResizeEnd)
}

const onAnnotationResize = (e) => {
  if (!isResizing.value || !dragStartPoint.value || !dragStartRect.value) return
  
  const relativeCoords = getRelativeCoords(e)
  const coords = getAbsoluteCoords(relativeCoords.x, relativeCoords.y)
  const dx = coords.x - dragStartPoint.value.x
  const dy = coords.y - dragStartPoint.value.y
  
  const anns = images.value[currentImageIndex.value].annotations
  const original = dragStartRect.value
  
  const minSize = 10
  let newAnn = { ...original }
  
  switch (resizeHandle.value) {
    case 'tl':
      newAnn.x = Math.min(original.x + original.width - minSize, original.x + dx)
      newAnn.y = Math.min(original.y + original.height - minSize, original.y + dy)
      newAnn.width = Math.max(minSize, original.width - (newAnn.x - original.x))
      newAnn.height = Math.max(minSize, original.height - (newAnn.y - original.y))
      break
    case 'tr':
      newAnn.y = Math.min(original.y + original.height - minSize, original.y + dy)
      newAnn.width = Math.max(minSize, original.width + dx)
      newAnn.height = Math.max(minSize, original.height - (newAnn.y - original.y))
      break
    case 'bl':
      newAnn.x = Math.min(original.x + original.width - minSize, original.x + dx)
      newAnn.width = Math.max(minSize, original.width - (newAnn.x - original.x))
      newAnn.height = Math.max(minSize, original.height + dy)
      break
    case 'br':
      newAnn.width = Math.max(minSize, original.width + dx)
      newAnn.height = Math.max(minSize, original.height + dy)
      break
    case 't':
      newAnn.y = Math.min(original.y + original.height - minSize, original.y + dy)
      newAnn.height = Math.max(minSize, original.height - (newAnn.y - original.y))
      break
    case 'b':
      newAnn.height = Math.max(minSize, original.height + dy)
      break
    case 'l':
      newAnn.x = Math.min(original.x + original.width - minSize, original.x + dx)
      newAnn.width = Math.max(minSize, original.width - (newAnn.x - original.x))
      break
    case 'r':
      newAnn.width = Math.max(minSize, original.width + dx)
      break
  }
  
  newAnn.x = Math.max(0, newAnn.x)
  newAnn.y = Math.max(0, newAnn.y)
  anns[selectedAnnotation.value] = newAnn
}

const onAnnotationResizeEnd = () => {
  isResizing.value = false
  resizeHandle.value = null
  dragStartPoint.value = null
  dragStartRect.value = null
  document.removeEventListener('mousemove', onAnnotationResize)
  document.removeEventListener('mouseup', onAnnotationResizeEnd)
  pushHistory()
}

// ========== 标注管理 ==========
const selectAnnotation = (index) => {
  selectedAnnotation.value = index
}

const deleteAnnotation = (index) => {
  images.value[currentImageIndex.value].annotations.splice(index, 1)
  if (selectedAnnotation.value === index) {
    selectedAnnotation.value = -1
  } else if (selectedAnnotation.value > index) {
    selectedAnnotation.value--
  }
  pushHistory()
}

const clearAnnotations = async () => {
  try {
    await ElMessageBox.confirm('确定清除所有标注？', '提示', { type: 'warning' })
    images.value[currentImageIndex.value].annotations = []
    selectedAnnotation.value = -1
    pushHistory()
    ElMessage.success('标注已清除')
  } catch {}
}

const getAnnotationStyle = (ann) => {
  const rect = canvasContainer.value?.getBoundingClientRect()
  if (!rect || !imageWidth.value) return {}
  const scaleX = rect.width / imageWidth.value
  const scaleY = rect.height / imageHeight.value
  const color = getCategoryColor(ann.categoryId)
  
  if (ann.type === 'rect') {
    return {
      left: `${ann.x * scaleX}px`,
      top: `${ann.y * scaleY}px`,
      width: `${ann.width * scaleX}px`,
      height: `${ann.height * scaleY}px`,
      borderColor: color,
      backgroundColor: color + '20',
      border: `2px solid ${color}`
    }
  } else if (ann.type === 'polygon') {
    // 多边形使用SVG路径
    const pointsStr = ann.points.map(p => `${p.x * scaleX}px ${p.y * scaleY}px`).join(',')
    return {
      clipPath: `polygon(${pointsStr})`,
      backgroundColor: color + '30',
      border: `2px solid ${color}`,
      position: 'absolute',
      left: '0',
      top: '0',
      right: '0',
      bottom: '0'
    }
  }
  return {}
}

// ========== 历史记录（撤销/重做）==========
const history = ref([])
const historyIndex = ref(-1)
const MAX_HISTORY = 50

const pushHistory = () => {
  const snapshot = JSON.stringify(images.value.map(img => ({
    ...img,
    annotations: [...img.annotations]
  })))
  
  // 删除当前位置之后的历史
  history.value = history.value.slice(0, historyIndex.value + 1)
  history.value.push(snapshot)
  
  // 限制历史长度
  if (history.value.length > MAX_HISTORY) {
    history.value.shift()
  }
  historyIndex.value = history.value.length - 1
}

const undo = () => {
  if (historyIndex.value > 0) {
    historyIndex.value--
    restoreFromHistory()
  }
}

const redo = () => {
  if (historyIndex.value < history.value.length - 1) {
    historyIndex.value++
    restoreFromHistory()
  }
}

const restoreFromHistory = () => {
  const snapshot = JSON.parse(history.value[historyIndex.value])
  images.value = snapshot
}

// ========== AI辅助标注 ==========
const showAIDialog = ref(false)
const aiModel = ref('yolov8n.pt')
const aiConfidence = ref(0.5)
const aiMode = ref('replace')
const aiLoading = ref(false)
const customModels = ref([])
const modelClasses = ref([])
const aiSelectedClasses = ref([])

watch(showAIDialog, async (val) => {
  if (val) {
    await loadModelClasses()
  }
})

// 加载自定义模型列表
const loadCustomModels = async () => {
  try {
    const res = await request.get('/detect/models')
    if (res.code === 200 && res.data?.models) {
      customModels.value = res.data.models.filter(m => !m.name.startsWith('yolo'))
    }
  } catch (err) {
    console.error('加载模型列表失败:', err)
  }
}

// 加载模型类别
const loadModelClasses = async () => {
  modelClasses.value = []
  aiSelectedClasses.value = []
  
  // 预设模型的COCO类别
  const cocoClasses = ['person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat', 
    'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'bird', 'cat', 'dog', 'horse', 
    'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 
    'suitcase', 'frisbee', 'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove', 
    'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 
    'bowl', 'banana', 'apple', 'sandwich', 'orange', 'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 
    'cake', 'chair', 'couch', 'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse', 
    'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink', 'refrigerator', 'book', 
    'clock', 'vase', 'scissors', 'teddy bear', 'hair drier', 'toothbrush']
  
  const presetModels = ['yolo11n.pt', 'yolo11s.pt', 'yolov8n.pt', 'yolov8s.pt']
  if (presetModels.includes(aiModel.value)) {
    modelClasses.value = cocoClasses
    return
  }
  
  // 自定义模型从后端获取类别
  try {
    const res = await request.get(`/detect/models/classes?model=${aiModel.value}`)
    if (res.code === 200 && res.data?.classes) {
      modelClasses.value = res.data.classes
    }
  } catch (err) {
    console.error('加载模型类别失败:', err)
  }
}

const runAIDetection = async () => {
  if (!currentImage.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  
  aiLoading.value = true
  try {
    const res = await request.post('/annotation/ai-detect', {
      image_id: currentImage.value.id,
      model: aiModel.value,
      confidence: aiConfidence.value,
      mode: aiMode.value,
      filter_classes: aiSelectedClasses.value.length > 0 ? aiSelectedClasses.value : null
    })
    
    if (res.success) {
      let detections = res.detections || []
      
      // 如果用户选择了特定类别，只保留这些类别
      if (aiSelectedClasses.value.length > 0) {
        detections = detections.filter(det => aiSelectedClasses.value.includes(det.label))
      }
      
      if (aiMode.value === 'replace') {
        images.value[currentImageIndex.value].annotations = []
      }
      
      detections.forEach(det => {
        const catId = findOrCreateCategory(det.label)
        images.value[currentImageIndex.value].annotations.push({
          type: 'rect',
          categoryId: catId,
          x: det.bbox[0],
          y: det.bbox[1],
          width: det.bbox[2],
          height: det.bbox[3]
        })
      })
      
      pushHistory()
      showAIDialog.value = false
      ElMessage.success(`AI检测完成，发现 ${detections.length} 个目标`)
    }
  } catch (err) {
    ElMessage.error('AI标注失败: ' + err.message)
  }
  aiLoading.value = false
}

const getCategoryNameWithoutPrefix = (name) => {
  const match = name.match(/^\d+:(.+)$/)
  return match ? match[1] : name
}

const findOrCreateCategory = (label) => {
  const pureLabel = getCategoryNameWithoutPrefix(label)
  const existing = categories.value.find(c => getCategoryNameWithoutPrefix(c.name) === pureLabel)
  if (existing) return existing.id
  const newId = Math.max(...categories.value.map(c => c.id), -1) + 1
  categories.value.push({
    id: newId,
    name: `${newId}:${pureLabel}`,
    color: getRandomColor()
  })
  return newId
}

// ========== 数据增强 ==========
const showAugmentDialog = ref(false)
const augmentLoading = ref(false)
const augmentTab = ref('geometric')

// 已选增强数量
const selectedAugmentCount = computed(() => {
  const opts = augmentOptions.value
  let count = 0
  if (opts.horizontalFlip) count++
  if (opts.verticalFlip) count++
  if (opts.brightness) count++
  if (opts.contrast) count++
  if (opts.saturation) count++
  if (opts.rotation) count++
  if (opts.scale) count++
  return count
})

const augmentOptions = ref({
  horizontalFlip: false,
  verticalFlip: false,
  brightness: false,
  brightnessValue: 0,
  contrast: false,
  contrastValue: 0,
  saturation: false,
  saturationValue: 0,
  rotation: false,
  rotationRange: 15,
  scale: false,
  scaleRange: 100,
  count: 3
})

const applyAugment = async () => {
  if (!currentImage.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  
  // 检查是否选择了任何增强选项
  const hasOptions = augmentOptions.value.horizontalFlip || 
                     augmentOptions.value.verticalFlip ||
                     augmentOptions.value.brightness ||
                     augmentOptions.value.contrast ||
                     augmentOptions.value.saturation ||
                     augmentOptions.value.rotation ||
                     augmentOptions.value.scale
  
  if (!hasOptions) {
    ElMessage.warning('请选择至少一种增强方式')
    return
  }
  
  augmentLoading.value = true
  try {
    const res = await request.post('/annotation/augment', {
      image_id: currentImage.value.id,
      annotations: currentAnnotations.value,
      options: augmentOptions.value
    })
    
    if (res.success) {
      res.new_images.forEach(img => {
        images.value.push({
          id: img.id,
          name: img.name,
          url: img.url,
          annotations: img.annotations || []
        })
      })
      ElMessage.success(`已生成 ${res.new_images.length} 张增强图片`)
      showAugmentDialog.value = false
    }
  } catch (err) {
    ElMessage.error('增强失败: ' + err.message)
  }
  augmentLoading.value = false
}

// ========== 视频拆帧 ==========
const showFrameDialog = ref(false)
const frameMode = ref('fps')
const frameFps = ref(5)
const frameTotal = ref(10)
const frameLoading = ref(false)
const pendingVideo = ref(null)

const extractFrames = async () => {
  if (!pendingVideo.value) return
  frameLoading.value = true
  
  const formData = new FormData()
  formData.append('video', pendingVideo.value)
  formData.append('mode', frameMode.value)
  formData.append('fps', String(frameFps.value))
  formData.append('total', String(frameTotal.value))
  
  try {
    const res = await request.post('/annotation/extract-frames', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    if (res.success) {
      res.frames.forEach(frame => {
        images.value.push({
          id: frame.id,
          name: frame.name,
          url: frame.url,
          annotations: []
        })
      })
      ElMessage.success(`已提取 ${res.frames.length} 帧`)
      showFrameDialog.value = false
      pendingVideo.value = null
    }
  } catch (err) {
    ElMessage.error('拆帧失败: ' + err.message)
  }
  frameLoading.value = false
}

// ========== 保存与导出 ==========
const saveAnnotations = async () => {
  if (!currentImage.value) {
    ElMessage.warning('请先上传图片')
    return
  }
  
  try {
    const res = await request.post('/annotation/save', {
      image_id: currentImage.value.id,
      annotations: currentAnnotations.value,
      categories: categories.value
    })
    
    if (res.success) {
      ElMessage.success('标注已保存')
      pushHistory()
    }
  } catch (err) {
    ElMessage.error('保存失败: ' + err.message)
  }
}

const exportDataset = async () => {
  if (images.value.length === 0) {
    ElMessage.warning('没有可导出的数据')
    return
  }
  
  const totalAnnotations = images.value.reduce((sum, img) => sum + (img.annotations?.length || 0), 0)
  if (totalAnnotations === 0) {
    ElMessage.warning('请先添加标注')
    return
  }
  
  try {
    ElMessage.info('正在导出数据集...')
    
    const res = await request.post('/annotation/export', {
      images: images.value.map(img => ({
        id: img.id,
        name: img.name,
        annotations: img.annotations
      })),
      categories: categories.value
    })
    
    if (res.success && res.download_url) {
      // 下载文件
      const link = document.createElement('a')
      link.href = res.download_url
      link.download = 'dataset.zip'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      ElMessage.success('数据集导出成功')
    }
  } catch (err) {
    ElMessage.error('导出失败: ' + err.message)
  }
}

// ========== 键盘快捷键 ==========
const handleKeyDown = (e) => {
  // Ctrl+Z 撤销
  if (e.ctrlKey && e.key === 'z') {
    e.preventDefault()
    undo()
  }
  // Ctrl+Y 重做
  if (e.ctrlKey && e.key === 'y') {
    e.preventDefault()
    redo()
  }
  // Ctrl+S 保存
  if (e.ctrlKey && e.key === 's') {
    e.preventDefault()
    saveAnnotations()
  }
  // Esc 取消绘制
  if (e.key === 'Escape') {
    cancelDraw()
  }
  // Delete 删除选中
  if (e.key === 'Delete' && selectedAnnotation.value >= 0) {
    deleteAnnotation(selectedAnnotation.value)
  }
  // Enter 完成多边形
  if (e.key === 'Enter' && annotationType.value === 'polygon' && drawPoints.value.length >= 3) {
    finishPolygon()
  }
  // Ctrl+A 上一张
  if (e.ctrlKey && e.key === 'a') {
    e.preventDefault()
    prevImage()
  }
  // Ctrl+D 下一张
  if (e.ctrlKey && e.key === 'd') {
    e.preventDefault()
    nextImage()
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleKeyDown)
  // 初始化历史
  pushHistory()
  // 加载自定义模型列表
  loadCustomModels()
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown)
})
</script>

<style scoped>
.annotation-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f0f2f5;
}

/* 工具栏 */
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.image-count {
  color: #909399;
  font-size: 14px;
}

/* 主内容区 */
.main-content {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* 左侧图片列表 */
.image-list {
  width: 200px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.list-header {
  padding: 12px;
  font-weight: 500;
  border-bottom: 1px solid #e4e7ed;
}

.list-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.image-card {
  position: relative;
  padding: 8px;
  margin-bottom: 8px;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  cursor: pointer;
}

.image-card.active {
  border-color: #409eff;
  background: #f0f7ff;
}

.image-card img {
  width: 100%;
  height: 80px;
  object-fit: cover;
  border-radius: 4px;
}

.image-info {
  display: flex;
  justify-content: space-between;
  margin-top: 4px;
  font-size: 12px;
}

.image-name {
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.annotation-count {
  color: #909399;
}

.close-btn {
  position: absolute;
  top: 4px;
  right: 4px;
  opacity: 0;
  transition: opacity 0.2s;
}

.image-card:hover .close-btn {
  opacity: 1;
}

/* 中间画布区 */
.canvas-wrapper {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  background: #e8e8e8;
  overflow: hidden;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  color: #909399;
}

.canvas-container {
  position: relative;
}

.polygon-hint {
  position: absolute;
  top: 10px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(0, 0, 0, 0.75);
  padding: 8px 16px;
  border-radius: 20px;
  z-index: 100;
}

.polygon-hint .hint-text {
  color: #fff;
  font-size: 13px;
}

.annotation-image {
  max-width: 100%;
  max-height: 100%;
  display: block;
}

.annotations-layer {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  pointer-events: none;
  z-index: 20;
}

.annotation-box {
  position: absolute;
  cursor: pointer;
  pointer-events: auto;
  transition: box-shadow 0.2s;
}

.annotation-box.selected {
  box-shadow: 0 0 0 2px #fff, 0 0 0 4px #409eff;
}

.annotation-box.selected:hover {
  cursor: move;
}

.resize-handle {
  position: absolute;
  width: 8px;
  height: 8px;
  background: #409eff;
  border: 2px solid #fff;
  border-radius: 50%;
  cursor: default;
  z-index: 10;
}

.resize-handle.tl {
  top: -4px;
  left: -4px;
  cursor: nw-resize;
}

.resize-handle.tr {
  top: -4px;
  right: -4px;
  cursor: ne-resize;
}

.resize-handle.bl {
  bottom: -4px;
  left: -4px;
  cursor: sw-resize;
}

.resize-handle.br {
  bottom: -4px;
  right: -4px;
  cursor: se-resize;
}

.resize-handle.t {
  top: -4px;
  left: 50%;
  transform: translateX(-50%);
  cursor: n-resize;
}

.resize-handle.b {
  bottom: -4px;
  left: 50%;
  transform: translateX(-50%);
  cursor: s-resize;
}

.resize-handle.l {
  left: -4px;
  top: 50%;
  transform: translateY(-50%);
  cursor: w-resize;
}

.resize-handle.r {
  right: -4px;
  top: 50%;
  transform: translateY(-50%);
  cursor: e-resize;
}

.annotation-label {
  position: absolute;
  top: -20px;
  left: 0;
  padding: 2px 6px;
  font-size: 12px;
  color: #fff;
  border-radius: 2px;
  white-space: nowrap;
}

.delete-btn {
  position: absolute;
  top: -8px;
  right: -8px;
  width: 20px;
  height: 20px;
}

.draw-canvas {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: auto;
  z-index: 10;
}

/* 右侧标注面板 */
.annotation-panel {
  width: 250px;
  background: #fff;
  border-left: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.panel-header {
  padding: 12px;
  font-weight: 500;
  border-bottom: 1px solid #e4e7ed;
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.annotation-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  margin-bottom: 4px;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  cursor: pointer;
}

.annotation-item.selected {
  border-color: #409eff;
  background: #f0f7ff;
}

.item-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.item-category {
  font-size: 14px;
}

.item-type {
  font-size: 12px;
  color: #909399;
}

.empty-annotations {
  text-align: center;
  color: #909399;
  padding: 20px;
}

/* 快捷键 */
.shortcut-section {
  padding: 12px;
  border-top: 1px solid #e4e7ed;
}

.shortcut-title {
  font-weight: 500;
  margin-bottom: 8px;
}

.shortcut-list {
  font-size: 12px;
}

.shortcut-item {
  margin-bottom: 4px;
}

kbd {
  background: #f5f5f5;
  border: 1px solid #d9d9d9;
  border-radius: 3px;
  padding: 2px 6px;
  font-family: monospace;
}

/* 类别管理弹窗 */
.category-manager {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.category-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.add-category {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid #e4e7ed;
}

/* AI辅助标注弹窗 */
.el-form-item {
  margin-bottom: 16px;
}

/* 数据增强弹窗 */
.augment-dialog-content {
  display: flex;
  gap: 24px;
  min-height: 400px;
}

.augment-options-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.augment-settings-panel {
  width: 240px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.augment-group {
  background: #f8f9fb;
  border-radius: 8px;
  padding: 16px;
}

.augment-group-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #e4e7ed;
}

.augment-items {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.augment-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.augment-item .el-checkbox {
  display: flex;
  align-items: flex-start;
  flex-direction: column;
}

.augment-item .item-label {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.augment-item .item-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.augment-item .item-slider {
  width: 100%;
  margin-top: 4px;
}

.setting-card {
  background: #f8f9fb;
  border-radius: 8px;
  padding: 16px;
}

.setting-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.setting-label {
  font-size: 13px;
  color: #606266;
}

.setting-hint {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}

.selected-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.no-options {
  font-size: 13px;
  color: #909399;
}

.preview-card {
  flex: 1;
}

.preview-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.preview-img {
  max-width: 100%;
  max-height: 120px;
  border-radius: 4px;
  object-fit: contain;
}

.preview-label {
  font-size: 12px;
  color: #909399;
}

.preview-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  height: 120px;
  color: #909399;
  font-size: 13px;
}

.dialog-footer-info {
  display: flex;
  align-items: center;
  flex: 1;
}

.footer-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #909399;
}

.augment-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

.augment-count {
  display: flex;
  align-items: center;
  gap: 8px;
}

.augment-label {
  font-size: 14px;
  color: #606266;
  min-width: 100px;
}

.augment-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

.augment-count {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>