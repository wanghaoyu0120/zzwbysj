<template>
  <div class="ai-analyze-page">
    <el-card class="filter-card">
      <div class="filter-bar">
        <div class="filter-group">
          <span class="filter-label">检测类型</span>
          <el-select v-model="filterType" class="filter-select" placeholder="全部" @change="onFilterChange">
            <el-option label="全部" value="all" />
            <el-option label="图片检测" value="image" />
            <el-option label="视频检测" value="video" />
          </el-select>
        </div>
        <div class="filter-group">
          <span class="filter-label">日期范围</span>
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            class="filter-date"
            value-format="YYYY-MM-DD"
            @change="onFilterChange"
          />
        </div>
        <div class="filter-actions">
          <el-button type="primary" @click="loadAnalysis" :loading="loading">
            <el-icon><Refresh /></el-icon>
            刷新分析
          </el-button>
          <el-button type="success" @click="runAIAnalysis" :loading="analyzing">
            <el-icon><MagicStick /></el-icon>
            AI深度分析
          </el-button>
        </div>
      </div>
    </el-card>

    <div class="kpi-grid">
      <el-card class="kpi-card">
        <div class="kpi-icon-wrapper kpi-blue">
          <el-icon class="kpi-icon"><Search /></el-icon>
        </div>
        <div class="kpi-content">
          <div class="kpi-value">{{ stats.totalDetections }}</div>
          <div class="kpi-label">检测目标总数</div>
        </div>
      </el-card>
      <el-card class="kpi-card">
        <div class="kpi-icon-wrapper kpi-green">
          <el-icon class="kpi-icon"><TrendCharts /></el-icon>
        </div>
        <div class="kpi-content">
          <div class="kpi-value">{{ (stats.avgConfidence * 100).toFixed(1) }}%</div>
          <div class="kpi-label">平均置信度</div>
        </div>
      </el-card>
      <el-card class="kpi-card">
        <div class="kpi-icon-wrapper kpi-purple">
          <el-icon class="kpi-icon"><FolderOpened /></el-icon>
        </div>
        <div class="kpi-content">
          <div class="kpi-value">{{ stats.classCount }}</div>
          <div class="kpi-label">检测类别数</div>
        </div>
      </el-card>
      <el-card class="kpi-card">
        <div class="kpi-icon-wrapper kpi-orange">
          <el-icon class="kpi-icon"><Warning /></el-icon>
        </div>
        <div class="kpi-content">
          <div class="kpi-value">{{ stats.alertCount }}</div>
          <div class="kpi-label">预警数量</div>
        </div>
      </el-card>
    </div>

    <div class="chart-grid">
      <el-card class="chart-card">
        <template #header>
          <span class="chart-title">
            <el-icon><PieChart /></el-icon>
            类别分布
          </span>
        </template>
        <div ref="classPieChart" class="chart-container"></div>
      </el-card>
      <el-card class="chart-card">
        <template #header>
          <span class="chart-title">
            <el-icon><Histogram /></el-icon>
            置信度分布
          </span>
        </template>
        <div ref="confidenceBarChart" class="chart-container"></div>
      </el-card>
    </div>

    <div class="analysis-section">
      <el-card class="analysis-card">
        <template #header>
          <div class="analysis-header">
            <span class="analysis-title">
              <el-icon><Cpu /></el-icon>
              AI智能分析报告
            </span>
            <span v-if="aiResult" :class="['risk-badge', aiResult.risk_assessment?.risk_level]">
              {{ riskLevelText(aiResult.risk_assessment?.risk_level) }}
            </span>
          </div>
        </template>

        <div v-if="analyzing" class="loading-overlay">
          <el-icon class="loading-icon" :size="48" color="#409eff"><Loading /></el-icon>
          <p class="loading-text">AI正在深度分析中...</p>
          <p class="loading-sub">正在结合检测数据、目标类别、置信度等多维度信息生成专业分析报告</p>
        </div>

        <div v-else-if="aiResult" class="analysis-content">
          <el-collapse v-model="activeAnalysisTab">
            <el-collapse-item name="summary">
              <template #title>
                <el-icon><InfoFilled /></el-icon>
                总体概述
              </template>
              <div class="summary-section">
                <div class="summary-row">
                  <div class="summary-item">
                    <span class="summary-label">检测目标总数</span>
                    <span class="summary-value">{{ aiResult.summary?.total_detections || 0 }}</span>
                  </div>
                  <div class="summary-item">
                    <span class="summary-label">类别数量</span>
                    <span class="summary-value">{{ aiResult.summary?.class_count || 0 }}</span>
                  </div>
                  <div class="summary-item">
                    <span class="summary-label">平均置信度</span>
                    <span class="summary-value">{{ (stats.avgConfidence * 100).toFixed(1) }}%</span>
                  </div>
                </div>
                <div class="scene-box">
                  <div class="scene-title">{{ aiResult.summary?.scene || '未知场景' }}</div>
                  <div class="scene-detail">{{ aiResult.summary?.scene_detail || '' }}</div>
                </div>
              </div>
            </el-collapse-item>

            <el-collapse-item name="risk">
              <template #title>
                <el-icon><DataBoard /></el-icon>
                风险评估
              </template>
              <div class="risk-section">
                <div class="risk-main">
                  <div :class="['risk-circle', aiResult.risk_assessment?.risk_level]">
                    <span class="risk-level">{{ riskLevelText(aiResult.risk_assessment?.risk_level) }}</span>
                  </div>
                  <div class="risk-stats">
                    <div class="risk-stat">
                      <el-tag type="success">高置信度</el-tag>
                      <span class="risk-num">{{ aiResult.risk_assessment?.high_conf_count || 0 }}</span>
                    </div>
                    <div class="risk-stat">
                      <el-tag type="warning">中置信度</el-tag>
                      <span class="risk-num">{{ aiResult.risk_assessment?.mid_conf_count || 0 }}</span>
                    </div>
                    <div class="risk-stat">
                      <el-tag type="danger">低置信度</el-tag>
                      <span class="risk-num">{{ aiResult.risk_assessment?.low_conf_count || 0 }}</span>
                    </div>
                  </div>
                </div>
                <div ref="confidencePieChart" class="mini-chart"></div>
              </div>
            </el-collapse-item>

            <el-collapse-item name="distribution">
              <template #title>
                <el-icon><Grid /></el-icon>
                类别分析
              </template>
              <div class="distribution-section">
                <el-table :data="aiResult.class_distribution || []" style="width: 100%">
                  <el-table-column prop="name" label="类别名称" />
                  <el-table-column prop="count" label="检测数量" />
                  <el-table-column label="占比">
                    <template #default="{ row }">
                      <div class="progress-cell">
                        <el-progress :percentage="getClassPercentage(row.count)" :stroke-width="12" :show-text="false" />
                        <span class="count-text">{{ getClassPercentage(row.count).toFixed(2) }}%</span>
                      </div>
                    </template>
                  </el-table-column>
                  <el-table-column prop="level" label="重要程度">
                    <template #default="{ row }">
                      <el-tag :type="levelTagType(row.level)">{{ levelText(row.level) }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="desc" label="描述" />
                </el-table>
              </div>
            </el-collapse-item>

            <el-collapse-item name="anomalies">
              <template #title>
                <el-icon><Warning /></el-icon>
                异常检测
              </template>
              <div class="anomalies-section">
                <el-alert
                  v-for="(anomaly, idx) in aiResult.anomalies || []"
                  :key="idx"
                  :title="anomaly"
                  :type="getAnomalyType(anomaly)"
                  show-icon
                  :closable="false"
                  style="margin-bottom: 8px;"
                />
              </div>
            </el-collapse-item>

            <el-collapse-item name="recommendations">
              <template #title>
                <el-icon><Lightning /></el-icon>
                智能建议
              </template>
              <div class="recommendations-section">
                <div
                  v-for="(rec, idx) in aiResult.recommendations || []"
                  :key="idx"
                  class="recommendation-item"
                >
                  <span class="rec-num">{{ idx + 1 }}</span>
                  <span class="rec-text">{{ rec }}</span>
                </div>
              </div>
            </el-collapse-item>
          </el-collapse>
        </div>

        <el-empty v-else description="点击「AI深度分析」按钮生成分析报告" :image-size="80" />
      </el-card>
    </div>
  </div>
</template>

<script setup>import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue';
import { ElMessage } from 'element-plus';
import { Refresh, Search, TrendCharts, FolderOpened, Warning, PieChart, Histogram, Cpu, Loading, InfoFilled, DataBoard, Grid, Lightning, MagicStick } from '@element-plus/icons-vue';
import * as echarts from 'echarts';
import request from '../api/request';
const filterType = ref('all');
const dateRange = ref([]);
const loading = ref(false);
const analyzing = ref(false);
const activeAnalysisTab = ref(['summary', 'risk', 'distribution', 'anomalies', 'recommendations']);
const stats = reactive({
 totalDetections: 0,
 avgConfidence: 0,
 classCount: 0,
 alertCount: 0
});
const aiResult = ref(null);
const classPieChart = ref(null);
const confidenceBarChart = ref(null);
const confidencePieChart = ref(null);
let pieChartInstance = null;
let barChartInstance = null;
let pieConfChartInstance = null;
const loadAnalysis = async () => {
 loading.value = true;
 try {
 const statsData = await loadDetectionStats();
 await renderCharts(statsData);
 ElMessage.success('数据刷新成功');
 }
 catch (e) {
 console.error('加载分析数据失败', e);
 ElMessage.error('加载失败');
 }
 finally {
 loading.value = false;
 }
};
const onFilterChange = async () => {
 await loadAnalysis();
};

const loadDetectionStats = async () => {
 const requests = [];
 const dateRangeVal = dateRange.value || [];
 const startDate = dateRangeVal[0] || null;
 const endDate = dateRangeVal[1] || null;
 
 let imgUrl = '/history/img?page=1&limit=100';
 let videoUrl = '/history/video?page=1&limit=100';
 
 if (startDate) {
 imgUrl += `&start_date=${startDate}`;
 videoUrl += `&start_date=${startDate}`;
 }
 if (endDate) {
 imgUrl += `&end_date=${endDate}`;
 videoUrl += `&end_date=${endDate}`;
 }
 
 if (filterType.value === 'all' || filterType.value === 'image') {
 requests.push(request.get(imgUrl));
 } else {
 requests.push(Promise.resolve({ code: 200, data: { records: [] } }));
 }
 
 if (filterType.value === 'all' || filterType.value === 'video') {
 requests.push(request.get(videoUrl));
 } else {
 requests.push(Promise.resolve({ code: 200, data: { records: [] } }));
 }
 
 requests.push(request.get('/alerts/statistics'));
 
 const [imgRes, videoRes, alertRes] = await Promise.all(requests);
 const classCounts = {};
 const confidenceList = [];
 let totalDetections = 0;
 if (imgRes.code === 200 && imgRes.data.records) {
 for (const record of imgRes.data.records) {
 try {
 const detections = record.detections || [];
 for (const item of detections) {
 const cls = item.class || item.name || '目标';
 classCounts[cls] = (classCounts[cls] || 0) + 1;
 confidenceList.push(item.confidence || item.conf || 0);
 totalDetections++;
 }
 }
 catch (e) {
 console.error('解析检测记录失败:', e);
 }
 }
 }
 if (videoRes.code === 200 && videoRes.data.records) {
 for (const record of videoRes.data.records) {
 try {
 const detectionsData = record.detections || {};
 let detections = [];
 if (Array.isArray(detectionsData)) {
 detections = detectionsData;
 } else if (detectionsData.detections_list && Array.isArray(detectionsData.detections_list)) {
 detections = detectionsData.detections_list;
 } else if (detectionsData.total !== undefined && detectionsData.class_count) {
 for (const [cls, count] of Object.entries(detectionsData.class_count)) {
 classCounts[cls] = (classCounts[cls] || 0) + count;
 totalDetections += count;
 const avgConf = detectionsData.avg_confidence || 0.5;
 for (let i = 0; i < count; i++) {
 confidenceList.push(avgConf);
 }
 }
 continue;
 }
 for (const item of detections) {
 const cls = item.class || item.name || '目标';
 classCounts[cls] = (classCounts[cls] || 0) + 1;
 confidenceList.push(item.confidence || item.conf || 0);
 totalDetections++;
 }
 }
 catch (e) {
 console.error('解析视频检测记录失败:', e);
 }
 }
 }
 stats.totalDetections = totalDetections;
 stats.classCount = Object.keys(classCounts).length;
 stats.avgConfidence = confidenceList.length > 0
          ? confidenceList.reduce((a, b) => a + b, 0) / confidenceList.length
          : 0;
 stats.alertCount = alertRes.code === 200 ? Object.values(alertRes.data?.level_stats || {}).reduce((a, b) => a + b, 0) : 0;
 return { classCounts, confidenceList };
};
const renderCharts = async (statsData) => {
 await nextTick();
 const { classCounts, confidenceList } = statsData || await loadDetectionStats();
 if (classPieChart.value) {
 if (pieChartInstance)
 pieChartInstance.dispose();
 pieChartInstance = echarts.init(classPieChart.value);
 const pieData = Object.entries(classCounts).map(([name, value]) => ({ name, value }));
 pieChartInstance.setOption({
 tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
 legend: { bottom: 0, orient: 'horizontal' },
 series: [{
 type: 'pie',
 radius: ['40%', '70%'],
 center: ['50%', '40%'],
 avoidLabelOverlap: true,
 itemStyle: { borderRadius: 8, borderColor: '#fff', borderWidth: 2 },
 label: { show: true, formatter: '{b}\n{c}' },
 data: pieData.length > 0 ? pieData : [{ name: '暂无数据', value: 1 }]
 }]
 });
 }
 if (confidenceBarChart.value) {
 if (barChartInstance)
 barChartInstance.dispose();
 barChartInstance = echarts.init(confidenceBarChart.value);
 const highConf = confidenceList.filter(c => c >= 0.7).length;
 const midConf = confidenceList.filter(c => c >= 0.4 && c < 0.7).length;
 const lowConf = confidenceList.filter(c => c < 0.4).length;
 barChartInstance.setOption({
 tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
 grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
 xAxis: { type: 'category', data: ['高置信度(≥70%)', '中置信度(40%-70%)', '低置信度(<40%)'] },
 yAxis: { type: 'value' },
 series: [{
 type: 'bar',
 data: [
 { value: highConf, itemStyle: { color: '#67c23a' } },
 { value: midConf, itemStyle: { color: '#e6a23c' } },
 { value: lowConf, itemStyle: { color: '#f56c6c' } }
 ],
 barWidth: '50%',
 borderRadius: [6, 6, 0, 0]
 }]
 });
 }
 if (confidencePieChart.value && aiResult.value) {
 if (pieConfChartInstance)
 pieConfChartInstance.dispose();
 pieConfChartInstance = echarts.init(confidencePieChart.value);
 const dist = aiResult.value.risk_assessment?.confidence_distribution || { high: 0, medium: 0, low: 0 };
 pieConfChartInstance.setOption({
 tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
 series: [{
 type: 'pie',
 radius: '70%',
 center: ['50%', '50%'],
 data: [
 { name: '高置信度', value: dist.high, itemStyle: { color: '#67c23a' } },
 { name: '中置信度', value: dist.medium, itemStyle: { color: '#e6a23c' } },
 { name: '低置信度', value: dist.low, itemStyle: { color: '#f56c6c' } }
 ],
 label: { show: false }
 }]
 });
 }
};
const runAIAnalysis = async () => {
 analyzing.value = true;
 aiResult.value = null;
 try {
 const { classCounts, confidenceList } = await loadDetectionStats();
 const response = await fetch('/api/detect/ai-analyze', {
 method: 'POST',
 headers: { 'Content-Type': 'application/json' },
 credentials: 'include',
 body: JSON.stringify({
 detection_data: {
 type: 'all',
 classes: Object.keys(classCounts),
 counts: classCounts,
 confidences: confidenceList,
 total: stats.totalDetections,
 avg_confidence: stats.avgConfidence
 }
 })
 });
 if (!response.ok)
 throw new Error('分析请求失败');
 const data = await response.json();
 if (data.code !== 200) {
 ElMessage.error(data.error || '分析失败');
 return;
 }
 aiResult.value = data.data?.analysis;
 if (data.data?.demo_mode) {
 ElMessage.info('当前为演示模式，配置真实API Key可获得更深入分析');
 }
 else {
 ElMessage.success('AI分析完成');
 }
 await nextTick();
 await renderCharts();
 }
 catch (e) {
 console.error('AI分析失败', e);
 ElMessage.error('AI分析失败：' + e.message);
 }
 finally {
 analyzing.value = false;
 }
};
const riskLevelText = (level) => {
 const map = { high: '高风险', medium: '中风险', low: '低风险' };
 return map[level] || '未知';
};
const levelTagType = (level) => {
 const map = { high: 'danger', medium: 'warning', low: 'success' };
 return map[level] || 'info';
};
const levelText = (level) => {
 const map = { high: '高频', medium: '中频', low: '低频' };
 return map[level] || '未知';
};
const getAnomalyType = (anomaly) => {
 if (anomaly.includes('破损') || anomaly.includes('污染') || anomaly.includes('缺失')) {
 return 'error';
 }
 if (anomaly.includes('异常') || anomaly.includes('低置信')) {
 return 'warning';
 }
 return 'info';
};
const getClassPercentage = (count) => {
 const total = aiResult.value?.summary?.total_detections || 0;
 if (total === 0)
 return 0;
 return Math.min(100, (count / total) * 100);
};
const handleResize = () => {
 pieChartInstance?.resize();
 barChartInstance?.resize();
 pieConfChartInstance?.resize();
};
onMounted(() => {
 loadAnalysis();
 window.addEventListener('resize', handleResize);
});
onUnmounted(() => {
 window.removeEventListener('resize', handleResize);
 pieChartInstance?.dispose();
 barChartInstance?.dispose();
 pieConfChartInstance?.dispose();
});
</script>

<style scoped>
.ai-analyze-page {
  padding: 0;
}

.filter-card {
  margin-bottom: 20px;
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-size: 14px;
  color: #606266;
}

.filter-select {
  width: 140px;
}

.filter-date {
  width: 300px;
}

.filter-actions {
  display: flex;
  gap: 10px;
  margin-left: auto;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.kpi-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-radius: 12px;
}

.kpi-icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.kpi-blue { background: linear-gradient(135deg, #e6f7ff 0%, #b3d9ff 100%); }
.kpi-green { background: linear-gradient(135deg, #f6ffed 0%, #d9f7be 100%); }
.kpi-purple { background: linear-gradient(135deg, #f9f0ff 0%, #e9d5ff 100%); }
.kpi-orange { background: linear-gradient(135deg, #fff7e6 0%, #ffe5b4 100%); }

.kpi-icon {
  font-size: 28px;
  color: #409eff;
}

.kpi-blue .kpi-icon { color: #409eff; }
.kpi-green .kpi-icon { color: #67c23a; }
.kpi-purple .kpi-icon { color: #9b59b6; }
.kpi-orange .kpi-icon { color: #e67e22; }

.kpi-content {
  flex: 1;
}

.kpi-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.kpi-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.chart-card {
  height: 350px;
}

.chart-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.chart-container {
  width: 100%;
  height: calc(100% - 50px);
}

.analysis-section {
  margin-bottom: 20px;
}

.analysis-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.analysis-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.risk-badge {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
}

.risk-badge.high { background: #fef0f0; color: #f56c6c; }
.risk-badge.medium { background: #fdf6ec; color: #e6a23c; }
.risk-badge.low { background: #f0f9eb; color: #67c23a; }

.loading-overlay {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 0;
}

.loading-icon {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.loading-text {
  margin-top: 16px;
  font-size: 16px;
  color: #606266;
}

.loading-sub {
  margin-top: 8px;
  font-size: 13px;
  color: #909399;
}

.summary-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 20px;
}

.summary-item {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  text-align: center;
}

.summary-label {
  font-size: 13px;
  color: #909399;
  display: block;
}

.summary-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
  margin-top: 8px;
}

.scene-box {
  background: linear-gradient(135deg, #ecf5ff 0%, #f0f5ff 100%);
  padding: 20px;
  border-radius: 12px;
  border-left: 4px solid #409eff;
}

.scene-title {
  font-size: 16px;
  font-weight: 600;
  color: #409eff;
  margin-bottom: 8px;
}

.scene-detail {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}

.risk-section {
  display: flex;
  gap: 30px;
}

.risk-main {
  flex: 1;
}

.risk-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
}

.risk-circle.high { background: linear-gradient(135deg, #fef0f0 0%, #fde2e2 100%); }
.risk-circle.medium { background: linear-gradient(135deg, #fdf6ec 0%, #faecd8 100%); }
.risk-circle.low { background: linear-gradient(135deg, #f0f9eb 0%, #e1f3d8 100%); }

.risk-level {
  font-size: 18px;
  font-weight: 700;
}

.risk-circle.high .risk-level { color: #f56c6c; }
.risk-circle.medium .risk-level { color: #e6a23c; }
.risk-circle.low .risk-level { color: #67c23a; }

.risk-stats {
  display: flex;
  gap: 20px;
}

.risk-stat {
  display: flex;
  align-items: center;
  gap: 8px;
}

.risk-num {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
}

.mini-chart {
  width: 200px;
  height: 150px;
}

.distribution-section {
  .el-table {
    --el-table-row-hover-bg-color: #fafafa;
  }
}

.progress-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-cell .el-progress {
  flex: 1;
}

.count-text {
  font-weight: 600;
  color: #303133;
  min-width: 60px;
  text-align: right;
}

.anomalies-section {
  .el-alert {
    border-radius: 8px;
  }
}

.recommendations-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.recommendation-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  background: #f5f7fa;
  padding: 14px 16px;
  border-radius: 8px;
}

.rec-num {
  width: 24px;
  height: 24px;
  background: #409eff;
  color: #fff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.rec-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}

@media (max-width: 1200px) {
  .kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .chart-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .kpi-grid {
    grid-template-columns: 1fr;
  }
  .filter-bar {
    flex-direction: column;
    align-items: stretch;
  }
  .filter-actions {
    margin-left: 0;
    justify-content: flex-end;
  }
  .risk-section {
    flex-direction: column;
  }
}
</style>
