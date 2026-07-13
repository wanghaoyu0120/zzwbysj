<template>
  <!-- 数据仪表盘首页 - ECharts可视化图表 -->
  <div class="dashboard">
    <!-- 操作栏 -->
    <div class="dashboard-toolbar">
      <span class="toolbar-title">系统概览</span>
      <el-button type="primary" :icon="Refresh" @click="fetchDashboard" :loading="refreshing" text>
        刷新数据
      </el-button>
    </div>

    <!-- 顶部8个数据卡片 -->
    <el-row :gutter="16" class="card-row">
      <el-col :xs="12" :sm="8" :md="6" :lg="3" v-for="card in cardList" :key="card.key">
        <div class="stat-card" :style="{ borderTop: `3px solid ${card.color}` }">
            <div class="card-icon" :style="{ color: card.color }">
              <el-icon :size="28"><component :is="card.icon" /></el-icon>
            </div>
            <div class="card-info">
              <div class="card-value">
                {{ dashboardData.cards?.[card.key] ?? 0 }}<span v-if="card.suffix" class="card-suffix">{{ card.suffix }}</span>
              </div>
              <div class="card-label">{{ card.label }}</div>
            </div>
          </div>
      </el-col>
    </el-row>

    <!-- 中间图表区域：折线图 + 饼图 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :xs="24" :md="16">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="chart-header">
              <span class="chart-title">近7日使用趋势</span>
            </div>
          </template>
          <div ref="lineChartRef" class="chart-box"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="8">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="chart-header">
              <span class="chart-title">检测类别占比</span>
            </div>
          </template>
          <div ref="pieChartRef" class="chart-box"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 底部最近检测记录 -->
    <el-card shadow="hover" class="recent-card">
      <template #header>
        <div class="recent-header">
          <span class="chart-title">最近检测记录</span>
          <el-button type="primary" text @click="$router.push('/history')">
            查看全部 <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </template>

      <el-row :gutter="16" v-if="dashboardData.recent_records?.length">
        <el-col :xs="12" :sm="8" :md="6" v-for="record in dashboardData.recent_records" :key="record.id + record.type">
          <div class="record-item">
            <el-image
              v-if="record.type === '图片检测'"
              :src="record.result_url"
              fit="cover"
              class="record-img"
              :preview-src-list="[record.result_url]"
            >
              <template #error>
                <div class="img-placeholder">
                  <el-icon :size="32"><Picture /></el-icon>
                </div>
              </template>
            </el-image>
            <div v-else class="video-wrapper" @click="playVideo(record)">
              <video :src="record.result_url" class="record-video" poster="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 150'%3E%3Crect fill='%23333' width='200' height='150'/%3E%3Ccircle cx='100' cy='75' r='30' fill='none' stroke='%23666' stroke-width='2'/%3E%3Cpolygon points='90,65 90,85 110,75' fill='%23666'/%3E%3C/svg%3E">
                <source :src="record.result_url" type="video/mp4">
              </video>
              <div class="video-overlay">
                <el-icon :size="32"><VideoCamera /></el-icon>
                <span>点击播放</span>
              </div>
            </div>
            <div class="record-info">
              <el-tag size="small" :type="record.type === '图片检测' ? 'primary' : 'success'">
                {{ record.type }}
              </el-tag>
              <div class="record-content">{{ record.content || '暂无详情' }}</div>
              <div class="record-time">{{ record.time }}</div>
            </div>
          </div>
        </el-col>
      </el-row>
      <el-empty v-else description="暂无检测记录，快去目标检测中心试试吧" :image-size="100" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { Refresh } from '@element-plus/icons-vue'
import request from '../api/request'

// 数据卡片配置
const cardList = ref([
  { key: 'my_login_count', label: '登录次数', icon: 'Key', color: '#67c23a' },
  { key: 'total_chats', label: 'AI提问数', icon: 'ChatDotRound', color: '#722ed1' },
  { key: 'total_img_detect', label: '图片检测', icon: 'Picture', color: '#f56c6c' },
  { key: 'total_video_detect', label: '视频检测', icon: 'VideoCamera', color: '#409eff' },
  { key: 'total_detect', label: '累计检测', icon: 'Target', color: '#e6a23c' },
  { key: 'avg_confidence', label: '平均置信度', icon: 'TrendCharts', color: '#67c23a', suffix: '%' },
  { key: 'total_alerts', label: '预警总数', icon: 'Bell', color: '#f56c6c' },
  { key: 'unread_alerts', label: '未读预警', icon: 'Bell', color: '#e6a23c' }
])

// 管理员数据卡片配置
const adminCardList = [
  { key: 'total_users', label: '总用户数', icon: 'Users', color: '#67c23a' },
  { key: 'online_users', label: '在线用户', icon: 'Monitor', color: '#409eff' },
  { key: 'total_chats', label: 'AI提问数', icon: 'ChatDotRound', color: '#722ed1' },
  { key: 'total_img_detect', label: '图片检测', icon: 'Picture', color: '#f56c6c' },
  { key: 'total_video_detect', label: '视频检测', icon: 'VideoCamera', color: '#409eff' },
  { key: 'total_detect', label: '累计检测', icon: 'Target', color: '#e6a23c' },
  { key: 'avg_confidence', label: '平均置信度', icon: 'TrendCharts', color: '#67c23a', suffix: '%' },
  { key: 'total_alerts', label: '预警总数', icon: 'Bell', color: '#f56c6c' }
]

// 仪表盘数据
const dashboardData = reactive({
  cards: {},
  trend: { dates: [], chat_counts: [], detect_counts: [] },
  pie: [],
  recent_records: []
})

const refreshing = ref(false)

// 图表DOM引用
const lineChartRef = ref(null)
const pieChartRef = ref(null)
let lineChart = null
let pieChart = null
let timer = null

// 播放视频
const playVideo = (record) => {
  const video = document.querySelector(`video[src="${record.result_url}"]`)
  if (video) {
    video.play().catch(e => {
      console.error('播放视频失败:', e)
    })
  }
}

// 获取仪表盘数据
const fetchDashboard = async () => {
  refreshing.value = true
  try {
    const res = await request.get('/dashboard')
    if (res.code === 200) {
      Object.assign(dashboardData, res.data)
      if (res.data.is_admin) {
        cardList.value = [...adminCardList]
      } else {
        cardList.value = [
          { key: 'my_login_count', label: '登录次数', icon: 'Key', color: '#67c23a' },
          { key: 'total_chats', label: 'AI提问数', icon: 'ChatDotRound', color: '#722ed1' },
          { key: 'total_img_detect', label: '图片检测', icon: 'Picture', color: '#f56c6c' },
          { key: 'total_video_detect', label: '视频检测', icon: 'VideoCamera', color: '#409eff' },
          { key: 'total_detect', label: '累计检测', icon: 'Target', color: '#e6a23c' },
          { key: 'avg_confidence', label: '平均置信度', icon: 'TrendCharts', color: '#67c23a', suffix: '%' },
          { key: 'total_alerts', label: '预警总数', icon: 'Bell', color: '#f56c6c' },
          { key: 'unread_alerts', label: '未读预警', icon: 'Bell', color: '#e6a23c' }
        ]
      }
      await nextTick()
      renderLineChart()
      renderPieChart()
    }
  } catch (e) {
    console.error('获取仪表盘数据失败', e)
  } finally {
    refreshing.value = false
  }
}

// 渲染折线图
const renderLineChart = () => {
  if (!lineChartRef.value) return
  if (!lineChart) {
    lineChart = echarts.init(lineChartRef.value)
  }
  const trend = dashboardData.trend
  lineChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['AI问答', '目标检测'], top: 0 },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: {
      type: 'category',
      data: trend.dates,
      axisLabel: { formatter: val => val.slice(5) }
    },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: 'AI问答',
        type: 'line',
        data: trend.chat_counts,
        smooth: true,
        itemStyle: { color: '#e6a23c' },
        areaStyle: { color: 'rgba(230,162,60,0.15)' }
      },
      {
        name: '目标检测',
        type: 'line',
        data: trend.detect_counts,
        smooth: true,
        itemStyle: { color: '#409eff' },
        areaStyle: { color: 'rgba(64,158,255,0.15)' }
      }
    ]
  })
}

// 渲染饼图
const renderPieChart = () => {
  if (!pieChartRef.value) return
  if (!pieChart) {
    pieChart = echarts.init(pieChartRef.value)
  }
  const pieData = dashboardData.pie
  pieChart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { orient: 'horizontal', bottom: 0, type: 'scroll' },
    color: ['#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#909399', '#9b59b6', '#00d2ff', '#ff6b6b'],
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      data: pieData.length > 0 ? pieData : [{ name: '暂无数据', value: 1, itemStyle: { color: '#ddd' } }]
    }]
  })
}

// 窗口resize时重新调整图表大小
const handleResize = () => {
  lineChart?.resize()
  pieChart?.resize()
}

onMounted(() => {
  fetchDashboard()
  // 每60秒自动刷新数据
  timer = setInterval(fetchDashboard, 60000)
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  clearInterval(timer)
  window.removeEventListener('resize', handleResize)
  lineChart?.dispose()
  pieChart?.dispose()
})
</script>

<style scoped>
.dashboard {
  min-height: 100%;
}

.dashboard-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.toolbar-title {
  font-size: 18px;
  font-weight: 700;
  color: #303133;
}

/* 数据卡片 */
.card-row {
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: box-shadow 0.3s, transform 0.2s;
  cursor: default;
}
.stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-2px);
}
.card-icon {
  flex-shrink: 0;
}
.card-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
  display: flex;
  align-items: baseline;
}
.card-suffix {
  font-size: 16px;
  font-weight: 500;
  color: #909399;
  margin-left: 4px;
}
.card-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

/* 图表区域 */
.chart-row {
  margin-bottom: 16px;
}
.chart-card {
  border-radius: 8px;
}
.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.chart-box {
  height: 320px;
  width: 100%;
}

/* 最近记录 */
.recent-card {
  border-radius: 8px;
}
.recent-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.record-item {
  background: #fafafa;
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 12px;
  transition: box-shadow 0.3s;
}
.record-item:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}
.record-img {
  width: 100%;
  height: 140px;
}
.img-placeholder {
  width: 100%;
  height: 140px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  color: #c0c4cc;
}
.video-wrapper {
  width: 100%;
  height: 140px;
  position: relative;
  cursor: pointer;
  background: #f5f7fa;
  overflow: hidden;
}
.record-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.video-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.4);
  color: #fff;
  gap: 8px;
  font-size: 13px;
  transition: opacity 0.3s;
}
.video-wrapper:hover .video-overlay {
  opacity: 0.8;
}
.record-info {
  padding: 10px 12px;
}
.record-content {
  font-size: 13px;
  color: #606266;
  margin-top: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.record-time {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 4px;
}
</style>
