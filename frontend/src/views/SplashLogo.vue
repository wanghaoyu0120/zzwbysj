<template>
  <!-- 品牌Logo展示页 - 图三风格：上下分屏+居中Logo+底部进度条 -->
  <div class="splash-logo-page">
    <!-- 上半部分：深色背景 + 金色Logo + 装饰 -->
    <div class="upper-section">
      <!-- 顶部细字 崩坏 -->
      <div class="series-mark">崩坏</div>

      <!-- 中心Logo -->
      <div class="logo-wrap">
        <!-- 外层装饰 - 珍珠串半圆 -->
        <svg class="pearl-arc" viewBox="0 0 400 100" preserveAspectRatio="none">
          <path d="M 50 80 Q 200 -20 350 80" stroke="#d4af37" stroke-width="1" fill="none" stroke-dasharray="2,4" />
        </svg>

        <!-- 八角星芒 -->
        <div class="star-burst">
          <div class="ray"></div>
          <div class="ray"></div>
          <div class="ray"></div>
          <div class="ray"></div>
        </div>

        <!-- 主标题 -->
        <h1 class="logo-title">毕业设计</h1>

        <!-- 副标题 - 平台名 -->
        <div class="logo-subtitle">智能交互平台</div>

        <!-- 装饰 - 金色天平 + 玫瑰 -->
        <div class="balance-deco">
          <div class="balance-arm"></div>
          <div class="balance-left-rose">🌹</div>
          <div class="balance-right-rose">🌹</div>
        </div>

        <!-- 银杏叶装饰 -->
        <div class="leaf leaf-1">✦</div>
        <div class="leaf leaf-2">✦</div>
        <div class="leaf leaf-3">✦</div>
        <div class="leaf leaf-4">✦</div>
      </div>
    </div>

    <!-- 下半部分：浅棕色渐变 + 剧情文案 + 进度条 -->
    <div class="lower-section">
      <div class="quote-text">
        无锡商业职业技术学院<br />组员：朱熙婕 ， 张语涵 ， 王浩宇
      </div>

      <!-- 进度条 -->
      <div class="progress-container">
        <div class="progress-label">
          <span>载入中</span>
          <span class="progress-percent">{{ progress }}%</span>
        </div>
        <el-slider
          v-model="sliderValue"
          :show-tooltip="false"
          :max="100"
          :step="1"
          :marks="marks"
          @input="onSliderInput"
          @change="onSliderChange"
          class="custom-slider"
        />
        <div class="progress-hint">
          <el-icon><Aim /></el-icon>
          拖动进度条到 100% 进入
        </div>
      </div>

      <!-- 跳过按钮 -->
      <div class="skip-text" @click="forceEnter">点击此处快速进入 →</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const progress = ref(0)
const sliderValue = ref(0)
const marks = { 100: '100%' }

let timer = null

// 自动进度增长（同时给用户拖动的能力）
const startAutoProgress = () => {
  timer = setInterval(() => {
    if (progress.value < 100) {
      progress.value += 1
      sliderValue.value = progress.value
    } else {
      clearInterval(timer)
      enterSystem()
    }
  }, 60) // 60ms*100 = 6秒自动走完
}

// 用户拖动进度条
const onSliderInput = (val) => {
  // 用户拖动时，暂停自动
  if (timer) { clearInterval(timer); timer = null }
  progress.value = val
}

const onSliderChange = (val) => {
  if (val >= 100) {
    progress.value = 100
    enterSystem()
  } else {
    // 用户松开但没拉满，恢复自动
    progress.value = val
    sliderValue.value = val
    startAutoProgress()
  }
}

const forceEnter = () => {
  if (timer) { clearInterval(timer); timer = null }
  progress.value = 100
  sliderValue.value = 100
  enterSystem()
}

const enterSystem = () => {
  if (timer) { clearInterval(timer); timer = null }
  ElMessage.success('欢迎进入智能交互平台')
  // 进入登录页
  setTimeout(() => router.push('/login'), 300)
}

onMounted(() => {
  startAutoProgress()
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.splash-logo-page {
  position: fixed;
  inset: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  z-index: 9998;
  background: #000;
}

/* 上半部分 - 深色背景 + 中心Logo */
.upper-section {
  flex: 1.2;
  background: linear-gradient(180deg, #000000 0%, #0a0612 100%);
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding-top: 30px;
}

.series-mark {
  position: absolute;
  top: 30px;
  left: 40px;
  color: #fff;
  font-size: 14px;
  letter-spacing: 4px;
  font-weight: 300;
  opacity: 0.8;
}

.logo-wrap {
  position: relative;
  text-align: center;
  width: 90%;
  max-width: 500px;
}

.pearl-arc {
  position: absolute;
  top: -30px;
  left: 0;
  width: 100%;
  height: 60px;
  opacity: 0.5;
}

/* 八角星芒 */
.star-burst {
  position: absolute;
  top: -10px;
  left: 50%;
  transform: translateX(-50%);
  width: 60px;
  height: 60px;
}
.star-burst .ray {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 30px;
  height: 1.5px;
  background: linear-gradient(90deg, #ffd700, transparent);
  transform-origin: 0 50%;
  animation: starRotate 4s linear infinite;
}
.star-burst .ray:nth-child(1) { transform: rotate(0deg); }
.star-burst .ray:nth-child(2) { transform: rotate(90deg); }
.star-burst .ray:nth-child(3) { transform: rotate(45deg); }
.star-burst .ray:nth-child(4) { transform: rotate(135deg); }
@keyframes starRotate {
  from { opacity: 0.6; }
  50% { opacity: 1; }
  to { opacity: 0.6; }
}

.logo-title {
  font-size: 56px;
  font-weight: 900;
  background: linear-gradient(180deg, #f4d03f 0%, #b8860b 50%, #8b6914 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  letter-spacing: 6px;
  margin: 0;
  padding: 0;
  text-shadow: 0 2px 8px rgba(255,215,0,0.3);
  position: relative;
  z-index: 2;
  font-family: 'Microsoft YaHei', 'PingFang SC', serif;
}
.logo-subtitle {
  font-size: 18px;
  color: #d4af37;
  letter-spacing: 8px;
  margin-top: 10px;
  font-weight: 300;
}

/* 装饰 - 天平 + 玫瑰 */
.balance-deco {
  position: relative;
  margin: 20px auto 0;
  width: 200px;
  height: 40px;
}
.balance-arm {
  position: absolute;
  top: 5px;
  left: 50%;
  transform: translateX(-50%);
  width: 140px;
  height: 2px;
  background: linear-gradient(90deg, transparent, #d4af37, transparent);
}
.balance-left-rose, .balance-right-rose {
  position: absolute;
  top: 0;
  font-size: 22px;
  filter: drop-shadow(0 0 6px rgba(255,215,0,0.6));
}
.balance-left-rose { left: 20px; }
.balance-right-rose { right: 20px; }

/* 银杏叶装饰 */
.leaf {
  position: absolute;
  color: #d4af37;
  font-size: 18px;
  opacity: 0.6;
  animation: leafFloat 3s ease-in-out infinite;
}
.leaf-1 { top: 10%; left: 20%; animation-delay: 0s; }
.leaf-2 { top: 30%; right: 15%; animation-delay: 0.5s; }
.leaf-3 { bottom: 20%; left: 15%; animation-delay: 1s; }
.leaf-4 { bottom: 30%; right: 20%; animation-delay: 1.5s; }
@keyframes leafFloat {
  0%, 100% { transform: translateY(0) rotate(0deg); opacity: 0.4; }
  50% { transform: translateY(-10px) rotate(15deg); opacity: 0.8; }
}

/* 下半部分 - 浅棕色 + 剧情 + 进度条 */
.lower-section {
  flex: 1;
  background: linear-gradient(180deg, #6b4e3d 0%, #8b6f5a 50%, #a08770 100%);
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  padding: 40px;
}

.quote-text {
  color: #fff;
  font-size: 16px;
  line-height: 2;
  text-align: center;
  letter-spacing: 1.5px;
  font-weight: 300;
  margin-top: 20px;
}

/* 进度条 */
.progress-container {
  width: 80%;
  max-width: 500px;
  margin: 0 auto;
}
.progress-label {
  display: flex;
  justify-content: space-between;
  color: #fff;
  font-size: 13px;
  margin-bottom: 6px;
  opacity: 0.85;
}
.progress-percent {
  font-weight: 600;
  color: #ffd700;
}

.custom-slider {
  width: 100%;
}
.custom-slider :deep(.el-slider__bar) {
  background: linear-gradient(90deg, #ffd700 0%, #f0c040 100%) !important;
  height: 4px;
}
.custom-slider :deep(.el-slider__runway) {
  background: rgba(255,255,255,0.2);
  height: 4px;
}
.custom-slider :deep(.el-slider__button) {
  border: 2px solid #ffd700 !important;
  background: #fff !important;
  width: 18px !important;
  height: 18px !important;
}

.progress-hint {
  text-align: center;
  color: rgba(255,255,255,0.6);
  font-size: 12px;
  margin-top: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.skip-text {
  color: rgba(255,255,255,0.5);
  font-size: 12px;
  cursor: pointer;
  transition: color 0.3s;
  text-decoration: underline;
}
.skip-text:hover {
  color: #ffd700;
}
</style>
