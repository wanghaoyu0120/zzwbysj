<!--
  =============================================
  ★ 崩坏：星穹铁道风格进场动画 ★
  【新增模块】仿《崩坏：星穹铁道》登录转场效果
  - 星空粒子背景
  - 列车穿行动画
  - 星核闪烁特效
  - 轨道线条延伸
  - 最终淡出跳转
  =============================================
-->
<template>
  <transition name="srt-fade">
    <div v-if="visible" class="srt-overlay">
      <!-- 星空粒子背景 -->
      <div class="srt-starfield">
        <div v-for="i in 60" :key="'star-'+i"
          class="srt-star"
          :style="starStyle(i)"
        />
      </div>

      <!-- 星轨线条 -->
      <div class="srt-trail-track">
        <div class="srt-trail-line srt-trail-1" />
        <div class="srt-trail-line srt-trail-2" />
        <div class="srt-trail-line srt-trail-3" />
      </div>

      <!-- 列车剪影 -->
      <div class="srt-train" :class="{ 'srt-train-active': phase >= 1 }">
        <div class="srt-train-body">
          <div class="srt-train-front" />
          <div class="srt-train-car" />
          <div class="srt-train-car srt-train-car-2" />
          <div class="srt-train-tail" />
        </div>
        <div class="srt-train-glow" />
      </div>

      <!-- 中心星核 -->
      <div class="srt-core" :class="{ 'srt-core-active': phase >= 2 }">
        <div class="srt-core-ring srt-core-ring-1" />
        <div class="srt-core-ring srt-core-ring-2" />
        <div class="srt-core-ring srt-core-ring-3" />
        <div class="srt-core-gem" />
      </div>

      <!-- 系统标题 -->
      <div class="srt-title" :class="{ 'srt-title-active': phase >= 2 }">
        <div class="srt-title-line" />
        <div class="srt-title-text">
          <span class="srt-title-cn">智能交互平台</span>
          <span class="srt-title-en">INTELLIGENT INTERACTION PLATFORM</span>
        </div>
        <div class="srt-title-line" />
      </div>

      <!-- 加载进度 -->
      <div class="srt-progress" :class="{ 'srt-progress-active': phase >= 2 }">
        <div class="srt-progress-bar">
          <div class="srt-progress-fill" :style="{ width: progress + '%' }" />
        </div>
        <div class="srt-progress-text">{{ loadingText }}</div>
      </div>

      <!-- 淡出遮罩 -->
      <div class="srt-fadeout" :class="{ 'srt-fadeout-active': phase >= 3 }" />
    </div>
  </transition>
</template>

<script setup>
/**
 * ★ 星穹铁道风格进场动画 ★
 * 阶段：
 * phase 0: 星空粒子+轨道出现
 * phase 1: 列车穿行
 * phase 2: 星核闪烁+标题+进度条
 * phase 3: 淡出
 */
import { ref, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
  duration: { type: Number, default: 4500 }  // 动画总时长(ms)
})

const emit = defineEmits(['complete'])

const phase = ref(0)
const progress = ref(0)
const loadingText = ref('正在连接星核...')

let timers = []

/** 生成星空粒子位置 */
const starStyle = (i) => {
  const x = Math.random() * 100
  const y = Math.random() * 100
  const size = 1 + Math.random() * 2.5
  const delay = Math.random() * 3
  const dur = 1.5 + Math.random() * 2
  return {
    left: x + '%',
    top: y + '%',
    width: size + 'px',
    height: size + 'px',
    animationDelay: delay + 's',
    animationDuration: dur + 's'
  }
}

/** 启动动画序列 */
const startAnimation = () => {
  if (!props.visible) return

  // 加载文本轮换
  const texts = [
    '正在连接星核...',
    '载入智能分析模块...',
    '初始化目标检测引擎...',
    '同步AI知识库...',
    '系统就绪'
  ]

  // 阶段1：列车穿行（0.5s后）
  timers.push(setTimeout(() => { phase.value = 1 }, 500))

  // 阶段2：星核+标题+进度条（1.5s后）
  timers.push(setTimeout(() => {
    phase.value = 2
    // 进度条动画
    const progressInterval = setInterval(() => {
      if (progress.value < 100) {
        progress.value += 2
        const textIdx = Math.min(Math.floor(progress.value / 25), texts.length - 1)
        loadingText.value = texts[textIdx]
      } else {
        clearInterval(progressInterval)
      }
    }, 40)
    timers.push(progressInterval)
  }, 1500))

  // 阶段3：淡出（duration-800ms时）
  timers.push(setTimeout(() => { phase.value = 3 }, props.duration - 800))

  // 动画结束，通知父组件
  timers.push(setTimeout(() => {
    emit('complete')
  }, props.duration))
}

/** 清理定时器 */
const cleanup = () => {
  timers.forEach(t => clearTimeout(t) || clearInterval(t))
  timers = []
}

// 监听visible变化
import { watch } from 'vue'
watch(() => props.visible, (val) => {
  if (val) {
    phase.value = 0
    progress.value = 0
    loadingText.value = '正在连接星核...'
    cleanup()
    startAnimation()
  } else {
    cleanup()
  }
})

onMounted(() => {
  if (props.visible) startAnimation()
})

onUnmounted(() => { cleanup() })
</script>

<style scoped>
/* =============================================
   星穹铁道风格进场动画
   ============================================= */

/* --- 遮罩层 --- */
.srt-overlay {
  position: fixed;
  top: 0; left: 0;
  width: 100vw; height: 100vh;
  background: radial-gradient(ellipse at center, #0a0e27 0%, #020408 100%);
  z-index: 99999;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  perspective: 800px;
}

/* --- 过渡动画 --- */
.srt-fade-enter-active { transition: opacity 0.3s; }
.srt-fade-leave-active { transition: opacity 0.5s; }
.srt-fade-enter-from, .srt-fade-leave-to { opacity: 0; }

/* --- 星空粒子 --- */
.srt-starfield {
  position: absolute;
  width: 100%; height: 100%;
  overflow: hidden;
}
.srt-star {
  position: absolute;
  background: #fff;
  border-radius: 50%;
  animation: srt-twinkle 2s ease-in-out infinite alternate;
}
@keyframes srt-twinkle {
  0% { opacity: 0.2; transform: scale(0.8); }
  100% { opacity: 1; transform: scale(1.2); }
}

/* --- 星轨线条 --- */
.srt-trail-track {
  position: absolute;
  width: 100%; height: 100%;
  overflow: hidden;
}
.srt-trail-line {
  position: absolute;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(100,180,255,0.4), transparent);
  animation: srt-trail-extend 2s ease-out forwards;
}
.srt-trail-1 { top: 30%; left: 0; width: 100%; animation-delay: 0.2s; }
.srt-trail-2 { top: 50%; left: 0; width: 100%; animation-delay: 0.4s; }
.srt-trail-3 { top: 70%; left: 0; width: 100%; animation-delay: 0.6s; }
@keyframes srt-trail-extend {
  0% { transform: scaleX(0); opacity: 0; }
  50% { transform: scaleX(1); opacity: 1; }
  100% { transform: scaleX(1); opacity: 0.3; }
}

/* --- 列车 --- */
.srt-train {
  position: absolute;
  top: 50%;
  left: -30%;
  transform: translateY(-50%);
  transition: left 1.5s cubic-bezier(0.22, 1, 0.36, 1);
  z-index: 10;
}
.srt-train-active {
  left: 110%;
}
.srt-train-body {
  display: flex;
  align-items: flex-end;
  gap: 2px;
}
.srt-train-front {
  width: 60px; height: 24px;
  background: linear-gradient(135deg, #c9a44a, #f0d78c);
  clip-path: polygon(0 0, 80% 0, 100% 50%, 80% 100%, 0 100%);
  border-radius: 2px;
}
.srt-train-car {
  width: 50px; height: 20px;
  background: linear-gradient(135deg, #d4af57, #f5e6a3);
  border-radius: 3px;
  border: 1px solid rgba(255,255,255,0.3);
}
.srt-train-car-2 { width: 45px; height: 18px; }
.srt-train-tail {
  width: 30px; height: 16px;
  background: linear-gradient(135deg, #c9a44a, #e8c96a);
  clip-path: polygon(20% 0, 100% 0, 100% 100%, 20% 100%, 0 50%);
}
.srt-train-glow {
  position: absolute;
  top: 50%; left: -20px;
  transform: translateY(-50%);
  width: 80px; height: 80px;
  background: radial-gradient(circle, rgba(100,180,255,0.6), transparent 70%);
  animation: srt-glow-pulse 0.5s ease-in-out infinite alternate;
}
@keyframes srt-glow-pulse {
  0% { opacity: 0.5; transform: translateY(-50%) scale(0.9); }
  100% { opacity: 1; transform: translateY(-50%) scale(1.1); }
}

/* --- 星核 --- */
.srt-core {
  position: relative;
  width: 120px; height: 120px;
  opacity: 0;
  transform: scale(0.3);
  transition: all 0.8s cubic-bezier(0.34, 1.56, 0.64, 1);
  z-index: 5;
}
.srt-core-active {
  opacity: 1;
  transform: scale(1);
}
.srt-core-ring {
  position: absolute;
  border: 2px solid;
  border-radius: 50%;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
}
.srt-core-ring-1 {
  width: 100%; height: 100%;
  border-color: rgba(100,180,255,0.5);
  animation: srt-ring-spin 4s linear infinite;
}
.srt-core-ring-2 {
  width: 75%; height: 75%;
  border-color: rgba(200,170,80,0.6);
  animation: srt-ring-spin 3s linear infinite reverse;
}
.srt-core-ring-3 {
  width: 50%; height: 50%;
  border-color: rgba(100,180,255,0.8);
  animation: srt-ring-spin 2s linear infinite;
}
@keyframes srt-ring-spin {
  from { transform: translate(-50%, -50%) rotate(0deg); }
  to { transform: translate(-50%, -50%) rotate(360deg); }
}
.srt-core-gem {
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 20px; height: 20px;
  background: radial-gradient(circle, #fff 0%, #64b4ff 40%, #c9a44a 100%);
  border-radius: 50%;
  box-shadow: 0 0 30px rgba(100,180,255,0.8), 0 0 60px rgba(200,170,80,0.4);
  animation: srt-gem-pulse 1.5s ease-in-out infinite;
}
@keyframes srt-gem-pulse {
  0%, 100% { box-shadow: 0 0 30px rgba(100,180,255,0.8), 0 0 60px rgba(200,170,80,0.4); }
  50% { box-shadow: 0 0 50px rgba(100,180,255,1), 0 0 80px rgba(200,170,80,0.7); }
}

/* --- 标题 --- */
.srt-title {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 30px;
  opacity: 0;
  transform: translateY(20px);
  transition: all 0.6s ease;
  z-index: 5;
}
.srt-title-active {
  opacity: 1;
  transform: translateY(0);
}
.srt-title-line {
  width: 60px; height: 2px;
  background: linear-gradient(90deg, transparent, #c9a44a, transparent);
}
.srt-title-text {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.srt-title-cn {
  font-size: 22px;
  font-weight: 700;
  color: #f0d78c;
  letter-spacing: 6px;
  text-shadow: 0 0 20px rgba(200,170,80,0.5);
}
.srt-title-en {
  font-size: 10px;
  color: rgba(100,180,255,0.7);
  letter-spacing: 3px;
  font-family: 'Georgia', serif;
}

/* --- 进度条 --- */
.srt-progress {
  margin-top: 24px;
  width: 280px;
  opacity: 0;
  transition: opacity 0.5s ease 0.3s;
  z-index: 5;
}
.srt-progress-active { opacity: 1; }
.srt-progress-bar {
  height: 3px;
  background: rgba(255,255,255,0.1);
  border-radius: 2px;
  overflow: hidden;
}
.srt-progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #64b4ff, #c9a44a);
  border-radius: 2px;
  transition: width 0.1s linear;
  box-shadow: 0 0 8px rgba(100,180,255,0.5);
}
.srt-progress-text {
  margin-top: 8px;
  font-size: 12px;
  color: rgba(255,255,255,0.5);
  text-align: center;
  letter-spacing: 2px;
}

/* --- 淡出遮罩 --- */
.srt-fadeout {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  background: #020408;
  opacity: 0;
  transition: opacity 0.6s ease;
  z-index: 50;
}
.srt-fadeout-active { opacity: 1; }
</style>
