# =============================================
# 基于大模型与YOLO多介质检测的智能交互平台
# FastAPI主入口 - 路由注册、跨域配置、静态文件服务
# =============================================

import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.middleware.sessions import SessionMiddleware
from fastapi.staticfiles import StaticFiles

# 导入数据库初始化
from db import init_db

# 导入各业务模块路由
from auth import router as auth_router
from chat_api import router as chat_router
from detect_api import router as detect_router
from dashboard_api import router as dashboard_router
from conversation_api import router as conversation_router
from ai_config_api import router as ai_config_router
from detect_ai_api import router as detect_ai_router
from annotation_api import router as annotation_router
from dataset_api import router as dataset_router
from train_api import router as train_router
from alert_api import router as alert_router
from video_source_api import router as video_source_router

# ========== 创建FastAPI应用 ==========
app = FastAPI(
    title="基于大模型与YOLO多介质检测的智能交互平台",
    description="毕业设计 - 智能交互平台后端API",
    version="1.0.0"
)

# ========== 跨域配置（前后端分离联调必须） ==========
# 前端axios设置了withCredentials: true，后端必须allow_credentials=True
# 此时allow_origins不能使用["*"]，需要指定具体源
# 获取当前部署域名作为允许源
import os as _os
_default_origin = f"https://{_os.environ.get('COZE_PROJECT_DOMAIN_DEFAULT', 'localhost:5000')}"
_cors_origins = [
    "http://localhost:3000",      # Vite开发服务器
    "http://localhost:5000",      # 本地后端
    "http://127.0.0.1:5000",
    "http://127.0.0.1:3000",
    _default_origin,              # 部署域名
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== Session中间件（用于登录状态管理） ==========
# samesite和secure需要根据部署环境配置
_session_same_site = "lax"
_session_secure = False
if _os.environ.get("COZE_PROJECT_ENV") == "PROD":
    _session_same_site = "none"
    _session_secure = True
app.add_middleware(
    SessionMiddleware,
    secret_key="smart_platform_secret_key_2024",
    same_site=_session_same_site,
    https_only=_session_secure,
)

# ========== 注册业务路由（必须在静态文件挂载之前） ==========
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(detect_router)
app.include_router(dashboard_router)
app.include_router(conversation_router)
app.include_router(ai_config_router)
app.include_router(detect_ai_router)
app.include_router(annotation_router)
app.include_router(dataset_router)
app.include_router(train_router)
app.include_router(alert_router)
app.include_router(video_source_router)

# ========== 挂载静态文件目录 ==========
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DIST_DIR = os.path.join(BASE_DIR, "dist")  # 前端构建产物

# 确保静态目录存在
for subdir in ["uploads", "video_upload", "result_img", "result_video", "images", "video", "annotation/uploads", "annotation/results", "annotation/augmented"]:
    os.makedirs(os.path.join(STATIC_DIR, subdir), exist_ok=True)

# 自定义静态文件服务类，添加缓存控制
class NoCacheStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

# 挂载 /static 路径到 backend/static 目录（包含uploads、images等）
if os.path.exists(STATIC_DIR):
    app.mount("/static", NoCacheStaticFiles(directory=STATIC_DIR), name="static")

# 挂载 /api/file 路径到 backend/static 目录（用于API返回文件URL）
if os.path.exists(STATIC_DIR):
    app.mount("/api/file", NoCacheStaticFiles(directory=STATIC_DIR), name="api-file")

# 挂载前端构建产物
if os.path.exists(DIST_DIR):
    app.mount("/assets", NoCacheStaticFiles(directory=os.path.join(DIST_DIR, "assets")), name="assets")


# ========== 缓存控制中间件 ==========
@app.middleware("http")
async def cache_control_middleware(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/assets/") or path.endswith(".js") or path.endswith(".css") or path.endswith(".png") or path.endswith(".jpg"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# ========== 健康检查 ==========
@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


# ========== SPA前端路由兜底（必须在最后） ==========
# 当前端构建产物存在时，托管前端页面
# API路由已优先注册，不会被此兜底拦截
@app.get("/{path:path}")
async def serve_spa(request: Request, path: str = ""):
    """
    SPA路由兜底：所有非API请求都返回index.html
    让Vue Router处理前端路由
    """
    # 如果dist目录不存在，返回提示信息
    if not os.path.exists(DIST_DIR):
        return {
            "message": "智能交互平台后端运行中",
            "hint": "请构建前端: cd frontend && pnpm build, 或开发模式: pnpm dev"
        }

    # 尝试匹配dist中的静态文件（js/css/img等）
    file_path = os.path.join(DIST_DIR, path)
    if path and os.path.isfile(file_path):
        return FileResponse(file_path)

    # 其他所有路径返回index.html（SPA前端路由处理）
    index_path = os.path.join(DIST_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)

    return {"message": "智能交互平台后端运行中"}


# ========== 启动事件：初始化数据库 ==========
@app.on_event("startup")
def startup():
    """应用启动时自动初始化数据库"""
    os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
    os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'loglevel=quiet'
    import warnings
    warnings.filterwarnings('ignore')
    init_db()
    port = int(os.environ.get("DEPLOY_RUN_PORT", "5000"))
    print("[系统] 智能交互平台后端服务已启动")
    print("[系统] 默认管理员: admin / admin123")
    print(f"[系统] API文档(Swagger): http://localhost:{port}/docs")
    print(f"[系统] API文档(ReDoc): http://localhost:{port}/redoc")
    if os.path.exists(DIST_DIR):
        print(f"[系统] 前端页面: http://localhost:{port}")
    else:
        print("[系统] 前端未构建，请执行: cd frontend && pnpm build")


# ========== 直接用Python运行本文件启动服务 ==========
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("DEPLOY_RUN_PORT", "5000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=(os.environ.get("COZE_PROJECT_ENV") != "PROD"))
