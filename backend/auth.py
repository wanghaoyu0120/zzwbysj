# =============================================
# 基于大模型与YOLO多介质检测的智能交互平台
# 用户认证模块 - 登录校验、用户信息查询
# =============================================

from typing import Optional
from fastapi import APIRouter, HTTPException, Request, File, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from db import get_db
import os
import uuid

# 创建认证路由器
router = APIRouter(prefix="/api", tags=["认证模块"])


class LoginRequest(BaseModel):
    """登录请求体模型"""
    username: str
    password: str


class RegisterRequest(BaseModel):
    """注册请求体模型"""
    username: str
    password: str


@router.post("/register")
def register(req: RegisterRequest):
    """
    用户注册接口
    - 校验用户名是否已存在
    - 注册成功后自动创建默认AI配置
    """
    username = req.username.strip()
    password = req.password.strip()

    if not username or not password:
        raise HTTPException(status_code=400, detail="用户名和密码不能为空")

    if len(username) < 2 or len(username) > 20:
        raise HTTPException(status_code=400, detail="用户名长度需在2-20个字符之间")

    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码长度不能少于6个字符")

    conn = get_db()
    cursor = conn.cursor()

    # 检查用户名是否已存在
    cursor.execute("SELECT id FROM user WHERE username=?", (username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="用户名已存在，请换一个")

    # 插入新用户
    cursor.execute(
        "INSERT INTO user (username, password, login_count) VALUES (?, ?, 0)",
        (username, password)
    )
    user_id = cursor.lastrowid

    # 为新用户创建默认AI配置
    cursor.execute(
        "INSERT INTO ai_config (user_id) VALUES (?)",
        (user_id,)
    )

    # 记录系统日志
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("register", f"新用户注册: {username}")
    )

    conn.commit()
    conn.close()

    return {
        "code": 200,
        "message": "注册成功",
        "data": {"user_id": user_id, "username": username}
    }


@router.post("/login")
def login(req: LoginRequest, request: Request):
    """
    用户登录接口
    - 校验用户名密码
    - 登录成功后累加登录次数
    - 将用户ID存入session
    """
    conn = get_db()
    cursor = conn.cursor()

    # 查询用户
    cursor.execute(
        "SELECT id, username, password, login_count FROM user WHERE username=?",
        (req.username,)
    )
    user = cursor.fetchone()

    if not user or user["password"] != req.password:
        conn.close()
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 累加登录次数并设置登录状态
    new_count = user["login_count"] + 1
    cursor.execute(
        "UPDATE user SET login_count=?, login_status=1 WHERE id=?",
        (new_count, user["id"])
    )

    # 记录系统日志
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("login", f"用户 {req.username} 登录系统")
    )

    conn.commit()

    # 将用户信息存入session
    request.session["user_id"] = user["id"]
    request.session["username"] = user["username"]

    conn.close()

    return {
        "code": 200,
        "message": "登录成功",
        "data": {
            "user_id": user["id"],
            "username": user["username"],
            "login_count": new_count
        }
    }


@router.get("/userinfo")
def get_userinfo(request: Request):
    """获取当前登录用户信息"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, password, login_count, is_admin, create_time, avatar_path FROM user WHERE id=?", (user_id,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")

    avatar_url = f"/api/user/avatar/{user['avatar_path']}" if user["avatar_path"] else ""

    return {
        "code": 200,
        "data": {
            "user_id": user["id"],
            "username": user["username"],
            "password": user["password"],
            "login_count": user["login_count"],
            "is_admin": user["is_admin"],
            "create_time": user["create_time"],
            "avatar_path": user["avatar_path"],
            "avatar_url": avatar_url
        }
    }


@router.post("/logout")
def logout(request: Request):
    """退出登录，清除session，更新登录状态"""
    user_id = request.session.get("user_id")
    if user_id:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("UPDATE user SET login_status=0 WHERE id=?", (user_id,))
        conn.commit()
        conn.close()
    request.session.clear()
    return {"code": 200, "message": "退出成功"}


# =============================================
# 管理员用户管理接口 - 查看/管理普通用户
# =============================================

class AdminChangePasswordRequest(BaseModel):
    """管理员修改用户密码请求体"""
    user_id: int
    new_password: str


@router.get("/admin/users")
async def get_users(request: Request):
    """
    获取所有用户列表（仅管理员）
    - 查看普通用户的登录状态、账号、密码
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT is_admin FROM user WHERE id=?", (user_id,))
    user = cursor.fetchone()
    if not user or user["is_admin"] != 1:
        conn.close()
        raise HTTPException(status_code=403, detail="权限不足，仅管理员可访问")

    cursor.execute("""
        SELECT id, username, password, login_count, is_admin, login_status, create_time 
        FROM user ORDER BY is_admin DESC, create_time DESC
    """)
    users = cursor.fetchall()

    user_list = []
    for u in users:
        user_list.append({
            "id": u["id"],
            "username": u["username"],
            "password": u["password"],
            "login_count": u["login_count"],
            "is_admin": u["is_admin"] == 1,
            "login_status": u["login_status"] == 1,
            "create_time": u["create_time"]
        })

    conn.close()
    return {"code": 200, "data": {"users": user_list}}


@router.post("/admin/users/change-password")
async def admin_change_password(req: AdminChangePasswordRequest, request: Request):
    """
    管理员修改用户密码
    - 无需旧密码，直接设置新密码
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT is_admin FROM user WHERE id=?", (user_id,))
    admin = cursor.fetchone()
    if not admin or admin["is_admin"] != 1:
        conn.close()
        raise HTTPException(status_code=403, detail="权限不足，仅管理员可操作")

    target_user_id = req.user_id
    new_password = (req.new_password or "").strip()

    if not new_password:
        conn.close()
        raise HTTPException(status_code=400, detail="新密码不能为空")

    if len(new_password) < 6:
        conn.close()
        raise HTTPException(status_code=400, detail="新密码长度不能少于6个字符")

    cursor.execute("SELECT username FROM user WHERE id=?", (target_user_id,))
    target_user = cursor.fetchone()
    if not target_user:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")

    cursor.execute("UPDATE user SET password=? WHERE id=?", (new_password, target_user_id))

    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("admin_change_password", f"管理员修改用户ID={target_user_id}({target_user['username']})的密码")
    )

    conn.commit()
    conn.close()

    return {"code": 200, "message": f"用户 {target_user['username']} 的密码修改成功"}


@router.delete("/admin/users/{user_id}")
async def delete_user(user_id: int, request: Request):
    """
    管理员删除用户
    - 删除后该用户将无法登录
    - 级联删除相关数据
    """
    current_user_id = request.session.get("user_id")
    if not current_user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT is_admin FROM user WHERE id=?", (current_user_id,))
    admin = cursor.fetchone()
    if not admin or admin["is_admin"] != 1:
        conn.close()
        raise HTTPException(status_code=403, detail="权限不足，仅管理员可操作")

    if user_id == int(current_user_id):
        conn.close()
        raise HTTPException(status_code=400, detail="不能删除自己")

    cursor.execute("SELECT username, is_admin FROM user WHERE id=?", (user_id,))
    target_user = cursor.fetchone()
    if not target_user:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")

    if target_user["is_admin"] == 1:
        conn.close()
        raise HTTPException(status_code=400, detail="不能删除管理员")

    username = target_user["username"]

    cursor.execute("DELETE FROM conversation WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM chat_record WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM ai_config WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM detect_img_record WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM detect_video_record WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM alert_record WHERE user_id=?", (user_id,))
    cursor.execute("DELETE FROM video_source WHERE user_id=?", (user_id,))

    cursor.execute("DELETE FROM user WHERE id=?", (user_id,))

    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("delete_user", f"管理员删除用户: {username}(ID={user_id})")
    )

    conn.commit()
    conn.close()

    return {"code": 200, "message": f"用户 {username} 已删除"}


@router.post("/admin/users")
async def admin_create_user(req: RegisterRequest, request: Request):
    """
    管理员创建普通用户
    - 与注册逻辑相同，但由管理员操作
    - 创建的用户为普通用户（is_admin=0）
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT is_admin FROM user WHERE id=?", (user_id,))
    admin = cursor.fetchone()
    if not admin or admin["is_admin"] != 1:
        conn.close()
        raise HTTPException(status_code=403, detail="权限不足，仅管理员可操作")

    username = req.username.strip()
    password = req.password.strip()

    if not username or not password:
        conn.close()
        raise HTTPException(status_code=400, detail="用户名和密码不能为空")

    if len(username) < 2 or len(username) > 20:
        conn.close()
        raise HTTPException(status_code=400, detail="用户名长度需在2-20个字符之间")

    if len(password) < 6:
        conn.close()
        raise HTTPException(status_code=400, detail="密码长度不能少于6个字符")

    cursor.execute("SELECT id FROM user WHERE username=?", (username,))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="用户名已存在，请换一个")

    cursor.execute(
        "INSERT INTO user (username, password, login_count, is_admin) VALUES (?, ?, ?, ?)",
        (username, password, 0, 0)
    )
    new_user_id = cursor.lastrowid

    cursor.execute(
        "INSERT INTO ai_config (user_id) VALUES (?)",
        (new_user_id,)
    )

    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("admin_create_user", f"管理员创建用户: {username}")
    )

    conn.commit()
    conn.close()

    return {
        "code": 200,
        "message": f"用户 {username} 创建成功",
        "data": {"user_id": new_user_id, "username": username}
    }


# =============================================
# 用户管理接口 - 修改用户名/密码
# =============================================

class ChangeUsernameRequest(BaseModel):
    """修改用户名请求体（兼容驼峰和蛇形命名）"""
    newUsername: Optional[str] = None
    new_username: Optional[str] = None
    password: Optional[str] = None
    oldPassword: Optional[str] = None
    old_password: Optional[str] = None

    def get_new(self):
        # 优先驼峰命名，向后兼容蛇形
        return self.newUsername or self.new_username

    def get_password(self):
        # 优先驼峰命名（前端UserManage.vue用的是newUsername/oldPassword）
        return self.oldPassword or self.password or self.old_password


class ChangePasswordRequest(BaseModel):
    """修改密码请求体（兼容驼峰和蛇形命名）"""
    oldPassword: Optional[str] = None
    old_password: Optional[str] = None
    newPassword: Optional[str] = None
    new_password: Optional[str] = None

    def get_old(self):
        return self.oldPassword or self.old_password

    def get_new(self):
        return self.newPassword or self.new_password


@router.post("/user/change-username")
def change_username(req: ChangeUsernameRequest, request: Request):
    """
    修改用户名
    - 校验当前密码
    - 校验新用户名是否已被占用
    - 修改后清除session，前端引导用户重新登录
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    new_username = req.get_new()
    password = req.get_password()
    if not new_username:
        new_username = ""
    if not password:
        password = ""
    new_username = new_username.strip()
    password = password.strip()

    if not new_username or not password:
        raise HTTPException(status_code=400, detail="新用户名和密码不能为空")

    if len(new_username) < 2 or len(new_username) > 20:
        raise HTTPException(status_code=400, detail="用户名长度需在2-20个字符之间")

    conn = get_db()
    cursor = conn.cursor()

    # 校验当前用户密码
    cursor.execute("SELECT password FROM user WHERE id=?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")
    if user["password"] != password:
        conn.close()
        raise HTTPException(status_code=400, detail="当前密码错误")

    # 校验新用户名是否被占用
    cursor.execute("SELECT id FROM user WHERE username=? AND id!=?", (new_username, user_id))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=409, detail="新用户名已被占用")

    # 修改用户名
    cursor.execute("UPDATE user SET username=? WHERE id=?", (new_username, user_id))

    # 记录系统日志
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("change_username", f"用户ID={user_id} 修改用户名")
    )

    conn.commit()
    conn.close()

    # 清除session强制重新登录
    request.session.clear()

    return {
        "code": 200,
        "message": "用户名修改成功，请重新登录",
        "data": {"new_username": new_username}
    }


@router.post("/user/change-password")
def change_password(req: ChangePasswordRequest, request: Request):
    """
    修改密码
    - 校验旧密码
    - 校验新密码长度
    - 修改后清除session，强制重新登录
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    old_password = (req.get_old() or "").strip()
    new_password = (req.get_new() or "").strip()

    if not old_password or not new_password:
        raise HTTPException(status_code=400, detail="旧密码和新密码不能为空")

    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="新密码长度不能少于6个字符")

    if old_password == new_password:
        raise HTTPException(status_code=400, detail="新密码不能与旧密码相同")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT password FROM user WHERE id=?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="用户不存在")
    if user["password"] != old_password:
        conn.close()
        raise HTTPException(status_code=400, detail="当前密码错误")

    cursor.execute("UPDATE user SET password=? WHERE id=?", (new_password, user_id))

    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("change_password", f"用户ID={user_id} 修改密码")
    )

    conn.commit()
    conn.close()

    request.session.clear()

    return {
        "code": 200,
        "message": "密码修改成功，请重新登录"
    }


# =============================================
# 用户头像管理接口
# =============================================

AVATAR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "avatars")

if not os.path.exists(AVATAR_DIR):
    os.makedirs(AVATAR_DIR)


@router.post("/user/upload-avatar")
async def upload_avatar(request: Request, file: UploadFile = File(None)):
    """
    上传用户头像
    - 支持 JPG、PNG、GIF、WebP 格式
    - 文件大小限制 5MB
    - 支持直接上传文件或base64编码的裁剪图片
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    content = None
    ext = "png"

    if file and file.filename:
        filename = file.filename.lower()
        ext = filename.split(".")[-1] if "." in filename else "png"
        
        allowed_extensions = {"jpg", "jpeg", "png", "gif", "webp"}
        if ext not in allowed_extensions:
            raise HTTPException(status_code=400, detail="只支持 JPG、PNG、GIF、WebP 格式的图片")

        content = await file.read()
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="图片大小不能超过5MB")
    else:
        body = await request.json()
        base64_data = body.get("image")
        if not base64_data:
            raise HTTPException(status_code=400, detail="请提供图片文件")
        
        if base64_data.startswith("data:image/"):
            base64_data = base64_data.split(",")[1]
        
        try:
            import base64
            content = base64.b64decode(base64_data)
        except:
            raise HTTPException(status_code=400, detail="无效的图片数据")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT avatar_path FROM user WHERE id=?", (user_id,))
    existing_user = cursor.fetchone()
    if existing_user and existing_user["avatar_path"]:
        old_path = os.path.join(AVATAR_DIR, existing_user["avatar_path"])
        if os.path.exists(old_path):
            os.remove(old_path)

    new_filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(AVATAR_DIR, new_filename)

    with open(save_path, "wb") as f:
        f.write(content)

    cursor.execute("UPDATE user SET avatar_path=? WHERE id=?", (new_filename, user_id))
    conn.commit()
    conn.close()

    return {
        "code": 200,
        "message": "头像上传成功",
        "data": {"avatar_url": f"/api/user/avatar/{new_filename}"}
    }


@router.get("/user/avatar/{filename}")
async def get_avatar(filename: str):
    """获取用户头像"""
    avatar_path = os.path.join(AVATAR_DIR, filename)
    if not os.path.exists(avatar_path):
        raise HTTPException(status_code=404, detail="头像不存在")
    return FileResponse(avatar_path)
