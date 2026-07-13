# AGENTS1.0.md - 智能交互平台项目全面指南（2026.07 版）

## 项目概览

基于大语言模型与 YOLO 多介质检测的智能交互平台（毕业设计系统）。集 **AI 智能问答、目标检测、数据标注、数据集管理、模型训练、预警系统、视频源管理** 于一体的全栈应用。

- **前端**：Vue3 + Element Plus + Vite + ECharts
- **后端**：Python FastAPI + SQLite + Ultralytics + OpenCV
- **核心特色**：
  - 星穹铁道风格进场动画
  - AI 对话流式 SSE 输出
  - YOLO 图片 / 视频 / 摄像头实时检测
  - 完整数据标注工具（矩形 / 多边形、AI 预标注、视频拆帧）
  - 数据集 ZIP 上传、YOLO 格式解析
  - 模型训练全流程（配置 → 监控 → 结果下载）
  - 预警系统（多级告警、自动触发）
  - 视频源管理（RTSP / HTTP / 文件，HLS 代理）
  - 管理员用户管理 + 头像上传裁剪

---

## 项目目录结构

```
/workspace/projects/
├── .coze                       # 部署配置文件
├── .gitignore
├── AGENTS.md                   # 项目架构文档（保留原版本）
├── AGENTS1.0.md                # 本文件 — 1.0 全面版
├── DESIGN.md                   # 设计规范文档
├── DEPLOY_WINDOWS.md           # Windows 部署教程
│
├── backend/                    # Python 后端
│   ├── main.py                 # FastAPI 入口（注册路由、跨域、静态文件、缓存控制）
│   ├── db.py                   # SQLite 初始化（WAL 模式，10 张表）
│   ├── requirements.txt        # Python 依赖
│   ├── start.sh                # Linux 启动脚本
│   ├── smart_platform.db       # SQLite 数据库文件
│   ├── yolov8n.pt              # YOLOv8n 预训练模型（放在根目录）
│   ├── dataset_db.json         # 数据集元数据（JSON 文件存储）
│   ├── train_db.json           # 训练任务元数据
│   │
│   ├── auth.py                 # 登录 / 注册 / 用户管理 / 头像
│   ├── chat_api.py             # AI 问答（SSE 流式 + 会话上下文）
│   ├── conversation_api.py     # 会话 CRUD（新建 / 切换 / 删除 / 重命名）
│   ├── ai_config_api.py        # AI 配置（多模型、API Key、演示模式）
│   ├── detect_api.py           # 检测模块核心（图片 / 视频 / 摄像头 / 模型管理 / 预警触发）
│   ├── detect_ai_api.py        # 检测结果 AI 分析（SSE 流式）
│   ├── dashboard_api.py        # 仪表盘统计
│   ├── annotation_api.py       # 数据标注 API（上传 / 保存 / AI 预标注 / 增强 / 拆帧 / 导出）
│   ├── dataset_api.py          # 数据集管理（ZIP 上传 / YOLO 解析 / 列表 / 导出）
│   ├── train_api.py            # 模型训练（配置 / 启动 / 监控 / 停止 / 结果下载）
│   ├── alert_api.py            # 预警信息（列表 / 统计 / 已读 / 删除）
│   ├── video_source_api.py     # 视频源管理（增删改查 / HLS 代理 / 测试）
│   │
│   ├── weights/                # 模型权重目录
│   │   ├── ypbest.pt           # 药片检测默认模型（~6MB）
│   │   ├── model_names.json    # 自定义模型显示名映射
│   │   └── .gitkeep
│   │
│   ├── static/                 # 静态文件与上传目录
│   │   ├── uploads/            # 上传原图（检测用）
│   │   ├── video_upload/       # 上传原视频
│   │   ├── result_img/         # 图片检测结果
│   │   ├── result_video/       # 视频检测结果
│   │   ├── video/              # 进场视频（entrance.mp4）
│   │   ├── images/             # 静态图片（login_bg.jpg 等）
│   │   ├── annotation/         # 数据标注目录
│   │   │   ├── uploads/        # 标注图片源文件
│   │   │   ├── results/        # 标注结果图
│   │   │   ├── augmented/      # 数据增强后图片
│   │   │   └── annotations.json  # 标注数据（JSON 文件存储）
│   │   ├── datasets/           # 解析后的数据集目录
│   │   ├── training_runs/      # 训练任务输出
│   │   ├── augment_preview/    # 增强预览图
│   │   ├── enhanced/           # 增强后数据
│   │   └── annotations/        # （历史保留）标注文件目录
│   │
│   ├── runs/                   # YOLO 训练产物目录
│   │   └── detect/static/train_runs/  # 训练权重与日志
│   │
│   └── dist/                   # 前端构建产物（后端静态托管）
│
├── frontend/                   # Vue3 前端
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── pnpm-lock.yaml
│   ├── pnpm-workspace.yaml
│   └── src/
│       ├── main.js             # 入口
│       ├── App.vue
│       ├── api/
│       │   └── request.js      # Axios 封装（统一请求/响应拦截）
│       ├── router/
│       │   └── index.js        # 路由配置
│       ├── components/
│       │   ├── AiConfigModal.vue       # AI 配置弹窗（Dify 风格）
│       │   ├── StarRailTransition.vue  # 星穹铁道进场动画
│       │   └── VideoSourceModal.vue    # 视频源管理弹窗
│       └── views/
│           ├── SplashVideo.vue         # 进场视频页
│           ├── SplashLogo.vue          # 品牌展示页
│           ├── Login.vue               # 登录页
│           ├── Register.vue            # 注册页
│           ├── MainLayout.vue          # 主布局（侧边栏 + 顶栏）
│           ├── Dashboard.vue           # 仪表盘（ECharts）
│           ├── Chat.vue                # AI 对话（豆包风格）
│           ├── Annotation.vue          # 数据标注（矩形/多边形/AI预标注）
│           ├── Dataset.vue             # 数据集管理（ZIP 上传）
│           ├── Train.vue               # 模型训练（配置+监控）
│           ├── DetectImage.vue         # 图片检测
│           ├── DetectRealtime.vue      # 实时检测（摄像头/视频/监控探头）
│           ├── VideoSource.vue         # 视频源管理
│           ├── History.vue             # 历史记录
│           ├── Alerts.vue              # 预警信息
│           ├── ModelManage.vue         # 模型管理
│           ├── AiAnalyze.vue           # AI 分析面板
│           ├── UserManage.vue          # 个人资料 / 头像
│           └── AdminUserManage.vue     # 管理员用户管理
│
└── assets/                     # 项目资源文件（截图等）
```

---

## 数据库表结构（10 张）

| 序号 | 表名 | 关键字段 | 说明 |
|------|------|----------|------|
| 1 | **user** | id, username, password, login_count, is_admin, login_status, avatar_path, create_time | 用户表（管理员/普通用户） |
| 2 | **conversation** | id, user_id, title, created_at, updated_at | 会话表 |
| 3 | **chat_record** | id, user_id, conversation_id, question, answer, create_time | 问答记录表 |
| 4 | **ai_config** | id, user_id, api_url, api_key, model, validated, demo_mode, created_at, updated_at | AI 配置表 |
| 5 | **detect_img_record** | id, user_id, orig_path, result_path, detect_content, detections, create_time | 图片检测记录 |
| 6 | **detect_video_record** | id, user_id, orig_path, result_path, detect_info, duration, detections, frames_processed, create_time | 视频检测记录 |
| 7 | **system_log** | id, log_type, log_content, create_time | 系统日志 |
| 8 | **alert_record** | id, user_id, level, category, content, source, detect_type, confidence, detected_class, is_read, create_time | 预警记录表 |
| 9 | **video_source** | id, user_id, name, url, type, status, create_time | 视频源表 |
| 10 | **sqlite_sequence** | — | 自增序列（SQLite 内置） |

> 说明：数据集、训练任务、标注数据以 JSON 文件形式存储（dataset_db.json / train_db.json / annotations.json），不经过 SQLite，开发更灵活。

---

## 功能模块详解

### 1. 系统认证（auth.py）
- **登录 / 注册**：密码明文存储（开发模式），登录状态写入 session
- **用户信息**：头像上传（支持 base64 裁剪图片）、修改用户名 / 密码
- **管理员功能**：查看所有用户、添加用户、修改密码、删除用户、登录状态监控
- **默认账号**：admin / admin123（管理员）

### 2. AI 对话（chat_api.py + conversation_api.py）
- **流式 SSE**：基于 httpx 流式转发，打字机效果
- **会话管理**：新建 / 切换 / 删除 / 重命名 / 历史消息
- **上下文**：自动拼接会话历史
- **多模型**：DeepSeek / OpenAI / Kimi / 豆包

### 3. AI 配置（ai_config_api.py）
- API 地址 / Key / 模型配置
- **演示模式**：无 API Key 时模拟响应
- **预设 URL 列表**：常见大模型 API 地址一键填入
- **唯一性校验**：配置失败时全局禁用 AI 调用

### 4. 图片检测（detect_api.py）
- **接口**：`POST /api/detect/image`
- **参数**：image 文件、model_name、conf（置信度）
- **流程**：接收图片 → 加载 YOLO 模型 → 推理 → 绘制框 → 保存结果 → 返回
- **模型缓存**：L  RU 缓存，减少重复加载

### 5. 视频检测（detect_api.py）
- **接口**：`POST /api/detect/video`
- **功能**：逐帧检测 + 绘制 + 编码输出
- **优化**：前端已发统计数据时跳过逐帧检测，直接复制原视频（加速响应）
- **预警触发**：检测到异常类别自动写入 alert_record

### 6. 摄像头实时检测（detect_api.py + DetectRealtime.vue）
- **接口**：
  - `POST /api/detect/camera/start` - 启动
  - `POST /api/detect/camera/frame` - 单帧检测（含预警）
  - `POST /api/detect/camera/video-save` - 保存录制视频
  - `POST /api/detect/camera/stop` - 停止
- **前端录制**：MediaRecorder API，录制后上传后端转码
- **监控探头**：四宫格 / 九宫格布局，支持 RTSP / HTTP 流

### 7. 数据标注（annotation_api.py + Annotation.vue）
- **画布**：HTML5 Canvas 原生实现
- **形状**：矩形（拖拽 + 8 控制点缩放）、多边形（顶点编辑）
- **AI 预标注**：调用 YOLO 模型自动标注，支持类别筛选
- **视频拆帧**：上传视频按 fps 或总帧数拆解
- **数据增强**：翻转 / 亮度 / 对比度 / 饱和度 / 旋转 / 缩放
- **导出**：YOLO 格式 ZIP（images/ + labels/ + data.yaml）
- **存储**：annotations.json（文件模式）+ static/annotation/ 目录

### 8. 数据集管理（dataset_api.py + Dataset.vue）
- **上传**：ZIP 文件拖拽上传，自动识别 YOLO 结构
- **解析**：images/ + labels/ + data.yaml
- **列表**：数据集名称、图片数、标注数、类别数、大小
- **详情**：类别分布、图片预览（带标注框）、YAML 内容
- **导出**：重新打包 ZIP 下载
- **存储**：dataset_db.json 元数据 + static/datasets/ 目录

### 9. 模型训练（train_api.py + Train.vue）
- **训练引擎**：Ultralytics Python API（非命令行）
- **回调监听**：on_train_epoch_end / on_train_log 实时记录进度
- **接口**：
  - `GET /api/train/presets` - 预设场景
  - `POST /api/train/start` - 启动训练
  - `GET /api/train/status/{task_id}` - 任务详情（实时）
  - `POST /api/train/stop/{task_id}` - 停止训练
  - `GET /api/train/download/{task_id}/{filename}` - 下载产物
- **产物**：best.pt / last.pt / results.png / 混淆矩阵 / 日志

### 10. 模型管理（detect_api.py + ModelManage.vue）
- **列表**：扫描 weights/ 目录下所有 .pt 文件
- **自定义名称**：model_names.json 映射显示名
- **切换模型**：前端选择，后端按 model_name 加载
- **上传模型**：上传 .pt 到 weights/
- **重命名 / 删除**：操作文件 + 更新配置
- **清缓存**：卸载已加载模型

### 11. 预警系统（alert_api.py + Alerts.vue）
- **触发源**：图片检测 / 视频检测 / 摄像头检测
- **级别**：高危(high) / 中危(mid) / 低危(low)
- **类别**：药片缺失 / 破损 / 污染 / 过期 / 错放 / 裂纹 / 缺陷 / 低置信度 等
- **特殊处理**：good / normal / ok 类别（正常状态）高置信度不触发预警
- **功能**：分页列表、未读计数、标记已读、批量删除、统计图表

### 12. 视频源管理（video_source_api.py + VideoSource.vue）
- **支持类型**：RTSP / HTTP / 本地文件
- **功能**：添加 / 编辑 / 删除 / 状态切换 / 连接测试
- **HLS 代理**：`/api/video-source/proxy/{id}/{path}` 解决跨域
- **实时检测**：多宫格展示，选中可录制保存

### 13. 仪表盘（dashboard_api.py + Dashboard.vue）
- **统计卡片**：用户数 / 检测次数 / 预警数 / 模型数
- **ECharts**：趋势图、饼图、柱状图
- **视频记录**：可点击直接播放

### 14. 检测 AI 分析（detect_ai_api.py + AiAnalyze.vue）
- **功能**：检测完成后自动将结果传给大模型生成专业分析
- **SSE 流式**：逐字输出分析报告
- **展示**：KPI 卡片 + 可视化图表 + 占比进度条

### 15. 进场动画（StarRailTransition.vue / SplashVideo.vue）
- **星穹铁道风格**：深空蓝渐变 + 金色星芒 + 轨道元素
- **时长**：3.5 秒（可跳过）
- **降级**：视频加载失败时自动切换 Logo 动画

---

## 完整 API 端点列表

### 认证 & 用户
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/register | 用户注册 |
| POST | /api/login | 用户登录 |
| GET | /api/userinfo | 获取用户信息 |
| POST | /api/logout | 退出登录 |
| POST | /api/user/change-username | 修改用户名 |
| POST | /api/user/change-password | 修改密码 |
| POST | /api/user/upload-avatar | 上传头像（base64 裁剪图） |
| GET | /api/user/avatar/{filename} | 获取头像 |
| GET | /api/admin/users | 管理员-用户列表 |
| POST | /api/admin/users | 管理员-创建用户 |
| POST | /api/admin/users/change-password | 管理员-修改密码 |
| DELETE | /api/admin/users/{user_id} | 管理员-删除用户 |

### AI 对话 & 会话
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/chat | AI 问答（SSE 流式） |
| GET | /api/chat/history | 问答历史 |
| POST | /api/conversation/create | 新建会话 |
| GET | /api/conversation/list | 会话列表 |
| GET | /api/conversation/messages/{id} | 会话消息 |
| PUT | /api/conversation/rename/{id} | 重命名会话 |
| DELETE | /api/conversation/delete/{id} | 删除会话 |

### AI 配置
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/ai-config/get | 获取配置 |
| POST | /api/ai-config/save | 保存配置 |
| POST | /api/ai-config/validate | 测试连接 |
| POST | /api/ai-config/mark-validated | 标记校验通过 |
| GET | /api/ai-config/status | 校验状态 |
| GET | /api/ai-config/models | 可用模型列表 |
| GET | /api/ai-config/preset-urls | 预设 API 地址 |
| POST | /api/ai-config/demo-mode | 切换演示模式 |

### 检测模块
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/detect/image | 图片检测 |
| POST | /api/detect/video | 视频检测 |
| POST | /api/detect/video/save-record | 保存视频检测记录 |
| POST | /api/detect/video-record | 保存实时录制记录 |
| POST | /api/detect/camera/start | 启动摄像头 |
| POST | /api/detect/camera/stop | 停止摄像头 |
| POST | /api/detect/camera/frame | 单帧检测（含预警） |
| POST | /api/detect/camera/video-save | 保存录制视频 |
| POST | /api/detect/ai-analyze | 检测结果 AI 分析（SSE） |
| GET | /api/detect/models | 模型列表 |
| GET | /api/detect/models/classes | 模型类别列表 |
| POST | /api/detect/models/switch | 切换当前模型 |
| POST | /api/detect/models/upload | 上传新模型 |
| POST | /api/detect/models/rename | 重命名模型 |
| POST | /api/detect/models/clear-cache | 清模型缓存 |
| DELETE | /api/detect/models/{name} | 删除模型 |

### 文件访问（检测相关）
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/file/uploads/{filename} | 原图访问 |
| GET | /api/file/result_img/{filename} | 检测结果图 |
| GET | /api/file/video_upload/{filename} | 上传视频 |
| GET | /api/file/result_video/{filename} | 检测结果视频 |

### 历史记录
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/history/img | 图片检测历史（分页 + 日期筛选） |
| DELETE | /api/history/img/{id} | 删除图片记录 |
| GET | /api/history/video | 视频检测历史（分页 + 日期筛选） |
| DELETE | /api/history/video/{id} | 删除视频记录 |

### 数据标注
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/annotation/list | 标注图片列表 |
| GET | /api/annotation/get/{id} | 单张标注详情 |
| GET | /api/annotation/categories | 标注类别列表 |
| POST | /api/annotation/upload-image | 上传标注图片 |
| POST | /api/annotation/save | 保存标注 |
| POST | /api/annotation/ai-detect | AI 预标注 |
| POST | /api/annotation/augment-preview | 数据增强预览 |
| POST | /api/annotation/augment | 应用数据增强 |
| POST | /api/annotation/extract-frames | 视频拆帧 |
| POST | /api/annotation/export | 导出 YOLO 数据集 ZIP |

### 数据集管理
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/dataset/upload | 上传数据集 ZIP |
| GET | /api/dataset/list | 数据集列表 |
| GET | /api/dataset/{id} | 数据集详情 |
| DELETE | /api/dataset/{id} | 删除数据集 |
| POST | /api/dataset/batch-delete | 批量删除 |
| GET | /api/dataset/export/{id} | 导出数据集 ZIP |
| GET | /api/dataset/classes/{id} | 数据集类别列表 |
| GET | /api/dataset/image-with-labels/{id}/{name} | 单张带标注预览 |

### 模型训练
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/train/presets | 训练预设场景 |
| GET | /api/train/models | 可用模型列表 |
| GET | /api/train/dataset/{id}/classes | 数据集类别 |
| POST | /api/train/start | 启动训练任务 |
| GET | /api/train/list | 任务列表 |
| GET | /api/train/status/{task_id} | 任务详情（实时进度） |
| POST | /api/train/stop/{task_id} | 停止任务 |
| DELETE | /api/train/delete/{task_id} | 删除任务 |
| DELETE | /api/train/clear-all | 清空所有任务 |
| GET | /api/train/results/{task_id} | 训练结果摘要 |
| GET | /api/train/resources | 系统资源（CPU/内存/GPU） |
| GET | /api/train/download/{task_id}/{file} | 下载产物文件 |
| GET | /api/train/download-weights/{name} | 下载权重 |

### 预警系统
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/alerts/list | 预警列表（分页 + 级别筛选） |
| GET | /api/alerts/unread-count | 未读数量 |
| POST | /api/alerts/mark-read/{id} | 标记单条已读 |
| POST | /api/alerts/mark-all-read | 全部标记已读 |
| DELETE | /api/alerts/{id} | 删除单条 |
| DELETE | /api/alerts/batch-delete | 批量删除 |
| GET | /api/alerts/statistics | 统计数据 |

### 视频源管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/video-source/list | 视频源列表 |
| POST | /api/video-source/add | 添加视频源 |
| PUT | /api/video-source/{id} | 更新视频源 |
| DELETE | /api/video-source/{id} | 删除视频源 |
| POST | /api/video-source/test | 测试连接 |
| POST | /api/video-source/update-status | 更新状态 |
| GET | /api/video-source/proxy/{id}/{path:path} | HLS 流代理 |

### 仪表盘
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/dashboard | 仪表盘统计数据 |

### 系统
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 健康检查 |

---

## 前端路由表

| 路径 | 组件 | 说明 |
|------|------|------|
| /splash | SplashVideo | 进场视频 |
| /splash-logo | SplashLogo | Logo 动画 |
| /login | Login | 登录 |
| /register | Register | 注册 |
| / | MainLayout | 主布局 |
| /dashboard | Dashboard | 仪表盘 |
| /chat | Chat | AI 对话 |
| /annotation | Annotation | 数据标注 |
| /dataset | Dataset | 数据集管理 |
| /train | Train | 模型训练 |
| /detect-image | DetectImage | 图片检测 |
| /detect-realtime | DetectRealtime | 实时检测 |
| /video-source | VideoSource | 视频源管理 |
| /history | History | 历史记录 |
| /alerts | Alerts | 预警信息 |
| /model-manage | ModelManage | 模型管理 |
| /ai-analyze | AiAnalyze | AI 分析面板 |
| /user-manage | UserManage | 个人资料 |
| /admin-user-manage | AdminUserManage | 管理员用户管理 |

---

## 关键技术点

### 后端
- **FastAPI**：异步 + 类型标注 + 自动文档（/docs）
- **Ultralytics Python API**：使用回调机制实时监听训练进度（on_train_epoch_end / on_train_log），比命令行解析更稳定
- **OpenCV**：视频编解码、摄像头帧处理、标注绘制
- **SQLite WAL**：高并发写入友好
- **静态文件缓存控制**：NoCacheStaticFiles 避免前端缓存问题
- **跨域**：CORS 中间件（开发模式）
- **GPU 检测**：优先用 nvidia-smi 命令获取 GPU 信息，GPUtil 兜底

### 前端
- **Vue3 Composition API** + Element Plus
- **ECharts**：数据可视化
- **Axios 封装**：统一拦截器、token 管理
- **SSE 流式**：EventSource / fetch reader 处理打字机效果
- **Canvas 标注**：原生实现矩形 / 多边形绘制与编辑
- **MediaRecorder**：摄像头 / 屏幕录制
- **Vite 代理**：开发模式代理 /api 到后端 5000 端口

---

## 设计风格（DESIGN.md 摘要）

- **气质**：星穹铁道科技感 + 深蓝专业感
- **主色**：Element Plus 蓝 #409eff
- **侧边栏**：深色 #001529
- **成功色**：#67c23a
- **警告色**：#e6a23c
- **危险色**：#f56c6c
- **卡片圆角**：8px（普通）→ 16px（登录）
- **动画**：3.5s 星穹铁道进场（可跳过）

---

## 启动方式

### Windows 部署（生产模式）
```bash
# 安装依赖
cd frontend && pnpm install && pnpm build
cd ../backend && pip install -r requirements.txt

# 启动（后端托管前端）
python main.py
# 访问 http://localhost:5000
```

### 开发模式（前后端分离）
```bash
# 终端1：后端
cd backend && python main.py        # 端口 5000

# 终端2：前端
cd frontend && pnpm dev             # 端口 3000，自动代理 /api
# 访问 http://localhost:3000
```

### 默认账号
- **管理员**：admin / admin123
- **普通用户**：自行注册

---

## 依赖清单（Python）
```
fastapi
uvicorn
python-multipart
python-jose[cryptography]
passlib[bcrypt]
httpx
ultralytics
opencv-python
numpy
pillow
pydantic
aiofiles
```
> 以 backend/requirements.txt 为准

---

## 常见问题排查

### 模型加载失败
1. 检查 `backend/weights/` 目录是否有 .pt 文件
2. 检查 yolov8n.pt 是否在 backend/ 根目录
3. 确保 ultralytics 版本兼容（推荐 8.x）

### 视频检测无输出
1. 确认 ffmpeg 已安装（环境变量 PATH 可用）
2. 检查 OpenCV 编码器（mp4v / avc1）
3. 查看后端控制台是否有 H264 警告（正常现象，不影响功能）

### 训练不启动
1. 检查数据集路径是否正确
2. 确认 ultralytics 已安装：`pip show ultralytics`
3. 查看 train_db.json 中的任务状态

### 数据标注不显示图片
1. 检查 `backend/static/annotation/uploads/` 目录权限
2. 确认 annotations.json 格式正确
3. 浏览器控制台查看 404 错误

### 预警不触发
1. 检测类别是否匹配预警规则
2. good/normal/ok 类别高置信度不触发（属于正常）
3. 检查 alert_record 表数据

---

## 更新记录

- **2026-07-03 v1.0**：全面整理项目结构，完善所有 API 文档，补充数据库表、前端路由、常见问题排查
