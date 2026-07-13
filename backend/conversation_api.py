# =============================================
# 智能交互平台 - 会话管理模块
# 支持新建会话、切换会话、删除会话、获取历史消息
# =============================================

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from db import get_db

router = APIRouter(prefix="/api/conversation", tags=["会话管理"])


class CreateConversationRequest(BaseModel):
    """新建会话请求体"""
    title: str = "新对话"


@router.post("/create")
def create_conversation(req: CreateConversationRequest, request: Request):
    """新建一个对话会话"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO conversation (user_id, title) VALUES (?, ?)",
        (user_id, req.title or "新对话")
    )
    conv_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return {
        "code": 200,
        "message": "创建成功",
        "data": {"id": conv_id, "title": req.title or "新对话"}
    }


@router.get("/list")
def list_conversations(request: Request):
    """获取当前用户的所有会话列表（按更新时间倒序）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT c.id, c.title, c.created_at, c.updated_at,
                  (SELECT COUNT(*) FROM chat_record WHERE conversation_id = c.id) as msg_count
           FROM conversation c
           WHERE c.user_id = ?
           ORDER BY c.updated_at DESC""",
        (user_id,)
    )
    conversations = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {"code": 200, "data": conversations}


@router.delete("/delete/{conv_id}")
def delete_conversation(conv_id: int, request: Request):
    """删除指定会话（同时级联删除该会话下的所有聊天记录）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    # 校验所有权
    cursor.execute(
        "SELECT id FROM conversation WHERE id=? AND user_id=?",
        (conv_id, user_id)
    )
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="会话不存在或无权删除")

    # 删除会话（chat_record 设置了 ON DELETE CASCADE，会自动删除关联记录）
    cursor.execute("DELETE FROM conversation WHERE id=? AND user_id=?", (conv_id, user_id))
    conn.commit()
    conn.close()

    return {"code": 200, "message": "删除成功"}


@router.put("/rename/{conv_id}")
def rename_conversation(conv_id: int, req: CreateConversationRequest, request: Request):
    """重命名会话"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE conversation SET title=?, updated_at=datetime('now','localtime') WHERE id=? AND user_id=?",
        (req.title, conv_id, user_id)
    )
    conn.commit()
    conn.close()

    return {"code": 200, "message": "重命名成功"}


@router.get("/messages/{conv_id}")
def get_conversation_messages(conv_id: int, request: Request):
    """获取指定会话的全部聊天记录"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    # 校验所有权
    cursor.execute(
        "SELECT id, title FROM conversation WHERE id=? AND user_id=?",
        (conv_id, user_id)
    )
    conv = cursor.fetchone()
    if not conv:
        conn.close()
        raise HTTPException(status_code=404, detail="会话不存在")

    # 获取该会话下的所有消息
    cursor.execute(
        """SELECT id, question, answer, create_time
           FROM chat_record
           WHERE conversation_id=?
           ORDER BY id ASC""",
        (conv_id,)
    )
    records = []
    for row in cursor.fetchall():
        records.append({"id": row["id"], "question": row["question"],
                        "answer": row["answer"], "create_time": row["create_time"]})

    conn.close()

    return {
        "code": 200,
        "data": {
            "conversation": {"id": conv["id"], "title": conv["title"]},
            "messages": records
        }
    }