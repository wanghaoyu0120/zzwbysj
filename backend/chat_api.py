# =============================================
# 智能交互平台 - AI智能问答模块
# 支持：会话上下文关联、流式SSE输出、多模型切换
# =============================================

import json
import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from db import get_db

router = APIRouter(prefix="/api", tags=["AI问答模块"])

# 系统提示词
SYSTEM_PROMPT = (
    "你是一个专业的人工智能助手，擅长回答关于人工智能、深度学习、目标检测、"
    "YOLO算法、Python编程等领域的问题。请用简洁专业的中文回答。"
)


class ChatRequest(BaseModel):
    """聊天请求体"""
    question: str
    conversation_id: int | None = None  # 可选：关联到指定会话


def _get_ai_config(user_id: int):
    """从数据库获取用户的AI配置（含演示模式检测）"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT api_url, api_key, model, demo_mode FROM ai_config WHERE user_id=?",
        (user_id,)
    )
    config = cursor.fetchone()
    conn.close()

    if config:
        return {
            "api_url": config["api_url"],
            "api_key": config["api_key"],
            "model": config["model"],
            "demo_mode": bool(config["demo_mode"]) if config["demo_mode"] is not None else False
        }
    # 返回默认配置
    return {
        "api_url": "https://api.deepseek.com/v1/chat/completions",
        "api_key": "",
        "model": "deepseek-chat",
        "demo_mode": False
    }


def _get_context_messages(user_id: int, conversation_id: int, max_pairs: int = 10) -> list:
    """
    获取指定会话的上下文消息（最近 max_pairs 轮问答）
    返回格式：[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
    """
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT question, answer FROM chat_record
           WHERE user_id=? AND conversation_id=?
           ORDER BY id ASC""",
        (user_id, conversation_id)
    )
    records = cursor.fetchall()
    conn.close()

    messages = []
    # 取最近 max_pairs 轮
    for row in records[-max_pairs:]:
        messages.append({"role": "user", "content": row["question"]})
        messages.append({"role": "assistant", "content": row["answer"]})
    return messages


@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """
    AI智能问答接口 - 流式返回
    - 支持会话上下文关联（传入 conversation_id）
    - 根据用户配置调用对应的大模型API
    - 问答记录自动入库
    """
    # 校验登录状态
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    # 获取用户的AI配置
    ai_config = _get_ai_config(user_id)

    # 检查演示模式或API Key配置
    if ai_config.get("demo_mode") or not ai_config["api_key"]:
        if ai_config.get("demo_mode"):
            # ★ 演示模式 - 生成带上下文的智能回复 ★
            mock_answer = _generate_demo_reply(question, user_id, req.conversation_id)
        else:
            mock_answer = (
                f"【提示】您的问题是：「{question}」\n\n"
                "当前未配置大模型API密钥。您可以选择：\n\n"
                "1️⃣ 开启【演示模式】—— 在AI配置面板中开启，无需API Key即可体验完整功能\n"
                "2️⃣ 配置真实API Key —— 填入你的API Key和接口地址使用真实AI\n\n"
                "已为您自动开启演示模式体验..."
            )
        # 保存到数据库
        _save_chat_record(user_id, question, mock_answer, req.conversation_id)
        return StreamingResponse(
            _mock_stream(mock_answer),
            media_type="text/event-stream"
        )

    # 调用大模型API流式返回（带上下文）
    return StreamingResponse(
        _call_llm_stream(user_id, question, req.conversation_id, ai_config),
        media_type="text/event-stream"
    )


def _generate_demo_reply(question: str, user_id: int, conversation_id: int | None) -> str:
    """
    ★ 演示模式回复生成器 ★
    根据用户问题和会话上下文生成针对性的演示回复
    """
    # 获取上下文消息
    context_msgs = []
    if conversation_id:
        context_msgs = _get_context_messages(user_id, conversation_id)

    # 判断问题类型并生成针对性回复
    q_lower = question.lower()

    if any(kw in q_lower for kw in ["你好", "嗨", "hi", "hello", "在吗"]):
        return (
            f"你好！👋 我是智能分析助手。当前系统处于 🎓**演示模式**，\n\n"
            "我可以帮你：\n"
            "• 🔍 **目标检测** — 上传图片/视频，自动识别物体类别与位置\n"
            "• 🤖 **AI分析** — 检测完成后自动生成分析报告\n"
            "• 💬 **智能问答** — 回答AI技术相关问题\n\n"
            "如需更强大的能力，请在右上角【AI配置】中填入真实API Key。"
        )

    if any(kw in q_lower for kw in ["目标检测", "yolo", "识别", "检测"]):
        return (
            "🎯 **关于目标检测**\n\n"
            "本平台集成了基于 YOLO 算法的目标检测能力，支持：\n\n"
            "📷 **图片检测** — 上传单张图片进行目标识别\n"
            "🎬 **视频检测** — 上传视频逐帧分析\n"
            "📹 **摄像头检测** — 实时摄像头画面目标检测\n\n"
            "每次检测完成后，系统会自动将检测结果（类别、坐标、置信度）\n"
            "传递给AI模型进行分析，生成智能诊断报告。\n\n"
            "💡 建议：上传一张包含多个物体的图片试试！"
        )

    if any(kw in q_lower for kw in ["配置", "api", "密钥", "key"]):
        return (
            "🔧 **AI配置说明**\n\n"
            "点击页面右上角【AI配置】按钮，你可以：\n\n"
            "1️⃣ **演示模式** — 一键开启，无需API Key即可体验所有功能\n"
            "2️⃣ **真实模型配置** — 填入API Key和接口地址\n\n"
            "支持的大模型：\n"
            "• DeepSeek（deepseek-chat / deepseek-reasoner）\n"
            "• OpenAI（GPT-4o / GPT-4o-mini）\n"
            "• Kimi（moonshot-v1）\n"
            "• 豆包（Doubao Pro / Lite）\n"
            "• **智谱 GLM**（GLM-4-Flash / GLM-4 / GLM-4-Air 等）\n\n"
            "当前状态：🎓 演示模式已开启"
        )

    # 通用回复 - 根据上下文略带智能
    history_hint = ""
    if context_msgs:
        history_hint = f"（基于前面 {len(context_msgs)//2} 轮对话上下文）"

    return (
        f"📝 **智能回复** {history_hint}\n\n"
        f"您的问题是：「{question}」\n\n"
        f"当前为 🎓**演示模式**，AI回复基于内置知识库生成。\n\n"
        f"**相关提示：**\n"
        f"• 本平台是一个集成了**目标检测 + AI分析**的智能系统\n"
        f"• 支持图片/视频/摄像头三种检测方式\n"
        f"• 检测结果会自动传递给AI进行深度分析\n\n"
        f"💡 **建议**：在AI配置中开启「演示模式」或配置真实API Key\n"
        f"以获得更精准的回答。\n\n"
        f"*🔄 当前对话已保存，刷新页面不会丢失*"
    )


async def _mock_stream(answer: str):
    """
    模拟流式输出（无需真实API时使用 - 兼容演示模式与未配置模式）
    按词/短语分块发送，模拟真实AI的token级别流式输出效果
    """
    import re
    # 按中文字符、英文单词、标点符号、空格分割
    chunks = re.findall(r'[^\n]+?\n?|[^\n]', answer)
    # 合并过短的片段
    merged = []
    buf = ''
    for chunk in chunks:
        buf += chunk
        # 每2-5个字符发送一次，模拟真实token速度
        if len(buf) >= 2 or chunk == '\n':
            merged.append(buf)
            buf = ''
    if buf:
        merged.append(buf)

    import asyncio
    for chunk in merged:
        yield f"data: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"
        # 模拟网络延迟，让前端能展示打字机效果
        await asyncio.sleep(0.03)
    yield "data: [DONE]\n\n"


async def _call_llm_stream(user_id: int, question: str,
                            conversation_id: int | None, ai_config: dict):
    """
    调用大模型API，流式返回结果
    - 如果传入了 conversation_id，会带上历史上下文
    """
    full_answer = ""

    # 构建消息列表（带上下文）
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if conversation_id:
        # 添加历史上下文
        context_msgs = _get_context_messages(user_id, conversation_id)
        messages.extend(context_msgs)

    # 添加当前问题
    messages.append({"role": "user", "content": question})

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                ai_config["api_url"],
                headers={
                    "Authorization": f"Bearer {ai_config['api_key']}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": ai_config["model"],
                    "messages": messages,
                    "stream": True
                }
            ) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                full_answer += content
                                yield f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n"
                        except json.JSONDecodeError:
                            continue
    except Exception as e:
        error_msg = f"大模型调用失败: {str(e)}\n\n请检查你的AI配置（API地址、Key、模型名）是否正确。"
        full_answer = error_msg
        yield f"data: {json.dumps({'content': error_msg}, ensure_ascii=False)}\n\n"

    # 存入数据库
    _save_chat_record(user_id, question, full_answer, conversation_id)
    yield "data: [DONE]\n\n"


def _save_chat_record(user_id: int, question: str, answer: str, conversation_id: int | None = None):
    """保存问答记录到数据库"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO chat_record (user_id, conversation_id, question, answer) VALUES (?, ?, ?, ?)",
        (user_id, conversation_id, question, answer)
    )

    # 如果有会话ID，更新会话的更新时间
    if conversation_id:
        cursor.execute(
            "UPDATE conversation SET updated_at=datetime('now','localtime') WHERE id=?",
            (conversation_id,)
        )

    # 记录系统日志
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("chat", f"AI问答: {question[:50]}")
    )
    conn.commit()
    conn.close()


@router.get("/chat/history")
def get_chat_history(request: Request, page: int = 1, page_size: int = 10):
    """获取当前用户的聊天历史记录（分页）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM chat_record WHERE user_id=?", (user_id,))
    total = cursor.fetchone()[0]

    offset = (page - 1) * page_size
    cursor.execute(
        "SELECT id, question, answer, create_time FROM chat_record WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
        (user_id, page_size, offset)
    )
    records = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {
        "code": 200,
        "data": {
            "records": records,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    }