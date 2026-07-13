# AGENTS.md - 智能交互平台项目指南

## 项目概览
基于大模型与YOLO多介质检测的智能交互平台（毕业设计系统）
- **前端**：Vue3 + Element Plus + Vite
- **后端**：Python FastAPI + SQLite + httpx
- **功能**：用户登录/注册、数据仪表盘、AI智能问答(流式SSE、会话管理、多模型切换)、目标检测(图片/视频/摄像头，三栏布局检测中心)、监控探头(四宫格/九宫格布局切换、视频源拖拽排序、删除功能、选中视频录制保存)、历史记录、AI配置管理、进场动画、检测AI分析面板、数据标注(矩形框拖拽缩放/多边形绘制、AI预标注类别筛选、视频拆帧)、数据增强(翻转/亮度/对比度/饱和度/旋转/缩放)、数据集管理(ZIP上传/YOLO解析)、模型训练(配置/监控/详情实时同步/多任务)、模型管理(上传/切换/自定义命名)、预警信息系统(检测异常自动触发、多级别预警、统计分析)、视频源管理(添加/删除/状态管理/HLS代理)、摄像头实时录制(自动保存视频、预警写入)、管理员用户管理(查看/添加/修改密码/删除普通用户，登录状态监控)、用户头像上传(支持自由裁剪、旋转、缩放)

## 项目结构
```
c:\Users\35644\Desktop\bysj0626\
├── backend/                    # Python后端
│   ├── main.py                 # FastAPI启动入口（注册路由、跨域、静态文件、缓存控制）
│   ├── db.py                   # SQLite数据库初始化（WAL模式）
│   ├── auth.py                 # 登录/注册认证接口
│   ├── chat_api.py             # AI问答接口(流式SSE，支持会话上下文)
│   ├── conversation_api.py     # 会话CRUD（新建/切换/删除/重命名/消息）
│   ├── ai_config_api.py        # AI配置管理（多模型切换、API Key管理、演示模式）
│   ├── detect_api.py           # 图片/视频/摄像头检测 + 历史记录接口 + 模型管理 + 预警触发
│   ├── detect_ai_api.py        # 检测结果AI分析(SSE流式)
│   ├── dashboard_api.py        # 仪表盘统计接口
│   ├── annotation_api.py       # 数据标注API（上传、标注保存、AI预标注、数据增强、视频拆帧、导出）
│   ├── dataset_api.py          # 数据集管理API（ZIP上传、YOLO解析、列表管理）
│   ├── train_api.py            # 模型训练API（配置、启动、监控、停止、结果下载）
│   ├── alert_api.py            # 预警信息API（列表、统计、标记已读、删除、批量删除）
│   ├── video_source_api.py     # 视频源管理API（列表、添加、更新、更新状态、删除）
│   ├── start.sh                # 启动脚本
│   ├── weights/                # YOLO模型文件目录
│   │   ├── ypbest.pt           # 药片检测模型（默认）
│   │   └── model_names.json    # 自定义模型名称配置
│   ├── static/                 # 文件存储目录
│   │   ├── uploads/            # 上传原图
│   │   ├── video_upload/       # 上传原视频
│   │   ├── result_img/         # 图片检测结果
│   │   ├── result_video/       # 视频检测结果
│   │   ├── video/              # 进场视频(entrance.mp4)
│   │   ├── images/             # 静态图片(login_bg.jpg等)
│   │   └── annotation/         # 数据标注文件（uploads/results/augmented）
│   ├── runs/                   # 训练结果目录
│   │   └── detect/static/train_runs/  # 训练任务输出
│   ├── dist/                   # 前端构建产物（后端直接托管）
│   ├── smart_platform.db       # SQLite数据库文件
│   ├── dataset_db.json         # 数据集元数据
│   └── requirements.txt        # Python依赖
├── frontend/                   # Vue3前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   │   ├── SplashVideo.vue # 进场视频页（星穹铁道风格）
│   │   │   ├── SplashLogo.vue  # 品牌展示页（星穹铁道风格）
│   │   │   ├── Login.vue       # 登录页（含注册入口）
│   │   │   ├── Register.vue    # 注册页（表单校验）
│   │   │   ├── MainLayout.vue      # 主布局（侧边栏+顶栏，含模型处理与训练/模型推理下拉菜单）
│   │   │   ├── Dashboard.vue       # 仪表盘（ECharts，视频可点击播放）
│   │   │   ├── Annotation.vue      # 数据标注（矩形拖拽缩放/多边形绘制、AI预标注类别筛选、数据增强）
│   │   │   ├── Dataset.vue         # 数据集管理（ZIP上传、YOLO解析）
│   │   │   ├── Train.vue           # 模型训练（配置表单、训练监控、详情实时同步）
│   │   │   ├── DetectImage.vue     # 图片检测页面
│   │   │   ├── DetectRealtime.vue  # 实时检测页面（摄像头/视频上传/监控探头四宫格/九宫格）
│   │   │   ├── VideoSource.vue     # 视频源管理页面（添加、编辑、测试、删除）
│   │   │   ├── History.vue         # 历史记录（视频预览/下载）
│   │   │   ├── Alerts.vue          # 预警信息页面（统计卡片、预警列表、详情弹窗）
│   │   │   ├── ModelManage.vue     # 模型管理（上传、切换、重命名、删除）
│   │   │   ├── AiAnalyze.vue       # AI分析面板页面（KPI卡片+可视化图表+占比进度条）
│   │   │   ├── Chat.vue            # AI对话（豆包风格布局）
│   │   │   ├── UserManage.vue      # 用户管理页面（个人资料管理）
│   │   │   └── AdminUserManage.vue # 管理员用户管理页面（普通用户管理）
│   │   ├── components/
│   │   │   ├── AiConfigModal.vue # AI配置弹窗（Dify风格，含唯一性校验）
│   │   │   ├── StarRailTransition.vue # 星穹铁道风格进场动画组件
│   │   │   └── VideoSourceModal.vue # 视频源管理弹窗
│   │   ├── router/index.js     # 路由配置
│   │   ├── api/request.js      # Axios封装
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   └── vite.config.js
├── assets/                     # 资源文件（截图等）
├── .coze                       # 部署配置
├── .gitignore
├── AGENTS.md                   # 项目架构文档
├── DESIGN.md                   # 设计规范文档
└── DEPLOY_WINDOWS.md           # Windows部署教程
```

## 数据库表
1. **user** - 用户表(id, username, password, login_count, is_admin, login_status, create_time, avatar_path)
2. **conversation** - 会话表(id, user_id, title, created_at, updated_at) 
3. **chat_record** - 问答记录(id, user_id, conversation_id, question, answer, create_time)
4. **ai_config** - AI配置表(id, user_id, api_url, api_key, model, validated, demo_mode, created_at, updated_at)
5. **detect_img_record** - 图片检测记录(id, user_id, orig_path, result_path, detect_content, detections, create_time)
6. **detect_video_record** - 视频检测记录(id, user_id, orig_path, result_path, detect_info, duration, detections, frames_processed, create_time)
7. **system_log** - 系统日志(id, log_type, log_content, create_time)
8. **alert_record** - 预警记录表(id, user_id, level, category, content, source, detect_type, confidence, detected_class, is_read, create_time)
9. **video_source** - 视频源表(id, user_id, name, url, type, status, create_time)

## 启动方式

### Windows 部署方式
```bash
# 1. 安装 Python 3.12+ （https://www.python.org/downloads/）
# 2. 安装 Node.js 18+ （https://nodejs.org/）
# 3. 安装 pnpm （以管理员身份运行 PowerShell）
npm install -g pnpm

# 4. 进入项目前端目录安装依赖
cd frontend
pnpm install

# 5. 构建前端
pnpm build

# 6. 安装后端依赖
cd ../backend
pip install -r requirements.txt

# 7. 启动后端（会同时托管前端页面）
python main.py

# 8. 浏览器访问 http://localhost:5000
```

### 开发模式（前后端分离热更新）
```bash
# 终端1：启动后端
cd backend && python main.py

# 终端2：启动前端开发服务器（支持热更新）
cd frontend && pnpm dev
# 访问 http://localhost:3000（自动代理API到5000）
```

## 默认账号
- **管理员**：admin / admin123
- **新用户**：通过注册页自行注册

## API端点
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 健康检查 |
| POST | /api/register | 用户注册 |
| POST | /api/login | 用户登录 |
| GET | /api/userinfo | 获取用户信息 |
| POST | /api/logout | 退出登录 |
| POST | /api/user/change-username | 修改用户名 |
| POST | /api/user/change-password | 修改密码 |
| POST | /api/user/upload-avatar | 上传用户头像（支持base64裁剪图片） |
| GET | /api/user/avatar/{filename} | 获取用户头像图片 |
| GET | /api/dashboard | 仪表盘数据 |
| GET | /api/annotation/categories | 获取标注类别列表 |
| POST | /api/annotation/upload-image | 上传标注图片 |
| POST | /api/annotation/save | 保存标注数据 |
| POST | /api/annotation/ai-detect | AI预标注（支持model/confidence/mode/filter_classes参数） |
| POST | /api/annotation/augment-preview | 数据增强预览 |
| POST | /api/annotation/augment | 应用数据增强 |
| POST | /api/annotation/extract-frames | 视频拆帧 |
| POST | /api/annotation/export | 导出数据集（YOLO格式，含data.yaml） |
| GET | /api/annotation/list | 标注图片列表 |
| GET | /api/annotation/get/{image_id} | 获取单个标注详情 |
| POST | /api/dataset/upload | 上传数据集ZIP |
| GET | /api/dataset/list | 数据集列表 |
| GET | /api/dataset/{dataset_id} | 获取数据集详情 |
| GET | /api/dataset/classes/{dataset_id} | 获取数据集类别 |
| GET | /api/dataset/image-with-labels/{dataset_id}/{image_name} | 获取标注图片 |
| DELETE | /api/dataset/{dataset_id} | 删除数据集 |
| POST | /api/dataset/batch-delete | 批量删除数据集 |
| GET | /api/dataset/export/{dataset_id} | 导出数据集 |
| GET | /api/train/presets | 获取训练预设配置 |
| GET | /api/train/models | 获取可用训练模型 |
| GET | /api/train/dataset/{dataset_id}/classes | 获取数据集类别（训练用） |
| POST | /api/train/start | 启动训练任务 |
| GET | /api/train/status | 获取训练状态（列表） |
| GET | /api/train/status/{task_id} | 获取单个任务详情（含日志） |
| GET | /api/train/list | 获取训练任务列表 |
| POST | /api/train/stop/{task_id} | 停止训练任务 |
| DELETE | /api/train/delete/{task_id} | 删除训练任务 |
| DELETE | /api/train/clear-all | 清除所有训练任务 |
| GET | /api/train/resources | 系统资源监控 |
| GET | /api/train/results/{task_id} | 获取训练结果 |
| GET | /api/train/download/{task_id}/{file_name} | 下载训练文件 |
| GET | /api/train/download-weights/{model_name} | 下载训练权重 |
| POST | /api/detect/image | 图片检测（支持model_name/conf参数） |
| POST | /api/detect/video | 视频检测（支持model_name/conf参数，支持前端统计数据覆盖） |
| POST | /api/detect/video/save-record | 保存实时视频检测记录（支持上传标注视频） |
| POST | /api/detect/video-record | 保存实时视频检测记录（JSON格式） |
| POST | /api/detect/camera/start | 启动摄像头 |
| POST | /api/detect/camera/stop | 停止摄像头 |
| POST | /api/detect/camera/frame | 摄像头帧检测（含预警触发） |
| POST | /api/detect/camera/video-save | 保存摄像头录制视频并检测 |
| GET | /api/file/uploads/{filename} | 获取上传图片 |
| GET | /api/file/result_img/{filename} | 获取检测结果图片 |
| GET | /api/file/video_upload/{filename} | 获取上传视频 |
| GET | /api/file/result_video/{filename} | 获取检测结果视频 |
| GET | /api/video-source/list | 获取视频源列表 |
| POST | /api/video-source/add | 添加视频源 |
| PUT | /api/video-source/{source_id} | 更新视频源（修改名称、类型、地址） |
| POST | /api/video-source/test | 测试视频源连接（RTSP/HTTP/文件） |
| POST | /api/video-source/update-status | 更新视频源状态 |
| DELETE | /api/video-source/{source_id} | 删除视频源 |
| GET | /api/video-source/proxy/{source_id}/{path:path} | 视频流代理接口（解决HLS跨域） |
| GET | /api/history/img | 图片检测历史记录(分页，支持日期筛选) |
| DELETE | /api/history/img/{record_id} | 删除图片检测记录 |
| GET | /api/history/video | 视频检测历史记录(分页，支持日期筛选) |
| DELETE | /api/history/video/{record_id} | 删除视频检测记录 |
| GET | /api/alerts/list | 获取预警列表（支持分页和级别筛选） |
| GET | /api/alerts/unread-count | 获取未读预警数量 |
| POST | /api/alerts/mark-read/{alert_id} | 标记单条预警为已读 |
| POST | /api/alerts/mark-all-read | 标记所有预警为已读 |
| DELETE | /api/alerts/{alert_id} | 删除单条预警 |
| DELETE | /api/alerts/batch-delete | 批量删除预警 |
| GET | /api/alerts/statistics | 获取预警统计信息（支持级别筛选，统计所有数据而非当前页） |
| GET | /api/detect/models | 获取可用模型列表（含类别数、模型类型） |
| GET | /api/detect/models/classes | 获取模型可检测的类别列表 |
| POST | /api/detect/models/switch | 切换当前模型 |
| POST | /api/detect/models/upload | 上传新模型 |
| POST | /api/detect/models/rename | 重命名模型显示名称 |
| POST | /api/detect/models/clear-cache | 清除模型缓存 |
| DELETE | /api/detect/models/{model_name} | 删除模型 |
| POST | /api/detect/ai-analyze | 检测结果AI分析 |
| POST | /api/chat | AI问答(SSE流式，支持conversation_id) |
| GET | /api/chat/history | 问答历史 |
| POST | /api/conversation/create | 新建会话 |
| GET | /api/conversation/list | 会话列表 |
| DELETE | /api/conversation/delete/{conv_id} | 删除会话 |
| PUT | /api/conversation/rename/{conv_id} | 重命名会话 |
| GET | /api/conversation/messages/{conv_id} | 获取会话消息 |
| GET | /api/ai-config/get | 获取AI配置 |
| POST | /api/ai-config/save | 保存AI配置（含格式校验） |
| POST | /api/ai-config/validate | 测试AI连接（唯一性校验） |
| POST | /api/ai-config/mark-validated | 标记配置校验通过 |
| GET | /api/ai-config/status | 获取配置校验状态 |
| POST | /api/ai-config/demo-mode | 切换演示模式 |
| GET | /api/ai-config/models | 可用模型列表 |
| GET | /api/ai-config/preset-urls | 预设API地址 |
| GET | /api/admin/users | 获取所有用户列表（仅管理员） |
| POST | /api/admin/users | 创建普通用户（仅管理员） |
| POST | /api/admin/users/change-password | 修改用户密码（仅管理员） |
| DELETE | /api/admin/users/{user_id} | 删除用户（仅管理员） |

## 支持的大模型
- **DeepSeek**：deepseek-chat / deepseek-reasoner
- **OpenAI**：gpt-4o / gpt-4o-mini
- **Kimi**：moonshot-v1-8k / moonshot-v1-32k
- **豆包**：Doubao Pro 32K / Doubao Lite 32K
- **智谱GLM**：glm-4-flash / glm-4 / glm-4-air / glm-4-airx / glm-4-long / glm-z1-air / glm-z1-airx / glm-z1-flash

## 预警系统说明
- **预警级别**：高危(high)、中危(mid)、低危(low)
- **预警类别**：药片缺失(missing)、药片破损(broken)、药片污染(contamination)、药片过期(expired)、药片错放(wrong_type)、裂纹(crack)、缺陷(defect)、低置信度(low_confidence)、质量问题(quality)、其他(other)
- **触发机制**：图片检测、视频检测、摄像头实时检测时自动触发，含时间窗口去重机制
- **置信度阈值**：高危≥0.8、中危≥0.5、低危<0.5
- **正常状态处理**：good/normal/ok类别为正常状态，高置信度不触发预警，仅记录日志；低置信度(<0.3)时提示可能误判

## 代码风格
- 后端：PEP 8、类型标注、模块化路由
- 前端：Vue3 Composition API、组件化、Element Plus
- 数据库：SQLite + WAL模式（高并发友好）

## 更新记录
- 2026-07-05：更新AGENTS.md文档（补充user表avatar_path字段、新增智谱GLM系列模型、同步API端点），数据标注页面优化（类别下拉框初始为空，需手动添加，添加时随机分配颜色；AI辅助标注自动创建缺失类别，格式为0:name、1:name带序号形式；支持按住Ctrl多选上传图片；新增快捷键Ctrl+A上一张、Ctrl+D下一张），模型管理页面优化（表格新增模型类型列；模型类型检测根据文件名前缀（支持yolov1-yolov26，带v和不带v两种格式）和模型文件内容的yaml配置自动识别；自定义训练模型默认显示YOLOv8；切换模型时优化加载状态显示，暂停自动刷新），修复模型管理页面CSS语法错误（style属性改为动态:style绑定）
- 2026-07-03：修复训练进度实时更新问题（从subprocess命令行改为Ultralytics Python API，使用add_callback注册训练事件监听，修复callbacks参数不支持、batch_idx属性不存在问题），修复训练日志实时显示（添加on_train_log回调记录指标数据），修复训练完成后epoch显示问题（显示正确的X/Y格式），修复GPUtil导入问题（使用nvidia-smi命令替代），修复侧边栏子菜单图标显示问题（添加CSS样式确保图标可见），用户管理子菜单图标区分（个人资料管理用User图标，普通用户管理用Users图标），修复视频文件检测和监控探头检测结果中类别统计缺失问题（视频文件检测：恢复use_frontend_stats自动判断——前端发送统计数据时使用前端数据，确保与右侧状态面板一致；无前端数据时使用后端逐帧加权平均计算；监控探头：完全使用前端传递的统计数据——frames、detections、avg_confidence、class_counts，确保与右侧状态面板数据完全一致），添加OpenCV日志级别设置抑制H264/libopenh264警告（移至import cv2之前确保生效），调整编码器优先级为mp4v在前避免libopenh264版本冲突，修复监控探头MediaRecorder崩溃问题（ondataavailable回调中recordedBlobs数组未初始化导致Cannot read properties of undefined错误），优化视频文件检测响应速度（当前端已发送统计数据时，跳过视频逐帧检测、编码、ffmpeg转码等耗时操作，直接复制原始视频并使用前端统计数据生成检测记录，响应时间从几十秒缩短到几百毫秒），修复视频检测类别统计显示格式（检测信息格式：处理31帧，检测43个目标，平均置信度0.78，crack: 30次; contamination: 13次），修复监控探头响应慢问题（subprocess.run添加stdin=subprocess.DEVNULL防止ffmpeg等待输入，摄像头录制流程使用asyncio.to_thread()移到线程池避免阻塞事件循环，修复out.release()在out为None时崩溃问题），优化预警系统（新增GOOD_CLASSES处理逻辑，good/normal/ok类别高置信度不触发预警，低置信度提示可能误判，高危/中危类根据置信度分级处理，摄像头录制改为调用统一的trigger_alerts函数），清理孤立训练目录（删除runs/detect/static/train_runs和static/train_runs中数据库无记录的30个孤立目录），修复训练任务删除逻辑（新增delete_task_directories函数，删除训练任务时同步清理所有相关目录，确保前端删除后后端文件和数据库记录完全清除）
- 2026-07-01：新增摄像头实时检测录制视频功能（前端MediaRecorder录制，后端保存并使用ffmpeg转码为H.264格式，支持预览和下载），预警信息在摄像头录制检测时自动写入，历史记录页面下载文件名根据实际扩展名自动判断，进场视频文字修改（星穹铁道→毕业设计），进场Logo副标题修改为团队信息，实时检测页面按钮垂直对齐优化，视频源管理后端持久化修复，预警统计接口支持级别筛选（统计所有数据而非当前页），新增管理员用户管理功能（查看普通用户登录状态、账号、密码，添加/修改密码/删除普通用户，用户表新增is_admin和login_status字段）
- 2026-06-27：完善数据标注功能（矩形拖拽移动+8控制点缩放、多边形绘制优化+多种完成方式、AI预标注类别筛选下拉框、类别自动编号、点击空白取消选中），AI分析页面优化（占比进度条显示、字段名兼容修复），模型训练详情实时同步更新，后端静态文件缓存控制（NoCacheStaticFiles），修复检测AI分析响应阻塞问题
- 2026-06-26：更新数据库表结构（新增validated、demo_mode、frames_processed字段），更新项目结构（新增runs目录），更新API端点（新增日期筛选参数），更新仪表盘功能（视频可点击播放）
