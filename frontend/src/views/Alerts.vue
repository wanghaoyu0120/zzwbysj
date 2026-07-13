<template>
  <div class="alerts-page">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card total">
          <div class="stat-icon">
            <el-icon :size="32"><Bell /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ totalCount }}</div>
            <div class="stat-label">预警总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card high">
          <div class="stat-icon">
            <el-icon :size="32"><Warning /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ highCount }}</div>
            <div class="stat-label">高危预警</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card medium">
          <div class="stat-icon">
            <svg viewBox="0 0 48 48" width="36" height="36">
              <path d="M24 4L6 44h36L24 4z" fill="none" stroke="#e6a23c" stroke-width="3"/>
              <path d="M24 16v12" stroke="#e6a23c" stroke-width="3" stroke-linecap="round"/>
              <circle cx="24" cy="32" r="3" fill="#e6a23c"/>
            </svg>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ mediumCount }}</div>
            <div class="stat-label">中危预警</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card low">
          <div class="stat-icon">
            <el-icon :size="32"><InfoFilled /></el-icon>
          </div>
          <div class="stat-info">
            <div class="stat-value">{{ lowCount }}</div>
            <div class="stat-label">低危预警</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 类别统计 -->
    <el-row :gutter="20" class="category-row">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span class="card-title">检测类别分布</span>
          </template>
          <div class="category-tags">
            <el-tag
              v-for="(count, category) in categoryStats"
              :key="category"
              :type="getCategoryType(category)"
              size="large"
              class="category-tag"
            >
              {{ getCategoryName(category) }}: {{ count }}
            </el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 筛选和操作栏 -->
    <el-card>
      <template #header>
        <div class="header-row">
          <div class="header-left">
            <el-icon :size="24" color="#409eff"><Bell /></el-icon>
            <span class="title">药片检测预警</span>
            <el-badge v-if="unreadCount > 0" :value="unreadCount" class="badge" />
          </div>
          <div class="header-right">
            <el-select v-model="filterLevel" placeholder="选择预警级别" style="width: 120px" @change="loadAlerts">
              <el-option label="全部" value="" />
              <el-option label="高危" value="high" />
              <el-option label="中危" value="mid" />
              <el-option label="低危" value="low" />
            </el-select>
            <el-button type="primary" @click="loadAlerts" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
            <el-button type="warning" @click="markAllRead" :disabled="alerts.length === 0">
              <el-icon><Check /></el-icon>
              全部标记已读
            </el-button>
            <el-button type="danger" @click="batchDelete" :disabled="selectedAlerts.length === 0">
              <el-icon><Delete /></el-icon>
              批量删除
            </el-button>
          </div>
        </div>
      </template>

      <!-- 预警列表 -->
      <el-table 
        :data="alerts" 
        stripe 
        v-loading="loading"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column type="index" width="60" label="序号" />
        <el-table-column prop="level" label="预警级别" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="getLevelType(row.level)" 
              effect="dark"
              class="level-tag"
            >
              <svg v-if="row.level === 'mid'" viewBox="0 0 48 48" width="16" height="16">
                <path d="M24 4L6 44h36L24 4z" fill="none" stroke="currentColor" stroke-width="3"/>
                <path d="M24 16v12" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
                <circle cx="24" cy="32" r="3" fill="currentColor"/>
              </svg>
              <el-icon v-else><component :is="getLevelIcon(row.level)" /></el-icon>
              {{ getLevelName(row.level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="预警类别" width="120">
          <template #default="{ row }">
            <el-tag :type="getCategoryType(row.category)" size="small">
              {{ getCategoryName(row.category) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="content" label="预警内容" min-width="300">
          <template #default="{ row }">
            <div class="content-cell">
              <span :class="{ 'unread': !row.is_read }">{{ row.content }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="detected_class" label="检测类别" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.detected_class" type="info" size="small">
              {{ row.detected_class }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="confidence" label="置信度" width="100">
          <template #default="{ row }">
            <div v-if="row.confidence > 0">
              <el-progress 
                :percentage="Math.round(row.confidence * 100)" 
                :color="getConfidenceColor(row.confidence)"
                :stroke-width="12"
                :text-inside="true"
                style="width: 80px"
              />
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="source" label="来源" width="150" />
        <el-table-column prop="detect_type" label="检测类型" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="row.detect_type === 'image' ? 'success' : 'primary'" 
              size="small"
            >
              {{ row.detect_type === 'image' ? '图片检测' : '视频检测' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="create_time" label="时间" width="180" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button 
              v-if="!row.is_read"
              link type="primary" 
              @click="markRead(row.id)"
              size="small"
            >
              <el-icon><Check /></el-icon>
              标为已读
            </el-button>
            <el-button 
              v-else
              link type="success" 
              size="small"
              disabled
            >
              <el-icon><Check /></el-icon>
              已读
            </el-button>
            <el-button 
              link type="danger" 
              @click="deleteAlert(row.id)"
              size="small"
            >
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-row" v-if="total > pageSize">
        <el-pagination
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
          :current-page="currentPage"
          :page-sizes="[10, 20, 50, 100]"
          :page-size="pageSize"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
        />
      </div>

      <el-empty v-if="!loading && alerts.length === 0" description="暂无预警信息">
        <template #image>
          <el-icon :size="64" color="#409eff"><Bell /></el-icon>
        </template>
        <template #description>
          <p>药片检测系统运行正常</p>
          <p style="font-size: 12px; color: #999;">未检测到异常情况</p>
        </template>
      </el-empty>
    </el-card>

    <!-- 预警详情弹窗 -->
    <el-dialog 
      v-model="showDetail" 
      title="预警详情" 
      width="500px"
    >
      <el-descriptions :column="2" border v-if="selectedAlert">
        <el-descriptions-item label="预警级别">
          <el-tag :type="getLevelType(selectedAlert.level)" effect="dark">
            {{ getLevelName(selectedAlert.level) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="预警类别">
          <el-tag :type="getCategoryType(selectedAlert.category)">
            {{ getCategoryName(selectedAlert.category) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="检测类别" :span="2">
          {{ selectedAlert.detected_class || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="置信度" :span="2">
          <el-progress 
            :percentage="Math.round((selectedAlert.confidence || 0) * 100)" 
            :color="getConfidenceColor(selectedAlert.confidence)"
            :stroke-width="16"
            :text-inside="true"
            style="width: 100%"
          />
        </el-descriptions-item>
        <el-descriptions-item label="预警内容" :span="2">
          {{ selectedAlert.content }}
        </el-descriptions-item>
        <el-descriptions-item label="来源">
          {{ selectedAlert.source }}
        </el-descriptions-item>
        <el-descriptions-item label="检测类型">
          {{ selectedAlert.detect_type === 'image' ? '图片检测' : '视频检测' }}
        </el-descriptions-item>
        <el-descriptions-item label="时间" :span="2">
          {{ selectedAlert.create_time }}
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="selectedAlert.is_read ? 'success' : 'warning'">
            {{ selectedAlert.is_read ? '已读' : '未读' }}
          </el-tag>
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="showDetail = false">关闭</el-button>
        <el-button 
          v-if="!selectedAlert?.is_read"
          type="primary" 
          @click="markRead(selectedAlert.id); showDetail = false"
        >
          标为已读
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Bell, Warning, InfoFilled, Refresh, Check, Delete
} from '@element-plus/icons-vue'
import request from '../api/request'

const loading = ref(false)
const alerts = ref([])
const selectedAlerts = ref([])
const showDetail = ref(false)
const selectedAlert = ref(null)
const filterLevel = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const unreadCount = ref(0)
const categoryStats = ref({})
const totalCount = ref(0)
const highCount = ref(0)
const mediumCount = ref(0)
const lowCount = ref(0)
let refreshTimer = null

const getLevelType = (level) => {
  const types = { high: 'danger', mid: 'warning', low: 'info' }
  return types[level] || 'info'
}

const getLevelName = (level) => {
  const names = { high: '高危', mid: '中危', low: '低危' }
  return names[level] || level
}

const getLevelIcon = (level) => {
  const icons = { high: Warning, mid: 'medium', low: InfoFilled }
  return icons[level] || InfoFilled
}

const getCategoryType = (category) => {
  const types = {
    'missing': 'danger',
    'broken': 'danger',
    'contamination': 'danger',
    'expired': 'warning',
    'wrong_type': 'warning',
    'low_confidence': 'info',
    'quality': 'warning',
    'other': 'info',
    'good': 'success'
  }
  return types[category] || 'info'
}

const getCategoryName = (category) => {
  const names = {
    'missing': '药片缺失',
    'broken': '药片破损',
    'contamination': '药片污染',
    'expired': '药片过期',
    'wrong_type': '药片错放',
    'low_confidence': '低置信度',
    'quality': '质量问题',
    'other': '其他',
    'good': '正常'
  }
  return names[category] || category
}

const getConfidenceColor = (confidence) => {
  if (confidence >= 0.8) return '#67c23a'
  if (confidence >= 0.5) return '#e6a23c'
  return '#f56c6c'
}

const loadAlerts = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams({
      page: currentPage.value,
      page_size: pageSize.value
    })
    if (filterLevel.value) {
      params.append('level', filterLevel.value)
    }
    const res = await request.get(`/alerts/list?${params}`)
    if (res.code === 200) {
      alerts.value = res.data.alerts
      total.value = res.data.total
    }
  } catch (e) {
    console.error('加载预警列表失败:', e)
    alerts.value = []
  }
  loading.value = false
  await loadStatistics()
}

const loadUnreadCount = async () => {
  try {
    const res = await request.get('/alerts/unread-count')
    if (res.code === 200) {
      unreadCount.value = res.data.unread_count
    }
  } catch (e) {
    console.error('获取未读数量失败:', e)
  }
}

const loadStatistics = async () => {
  try {
    const params = new URLSearchParams()
    if (filterLevel.value) {
      params.append('level', filterLevel.value)
    }
    const res = await request.get(`/alerts/statistics?${params}`)
    if (res.code === 200) {
      categoryStats.value = res.data.category_stats || {}
      const levelStats = res.data.level_stats || {}
      highCount.value = levelStats['high'] || 0
      mediumCount.value = levelStats['mid'] || 0
      lowCount.value = levelStats['low'] || 0
      totalCount.value = res.data.total_count || highCount.value + mediumCount.value + lowCount.value
    }
  } catch (e) {
    console.error('获取统计信息失败:', e)
  }
}

const markRead = async (alertId) => {
  try {
    const res = await request.post(`/alerts/mark-read/${alertId}`)
    if (res.code === 200) {
      const alert = alerts.value.find(a => a.id === alertId)
      if (alert) alert.is_read = 1
      loadUnreadCount()
      ElMessage.success('已标记为已读')
    }
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const markAllRead = async () => {
  try {
    const res = await request.post('/alerts/mark-all-read')
    if (res.code === 200) {
      alerts.value.forEach(a => a.is_read = 1)
      unreadCount.value = 0
      ElMessage.success(res.message)
    }
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const deleteAlert = async (alertId) => {
  try {
    await ElMessageBox.confirm('确定要删除这条预警吗？', '确认删除', {
      type: 'warning'
    })
    const res = await request.delete(`/alerts/${alertId}`)
    if (res.code === 200) {
      alerts.value = alerts.value.filter(a => a.id !== alertId)
      loadUnreadCount()
      loadStatistics()
      ElMessage.success('删除成功')
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const batchDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedAlerts.value.length} 条预警吗？`, 
      '批量删除确认', 
      { type: 'warning' }
    )
    const ids = selectedAlerts.value.map(a => a.id)
    const res = await request.delete('/alerts/batch-delete', { data: { ids } })
    if (res.code === 200) {
      alerts.value = alerts.value.filter(a => !ids.includes(a.id))
      selectedAlerts.value = []
      loadUnreadCount()
      loadStatistics()
      ElMessage.success(res.message)
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSelectionChange = (selection) => {
  selectedAlerts.value = selection
}

const handleSizeChange = (size) => {
  pageSize.value = size
  currentPage.value = 1
  loadAlerts()
}

const handleCurrentChange = (page) => {
  currentPage.value = page
  loadAlerts()
}

const viewDetail = (row) => {
  selectedAlert.value = row
  showDetail.value = true
  if (!row.is_read) {
    markRead(row.id)
  }
}

onMounted(() => {
  loadAlerts()
  loadUnreadCount()
  loadStatistics()
  refreshTimer = setInterval(() => {
    loadUnreadCount()
  }, 10000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
})
</script>

<style scoped>
.alerts-page {
  padding: 0;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 20px;
}

.stat-card .stat-icon {
  margin-right: 16px;
}

.stat-card.total .stat-icon { color: #409eff; }
.stat-card.high .stat-icon { color: #f56c6c; }
.stat-card.medium .stat-icon { color: #e6a23c; }
.stat-card.low .stat-icon { color: #67c23a; }

.stat-info .stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #333;
}

.stat-info .stat-label {
  font-size: 14px;
  color: #999;
  margin-top: 4px;
}

.category-row {
  margin-bottom: 20px;
}

.card-title {
  font-weight: 600;
}

.category-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.category-tag {
  margin-bottom: 8px;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title {
  font-size: 18px;
  font-weight: 600;
}

.badge {
  margin-left: 8px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.level-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.content-cell .unread {
  font-weight: 500;
}

.pagination-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>