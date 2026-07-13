<template>
  <div class="history-page">
    <el-card>
      <template #header>
        <span style="font-size: 18px; font-weight: 600;">检测记录</span>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="图片记录" name="img">
          <el-table :data="imgRecords" stripe border>
            <el-table-column type="index" width="60" />
            <el-table-column label="预览" width="100">
              <template #default="{ row }">
                <el-image
                  v-if="row.result_url"
                  :src="row.result_url"
                  :preview-src-list="[row.result_url]"
                  fit="cover"
                  style="width: 60px; height: 60px; border-radius: 4px;"
                  :preview-teleported="true"
                />
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="create_time" label="时间" width="180" />
            <el-table-column prop="detect_content" label="检测内容" show-overflow-tooltip />
            <el-table-column label="操作" width="150">
              <template #default="{ row }">
                <el-button link type="primary" @click="viewImgDetail(row)">详情</el-button>
                <el-button link type="danger" @click="deleteImgRecord(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="imgPage"
            :page-size="10"
            :total="imgTotal"
            layout="total, prev, pager, next"
            style="margin-top: 16px; text-align: right;"
          />
        </el-tab-pane>

        <el-tab-pane label="视频记录" name="video">
          <el-table :data="videoRecords" stripe border>
            <el-table-column type="index" width="60" />
            <el-table-column prop="create_time" label="时间" width="180" />
            <el-table-column prop="duration" label="时长" width="100" />
            <el-table-column prop="frames_processed" label="处理帧数" width="100" />
            <el-table-column prop="detect_info" label="检测信息" show-overflow-tooltip />
            <el-table-column label="操作" width="230">
              <template #default="{ row }">
                <el-button link type="primary" @click="playVideo(row)">预览</el-button>
                <el-button v-if="row.result_url || row.result_path" link type="primary" @click="downloadVideo(row)">下载</el-button>
                <el-button link type="danger" @click="deleteVideoRecord(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="videoPage"
            :page-size="10"
            :total="videoTotal"
            layout="total, prev, pager, next"
            style="margin-top: 16px; text-align: right;"
          />
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="videoDialog" :title="videoDialogTitle" width="700px">
      <video v-if="videoUrl" :src="videoUrl" controls style="width: 100%;" @error="onVideoError"></video>
      <div v-else-if="currentVideoDetail" class="video-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="视频名称">{{ currentVideoDetail.orig_path || '实时检测' }}</el-descriptions-item>
          <el-descriptions-item label="检测时间">{{ currentVideoDetail.create_time }}</el-descriptions-item>
          <el-descriptions-item label="处理帧数">{{ currentVideoDetail.frames_processed || 0 }}</el-descriptions-item>
          <el-descriptions-item label="检测目标">{{ currentVideoDetail.detect_info }}</el-descriptions-item>
          <el-descriptions-item label="时长" :span="2">{{ currentVideoDetail.duration || '-' }}</el-descriptions-item>
        </el-descriptions>
        
        <div v-if="currentVideoDetail.detections" style="margin-top: 16px;">
          <h4>检测详情</h4>
          <pre style="max-height: 300px; overflow-y: auto; background: #f5f5f5; padding: 10px; border-radius: 4px; font-size: 12px;">{{ JSON.stringify(JSON.parse(currentVideoDetail.detections), null, 2) }}</pre>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'

const activeTab = ref('img')
const imgRecords = ref([])
const imgPage = ref(1)
const imgTotal = ref(0)
const videoRecords = ref([])
const videoPage = ref(1)
const videoTotal = ref(0)
const videoDialog = ref(false)
const videoDialogTitle = ref('视频预览')
const videoUrl = ref('')
const currentVideoDetail = ref(null)

const loadImgRecords = async () => {
  try {
    const res = await request.get(`/history/img?page=${imgPage.value}&page_size=10`)
    if (res.code === 200) {
      imgRecords.value = res.data.records || []
      imgTotal.value = res.data.total || 0
    }
  } catch (e) {
    console.error(e)
  }
}

const loadVideoRecords = async () => {
  try {
    const res = await request.get(`/history/video?page=${videoPage.value}&page_size=10`)
    if (res.code === 200) {
      videoRecords.value = res.data.records || []
      videoTotal.value = res.data.total || 0
      if (videoRecords.value.length > 0) {
        console.log('[History] 视频记录第1条detect_info:', videoRecords.value[0].detect_info)
      }
    }
  } catch (e) {
    console.error(e)
  }
}

const viewImgDetail = (row) => {
  ElMessage.info(`图片ID: ${row.id}, 检测内容: ${row.detect_content}`)
}

const playVideo = (row) => {
  videoUrl.value = ''
  currentVideoDetail.value = null
  
  if (row.result_url || row.result_path) {
    videoDialogTitle.value = '视频预览'
    videoUrl.value = row.result_url || `/api/file/result_video/${row.result_path}`
  } else {
    videoDialogTitle.value = '检测详情'
    currentVideoDetail.value = row
  }
  
  videoDialog.value = true
}

const downloadVideo = async (row) => {
  const url = row.result_url || `/api/file/result_video/${row.result_path}`
  if (!url) return
  try {
    const res = await fetch(url)
    const blob = await res.blob()
    const downloadUrl = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = downloadUrl
    
    let ext = '.mp4'
    if (row.result_path) {
      const pathExt = row.result_path.split('.').pop()
      if (pathExt) ext = `.${pathExt}`
    } else if (row.result_url) {
      const urlExt = row.result_url.split('.').pop()
      if (urlExt && urlExt.length <= 5) ext = `.${urlExt}`
    }
    a.download = `video_${row.id}${ext}`
    a.click()
    window.URL.revokeObjectURL(downloadUrl)
    ElMessage.success('已开始下载')
  } catch (e) {
    ElMessage.error('下载失败')
  }
}

const onVideoError = (e) => {
  console.error('视频加载失败:', e)
  ElMessage.error('视频加载失败，请尝试重新上传视频')
  videoUrl.value = ''
  videoDialogTitle.value = '检测详情'
}

const deleteImgRecord = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这条图片检测记录吗？', '确认删除', {
      type: 'warning'
    })
    const res = await request.delete(`/history/img/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      loadImgRecords()
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const deleteVideoRecord = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除这条视频检测记录吗？', '确认删除', {
      type: 'warning'
    })
    const res = await request.delete(`/history/video/${row.id}`)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      loadVideoRecords()
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

watch(imgPage, loadImgRecords)
watch(videoPage, loadVideoRecords)
onMounted(() => {
  loadImgRecords()
  loadVideoRecords()
})
</script>

<style scoped>
.history-page { padding: 0; }
</style>
