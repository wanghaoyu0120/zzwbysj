<template>
  <!-- 开场视频页 - 视频播放完点击进入 -->
  <div class="splash-video-page">
    <video
      ref="videoRef"
      class="bg-video"
      :src="videoUrl"
      autoplay
      playsinline
      @ended="onVideoEnded"
      @error="onVideoError"
    ></video>

    <!-- 视频上的暗色遮罩与提示 -->
    <div class="video-overlay" v-if="!videoEnded">
      <div class="overlay-top">
        <div class="brand">毕业设计 · 智能交互平台</div>
      </div>
      <div class="overlay-bottom">
        <div class="skip-btn" @click="goNext">
          <el-icon><VideoPlay /></el-icon>
          <span>跳过视频</span>
        </div>
      </div>
    </div>

    <!-- 视频播放完毕 - 显示大点击进入按钮 -->
    <transition name="fade">
      <div v-if="videoEnded" class="enter-cover" @click="goNext">
        <div class="enter-content">
          <div class="enter-title">智能交互平台</div>
          <div class="enter-subtitle">基于大模型与YOLO多介质检测</div>
          <el-button type="primary" size="large" round class="enter-btn">
            <el-icon><Right /></el-icon>
            点击进入
          </el-button>
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const videoRef = ref(null)
const videoEnded = ref(false)

// 本地视频路径
const videoUrl = '/static/video/entrance.mp4'

const onVideoEnded = () => {
  videoEnded.value = true
}

const onVideoError = () => {
  ElMessage.warning('视频加载失败，将跳过直接进入')
  setTimeout(() => goNext(), 1000)
}

const goNext = () => {
  // 进入品牌展示页（星穹铁道Logo + 进度条）
  router.push('/splash-logo')
}

onMounted(() => {
  // 视频自动播放
  const v = videoRef.value
  if (v) {
    v.play().catch(() => {
      // 浏览器拦截自动播放，提示用户点击
      console.warn('autoplay blocked')
    })
  }
})
</script>

<style scoped>
.splash-video-page {
  position: fixed;
  inset: 0;
  background: #000;
  overflow: hidden;
  z-index: 9999;
}

.bg-video {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

/* 视频上的UI遮罩 */
.video-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 30px 50px;
  background: linear-gradient(180deg, rgba(0,0,0,0.4) 0%, transparent 30%, transparent 70%, rgba(0,0,0,0.5) 100%);
  pointer-events: none;
}
.overlay-top, .overlay-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.overlay-top { justify-content: flex-start; }
.overlay-bottom { justify-content: flex-end; }

.brand {
  color: #fff;
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 1px;
  text-shadow: 0 2px 8px rgba(0,0,0,0.6);
}

.skip-btn {
  pointer-events: auto;
  color: #fff;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: rgba(0,0,0,0.5);
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 20px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
  backdrop-filter: blur(8px);
}
.skip-btn:hover {
  background: rgba(255,215,0,0.2);
  border-color: #ffd700;
}

/* 视频结束后的全屏点击进入覆盖层 */
.enter-cover {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, #05091a 0%, #0a1628 50%, #0f2035 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 10;
}
.enter-content {
  text-align: center;
  animation: enterIn 0.8s ease-out;
}
@keyframes enterIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.enter-title {
  font-size: 42px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 4px;
  margin-bottom: 14px;
  text-shadow: 0 0 20px rgba(255,215,0,0.5);
}
.enter-subtitle {
  font-size: 16px;
  color: rgba(255,255,255,0.7);
  margin-bottom: 36px;
  letter-spacing: 2px;
}
.enter-btn {
  padding: 16px 48px !important;
  font-size: 18px !important;
  background: linear-gradient(135deg, #ffd700 0%, #f0c040 100%) !important;
  border: none !important;
  color: #1a1a2e !important;
  font-weight: 600 !important;
  box-shadow: 0 8px 24px rgba(255,215,0,0.4) !important;
  transition: all 0.3s !important;
}
.enter-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 12px 32px rgba(255,215,0,0.6) !important;
}

/* 过渡动画 */
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.5s;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
