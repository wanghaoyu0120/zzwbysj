# =============================================
# 基于大模型与YOLO多介质检测的智能交互平台
# 仪表盘数据统计接口
# =============================================

import os
import json
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Request
from db import get_db

router = APIRouter(prefix="/api", tags=["仪表盘"])

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")
VIDEO_DIR = os.path.join(STATIC_DIR, "video_upload")
RESULT_IMG_DIR = os.path.join(STATIC_DIR, "result_img")
RESULT_VIDEO_DIR = os.path.join(STATIC_DIR, "result_video")


def cleanup_deleted_records(conn, cursor, user_id):
    """清理文件已删除的检测记录及关联数据"""
    deleted_img_ids = []
    deleted_video_ids = []
    deleted_img_sources = []
    deleted_video_sources = []
    
    # 检查图片检测记录（原始图片或结果图片任一不存在则删除）
    cursor.execute("SELECT id, orig_path, result_path FROM detect_img_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        orig_path = row["orig_path"]
        result_path = row["result_path"]
        orig_exists = os.path.exists(os.path.join(UPLOAD_DIR, os.path.basename(orig_path))) if orig_path else False
        result_exists = os.path.exists(os.path.join(RESULT_IMG_DIR, os.path.basename(result_path))) if result_path else False
        if not orig_exists or not result_exists:
            deleted_img_ids.append(row["id"])
            deleted_img_sources.append(os.path.basename(orig_path))
    
    # 检查视频检测记录（原始视频或结果视频任一不存在则删除）
    cursor.execute("SELECT id, orig_path, result_path FROM detect_video_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        orig_path = row["orig_path"]
        result_path = row["result_path"]
        orig_exists = os.path.exists(os.path.join(VIDEO_DIR, os.path.basename(orig_path))) if orig_path else False
        result_exists = os.path.exists(os.path.join(RESULT_VIDEO_DIR, os.path.basename(result_path))) if result_path else False
        if not orig_exists or not result_exists:
            deleted_video_ids.append(row["id"])
            deleted_video_sources.append(os.path.basename(orig_path))
    
    # 删除图片检测记录
    if deleted_img_ids:
        placeholders = ",".join("?" * len(deleted_img_ids))
        cursor.execute(f"DELETE FROM detect_img_record WHERE id IN ({placeholders})", deleted_img_ids)
        for source_name in deleted_img_sources:
            cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='image'",
                         (user_id, f"%{source_name}%"))
    
    # 删除视频检测记录
    if deleted_video_ids:
        placeholders = ",".join("?" * len(deleted_video_ids))
        cursor.execute(f"DELETE FROM detect_video_record WHERE id IN ({placeholders})", deleted_video_ids)
        for source_name in deleted_video_sources:
            cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='video'",
                         (user_id, f"%{source_name}%"))
    
    if deleted_img_ids or deleted_video_ids:
        conn.commit()


@router.get("/dashboard")
def get_dashboard(request: Request):
    """
    仪表盘数据接口 - 汇总全部业务数据
    返回：数据卡片、折线图数据、饼图数据、最近检测记录
    管理员查看全局数据，普通用户只看到自己的数据
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    # 获取当前用户信息
    cursor.execute("SELECT login_count, username, is_admin FROM user WHERE id=?", (user_id,))
    user_info = cursor.fetchone()
    my_login_count = user_info["login_count"] if user_info else 0
    my_username = user_info["username"] if user_info else ""
    is_admin = user_info["is_admin"] if user_info else 0

    # 先清理已删除文件的记录及关联数据（只清理当前用户）
    cleanup_deleted_records(conn, cursor, user_id)

    # 确定查询范围：管理员查全局，普通用户查自己
    query_user_id = None if is_admin == 1 else user_id

    # ========== 1. 数据卡片统计 ==========
    # 累计AI提问条数
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM chat_record")
    else:
        cursor.execute("SELECT COUNT(*) FROM chat_record WHERE user_id=?", (user_id,))
    total_chats = cursor.fetchone()[0]

    # 累计图片检测量
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM detect_img_record")
    else:
        cursor.execute("SELECT COUNT(*) FROM detect_img_record WHERE user_id=?", (user_id,))
    total_img_detect = cursor.fetchone()[0]

    # 累计视频检测量
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM detect_video_record")
    else:
        cursor.execute("SELECT COUNT(*) FROM detect_video_record WHERE user_id=?", (user_id,))
    total_video_detect = cursor.fetchone()[0]

    # 累计摄像头检测次数
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM system_log WHERE log_type='detect_camera'")
    else:
        cursor.execute("SELECT COUNT(*) FROM system_log WHERE log_type='detect_camera' AND log_content LIKE ?", (f"%user_id={user_id}%",))
    total_camera_detect = cursor.fetchone()[0]

    # 累计检测总数（图片+视频+摄像头）
    total_detect = total_img_detect + total_video_detect + total_camera_detect

    # 检测准确率/平均置信度
    avg_confidence = 0
    total_detection_count = 0
    
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_img_record")
    else:
        cursor.execute("SELECT detections FROM detect_img_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if detections_str:
            try:
                detections = json.loads(detections_str)
                for det in detections:
                    conf = det.get("confidence", 0)
                    if conf > 1:
                        conf = conf / 100
                    avg_confidence += conf
                    total_detection_count += 1
            except:
                pass
    
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_video_record")
    else:
        cursor.execute("SELECT detections FROM detect_video_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if detections_str:
            try:
                detections_data = json.loads(detections_str)
                if isinstance(detections_data, list):
                    for det in detections_data:
                        conf = det.get("confidence", 0)
                        if conf > 1:
                            conf = conf / 100
                        avg_confidence += conf
                        total_detection_count += 1
                elif isinstance(detections_data, dict):
                    if "detections_list" in detections_data:
                        for det in detections_data["detections_list"]:
                            conf = det.get("confidence", 0)
                            if conf > 1:
                                conf = conf / 100
                            avg_confidence += conf
                            total_detection_count += 1
            except:
                pass
    
    if total_detection_count > 0:
        avg_confidence = round((avg_confidence / total_detection_count) * 100, 1)
    else:
        avg_confidence = 0

    # 预警数量
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM alert_record")
    else:
        cursor.execute("SELECT COUNT(*) FROM alert_record WHERE user_id=?", (user_id,))
    total_alerts = cursor.fetchone()[0]
    
    # 未读预警数量
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM alert_record WHERE is_read=0")
    else:
        cursor.execute("SELECT COUNT(*) FROM alert_record WHERE user_id=? AND is_read=0", (user_id,))
    unread_alerts = cursor.fetchone()[0]

    # 检测类别数
    unique_classes = set()
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_img_record")
    else:
        cursor.execute("SELECT detections FROM detect_img_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if detections_str:
            try:
                detections = json.loads(detections_str)
                for det in detections:
                    cls_name = det.get("class") or det.get("name")
                    if cls_name:
                        unique_classes.add(cls_name)
            except:
                pass
    
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_video_record")
    else:
        cursor.execute("SELECT detections FROM detect_video_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if detections_str:
            try:
                detections_data = json.loads(detections_str)
                if isinstance(detections_data, list):
                    for det in detections_data:
                        cls_name = det.get("class") or det.get("name")
                        if cls_name:
                            unique_classes.add(cls_name)
                elif isinstance(detections_data, dict):
                    if "class_count" in detections_data:
                        for cls_name in detections_data["class_count"].keys():
                            unique_classes.add(cls_name)
            except:
                pass
    
    total_classes = len(unique_classes)

    # 管理员额外统计数据
    total_users = 0
    online_users = 0
    if is_admin == 1:
        cursor.execute("SELECT COUNT(*) FROM user")
        total_users = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM user WHERE login_status=1")
        online_users = cursor.fetchone()[0]

    # ========== 2. 近7日每日使用趋势（折线图） ==========
    trend_data = {"dates": [], "chat_counts": [], "detect_counts": []}
    for i in range(6, -1, -1):
        date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        trend_data["dates"].append(date)

        # 当日问答数
        if is_admin == 1:
            cursor.execute(
                "SELECT COUNT(*) FROM chat_record WHERE DATE(create_time)=?",
                (date,)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM chat_record WHERE user_id=? AND DATE(create_time)=?",
                (user_id, date)
            )
        chat_count = cursor.fetchone()[0]
        trend_data["chat_counts"].append(chat_count)

        # 当日检测数（图片+视频）
        if is_admin == 1:
            cursor.execute(
                "SELECT COUNT(*) FROM detect_img_record WHERE DATE(create_time)=?",
                (date,)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM detect_img_record WHERE user_id=? AND DATE(create_time)=?",
                (user_id, date)
            )
        img_count = cursor.fetchone()[0]
        
        if is_admin == 1:
            cursor.execute(
                "SELECT COUNT(*) FROM detect_video_record WHERE DATE(create_time)=?",
                (date,)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) FROM detect_video_record WHERE user_id=? AND DATE(create_time)=?",
                (user_id, date)
            )
        video_count = cursor.fetchone()[0]
        trend_data["detect_counts"].append(img_count + video_count)

    # ========== 3. 各类别目标检测占比（饼图） ==========
    pie_data = []
    class_total = {}

    # 从图片检测记录获取类别统计
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_img_record")
    else:
        cursor.execute("SELECT detections FROM detect_img_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if not detections_str:
            continue
        try:
            detections = json.loads(detections_str)
            for det in detections:
                cls_name = det.get("class") or det.get("name") or "目标"
                class_total[cls_name] = class_total.get(cls_name, 0) + 1
        except:
            pass

    # 从视频检测记录获取类别统计
    if is_admin == 1:
        cursor.execute("SELECT detections FROM detect_video_record")
    else:
        cursor.execute("SELECT detections FROM detect_video_record WHERE user_id=?", (user_id,))
    for row in cursor.fetchall():
        detections_str = row["detections"]
        if not detections_str:
            continue
        try:
            detections_data = json.loads(detections_str)
            if isinstance(detections_data, list):
                for det in detections_data:
                    cls_name = det.get("class") or det.get("name") or "目标"
                    class_total[cls_name] = class_total.get(cls_name, 0) + 1
            elif isinstance(detections_data, dict):
                if "detections_list" in detections_data:
                    for det in detections_data["detections_list"]:
                        cls_name = det.get("class") or det.get("name") or "目标"
                        class_total[cls_name] = class_total.get(cls_name, 0) + 1
                elif "class_count" in detections_data:
                    for cls_name, count in detections_data["class_count"].items():
                        class_total[cls_name] = class_total.get(cls_name, 0) + count
        except:
            pass

    for cls_name, count in class_total.items():
        pie_data.append({"name": cls_name, "value": count})

    # ========== 4. 最近8条检测缩略记录 ==========
    recent_records = []

    # 最近图片检测
    if is_admin == 1:
        cursor.execute(
            "SELECT id, result_path, detect_content, create_time, 'image' as type FROM detect_img_record ORDER BY id DESC LIMIT 4"
        )
    else:
        cursor.execute(
            "SELECT id, result_path, detect_content, create_time, 'image' as type FROM detect_img_record WHERE user_id=? ORDER BY id DESC LIMIT 4",
            (user_id,)
        )
    for row in cursor.fetchall():
        recent_records.append({
            "id": row["id"],
            "type": "图片检测",
            "result_url": f"/api/file/result_img/{row['result_path']}",
            "content": row["detect_content"],
            "time": row["create_time"]
        })

    # 最近视频检测
    if is_admin == 1:
        cursor.execute(
            "SELECT id, result_path, detect_info, duration, create_time, 'video' as type FROM detect_video_record ORDER BY id DESC LIMIT 4"
        )
    else:
        cursor.execute(
            "SELECT id, result_path, detect_info, duration, create_time, 'video' as type FROM detect_video_record WHERE user_id=? ORDER BY id DESC LIMIT 4",
            (user_id,)
        )
    for row in cursor.fetchall():
        recent_records.append({
            "id": row["id"],
            "type": "视频检测",
            "result_url": f"/api/file/result_video/{row['result_path']}",
            "content": row["detect_info"],
            "time": row["create_time"]
        })

    # 按时间排序取最近8条
    recent_records.sort(key=lambda x: x["time"] if x["time"] else "", reverse=True)
    recent_records = recent_records[:8]

    conn.close()

    return {
        "code": 200,
        "data": {
            "is_admin": is_admin == 1,
            "cards": {
                "my_login_count": my_login_count,
                "total_chats": total_chats,
                "total_img_detect": total_img_detect,
                "total_video_detect": total_video_detect,
                "total_detect": total_detect,
                "avg_confidence": avg_confidence,
                "total_alerts": total_alerts,
                "unread_alerts": unread_alerts,
                "total_classes": total_classes,
                "total_users": total_users,
                "online_users": online_users
            },
            "trend": trend_data,
            "pie": pie_data,
            "recent_records": recent_records
        }
    }
