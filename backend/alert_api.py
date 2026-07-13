from fastapi import APIRouter, HTTPException, Request
from db import get_db
import json

router = APIRouter(prefix="/api", tags=["预警信息模块"])


def create_alert(user_id: int, level: str, category: str, content: str, 
                 source: str, detect_type: str = 'image', confidence: float = 0, 
                 detected_class: str = ''):
    """创建预警记录"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO alert_record (user_id, level, category, content, source, 
                                  detect_type, confidence, detected_class)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, level, category, content, source, detect_type, confidence, detected_class))
    conn.commit()
    conn.close()


@router.get("/alerts/list")
async def get_alerts(request: Request, page: int = 1, page_size: int = 20, level: str = None):
    """获取预警列表（支持分页和级别筛选）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM alert_record WHERE user_id = ?"
    params = [user_id]
    
    if level:
        query += " AND level = ?"
        params.append(level)
    
    query += " ORDER BY create_time DESC"
    
    cursor.execute(query, params)
    total = cursor.execute("SELECT COUNT(*) FROM alert_record WHERE user_id = ?", (user_id,)).fetchone()[0]
    
    offset = (page - 1) * page_size
    cursor.execute(query + " LIMIT ? OFFSET ?", params + [page_size, offset])
    records = cursor.fetchall()
    
    alerts = []
    for row in records:
        alerts.append({
            "id": row["id"],
            "level": row["level"],
            "category": row["category"],
            "content": row["content"],
            "source": row["source"],
            "detect_type": row["detect_type"],
            "confidence": row["confidence"],
            "detected_class": row["detected_class"],
            "is_read": row["is_read"],
            "create_time": row["create_time"]
        })
    
    conn.close()
    
    return {
        "code": 200,
        "data": {
            "alerts": alerts,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    }


@router.get("/alerts/unread-count")
async def get_unread_count(request: Request):
    """获取未读预警数量"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM alert_record WHERE user_id = ? AND is_read = 0", (user_id,))
    count = cursor.fetchone()[0]
    conn.close()
    
    return {"code": 200, "data": {"unread_count": count}}


@router.post("/alerts/mark-read/{alert_id}")
async def mark_read(request: Request, alert_id: int):
    """标记单条预警为已读"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE alert_record SET is_read = 1 
        WHERE id = ? AND user_id = ?
    """, (alert_id, user_id))
    conn.commit()
    conn.close()
    
    return {"code": 200, "message": "已标记为已读"}


@router.post("/alerts/mark-all-read")
async def mark_all_read(request: Request):
    """标记所有预警为已读"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE alert_record SET is_read = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    return {"code": 200, "message": "已全部标记为已读"}


@router.delete("/alerts/{alert_id}")
async def delete_alert(request: Request, alert_id: int):
    """删除单条预警"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM alert_record WHERE id = ? AND user_id = ?", (alert_id, user_id))
    conn.commit()
    conn.close()
    
    return {"code": 200, "message": "删除成功"}


@router.delete("/alerts/batch-delete")
async def batch_delete_alerts(request: Request):
    """批量删除预警"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    body = await request.json()
    alert_ids = body.get("ids", [])
    
    if not alert_ids:
        raise HTTPException(status_code=400, detail="请选择要删除的预警")
    
    conn = get_db()
    cursor = conn.cursor()
    placeholders = ",".join("?" * len(alert_ids))
    cursor.execute(f"DELETE FROM alert_record WHERE id IN ({placeholders}) AND user_id = ?", 
                   alert_ids + [user_id])
    conn.commit()
    conn.close()
    
    return {"code": 200, "message": f"成功删除 {len(alert_ids)} 条预警"}


@router.get("/alerts/statistics")
async def get_alert_statistics(request: Request, level: str = None):
    """获取预警统计信息（支持级别筛选）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    
    base_query = "WHERE user_id = ?"
    params = [user_id]
    
    if level:
        base_query += " AND level = ?"
        params.append(level)
    
    # 按级别统计
    cursor.execute(f"""
        SELECT level, COUNT(*) as count 
        FROM alert_record {base_query} 
        GROUP BY level
    """, params)
    level_stats = {row["level"]: row["count"] for row in cursor.fetchall()}
    
    # 按类别统计
    cursor.execute(f"""
        SELECT category, COUNT(*) as count 
        FROM alert_record {base_query} 
        GROUP BY category
    """, params)
    category_stats = {row["category"]: row["count"] for row in cursor.fetchall()}
    
    # 按检测类型统计
    cursor.execute(f"""
        SELECT detect_type, COUNT(*) as count 
        FROM alert_record {base_query} 
        GROUP BY detect_type
    """, params)
    type_stats = {row["detect_type"]: row["count"] for row in cursor.fetchall()}
    
    # 总数量
    cursor.execute(f"SELECT COUNT(*) FROM alert_record {base_query}", params)
    total_count = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "code": 200,
        "data": {
            "level_stats": level_stats,
            "category_stats": category_stats,
            "type_stats": type_stats,
            "total_count": total_count
        }
    }