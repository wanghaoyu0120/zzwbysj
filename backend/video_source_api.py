from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from db import get_db
import sqlite3
import cv2
import requests
import os
import time
import socket
from urllib.parse import urlparse

router = APIRouter(prefix="/api/video-source", tags=["视频源管理"])


def get_current_user_id(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    return user_id


@router.get("/list")
def get_video_sources(request: Request):
    user_id = get_current_user_id(request)
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM video_source WHERE user_id=? ORDER BY create_time DESC", (user_id,))
    sources = []
    for row in cursor.fetchall():
        sources.append({
            "id": row["id"],
            "name": row["name"],
            "url": row["url"],
            "type": row["type"],
            "status": row["status"],
            "createTime": row["create_time"]
        })
    conn.close()
    return {"success": True, "data": sources}


@router.post("/add")
async def add_video_source(request: Request):
    user_id = get_current_user_id(request)
    data = await request.json()
    name = data.get("name")
    url = data.get("url")
    source_type = data.get("type", "rtsp")
    
    if not name or not url:
        raise HTTPException(status_code=400, detail="名称和地址不能为空")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO video_source (user_id, name, url, type, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, url, source_type, "offline")
        )
        conn.commit()
        source_id = cursor.lastrowid
        cursor.execute("SELECT * FROM video_source WHERE id=?", (source_id,))
        row = cursor.fetchone()
        return {
            "success": True,
            "data": {
                "id": row["id"],
                "name": row["name"],
                "url": row["url"],
                "type": row["type"],
                "status": row["status"],
                "createTime": row["create_time"]
            }
        }
    except sqlite3.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")
    finally:
        conn.close()


@router.post("/update-status")
async def update_video_source_status(request: Request):
    user_id = get_current_user_id(request)
    data = await request.json()
    source_id = data.get("id")
    status = data.get("status")
    
    if not source_id or not status:
        raise HTTPException(status_code=400, detail="参数错误")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE video_source SET status=? WHERE id=? AND user_id=?",
            (status, source_id, user_id)
        )
        conn.commit()
        return {"success": True}
    except sqlite3.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")
    finally:
        conn.close()


def check_port(host, port, timeout=3):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            return result == 0
    except:
        return False


def normalize_url(url: str) -> str:
    if not url:
        return url
    lower_url = url.lower()
    if not lower_url.startswith('http://') and not lower_url.startswith('https://') and not lower_url.startswith('rtsp://'):
        return 'http://' + url
    return url


@router.post("/test")
async def test_video_source(request: Request):
    user_id = get_current_user_id(request)
    data = await request.json()
    source_id = data.get("id")
    url = data.get("url")
    source_type = data.get("type", "rtsp")
    
    url = normalize_url(url)
    
    print(f"[视频源测试] 收到请求 - ID: {source_id}, URL: {url}, Type: {source_type}")
    
    if not source_id or not url:
        raise HTTPException(status_code=400, detail="参数错误")
    
    status = "offline"
    error_msg = ""
    
    try:
        if source_type == "rtsp":
            parsed = urlparse(url)
            host = parsed.hostname or 'localhost'
            port = parsed.port or 554
            print(f"[视频源测试] RTSP - 检查 {host}:{port}")
            if not check_port(host, port, 3):
                error_msg = f"无法连接到 {host}:{port}"
                print(f"[视频源测试] RTSP - 端口不通，错误: {error_msg}")
            else:
                cap = cv2.VideoCapture(url)
                cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 3000)
                cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 3000)
                ret, _ = cap.read()
                cap.release()
                print(f"[视频源测试] RTSP - OpenCV读取结果: {ret}")
                if ret:
                    status = "online"
                else:
                    error_msg = "无法读取RTSP流"
        elif source_type == "http":
            parsed = urlparse(url)
            host = parsed.hostname or 'localhost'
            port = parsed.port or 80
            print(f"[视频源测试] HTTP - 检查 {host}:{port}")
            port_ok = check_port(host, port, 3)
            print(f"[视频源测试] HTTP - 端口检查结果: {port_ok}")
            if not port_ok:
                error_msg = f"无法连接到 {host}:{port}"
                print(f"[视频源测试] HTTP - 端口不通，错误: {error_msg}")
            else:
                try:
                    response = requests.get(url, timeout=5, stream=True)
                    response.close()
                    print(f"[视频源测试] HTTP - 请求状态码: {response.status_code}")
                    if response.status_code < 400:
                        status = "online"
                    else:
                        error_msg = f"HTTP状态码: {response.status_code}"
                except requests.exceptions.RequestException as e:
                    error_msg = f"请求失败: {str(e)}"
                    print(f"[视频源测试] HTTP - 请求异常: {error_msg}")
        elif source_type == "file":
            exists = os.path.exists(url)
            print(f"[视频源测试] 文件 - 存在: {exists}")
            if exists:
                status = "online"
            else:
                error_msg = "文件不存在"
        else:
            error_msg = "不支持的类型"
            print(f"[视频源测试] 不支持的类型: {source_type}")
    except Exception as e:
        error_msg = str(e)
        print(f"[视频源测试] 全局异常: {error_msg}")
    
    print(f"[视频源测试] 最终状态: {status}, 消息: {error_msg}")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE video_source SET status=? WHERE id=? AND user_id=?",
            (status, source_id, user_id)
        )
        conn.commit()
    except sqlite3.Error as e:
        conn.rollback()
    finally:
        conn.close()
    
    return {
        "success": True,
        "status": status,
        "message": error_msg if status == "offline" else "连接成功"
    }


@router.get("/proxy/{source_id}/{path:path}")
async def proxy_video_stream(request: Request, source_id: int, path: str):
    import httpx
    
    user_id = get_current_user_id(request)
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT url, type FROM video_source WHERE id=? AND user_id=?", (source_id, user_id))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="视频源不存在")
        
        base_url = row["url"]
        source_type = row["type"]
    finally:
        conn.close()
    
    base_url = normalize_url(base_url)
    
    parsed = urlparse(base_url)
    stream_url = f"{parsed.scheme}://{parsed.netloc}/{path}"
    
    print(f"[视频流代理] 源ID: {source_id}, 原始URL: {base_url}, 请求路径: {path}, 代理到: {stream_url}")
    
    headers = {}
    if path.endswith('.m3u8'):
        headers['Content-Type'] = 'application/vnd.apple.mpegurl'
    elif path.endswith('.ts'):
        headers['Content-Type'] = 'video/MP2T'
    
    headers['Access-Control-Allow-Origin'] = '*'
    headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    headers['Pragma'] = 'no-cache'
    headers['Expires'] = '0'
    
    async def stream_content():
        async with httpx.AsyncClient(timeout=30, limits=httpx.Limits(max_connections=20)) as client:
            async with client.stream('GET', stream_url) as response:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    yield chunk
    
    return StreamingResponse(
        stream_content(),
        status_code=200,
        headers=headers
    )


@router.put("/{source_id}")
async def update_video_source(request: Request, source_id: int):
    user_id = get_current_user_id(request)
    data = await request.json()
    name = data.get("name")
    url = data.get("url")
    source_type = data.get("type")
    
    if not name or not url:
        raise HTTPException(status_code=400, detail="名称和地址不能为空")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE video_source SET name=?, url=?, type=?, status='offline' WHERE id=? AND user_id=?",
            (name, normalize_url(url), source_type, source_id, user_id)
        )
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="视频源不存在")
        cursor.execute("SELECT * FROM video_source WHERE id=?", (source_id,))
        row = cursor.fetchone()
        return {
            "success": True,
            "data": {
                "id": row["id"],
                "name": row["name"],
                "url": row["url"],
                "type": row["type"],
                "status": row["status"],
                "createTime": row["create_time"]
            }
        }
    except sqlite3.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")
    finally:
        conn.close()


@router.delete("/{source_id}")
def delete_video_source(request: Request, source_id: int):
    user_id = get_current_user_id(request)
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM video_source WHERE id=? AND user_id=?", (source_id, user_id))
        conn.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="视频源不存在")
        return {"success": True}
    except sqlite3.Error as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
    finally:
        conn.close()