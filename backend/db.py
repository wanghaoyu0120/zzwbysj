# =============================================
# 基于大模型与YOLO多介质检测的智能交互平台
# 数据库初始化模块 - SQLite自动建库建表
# =============================================

import sqlite3
import os
from datetime import datetime

# 数据库文件路径（与db.py同目录下的smart_platform.db）
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smart_platform.db")


def get_db():
    """获取数据库连接，启用外键约束和字典游标"""
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row  # 让查询结果可以用字段名访问
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def init_db():
    """
    初始化数据库：创建所有业务表
    如果表已存在则跳过，保证安全重复执行
    """
    conn = get_db()
    cursor = conn.cursor()

    # 1. 用户表：存储账号信息和登录次数
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            login_count INTEGER DEFAULT 0,
            is_admin INTEGER DEFAULT 0,
            login_status INTEGER DEFAULT 0,
            create_time TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)
    # 兼容旧表：添加is_admin列
    try:
        cursor.execute("ALTER TABLE user ADD COLUMN is_admin INTEGER DEFAULT 0")
    except:
        pass
    # 兼容旧表：添加login_status列
    try:
        cursor.execute("ALTER TABLE user ADD COLUMN login_status INTEGER DEFAULT 0")
    except:
        pass
    # 兼容旧表：添加avatar_path列
    try:
        cursor.execute("ALTER TABLE user ADD COLUMN avatar_path TEXT DEFAULT ''")
    except:
        pass

    # 2. 会话表（conversation）：存储用户创建的对话会话
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL DEFAULT '新对话',
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)

    # 3. AI聊天记录表：存储每条问答，关联到会话
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            conversation_id INTEGER DEFAULT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            create_time TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id),
            FOREIGN KEY (conversation_id) REFERENCES conversation(id) ON DELETE CASCADE
        )
    """)

    # 4. AI配置表：存储用户的大模型API配置
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            api_url TEXT NOT NULL DEFAULT 'https://api.deepseek.com/v1/chat/completions',
            api_key TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT 'deepseek-chat',
            validated INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)
    # 兼容旧表：如果validated列不存在则添加
    try:
        cursor.execute("ALTER TABLE ai_config ADD COLUMN validated INTEGER NOT NULL DEFAULT 0")
    except:
        pass
    # 兼容旧表：添加demo_mode列
    try:
        cursor.execute("ALTER TABLE ai_config ADD COLUMN demo_mode INTEGER NOT NULL DEFAULT 0")
    except:
        pass

    # 5. 图片检测记录表：存储图片检测结果
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detect_img_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            orig_path TEXT NOT NULL,
            result_path TEXT NOT NULL,
            detect_content TEXT DEFAULT '',
            detections TEXT DEFAULT '',
            create_time TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)
    # 兼容旧表：添加detections列
    try:
        cursor.execute("ALTER TABLE detect_img_record ADD COLUMN detections TEXT DEFAULT ''")
    except:
        pass

    # 6. 视频检测记录表：存储视频检测结果
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS detect_video_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            orig_path TEXT NOT NULL,
            result_path TEXT NOT NULL,
            detect_info TEXT DEFAULT '',
            duration TEXT DEFAULT '0',
            detections TEXT DEFAULT '',
            frames_processed INTEGER DEFAULT 0,
            create_time TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)
    # 兼容旧表：添加detections列
    try:
        cursor.execute("ALTER TABLE detect_video_record ADD COLUMN detections TEXT DEFAULT ''")
    except:
        pass
    # 兼容旧表：添加frames_processed列
    try:
        cursor.execute("ALTER TABLE detect_video_record ADD COLUMN frames_processed INTEGER DEFAULT 0")
    except:
        pass

    # 7. 系统日志表：用于仪表盘汇总统计
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_type TEXT NOT NULL,
            log_content TEXT DEFAULT '',
            create_time TEXT DEFAULT (datetime('now', 'localtime'))
        )
    """)

    # 8. 预警信息表：存储药片检测预警记录
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alert_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            level TEXT NOT NULL DEFAULT 'low',
            category TEXT NOT NULL DEFAULT 'other',
            content TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            detect_type TEXT DEFAULT 'image',
            confidence REAL DEFAULT 0,
            detected_class TEXT DEFAULT '',
            is_read INTEGER NOT NULL DEFAULT 0,
            create_time TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)

    # 9. 视频源表：存储用户配置的视频源信息
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS video_source (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'rtsp',
            status TEXT NOT NULL DEFAULT 'offline',
            create_time TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES user(id)
        )
    """)

    # 插入默认管理员账号（用户名: admin, 密码: admin123）
    cursor.execute("SELECT COUNT(*) FROM user WHERE username='admin'")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO user (username, password, login_count, is_admin) VALUES (?, ?, ?, ?)",
            ("admin", "admin123", 0, 1)
        )
        print("[数据库] 默认管理员账号已创建: admin / admin123")
    else:
        cursor.execute("UPDATE user SET is_admin=1 WHERE username='admin'")

    conn.commit()
    conn.close()
    print("[数据库] 初始化完成，数据库文件:", DB_PATH)
