<template>
  <!-- AI对话页面 - 仿豆包布局：左侧会话列表 + 右侧聊天窗口 -->
  <div class="ai-chat-layout">
    <!-- ===== 左侧：历史会话列表 ===== -->
    <div class="conversation-sidebar" :class="{ collapsed: sidebarCollapsed }">
      <!-- 顶部：新建会话按钮 -->
      <div class="sidebar-header">
        <el-button
          type="primary"
          :icon="Plus"
          class="new-chat-btn"
          @click="createConversation"
          :size="sidebarCollapsed ? 'small' : 'default'"
        >
          <span v-if="!sidebarCollapsed">新建会话</span>
        </el-button>
      </div>

      <!-- 搜索/筛选 -->
      <div class="sidebar-search" v-if="!sidebarCollapsed">
        <el-input
          v-model="searchQuery"
          placeholder="搜索会话..."
          :prefix-icon="Search"
          size="small"
          clearable
        />
      </div>

      <!-- 会话列表 -->
      <div class="conversation-list" ref="convListRef">
        <div
          v-for="conv in filteredConversations"
          :key="conv.id"
          :class="['conv-item', { active: currentConvId === conv.id }]"
          @click="switchConversation(conv.id)"
        >
          <div class="conv-item-content">
            <el-icon class="conv-icon"><ChatDotSquare /></el-icon>
            <div class="conv-info" v-if="!sidebarCollapsed">
              <div class="conv-title">{{ conv.title }}</div>
              <div class="conv-meta">
                <span>{{ conv.msg_count || 0 }} 条消息</span>
                <span class="conv-time">{{ formatTime(conv.updated_at) }}</span>
              </div>
            </div>
          </div>
          <!-- 操作按钮 -->
          <div class="conv-actions" v-if="!sidebarCollapsed" @click.stop>
            <el-dropdown trigger="click" @command="(cmd) => handleConvAction(cmd, conv)">
              <el-button :icon="MoreFilled" size="small" text class="action-btn" />
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="rename">
                    <el-icon><Edit /></el-icon>重命名
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided>
                    <el-icon><Delete /></el-icon><span style="color:#f56c6c">删除</span>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>

        <!-- 空状态 -->
        <div v-if="filteredConversations.length === 0" class="conv-empty">
          <el-empty :description="searchQuery ? '未找到匹配会话' : '暂无会话，点击左上角新建'" :image-size="80" />
        </div>
      </div>

      <!-- 底部折叠按钮 -->
      <div class="sidebar-footer" v-if="!sidebarCollapsed">
        <el-button text size="small" @click="sidebarCollapsed = true" class="collapse-sidebar-btn">
          <el-icon><Fold /></el-icon> 收起侧栏
        </el-button>
      </div>
    </div>

    <!-- 展开侧栏按钮（折叠时显示） -->
    <div v-if="sidebarCollapsed" class="sidebar-expand-trigger" @click="sidebarCollapsed = false">
      <el-button :icon="Expand" text size="small" />
    </div>

    <!-- ===== 右侧：聊天窗口 ===== -->
    <div class="chat-main-area">
      <!-- 当前会话标题栏 -->
      <div class="chat-header">
        <div class="chat-header-left">
          <el-icon :size="20" class="header-conv-icon"><ChatDotSquare /></el-icon>
          <span class="current-conv-title">{{ currentConvTitle }}</span>
          <el-tag v-if="currentConvId" size="small" type="info" effect="plain">
            {{ currentConvMsgCount }} 条消息
          </el-tag>
        </div>
        <div class="chat-header-right">
          <!-- AI配置按钮 -->
          <el-button
            :icon="Setting"
            @click="showAiConfig = true"
            size="small"
            plain
          >
            AI配置
          </el-button>
          <!-- AI配置状态指示 -->
          <el-tag v-if="aiStatus.demo_mode" size="small" type="success" effect="dark" round>演示模式</el-tag>
          <el-tag v-else-if="aiStatus.validated" size="small" type="success" effect="dark" round>AI就绪</el-tag>
          <el-tag v-else size="small" type="warning" effect="dark" round>未配置</el-tag>
          <el-button
            :icon="Delete"
            @click="clearConversation"
            size="small"
            plain
            type="danger"
            :disabled="!currentConvId || messages.length === 0"
          >
            清空
          </el-button>
        </div>
      </div>

      <!-- 聊天消息区域 -->
      <div class="chat-messages" ref="messagesRef">
        <!-- 欢迎消息 -->
        <div class="message-row ai-row" v-if="messages.length === 0">
          <div class="avatar ai-avatar">
            <el-icon :size="22"><Monitor /></el-icon>
          </div>
          <div class="message-bubble ai-bubble welcome-bubble">
            <div class="welcome-title">你好！我是AI智能助手</div>
            <p>我擅长回答以下领域的问题：</p>
            <ul class="welcome-list">
              <li>人工智能 & 深度学习</li>
              <li>目标检测 & YOLO算法</li>
              <li>Python编程 & 数据分析</li>
              <li>计算机视觉 & 图像处理</li>
            </ul>
            <p style="margin-top:12px;">在下方输入你的问题，按 <b>Enter</b> 发送，开始对话吧！</p>
            <div v-if="!aiStatus.validated && !aiStatus.demo_mode" class="welcome-config-hint">
              <el-alert type="warning" :closable="false" show-icon style="margin-top:12px;">
                <template #title>AI模型未配置，请先点击右上角「AI配置」完成设置或开启演示模式</template>
              </el-alert>
            </div>
          </div>
        </div>

        <!-- 消息列表 -->
        <div
          v-for="(msg, idx) in messages"
          :key="idx"
          :class="['message-row', msg.role === 'user' ? 'user-row' : 'ai-row']"
        >
          <div :class="['avatar', msg.role === 'user' ? 'user-avatar' : 'ai-avatar']">
            <el-icon :size="20">
              <UserFilled v-if="msg.role === 'user'" />
              <Monitor v-else />
            </el-icon>
          </div>
          <div :class="['message-bubble', msg.role === 'user' ? 'user-bubble' : 'ai-bubble']">
            <div class="message-text" v-html="renderMarkdown(msg.content)"></div>
          </div>
        </div>

        <!-- AI正在输入指示器 - 流式输出时的打字效果 -->
        <div class="message-row ai-row" v-if="streaming && !hasStreamContent">
          <div class="avatar ai-avatar">
            <el-icon :size="20"><Monitor /></el-icon>
          </div>
          <div class="message-bubble ai-bubble typing-indicator">
            <span class="dot"></span><span class="dot"></span><span class="dot"></span>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <div class="input-wrapper">
          <el-input
            v-model="inputText"
            :placeholder="inputPlaceholder"
            :disabled="streaming || !currentConvId"
            @keyup.enter.exact="sendMessage"
            size="large"
            class="chat-input"
            clearable
            type="textarea"
            :rows="2"
            :autosize="{ minRows: 2, maxRows: 6 }"
          />
          <el-button
            type="primary"
            :icon="Promotion"
            :loading="streaming"
            @click="sendMessage"
            class="send-btn"
            :disabled="!currentConvId || (!aiStatus.validated && !aiStatus.demo_mode)"
            size="large"
          >
            {{ streaming ? '回答中' : '发送' }}
          </el-button>
        </div>
        <div class="input-bottom-tip">
          <el-text type="info" size="small">
            AI回复由大模型实时生成，按Enter发送
          </el-text>
        </div>
      </div>
    </div>

    <!-- AI配置弹窗 -->
    <AiConfigModal v-model:visible="showAiConfig" @saved="onAiConfigSaved" />
  </div>
</template>

<script setup>
/**
 * AI智能问答页面
 * 【核心修复】流式SSE实时打字机效果 + AI配置状态联动
 * - 使用 fetch + ReadableStream 实时读取SSE流
 * - 逐字追加显示，实现打字机效果
 * - AI未配置/未校验时禁用发送，给出明确提示
 */
import { ref, computed, nextTick, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Search, ChatDotSquare, MoreFilled,
  Edit, Delete, Setting, Promotion, Fold, Expand,
  UserFilled, Monitor
} from '@element-plus/icons-vue'
import request from '../api/request'
import AiConfigModal from '../components/AiConfigModal.vue'

// ============ 状态 ============
const messagesRef = ref(null)
const convListRef = ref(null)
const inputText = ref('')
const messages = ref([])
const streaming = ref(false)
const hasStreamContent = ref(false)  // 是否已有流式内容到达
const sidebarCollapsed = ref(false)
const searchQuery = ref('')
const showAiConfig = ref(false)

// AI配置状态
const aiStatus = ref({
  configured: false,
  validated: false,
  demo_mode: false,
  model: ''
})

// 会话列表
const conversations = ref([])
const currentConvId = ref(null)

// ============ 计算属性 ============
const filteredConversations = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  if (!query) return conversations.value
  return conversations.value.filter(c => c.title.toLowerCase().includes(query))
})

const currentConvTitle = computed(() => {
  if (!currentConvId.value) return '请选择或新建会话'
  const conv = conversations.value.find(c => c.id === currentConvId.value)
  return conv ? conv.title : '未命名会话'
})

const currentConvMsgCount = computed(() => {
  if (!currentConvId.value) return 0
  const conv = conversations.value.find(c => c.id === currentConvId.value)
  return conv ? (conv.msg_count || 0) : 0
})

const inputPlaceholder = computed(() => {
  if (!currentConvId.value) return '请先新建或选择一个会话'
  if (!aiStatus.value.validated && !aiStatus.value.demo_mode) {
    return '请先在右上角「AI配置」中完成配置或开启演示模式'
  }
  return '输入你的问题，按 Enter 发送...'
})

// ============ 生命周期 ============
onMounted(() => {
  loadConversations()
  checkAiStatus()
})

// ============ AI配置状态检查 ============
const checkAiStatus = async () => {
  try {
    const res = await request.get('/ai-config/status')
    if (res.code === 200) {
      aiStatus.value = res.data
    }
  } catch {
    // 未登录等
  }
}

const onAiConfigSaved = () => {
  checkAiStatus()
}

// ============ Markdown简易渲染 ============
const renderMarkdown = (text) => {
  if (!text) return ''
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code style="background:#f5f5f5;padding:2px 6px;border-radius:3px;font-size:13px;">$1</code>')
    .replace(/^### (.+)$/gm, '<h4 style="margin:8px 0 4px;font-size:15px;">$1</h4>')
    .replace(/^## (.+)$/gm, '<h3 style="margin:10px 0 6px;font-size:16px;">$1</h3>')
    .replace(/^# (.+)$/gm, '<h2 style="margin:12px 0 8px;font-size:18px;">$1</h2>')
    .replace(/^[-•] (.+)$/gm, '<div style="padding-left:16px;position:relative;"><span style="position:absolute;left:0;">•</span>$1</div>')
    .replace(/^(\d+)\. (.+)$/gm, '<div style="padding-left:20px;position:relative;"><span style="position:absolute;left:0;color:#409eff;font-weight:600;">$1.</span>$2</div>')
    .replace(/\n/g, '<br>')
}

// ============ 会话管理 ============

// 加载会话列表
const loadConversations = async () => {
  try {
    const res = await request.get('/conversation/list')
    if (res.code === 200) {
      conversations.value = res.data
    }
  } catch {
    // 未登录等
  }
}

// 新建会话
const createConversation = async () => {
  try {
    const res = await request.post('/conversation/create', { title: '新对话' })
    if (res.code === 200) {
      conversations.value.unshift({
        id: res.data.id,
        title: res.data.title,
        msg_count: 0,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      })
      await switchConversation(res.data.id)
      ElMessage.success('已创建新会话')
    }
  } catch {
    ElMessage.error('创建会话失败')
  }
}

// 切换会话
const switchConversation = async (convId) => {
  currentConvId.value = convId
  messages.value = []

  try {
    const res = await request.get(`/conversation/messages/${convId}`)
    if (res.code === 200) {
      const msgs = res.data.messages || []
      for (const record of msgs) {
        messages.value.push({
          role: 'user',
          content: record.question
        })
        messages.value.push({
          role: 'ai',
          content: record.answer
        })
      }
      scrollToBottom()
    }
  } catch {
    // 错误处理
  }
}

// 会话操作（重命名/删除）
const handleConvAction = (cmd, conv) => {
  if (cmd === 'rename') {
    renameConversation(conv)
  } else if (cmd === 'delete') {
    deleteConversation(conv)
  }
}

// 重命名会话
const renameConversation = async (conv) => {
  try {
    const { value } = await ElMessageBox.prompt('请输入新的会话名称', '重命名', {
      inputValue: conv.title,
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputValidator: (val) => val.trim() ? true : '名称不能为空'
    })
    if (value) {
      const res = await request.put(`/conversation/rename/${conv.id}`, { title: value.trim() })
      if (res.code === 200) {
        conv.title = value.trim()
        ElMessage.success('重命名成功')
      }
    }
  } catch {
    // 用户取消
  }
}

// 删除会话
const deleteConversation = async (conv) => {
  try {
    await ElMessageBox.confirm(
      `确定删除会话「${conv.title}」吗？删除后该会话下的所有聊天记录将永久丢失。`,
      '删除确认',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
    const res = await request.delete(`/conversation/delete/${conv.id}`)
    if (res.code === 200) {
      conversations.value = conversations.value.filter(c => c.id !== conv.id)
      if (currentConvId.value === conv.id) {
        currentConvId.value = null
        messages.value = []
      }
      ElMessage.success('会话已删除')
    }
  } catch {
    // 用户取消
  }
}

// 清空当前会话
const clearConversation = async () => {
  try {
    await ElMessageBox.confirm('确定清空当前会话的所有消息吗？', '清空确认', {
      confirmButtonText: '确定清空',
      cancelButtonText: '取消',
      type: 'warning'
    })
    messages.value = []
    ElMessage.success('会话已清空')
  } catch {
    // 用户取消
  }
}

// ============ 消息发送（核心流式SSE） ============

const sendMessage = async () => {
  const text = inputText.value.trim()
  if (!text || streaming.value || !currentConvId.value) return

  // 【校验】AI配置状态检查
  if (!aiStatus.value.validated && !aiStatus.value.demo_mode) {
    ElMessage.warning('请先在右上角「AI配置」中完成配置或开启演示模式')
    return
  }

  // 添加用户消息
  messages.value.push({ role: 'user', content: text })
  inputText.value = ''
  scrollToBottom()

  // 开始流式调用
  streaming.value = true
  hasStreamContent.value = false
  let aiContent = ''

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({
        question: text,
        conversation_id: currentConvId.value
      })
    })

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('登录已过期，请重新登录')
      }
      throw new Error(`请求失败 (HTTP ${response.status})`)
    }

    // 创建AI消息占位
    messages.value.push({ role: 'ai', content: '' })
    const aiIdx = messages.value.length - 1

    // ★★★ 核心流式SSE读取 ★★★
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      // 解码当前数据块
      buffer += decoder.decode(value, { stream: true })
      
      // 按行分割SSE数据
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''  // 保留不完整的行

      for (const line of lines) {
        const trimmedLine = line.trim()
        if (!trimmedLine || !trimmedLine.startsWith('data: ')) continue
        
        const data = trimmedLine.slice(6)  // 去掉 "data: " 前缀
        
        // 结束标记
        if (data === '[DONE]') continue

        try {
          const parsed = JSON.parse(data)
          if (parsed.content) {
            aiContent += parsed.content
            hasStreamContent.value = true
            // ★ 实时更新AI消息内容（打字机效果）
            messages.value[aiIdx] = { role: 'ai', content: aiContent }
            // 自动滚动到底部
            await nextTick()
            scrollToBottom()
          }
        } catch {
          // JSON解析失败，跳过
        }
      }
    }

    // 处理buffer中剩余的数据
    if (buffer.trim().startsWith('data: ')) {
      const data = buffer.trim().slice(6)
      if (data !== '[DONE]') {
        try {
          const parsed = JSON.parse(data)
          if (parsed.content) {
            aiContent += parsed.content
            messages.value[messages.value.length - 1] = { role: 'ai', content: aiContent }
          }
        } catch {}
      }
    }

    // 如果没有任何内容返回
    if (!aiContent) {
      messages.value[aiIdx] = { 
        role: 'ai', 
        content: 'AI未返回任何内容。请检查AI配置是否正确，或稍后重试。' 
      }
    }

  } catch (error) {
    const errMsg = error.message || '网络错误'
    // 如果最后一条是空的AI消息，填充错误信息
    if (messages.value.length > 0 && messages.value[messages.value.length - 1].role === 'ai'
        && !messages.value[messages.value.length - 1].content) {
      messages.value[messages.value.length - 1] = { role: 'ai', content: `请求出错: ${errMsg}。请检查后端服务是否启动。` }
    } else {
      messages.value.push({ role: 'ai', content: `请求出错: ${errMsg}` })
    }
  } finally {
    streaming.value = false
    hasStreamContent.value = false
    // 刷新会话列表
    await loadConversations()
    scrollToBottom()
  }
}

// ============ 工具函数 ============

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  const now = new Date()
  const diff = now - date
  if (diff < 86400000 && date.getDate() === now.getDate()) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }
  const yesterday = new Date(now)
  yesterday.setDate(yesterday.getDate() - 1)
  if (date.getDate() === yesterday.getDate() &&
      date.getMonth() === yesterday.getMonth()) {
    return '昨天 ' + date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }
  return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
}
</script>

<style scoped>
/* =============================================
   AI问答页面 - 仿豆包布局
   ============================================= */
.ai-chat-layout {
  display: flex;
  height: calc(100vh - 140px);
  background: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}

/* ===== 左侧会话列表 ===== */
.conversation-sidebar {
  width: 280px;
  min-width: 280px;
  background: #fff;
  border-right: 1px solid #e8ecf1;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
}
.conversation-sidebar.collapsed {
  width: 64px;
  min-width: 64px;
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid #f0f2f5;
}
.new-chat-btn {
  width: 100%;
}

.sidebar-search {
  padding: 8px 16px;
}

.conversation-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.conv-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 4px;
}
.conv-item:hover {
  background: #f5f7fa;
}
.conv-item.active {
  background: #ecf5ff;
  border-left: 3px solid #409eff;
}

.conv-item-content {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}
.conv-icon {
  color: #909399;
  flex-shrink: 0;
}
.conv-info {
  flex: 1;
  min-width: 0;
}
.conv-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conv-meta {
  display: flex;
  gap: 8px;
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}
.conv-time {
  color: #c0c4cc;
}

.conv-actions {
  opacity: 0;
  transition: opacity 0.2s;
}
.conv-item:hover .conv-actions {
  opacity: 1;
}

.conv-empty {
  padding: 40px 0;
}

.sidebar-footer {
  padding: 8px 16px;
  border-top: 1px solid #f0f2f5;
  text-align: center;
}

.sidebar-expand-trigger {
  padding: 12px 8px;
  background: #fff;
  border-right: 1px solid #e8ecf1;
}

/* ===== 右侧聊天窗口 ===== */
.chat-main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fafbfc;
  min-width: 0;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  background: #fff;
  border-bottom: 1px solid #e8ecf1;
  flex-shrink: 0;
}
.chat-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.header-conv-icon {
  color: #409eff;
}
.current-conv-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.chat-header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* ===== 消息区域 ===== */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  scroll-behavior: smooth;
}

.message-row {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.user-row {
  flex-direction: row-reverse;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  color: #fff;
}
.user-avatar {
  background: linear-gradient(135deg, #409eff, #79bbff);
}
.ai-avatar {
  background: linear-gradient(135deg, #722ed1, #b37feb);
}

.message-bubble {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}
.user-bubble {
  background: #409eff;
  color: #fff;
  border-top-right-radius: 4px;
}
.ai-bubble {
  background: #fff;
  color: #303133;
  border: 1px solid #e8ecf1;
  border-top-left-radius: 4px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.ai-bubble :deep(code) {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 13px;
  color: #c7254e;
}

/* 欢迎消息 */
.welcome-bubble {
  max-width: 80%;
}
.welcome-title {
  font-size: 18px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 8px;
}
.welcome-list {
  padding-left: 20px;
  margin: 8px 0;
  color: #606266;
}
.welcome-list li {
  margin-bottom: 4px;
}
.welcome-config-hint {
  margin-top: 8px;
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  gap: 6px;
  padding: 16px 20px;
}
.typing-indicator .dot {
  width: 8px;
  height: 8px;
  background: #b37feb;
  border-radius: 50%;
  animation: typing 1.2s infinite ease-in-out;
}
.typing-indicator .dot:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator .dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-8px); opacity: 1; }
}

/* ===== 输入区域 ===== */
.chat-input-area {
  padding: 16px 20px;
  background: #fff;
  border-top: 1px solid #e8ecf1;
  flex-shrink: 0;
}
.input-wrapper {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}
.chat-input {
  flex: 1;
}
.send-btn {
  height: 56px;
  min-width: 90px;
}
.input-bottom-tip {
  text-align: center;
  margin-top: 8px;
}

/* ===== 响应式 ===== */
@media (max-width: 768px) {
  .conversation-sidebar {
    width: 64px;
    min-width: 64px;
  }
  .message-bubble {
    max-width: 85%;
  }
}
</style>
