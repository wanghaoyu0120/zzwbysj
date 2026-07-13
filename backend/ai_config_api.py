# =============================================
# 智能交互平台 - AI配置管理模块
# 支持配置不同大模型的API Key、接口地址、模型名称
# 参考Dify密钥配置风格实现
# =============================================

import re
import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from db import get_db

router = APIRouter(prefix="/api/ai-config", tags=["AI配置管理"])


class AIConfigRequest(BaseModel):
    """AI配置请求体"""
    api_url: str = "https://api.deepseek.com/v1/chat/completions"
    api_key: str = ""
    model: str = "deepseek-chat"


# ========== 支持的模型列表（用户可切换） ==========
AVAILABLE_MODELS = {
    # DeepSeek 系列
    "deepseek-chat": "DeepSeek V3",
    "deepseek-reasoner": "DeepSeek R1",
    # OpenAI 系列
    "gpt-4o": "OpenAI GPT-4o",
    "gpt-4o-mini": "OpenAI GPT-4o-mini",
    # Kimi 系列
    "moonshot-v1-8k": "Kimi Moonshot v1",
    "moonshot-v1-32k": "Kimi Moonshot v1 (32k)",
    # 豆包系列
    "ep-20250218154822-vj7jn": "Doubao Pro 32K",
    "ep-20250218154822-wb7kn": "Doubao Lite 32K",
    # 智谱 GLM 系列
    "glm-4-flash": "智谱 GLM-4-Flash",
    "glm-4": "智谱 GLM-4",
    "glm-4-air": "智谱 GLM-4-Air",
    "glm-4-airx": "智谱 GLM-4-AirX",
    "glm-4-long": "智谱 GLM-4-Long",
    "glm-z1-air": "智谱 GLM-Z1-Air",
    "glm-z1-airx": "智谱 GLM-Z1-AirX",
    "glm-z1-flash": "智谱 GLM-Z1-Flash"
}

# ========== 预设API地址 ==========
PRESET_API_URLS = {
    "deepseek": "https://api.deepseek.com/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
    "kimi": "https://api.moonshot.cn/v1/chat/completions",
    "doubao": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
    "zhipu": "https://open.bigmodel.cn/api/paas/v4/chat/completions"
}

# ========== 模型与预设的映射关系（用于校验模型-地址匹配） ==========
MODEL_PRESET_MAP = {
    "deepseek": ["deepseek-chat", "deepseek-reasoner"],
    "openai": ["gpt-4o", "gpt-4o-mini"],
    "kimi": ["moonshot-v1-8k", "moonshot-v1-32k"],
    "doubao": ["ep-20250218154822-vj7jn", "ep-20250218154822-wb7kn"],
    "zhipu": ["glm-4-flash", "glm-4", "glm-4-air", "glm-4-airx", "glm-4-long", "glm-z1-air", "glm-z1-airx", "glm-z1-flash"]
}


def get_preset_by_model(model: str) -> str:
    """根据模型名称反向查找预设类型"""
    for preset, models in MODEL_PRESET_MAP.items():
        if model in models:
            return preset
    return ""


def validate_config_format(api_url: str, api_key: str, model: str) -> dict:
    """
    【校验逻辑】AI配置格式校验
    返回: {"valid": bool, "errors": [str]}
    """
    errors = []

    # ---- 校验1: 内容不能为空 ----
    if not api_url or not api_url.strip():
        errors.append("API接口地址不能为空")
    if not api_key or not api_key.strip():
        errors.append("API Key 不能为空")
    if not model or not model.strip():
        errors.append("请选择AI模型")

    # 如果关键字段为空，直接返回
    if errors:
        return {"valid": False, "errors": errors}

    # ---- 校验2: API地址格式必须合法 ----
    url_pattern = re.compile(
        r'^https?://'  # http:// 或 https://
        r'([a-zA-Z0-9.-]+(:[0-9]+)?)'  # 域名+端口
        r'(\/[a-zA-Z0-9._~:/?#\[\]@!$&\'()*+,;=-]*)?'  # 路径
        r'$'
    )
    if not url_pattern.match(api_url.strip()):
        errors.append("API接口地址格式无效，请输入合法的URL地址")

    # ---- 校验3: API Key 格式校验（不同平台有不同的前缀特征） ----
    api_key_stripped = api_key.strip()
    preset = get_preset_by_model(model)

    if preset == "deepseek" and not api_key_stripped.startswith("sk-"):
        errors.append("DeepSeek API Key 应以 sk- 开头，请检查密钥是否正确")
    elif preset == "openai" and not api_key_stripped.startswith("sk-"):
        errors.append("OpenAI API Key 应以 sk- 开头，请检查密钥是否正确")
    elif preset == "kimi" and not api_key_stripped.startswith("sk-"):
        errors.append("Kimi API Key 应以 sk- 开头，请检查密钥是否正确")
    elif preset == "doubao" and len(api_key_stripped) < 8:
        errors.append("豆包 API Key 长度不足，请检查密钥是否正确")
    elif preset == "zhipu" and not api_key_stripped.startswith("."):
        # 智谱 API Key 通常以 . 开头，但也可能有其他格式
        if len(api_key_stripped) < 20:
            errors.append("智谱 API Key 长度不足，请检查密钥是否正确")

    # ---- 校验4: 模型与地址是否匹配 ----
    if not errors:
        url_lower = api_url.strip().lower()
        if preset == "deepseek" and "deepseek.com" not in url_lower:
            errors.append(f"模型 {model} 的API地址应为 DeepSeek 地址 (api.deepseek.com)")
        elif preset == "openai" and "openai.com" not in url_lower and "openai.azure.com" not in url_lower:
            errors.append(f"模型 {model} 的API地址应为 OpenAI 地址 (api.openai.com)")
        elif preset == "kimi" and "moonshot.cn" not in url_lower:
            errors.append(f"模型 {model} 的API地址应为 Kimi 地址 (api.moonshot.cn)")
        elif preset == "doubao" and "volces.com" not in url_lower:
            errors.append(f"模型 {model} 的API地址应为豆包地址 (ark.cn-beijing.volces.com)")
        elif preset == "zhipu" and "bigmodel.cn" not in url_lower:
            errors.append(f"模型 {model} 的API地址应为智谱地址 (open.bigmodel.cn)")

    return {"valid": len(errors) == 0, "errors": errors}


@router.post("/validate")
async def validate_ai_config(req: AIConfigRequest, request: Request):
    """
    【核心校验接口】验证AI配置的合法性
    - 先做格式校验
    - 再发送真实测试请求验证API Key和模型是否可用
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    # ====== 第一步：格式合法性校验 ======
    format_check = validate_config_format(req.api_url, req.api_key, req.model)
    if not format_check["valid"]:
        return {"code": 400, "valid": False, "errors": format_check["errors"]}

    # ====== 第二步：发送真实测试请求验证 ======
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            test_payload = {
                "model": req.model,
                "messages": [{"role": "user", "content": "回复:ok"}],
                "max_tokens": 10,
                "temperature": 0.1
            }
            headers = {
                "Authorization": f"Bearer {req.api_key.strip()}",
                "Content-Type": "application/json"
            }
            resp = await client.post(req.api_url.strip(), json=test_payload, headers=headers)

            if resp.status_code == 200:
                return {"code": 200, "valid": True, "message": "配置校验通过，API Key 和模型可用"}
            elif resp.status_code == 401:
                return {"code": 401, "valid": False, "errors": ["API Key 无效或已过期，请检查密钥"]}
            elif resp.status_code == 404:
                return {"code": 404, "valid": False, "errors": ["API接口地址不存在，请检查URL"]}
            elif resp.status_code == 429:
                return {"code": 429, "valid": False, "errors": ["请求频率过高，请稍后重试"]}
            else:
                body = resp.text[:200]
                return {"code": resp.status_code, "valid": False, "errors": [f"API返回错误 ({resp.status_code}): {body}"]}

    except httpx.ConnectError:
        return {"code": 400, "valid": False, "errors": ["无法连接到API服务器，请检查接口地址是否正确"]}
    except httpx.TimeoutException:
        return {"code": 400, "valid": False, "errors": ["连接API服务器超时，请检查网络或接口地址"]}
    except Exception as e:
        return {"code": 400, "valid": False, "errors": [f"连接测试失败: {str(e)[:100]}"]}


@router.get("/get")
def get_ai_config(request: Request):
    """获取当前用户的AI配置"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, api_url, api_key, model, validated FROM ai_config WHERE user_id=?",
        (user_id,)
    )
    config = cursor.fetchone()
    conn.close()

    if not config:
        # 如果没有配置，创建默认配置
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO ai_config (user_id) VALUES (?)",
            (user_id,)
        )
        conn.commit()
        conn.close()
        return {
            "code": 200,
            "data": {
                "api_url": "https://api.deepseek.com/v1/chat/completions",
                "api_key": "",
                "model": "deepseek-chat",
                "validated": 0
            }
        }

    # 脱敏显示API Key（只显示前6位+后4位）
    api_key = config["api_key"]
    masked_key = api_key[:6] + "****" + api_key[-4:] if len(api_key) > 10 else ""

    return {
        "code": 200,
        "data": {
            "id": config["id"],
            "api_url": config["api_url"],
            "api_key": config["api_key"],
            "model": config["model"],
            "masked_key": masked_key,
            "validated": config["validated"]
        }
    }


@router.post("/save")
def save_ai_config(req: AIConfigRequest, request: Request):
    """保存/更新当前用户的AI配置（保存时不校验，由validate接口独立完成）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    # ---- 格式校验（快速拦截空内容） ----
    format_check = validate_config_format(req.api_url, req.api_key, req.model)
    if not format_check["valid"]:
        return {"code": 400, "valid": False, "errors": format_check["errors"]}

    conn = get_db()
    cursor = conn.cursor()

    # 检查是否已有配置
    cursor.execute("SELECT id, demo_mode FROM ai_config WHERE user_id=?", (user_id,))
    existing = cursor.fetchone()

    # 保存时保留demo_mode状态
    demo_mode_val = existing["demo_mode"] if existing else 0

    if existing:
        cursor.execute(
            """UPDATE ai_config
               SET api_url=?, api_key=?, model=?, validated=0, updated_at=datetime('now','localtime')
               WHERE user_id=?""",
            (req.api_url.strip(), req.api_key.strip(), req.model, user_id)
        )
    else:
        cursor.execute(
            "INSERT INTO ai_config (user_id, api_url, api_key, model) VALUES (?, ?, ?, ?)",
            (user_id, req.api_url.strip(), req.api_key.strip(), req.model)
        )

    conn.commit()
    conn.close()

    if demo_mode_val:
        return {"code": 200, "message": "AI配置已保存（演示模式已启用）", "demo_mode": True}
    return {"code": 200, "message": "AI配置已保存，请点击「测试连接」校验配置是否可用"}


@router.post("/mark-validated")
def mark_config_validated(request: Request):
    """标记配置为已验证通过"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE ai_config SET validated=1, demo_mode=0 WHERE user_id=?",
        (user_id,)
    )
    conn.commit()
    conn.close()
    return {"code": 200, "message": "配置已标记为通过校验"}


@router.get("/status")
def get_config_status(request: Request):
    """获取配置的校验状态"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, api_key, model, validated, demo_mode FROM ai_config WHERE user_id=?",
        (user_id,)
    )
    config = cursor.fetchone()
    conn.close()

    if not config:
        return {"code": 200, "data": {"configured": False, "validated": False, "demo_mode": False}}

    return {
        "code": 200,
        "data": {
            "configured": bool(config["api_key"]),
            "validated": bool(config["validated"]),
            "demo_mode": bool(config["demo_mode"]),
            "model": config["model"]
        }
    }


@router.get("/models")
def get_available_models():
    """获取支持的大模型列表"""
    models = [{"value": k, "label": v} for k, v in AVAILABLE_MODELS.items()]
    return {"code": 200, "data": models}


@router.get("/preset-urls")
def get_preset_urls():
    """获取预设的API地址列表"""
    return {"code": 200, "data": PRESET_API_URLS}


@router.post("/demo-mode")
async def toggle_demo_mode(request: Request):
    """切换演示模式（开启后无需API Key即可体验AI分析功能）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    body = await request.json()
    enabled = body.get("enabled", False)

    conn = get_db()
    cursor = conn.cursor()

    # 检查配置是否存在
    cursor.execute("SELECT id FROM ai_config WHERE user_id=?", (user_id,))
    config = cursor.fetchone()

    if config:
        cursor.execute(
            "UPDATE ai_config SET demo_mode=?, validated=? WHERE user_id=?",
            (1 if enabled else 0, 1 if enabled else 0, user_id)
        )
    else:
        cursor.execute(
            "INSERT INTO ai_config (user_id, demo_mode, validated) VALUES (?, ?, ?)",
            (user_id, 1 if enabled else 0, 1 if enabled else 0)
        )

    conn.commit()
    conn.close()

    msg = "🎓 演示模式已开启！无需API Key即可体验AI分析" if enabled else "演示模式已关闭"
    return {"code": 200, "message": msg, "demo_mode": enabled}