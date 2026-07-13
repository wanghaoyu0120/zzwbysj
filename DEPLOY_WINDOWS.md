# Windows 部署教程 - 基于大模型与YOLO多介质检测的智能交互平台

> 📚 **项目简介**：本项目是一个融合目标检测（YOLOv8）与AI大模型对话的智能交互平台，支持图片、视频、摄像头等多种介质的实时检测与智能分析。

---

## 1. 环境要求

| 项目 | 版本要求 | 说明 |
|------|---------|------|
| 操作系统 | Windows 10/11 64位 | 推荐 Windows 11 |
| Python | 3.10 - 3.12 | **推荐 Python 3.12** |
| Node.js | 18+ | 推荐 LTS 长期支持版 |
| pnpm | 最新版 | Node.js 包管理器 |
| FFmpeg | 最新版 | 视频转码工具（可选，用于摄像头录制视频转码） |

---

## 2. 安装步骤

### 2.1 安装 Python

**下载地址**：https://www.python.org/downloads/windows/

**安装注意事项**：

> ⚠️ **重要提示**：安装时务必勾选 **Add Python to PATH** 选项！

```
✅ Add Python to PATH          ← 必须勾选
✅ Install pip                  ← 自动勾选
✅ Install Python for all users ← 可选
```

**验证安装**：

```bash
python --version
pip --version
```

**预期输出**：
```
Python 3.12.x
pip 24.x
```

---

### 2.2 安装 Node.js

**下载地址**：https://nodejs.org/

**版本选择**：
- 推荐 **LTS（长期支持版）** - 稳定可靠
- 当前推荐版本：Node.js 20.x LTS

**验证安装**：

```bash
node --version
npm --version
```

**预期输出**：
```
v20.x.x
10.x.x
```

---

### 2.3 安装 pnpm

打开 **PowerShell** 或 **命令提示符（CMD）**，执行：

```bash
npm install -g pnpm
```

**验证安装**：

```bash
pnpm --version
```

**预期输出**：
```
9.x.x
```

---

### 2.4 安装 FFmpeg（可选）

> ⚠️ **注意**：如果需要使用摄像头录制视频功能，必须安装 FFmpeg。

**方式一：使用 winget 安装（推荐）**

打开 **PowerShell**（管理员模式），执行：

```bash
winget install Gyan.FFmpeg
```

**方式二：手动下载安装**

1. 访问 FFmpeg 官网：https://ffmpeg.org/download.html
2. 下载 Windows 版本（推荐 `ffmpeg-release-essentials.zip`）
3. 解压到 `C:\ffmpeg` 目录
4. 将 `C:\ffmpeg\bin` 添加到系统环境变量 `PATH`

**验证安装**：

```bash
ffmpeg --version
```

**预期输出**：
```
ffmpeg version x.x.x-essentials_build-xxxxx
```

---

### 2.5 获取项目代码

1. 解压项目压缩包到任意目录
2. 推荐路径：`D:\smart-platform` 或 `C:\project\smart-platform`

> 💡 **提示**：路径中避免使用中文名称和特殊字符。

**目录结构确认**：
```
D:\smart-platform\
├── backend\
│   ├── main.py
│   ├── db.py
│   ├── requirements.txt
│   ├── weights\
│   │   └── ypbest.pt
│   └── ...
└── frontend\
    ├── package.json
    ├── src\
    │   └── ...
    └── ...
```

---

### 2.6 安装后端依赖

打开终端，进入后端目录：

```bash
cd D:\smart-platform\backend
```

**安装依赖**：

```bash
pip install -r requirements.txt
```

> ⚠️ **注意**：
> - `ultralytics` 库会自动安装 PyTorch CPU 版本（约 500MB）
> - 首次安装需要下载约 600MB 的依赖包，请耐心等待

**下载加速**（强烈推荐）：

如果下载速度较慢，使用清华镜像源：

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

**依赖列表**（requirements.txt 主要内容）：
- `fastapi` - Web 框架
- `uvicorn` - ASGI 服务器
- `httpx` - HTTP 客户端
- `ultralytics` - YOLOv8 目标检测
- `opencv-python-headless` - OpenCV 图像处理
- `python-multipart` - 文件上传
- `Pillow` - 图片处理
- `numpy` - 数值计算
- `PyYAML` - YAML 配置
- `apscheduler` - 定时任务

---

### 2.7 安装前端依赖并构建

> 🚀 **生产部署**：需要执行构建，将前端代码打包到后端目录

```bash
cd D:\smart-platform\frontend
pnpm install
pnpm build
```

**依赖说明**：

> 💡 **提示**：`pnpm install` 会自动安装所有前端依赖，包括：
> - Vue3 + Vue Router
> - Element Plus 组件库
> - ECharts 图表库
> - vue-cropper 头像裁剪组件
> - hls.js 视频流播放组件
> - axios HTTP 客户端

**构建说明**：

> 💡 **提示**：构建完成后，产物会自动输出到 `backend/dist/` 目录，后端服务会自动托管前端页面。

**构建成功标志**：
```
✓ built in xx seconds
```

**可能遇到的问题**：

> ⚠️ **如果构建失败**：
> 1. 清理缓存重新安装：
> ```bash
> rm -rf node_modules pnpm-lock.yaml
> pnpm install
> pnpm build
> ```
> 2. 确保 Node.js 版本 >= 18
> 3. 确保网络连接正常（需要下载依赖包）

---

### 2.8 配置 YOLO 模型

**方式一：手动放置模型文件**

将训练好的 `.pt` 模型文件放入 `backend/weights/` 目录：

```
backend\weights\
├── ypbest.pt           ← 药片检测模型（默认）
├── yolov8n.pt          ← 如果没有自定义模型，系统会自动下载
├── your_model.pt       ← 自定义模型
└── another_model.pt
```

**方式二：在线自动下载**

如果没有自定义模型，系统首次启动时会自动下载 `yolov8n.pt` 预训练模型（约 6MB）。

**方式三：后台管理上传**

> 💡 **提示**：系统部署完成后，可在「模型管理」页面直接上传新的 `.pt` 模型文件。

---

### 2.9 启动服务

```bash
cd D:\smart-platform\backend
python main.py
```

**启动成功标志**：
```
INFO:     Uvicorn running on http://0.0.0.0:5000
INFO:     Application startup complete.
[数据库] 初始化完成，数据库文件: smart_platform.db
[系统] 智能交互平台后端服务已启动
[系统] 默认管理员: admin / admin123
[系统] API文档: http://localhost:5000/docs
[系统] 前端页面: http://localhost:5000
```

**访问系统**：

打开浏览器，访问：**http://localhost:5000**

> 🔐 **默认管理员账号**：
> - 用户名：`admin`
> - 密码：`admin123`

---

## 3. 开发模式（前后端分离热更新）

如果需要修改代码并实时查看效果，使用开发模式：

**终端 1 - 启动后端**：

```bash
cd D:\smart-platform\backend
python main.py
```

**终端 2 - 启动前端开发服务器**：

```bash
cd D:\smart-platform\frontend
pnpm dev
```

**访问开发地址**：http://localhost:3000

> 💡 **提示**：开发模式下，前端会自动代理 API 请求到 5000 端口，无需额外配置 CORS。

### 3.1 开发模式注意事项

- 前端开发服务器默认监听 3000 端口
- 修改前端代码后会自动热更新，无需刷新浏览器
- 修改后端代码后需要重启后端服务
- 数据库文件 `smart_platform.db` 位于 `backend/` 目录下

---

## 4. AI 大模型配置

系统支持多种大模型 API，配置方式如下：

### 4.1 进入配置页面

登录系统后，点击右上角 **「AI配置」** 按钮。

### 4.2 支持的模型

| 模型 | API 地址 | 说明 |
|------|---------|------|
| DeepSeek | https://api.deepseek.com | 性价比高 |
| OpenAI | https://api.openai.com | GPT 系列 |
| Kimi | https://api.moonshot.cn | 国产大模型 |
| 豆包 | https://ark.cn-beijing.volces.com | 字节跳动 |

### 4.3 配置项

| 配置项 | 说明 |
|-------|------|
| API 地址 | 大模型服务商的 API 端点 |
| API Key | 在对应平台申请的秘密密钥 |
| 模型名称 | 如 `deepseek-chat`、`gpt-4o-mini` |

### 4.4 演示模式

> 💡 **提示**：如果暂时没有 API Key，可以开启「演示模式」，系统会使用内置的模拟数据体验 AI 分析功能。

---

## 5. 功能说明

| 功能模块 | 说明 |
|---------|------|
| 🏠 **系统概览** | 仪表盘展示检测数据统计、可视化图表，最近检测记录中视频可点击播放 |
| 🖼️ **图片检测** | 上传单张图片进行 YOLO 检测，支持模型切换和 AI 结果分析 |
| 📹 **实时检测** | 接入摄像头进行实时目标检测，逐帧推理显示结果，支持视频文件上传检测 |
| 🎬 **视频检测** | 上传视频文件，逐帧检测并生成结果视频，统计处理帧数和检测目标数 |
| 🤖 **模型管理** | 上传、查看、切换、重命名、删除不同的 YOLO 模型 |
| 💬 **AI 智能问答** | 与大模型进行流式对话，支持多会话管理 |
| 📊 **AI 分析面板** | 基于检测历史数据的可视化分析，支持日期和检测类型筛选 |
| 📋 **检测记录** | 查看历史检测数据，视频记录支持预览和下载 |
| ⚠️ **预警信息** | 药片检测预警系统，支持多级别预警和统计分析 |
| 🎯 **数据标注** | 矩形框/多边形标注，AI 预标注，数据增强，视频拆帧 |
| 📁 **数据集管理** | ZIP 上传，YOLO 解析，统计分析 |
| 🏋️ **模型训练** | 配置训练参数，实时监控训练进度，支持 CPU 运行 |
| 👥 **用户管理** | 用户信息管理、头像上传（支持自由裁剪） |

---

## 6. 常见问题

### Q1: 端口 5000 被占用

**解决方案**：修改 `backend/main.py` 中的端口配置：

```python
# 找到这行
port = int(os.environ.get("DEPLOY_RUN_PORT", "5000"))
# 修改为其他端口，如 8080
port = int(os.environ.get("DEPLOY_RUN_PORT", "8080"))
```

重启服务后访问：**http://localhost:8080**

---

### Q2: Python 版本不兼容

**症状**：`SyntaxError` 或模块导入失败

**解决方案**：
```bash
# 确认 Python 版本
python --version

# 确保版本在 3.10-3.12 之间
# 如果不是，从 https://www.python.org/downloads/ 下载正确版本
```

---

### Q3: pip 安装超时/下载慢

**解决方案**：
1. 使用国内镜像源：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

2. 或设置全局镜像：
```bash
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

---

### Q4: 摄像头无法访问

**可能原因**：
1. 浏览器未授权摄像头权限
2. 浏览器要求 HTTPS 才能访问摄像头

**解决方案**：
1. 在浏览器地址栏左侧点击「锁」图标 → 允许摄像头权限
2. 或使用 Chrome 启动参数（开发模式）：
```bash
chrome.exe --user-data-dir=C:\ChromeDevSession --allow-insecure-localhost
```

---

### Q5: YOLO 模型加载失败

**可能原因**：
- 模型文件损坏
- 模型格式不兼容
- 文件路径有中文或特殊字符

**解决方案**：
1. 确认 `backend/weights/` 目录下的 `.pt` 文件完整
2. 文件名不要使用中文或空格
3. 重新下载或训练模型

---

### Q7: 前端构建失败

**解决方案**：
```bash
# 清理缓存重新安装
cd frontend
rm -rf node_modules pnpm-lock.yaml
pnpm install
pnpm build
```

---

### Q8: 页面显示空白

**可能原因**：
1. 前端构建未完成或构建失败
2. 后端服务未正确启动
3. 端口被占用
4. 浏览器缓存问题

**解决方案**：

1. **确认前端构建完成**：
```bash
# 检查 backend/dist/ 目录是否存在
dir D:\smart-platform\backend\dist
```

2. **确认后端服务启动**：
```bash
# 检查服务是否在运行
netstat -ano | findstr :5000
```

3. **清除浏览器缓存**：
   - Chrome: `Ctrl + Shift + Delete` → 清除缓存
   - Edge: `Ctrl + Shift + Delete` → 清除缓存

4. **尝试无痕模式**：
   - 使用浏览器无痕模式访问：`Ctrl + Shift + N`

5. **检查控制台错误**：
   - 按 `F12` 打开开发者工具
   - 查看「Console」标签页的错误信息

---

### Q9: 前端构建后页面显示空白

**可能原因**：
- `pnpm build` 失败但未报错
- 前端代码有语法错误

**解决方案**：
```bash
# 重新构建并查看详细输出
cd D:\smart-platform\frontend
pnpm build 2>&1
```

如果有错误，根据错误提示修复后重新构建。

---

### Q10: FFmpeg 未安装导致摄像头录制失败

**症状**：摄像头录制视频后无法播放或转码失败

**解决方案**：

按照 2.4 节的步骤安装 FFmpeg，并确保添加到系统 PATH。

**验证 FFmpeg**：
```bash
ffmpeg --version
```

如果未安装 FFmpeg，系统会使用原始视频格式（可能不兼容浏览器播放）。

---

### Q11: 数据库锁定问题

**症状**：`sqlite3.OperationalError: database is locked`

**解决方案**：

项目已启用 SQLite WAL 模式，如仍有问题：
1. 确保没有多个进程同时写入数据库
2. 重启后端服务
3. 删除 `backend/smart_platform.db` 并重启，系统会自动重建

---

### Q12: AI 分析页面报错 "Cannot read properties of null"

**可能原因**：清空日期筛选器后，代码未正确处理空值

**解决方案**：已修复，确保日期为空时使用空数组而非 null

---

### Q13: 检测类别占比数据不正确

**可能原因**：饼图数据同时从图片和视频检测的文本字段获取，格式不一致

**解决方案**：已修复，改为从 `detections` JSON 字段获取类别统计

---

## 7. 目录说明

| 目录路径 | 用途说明 |
|---------|---------|
| `backend/static/uploads/` | 用户上传的原始图片和视频文件 |
| `backend/static/result_img/` | 图片检测处理后的结果图片 |
| `backend/static/result_video/` | 视频检测处理后的结果视频 |
| `backend/static/avatars/` | 用户头像图片（自动创建） |
| `backend/weights/` | YOLO 模型文件（.pt 格式） |
| `backend/runs/detect/static/train_runs/` | 模型训练结果输出目录 |
| `backend/dist/` | 前端构建产物（生产环境） |
| `backend/smart_platform.db` | SQLite 数据库文件 |

---

## 8. 快速检查清单

部署完成后，确认以下事项：

```
✅ Python 3.10-3.12 已安装并配置 PATH
✅ Node.js 18+ 已安装
✅ pnpm 已安装
✅ FFmpeg 已安装（如需摄像头录制功能）
✅ 后端依赖安装完成（pip install -r requirements.txt）
✅ 前端依赖安装完成（pnpm install）
✅ 前端构建完成（pnpm build，dist 目录存在）
✅ YOLO 模型就位（weights/ypbest.pt）
✅ 服务启动成功（python main.py）
✅ 浏览器访问 http://localhost:5000 正常
✅ 默认账号登录成功（admin/admin123）
✅ 数据库文件 smart_platform.db 已创建
```

---

## 9. 技术支持

如遇问题，请检查：

1. **日志输出**：查看终端中的 `main.py` 运行日志
2. **控制台错误**：浏览器按 `F12` 查看前端控制台错误
3. **环境变量**：确认 PATH 配置正确

---

> 📝 **版本信息**：本教程适用于项目最新版本。
>
> 🔗 **相关文档**：
> - [项目设计文档](./DESIGN.md)
> - [项目架构文档](./AGENTS.md)
>
> 📅 **更新记录**：
> - 2026-07-02：完善部署文档，新增 FFmpeg 安装步骤，新增前端依赖说明（vue-cropper等），新增页面空白问题排查（Q8-Q9），新增头像功能说明，更新目录说明（新增 avatars 目录），更新检查清单
> - 2026-07-01：新增摄像头实时检测录制视频功能（需安装ffmpeg），更新部署步骤说明，新增视频格式兼容性要求（H.264编码），更新进场页文字修改说明
> - 2026-06-26：更新功能说明（新增 AI 分析面板、预警信息、数据标注等），新增常见问题（Q8-Q9），更新目录说明（新增 runs 目录）
