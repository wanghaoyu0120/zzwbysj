<template>
  <!--
    AI配置弹窗 - 参考Dify密钥配置风格
    【校验逻辑标注】
    1. 保存时：前端快速格式校验（非空、Key前缀、URL格式、模型-地址匹配）
    2. 测试连接时：调用后端 /api/ai-config/validate 发送真实请求校验
    3. 配置生效条件：校验通过后方可调用AI接口
  -->
  <el-dialog
    v-model="visible"
    title="AI 模型配置"
    width="560px"
    :close-on-click-modal="false"
    top="8vh"
    class="ai-config-dialog"
  >
    <!-- 配置状态提示 -->
    <el-alert
      v-if="configStatusText"
      :type="configStatusType"
      :closable="false"
      show-icon
      class="status-alert"
    >
      <template #title>{{ configStatusText }}</template>
    </el-alert>

    <el-form
      ref="configFormRef"
      :model="configForm"
      :rules="configRules"
      label-width="100px"
      label-position="top"
      size="large"
    >
      <!-- 模型选择 -->
      <el-form-item label="选择模型" prop="model">
        <el-select
          v-model="configForm.model"
          placeholder="请选择AI模型"
          style="width: 100%"
          @change="onModelChange"
        >
          <el-option
            v-for="m in modelList"
            :key="m.value"
            :label="m.label"
            :value="m.value"
          >
            <span>{{ m.label }}</span>
            <span class="model-value">({{ m.value }})</span>
          </el-option>
        </el-select>
      </el-form-item>

      <!-- API地址 -->
      <el-form-item label="API 接口地址" prop="api_url">
        <el-input
          v-model="configForm.api_url"
          placeholder="https://api.deepseek.com/v1/chat/completions"
          clearable
        >
          <template #prepend>
            <el-select
              v-model="selectedPreset"
              placeholder="预设"
              style="width: 110px"
              @change="onPresetChange"
            >
              <el-option label="DeepSeek" value="deepseek" />
              <el-option label="OpenAI" value="openai" />
              <el-option label="Kimi" value="kimi" />
              <el-option label="豆包" value="doubao" />
            </el-select>
          </template>
        </el-input>
        <div class="form-tip">
          填入API的完整请求地址，需兼容 OpenAI Chat Completions 格式
        </div>
      </el-form-item>

      <!-- API Key -->
      <el-form-item label="API Key" prop="api_key">
        <el-input
          v-model="configForm.api_key"
          :type="showKey ? 'text' : 'password'"
          placeholder="sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
          clearable
        >
          <template #append>
            <el-button @click="showKey = !showKey">
              <el-icon><View v-if="!showKey" /><Hide v-else /></el-icon>
            </el-button>
          </template>
        </el-input>
        <div class="form-tip">
          填写你的API密钥，密钥将保存在本地服务器中
        </div>
      </el-form-item>

      <!-- 模型名称提示 -->
      <el-alert
        type="info"
        :closable="false"
        show-icon
        class="config-alert"
      >
        <template #title>
          <span style="font-size: 13px;">
            当前选中模型 <strong>{{ configForm.model }}</strong>，
            保存后请点击「测试连接」校验配置是否可用。
          </span>
        </template>
      </el-alert>
    <!-- 演示模式 -->
      <el-divider content-position="left"><span style="font-size:13px;color:#67c23a;">🎓 演示模式</span></el-divider>
      <div class="demo-mode-section">
        <div class="demo-mode-info">
          <el-icon :size="20" color="#67c23a"><VideoCamera /></el-icon>
          <div class="demo-mode-text">
            <strong>无需API Key，一键体验</strong>
            <p>开启后系统使用本地AI引擎分析检测结果，无需配置真实API Key</p>
          </div>
        </div>
        <el-switch
          v-model="demoMode"
          active-text="已开启"
          inactive-text="已关闭"
          active-color="#67c23a"
          @change="onDemoModeChange"
          size="large"
        />
      </div>
    </el-form>

    <!-- 底部按钮 -->
    <template #footer>
      <div class="dialog-footer">
        <el-button @click="visible = false" size="large">取消</el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="saveConfig"
          size="large"
        >
          {{ saving ? '保存中...' : '保存配置' }}
        </el-button>
        <el-button
          @click="testConnection"
          :loading="testing"
          size="large"
          plain
          :disabled="!hasConfigSaved"
        >
          {{ testing ? '校验中...' : '测试连接' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { View, Hide } from '@element-plus/icons-vue'
import request from '../api/request'

const visible = defineModel('visible', { type: Boolean, default: false })
const emit = defineEmits(['saved'])

const configFormRef = ref(null)
const saving = ref(false)
const testing = ref(false)
const showKey = ref(false)
const modelList = ref([])
const selectedPreset = ref('')
const hasConfigSaved = ref(false)

// 配置状态提示
const configStatusText = ref('')
const configStatusType = ref('info')

// 配置表单数据
const configForm = reactive({
  api_url: 'https://api.deepseek.com/v1/chat/completions',
  api_key: '',
  model: 'deepseek-chat'
})

// 演示模式
const demoMode = ref(false)

/** 切换演示模式 */
const onDemoModeChange = async (val) => {
  try {
    const res = await request.post('/ai-config/demo-mode', { enabled: val })
    if (res.code === 200) {
      demoMode.value = val
      configStatusText.value = val ? '🎓 演示模式已开启！无需API Key即可体验AI分析功能' : '演示模式已关闭'
      configStatusType.value = val ? 'success' : 'info'
      ElMessage.success(res.message || (val ? '演示模式已开启' : '演示模式已关闭'))
      emit('saved', { demo_mode: val })
    }
  } catch (e) {
    ElMessage.error('切换失败')
    demoMode.value = !val
  }
}

// ====== 【校验逻辑1】表单校验规则（前端快速格式检查） ======
const validateApiKey = (rule, value, callback) => {
  if (!value || !value.trim()) {
    callback(new Error('API Key 不能为空'))
    return
  }
  // 校验Key格式：针对不同模型前缀不同
  const key = value.trim()
  const model = configForm.model
  if (model.startsWith('deepseek') && !key.startsWith('sk-')) {
    callback(new Error('DeepSeek Key 应以 sk- 开头'))
  } else if (model.startsWith('gpt') && !key.startsWith('sk-')) {
    callback(new Error('OpenAI Key 应以 sk- 开头'))
  } else if (model.startsWith('moonshot') && !key.startsWith('sk-')) {
    callback(new Error('Kimi Key 应以 sk- 开头'))
  } else if (model.startsWith('ep-') && key.length < 8) {
    callback(new Error('豆包 Key 长度不足'))
  } else {
    callback()
  }
}

const configRules = {
  api_url: [
    { required: true, message: '请输入API接口地址', trigger: 'blur' },
    { type: 'url', message: '请输入合法的URL地址', trigger: 'blur' }
  ],
  api_key: [
    { required: true, message: '请输入API Key', trigger: 'blur' },
    { validator: validateApiKey, trigger: 'blur' }
  ],
  model: [
    { required: true, message: '请选择AI模型', trigger: 'change' }
  ]
}

// 监听弹窗打开事件，加载配置
watch(visible, async (val) => {
  if (val) {
    configStatusText.value = ''
    await loadConfig()
    await loadModels()
  }
})

// 加载当前配置
const loadConfig = async () => {
  try {
    const res = await request.get('/ai-config/get')
    if (res.code === 200) {
      configForm.api_url = res.data.api_url || 'https://api.deepseek.com/v1/chat/completions'
      configForm.api_key = res.data.api_key || ''
      configForm.model = res.data.model || 'deepseek-chat'

      // 读取演示模式状态
      const statusRes = await request.get('/ai-config/status')
      if (statusRes.code === 200) {
        demoMode.value = statusRes.data.demo_mode || false
      }

      // 检查配置状态
      if (res.data.api_key) {
        hasConfigSaved.value = true
        if (res.data.validated) {
          configStatusText.value = '✅ 配置已通过校验，AI功能可用'
          configStatusType.value = 'success'
        } else {
          configStatusText.value = '⚠️ 配置已保存但未通过校验，请点击「测试连接」验证'
          configStatusType.value = 'warning'
        }
      }
    }
  } catch {
    // 使用默认值
  }
}

// 加载模型列表
const loadModels = async () => {
  try {
    const res = await request.get('/ai-config/models')
    if (res.code === 200) {
      modelList.value = res.data
    }
  } catch {
    // 使用内置列表
  }
}

// 预设地址选择
const onPresetChange = (val) => {
  if (!val) return
  request.get('/ai-config/preset-urls').then(res => {
    if (res.code === 200 && res.data[val]) {
      configForm.api_url = res.data[val]
    }
  }).catch(() => {})
}

// 模型切换时自动匹配预设地址
const onModelChange = (val) => {
  if (val.startsWith('deepseek')) {
    configForm.api_url = 'https://api.deepseek.com/v1/chat/completions'
    selectedPreset.value = 'deepseek'
  } else if (val.startsWith('gpt')) {
    configForm.api_url = 'https://api.openai.com/v1/chat/completions'
    selectedPreset.value = 'openai'
  } else if (val.startsWith('moonshot')) {
    configForm.api_url = 'https://api.moonshot.cn/v1/chat/completions'
    selectedPreset.value = 'kimi'
  } else if (val.startsWith('ep-')) {
    configForm.api_url = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'
    selectedPreset.value = 'doubao'
  }
}

// ====== 【校验逻辑2】保存配置 ======
const saveConfig = async () => {
  const valid = await configFormRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  configStatusText.value = ''
  try {
    const res = await request.post('/ai-config/save', {
      api_url: configForm.api_url,
      api_key: configForm.api_key,
      model: configForm.model
    })
    if (res.code === 200) {
      hasConfigSaved.value = true
      configStatusText.value = '⚠️ 配置已保存，请点击「测试连接」完成校验'
      configStatusType.value = 'warning'
      ElMessage.success(res.message || '配置保存成功')
      emit('saved', { ...configForm })
    } else if (res.code === 400 && res.errors) {
      // 后端返回格式校验错误
      ElMessage.error(res.errors.join('；'))
    }
  } catch (e) {
    const errMsg = e?.response?.data?.errors?.join('；') || '保存失败'
    ElMessage.error(errMsg)
  } finally {
    saving.value = false
  }
}

// ====== 【校验逻辑3】测试连接（发送真实API请求验证） ======
const testConnection = async () => {
  if (!configForm.api_key) {
    ElMessage.warning('请先填写API Key再测试')
    return
  }

  testing.value = true
  configStatusText.value = '🔄 正在校验配置，请稍候...'
  configStatusType.value = 'info'
  try {
    // 先保存当前配置
    await request.post('/ai-config/save', {
      api_url: configForm.api_url,
      api_key: configForm.api_key,
      model: configForm.model
    })

    // 调用后端校验接口（发送真实测试请求）
    const res = await request.post('/ai-config/validate', {
      api_url: configForm.api_url,
      api_key: configForm.api_key,
      model: configForm.model
    })

    if (res.valid) {
      // 标记配置为已验证
      await request.post('/ai-config/mark-validated')
      configStatusText.value = '✅ 配置校验通过！AI功能已可用'
      configStatusType.value = 'success'
      ElMessage.success('✅ 配置校验通过，API Key 和模型可用！')
      setTimeout(() => {
        window.location.reload()
      }, 1500)
    } else {
      // 【校验失败】显示具体错误原因
      const errors = res.errors || ['配置校验失败']
      configStatusText.value = '❌ ' + errors.join('；')
      configStatusType.value = 'error'
      ElMessage.error(errors.join('；'))
    }
  } catch (e) {
    const errData = e?.response?.data
    const errors = errData?.errors || ['连接测试失败，请检查配置']
    configStatusText.value = '❌ ' + errors.join('；')
    configStatusType.value = 'error'
    ElMessage.error(errors.join('；'))
  } finally {
    testing.value = false
  }
}
</script>

<style scoped>
.ai-config-dialog :deep(.el-dialog__body) {
  padding-top: 20px;
  padding-bottom: 10px;
}

.status-alert {
  margin-bottom: 16px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}

.model-value {
  color: #909399;
  font-size: 12px;
  margin-left: 8px;
}

.config-alert {
  margin-top: 8px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* 演示模式 */
.demo-mode-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: linear-gradient(135deg, #f0f9eb, #ffffff);
  border-radius: 8px;
  border: 1px solid #e1f3d8;
  margin-bottom: 8px;
}
.demo-mode-info {
  display: flex;
  align-items: center;
  gap: 10px;
}
.demo-mode-text strong {
  display: block;
  font-size: 14px;
  color: #303133;
}
.demo-mode-text p {
  margin: 2px 0 0;
  font-size: 12px;
  color: #909399;
}
</style>