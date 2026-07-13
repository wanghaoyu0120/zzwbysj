# =============================================
# 智能交互平台 - 检测结果AI分析模块
# 每次目标检测完成后，自动将检测数据传入AI模型分析
# 支持【演示模式】无需API Key即可生成分析结论
# =============================================

import httpx
import json
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from db import get_db

router = APIRouter(prefix="/api/detect", tags=["检测AI分析"])


class AIAnalysisRequest(BaseModel):
    """AI分析请求体"""
    detection_data: dict  # { "class": [...], "confidence": [...], "counts": {...}, "total": int }
    use_demo: bool = False  # 是否使用演示模式


def generate_demo_analysis(det_data: dict) -> dict:
    """
    【演示模式】本地AI分析引擎（无需API Key）
    根据检测数据生成智能分析结论，支持多种场景
    返回结构化JSON格式数据
    """
    total = det_data.get("total", 0)
    class_counts = det_data.get("counts", {})
    class_names = det_data.get("classes", det_data.get("class", []))
    confidences = det_data.get("confidences", det_data.get("confidence", []))

    avg_conf = (sum(confidences) / len(confidences)) if confidences else 0
    high_conf = sum(1 for c in confidences if c >= 0.7)
    mid_conf = sum(1 for c in confidences if 0.4 <= c < 0.7)
    low_conf = sum(1 for c in confidences if c < 0.4)

    cls_set = set(class_names)
    traffic_items = {"car", "truck", "bus", "motorcycle", "bicycle", "traffic light", "stop sign", "person"}
    indoor_items = {"chair", "couch", "dining table", "tv", "laptop", "remote", "book", "vase", "potted plant"}
    outdoor_items = {"dog", "cat", "bird", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe"}

    traffic_match = len(cls_set & traffic_items)
    indoor_match = len(cls_set & indoor_items)
    outdoor_match = len(cls_set & outdoor_items)

    if traffic_match >= 3:
        scene = "交通/道路场景"
        scene_emoji = "🚗"
        scene_detail = "检测到多个交通相关目标，可能为道路监控或自动驾驶场景。重点关注行人、车辆分布及交通信号状态。"
    elif indoor_match >= 2:
        scene = "室内/家居场景"
        scene_emoji = "🏠"
        scene_detail = "检测到多个室内常见物品，可能为家居环境、办公室或室内监控场景。"
    elif outdoor_match >= 2:
        scene = "户外/自然环境场景"
        scene_emoji = "🌳"
        scene_detail = "检测到动物或自然场景元素，可能是户外监控或野生动物观察场景。"
    else:
        scene = "混合/通用场景"
        scene_emoji = "📋"
        scene_detail = "检测目标分布广泛，需结合具体场景进一步分析。"

    anomalies = []
    for cls, cnt in class_counts.items():
        if cnt >= 10:
            anomalies.append(f"{cls}出现{cnt}次，数量异常偏高")
    if any(c < 30 for c in confidences):
        anomalies.append("存在低置信度检测结果，建议复核")
    if "broken" in class_counts:
        anomalies.append(f"检测到{class_counts['broken']}个破损目标")
    if "contamination" in class_counts:
        anomalies.append(f"检测到{class_counts['contamination']}个污染目标")

    recommendations = []
    if low_conf > high_conf:
        recommendations.append("建议优化模型，提高检测置信度")
    if "broken" in class_counts or "contamination" in class_counts:
        recommendations.append("检测到异常目标，建议立即排查")
    if total > 50:
        recommendations.append("检测目标数量较多，建议关注系统性能")
    recommendations.append("定期检查模型性能，及时更新")

    class_analysis = []
    for cls, cnt in sorted(class_counts.items(), key=lambda x: -x[1]):
        if cnt >= 5:
            class_analysis.append({"name": cls, "count": cnt, "level": "high", "desc": "数量较多，为主要检测目标类别"})
        elif cnt >= 2:
            class_analysis.append({"name": cls, "count": cnt, "level": "medium", "desc": "属于常规检测目标"})
        else:
            class_analysis.append({"name": cls, "count": cnt, "level": "low", "desc": "为低频检测目标"})

    return {
        "summary": {
            "total_detections": total,
            "class_count": len(class_counts),
            "avg_confidence": round(avg_conf, 4),
            "scene": f"{scene_emoji} {scene}",
            "scene_detail": scene_detail
        },
        "risk_assessment": {
            "risk_level": "high" if any(a in class_counts for a in ["broken", "contamination", "missing"]) else ("medium" if low_conf > high_conf else "low"),
            "high_conf_count": high_conf,
            "mid_conf_count": mid_conf,
            "low_conf_count": low_conf,
            "confidence_distribution": {
                "high": high_conf,
                "medium": mid_conf,
                "low": low_conf
            }
        },
        "class_distribution": class_analysis,
        "anomalies": anomalies if anomalies else ["未发现明显异常"],
        "recommendations": recommendations
    }


@router.post("/ai-analyze")
async def analyze_detection(req: AIAnalysisRequest, request: Request):
    """
    【AI分析接口】将检测结果发送给已配置的AI模型进行分析
    - 校验用户是否已登录
    - 校验AI配置是否已通过验证
    - 支持演示模式（use_demo=True时使用本地分析引擎）
    - 构造分析Prompt，调用AI模型
    - 返回分析结论文本
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    # ====== 读取AI配置并校验 ======
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT api_url, api_key, model, validated, demo_mode FROM ai_config WHERE user_id=?",
        (user_id,)
    )
    config = cursor.fetchone()
    conn.close()

    # 【校验逻辑】检查AI配置是否存在
    if not config:
        return {"code": 400, "error": "AI模型未配置", "detail": "请先在「AI配置」面板中配置并校验API Key"}

    # ====== 演示模式：使用本地分析引擎 ======
    if req.use_demo or config["demo_mode"]:
        analysis = generate_demo_analysis(req.detection_data)
        return {"code": 200, "data": {"analysis": analysis, "demo_mode": True}}

    # 【校验逻辑】检查API Key是否为空
    if not config["api_key"]:
        return {"code": 400, "error": "API Key为空", "detail": "请在AI配置面板中填写API Key"}

    # 【校验逻辑】检查配置是否已通过验证
    if not config["validated"]:
        return {"code": 400, "error": "AI配置未通过校验", "detail": "请先在AI配置面板中点击「测试连接」完成配置校验"}

    # ====== 构造分析Prompt ======
    det_data = req.detection_data
    total = det_data.get("total", 0)
    class_counts = det_data.get("counts", {})
    class_names = det_data.get("classes", det_data.get("class", []))
    confidences = det_data.get("confidences", det_data.get("confidence", []))

    count_desc = "、".join([f"{cls}: {cnt}个" for cls, cnt in class_counts.items()])
    detail_desc = ""
    for i, (cls_name, conf) in enumerate(zip(class_names, confidences)):
        detail_desc += f"  - 目标{i+1}: {cls_name} (置信度: {conf:.1f}%)\n"

    system_prompt = """你是一个专业的智能检测分析助手，请根据目标检测结果提供结构化的分析结论。
请严格按照以下JSON格式输出，不要包含任何额外的文本或标记：
{
  "summary": {
    "total_detections": 检测目标总数,
    "class_count": 类别数量,
    "avg_confidence": 平均置信度（0到1之间的小数，例如0.67表示67%）,
    "scene": "场景描述",
    "scene_detail": "场景详细说明"
  },
  "risk_assessment": {
    "risk_level": "high/medium/low",
    "high_conf_count": 高置信度目标数,
    "mid_conf_count": 中等置信度目标数,
    "low_conf_count": 低置信度目标数,
    "confidence_distribution": {
      "high": 数量,
      "medium": 数量,
      "low": 数量
    }
  },
  "class_distribution": [
    {"name": "类别名", "count": 数量, "level": "high/medium/low", "desc": "描述"}
  ],
  "anomalies": ["异常1", "异常2"],
  "recommendations": ["建议1", "建议2"]
}"""

    user_prompt = f"""以下是本次目标检测的结果数据：

检测目标总数：{total} 个
各类别统计：{count_desc}

详细检测数据：
{detail_desc}

请根据以上数据提供专业的分析结论，严格按照要求的JSON格式输出。"""

    # ====== 调用AI模型进行流式分析 ======
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            payload = {
                "model": config["model"],
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "max_tokens": 3000,
                "temperature": 0.7,
                "stream": False
            }
            headers = {
                "Authorization": f"Bearer {config['api_key']}",
                "Content-Type": "application/json"
            }

            response = await client.post(
                config["api_url"],
                json=payload,
                headers=headers,
                timeout=60.0
            )

            if response.status_code != 200:
                error_detail = response.text[:200]
                return {"code": response.status_code, "error": f"AI模型调用失败", "detail": error_detail}

            try:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
            except (json.JSONDecodeError, KeyError, IndexError):
                content = response.text

            if not content:
                return {"code": 200, "data": {"analysis": {"summary": {"total_detections": total, "class_count": len(class_counts), "avg_confidence": 0, "scene": "未知场景", "scene_detail": "AI分析完成，但返回内容为空"}, "risk_assessment": {"risk_level": "low", "high_conf_count": 0, "mid_conf_count": 0, "low_conf_count": 0, "confidence_distribution": {"high": 0, "medium": 0, "low": 0}}, "class_distribution": [], "anomalies": ["未发现异常"], "recommendations": ["请检查模型配置"]}}}

            try:
                parsed_result = json.loads(content)
                return {"code": 200, "data": {"analysis": parsed_result, "demo_mode": False}}
            except json.JSONDecodeError:
                return {"code": 200, "data": {"analysis": {"summary": {"total_detections": total, "class_count": len(class_counts), "avg_confidence": 0, "scene": "分析完成", "scene_detail": content}, "risk_assessment": {"risk_level": "low", "high_conf_count": 0, "mid_conf_count": 0, "low_conf_count": 0, "confidence_distribution": {"high": 0, "medium": 0, "low": 0}}, "class_distribution": [], "anomalies": ["分析返回非JSON格式"], "recommendations": []}}}

    except httpx.ConnectError:
        return {"code": 400, "error": "连接失败", "detail": "无法连接到AI模型服务器，请检查API地址配置"}
    except httpx.TimeoutException:
        return {"code": 400, "error": "请求超时", "detail": "AI模型响应超时，请稍后重试"}
    except Exception as e:
        return {"code": 500, "error": "分析失败", "detail": str(e)[:200]}
