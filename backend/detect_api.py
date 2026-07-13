# =============================================
# 基于大模型与YOLO多介质检测的智能交互平台
# 目标检测核心模块 - 图片+视频+摄像头三合一检测
# 支持多模型切换
# =============================================

import os
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_FFMPEG_CAPTURE_OPTIONS'] = 'loglevel=quiet'

import time
import json
import uuid
import cv2
import numpy as np
import contextlib
import asyncio
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from db import get_db
from typing import Optional
from alert_api import create_alert

router = APIRouter(prefix="/api", tags=["目标检测模块"])


@contextlib.contextmanager
def suppress_stderr():
    """上下文管理器：临时抑制stderr输出（用于消除FFmpeg H264解码警告）"""
    old_stderr = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 2)
    try:
        yield
    finally:
        os.dup2(old_stderr, 2)
        os.close(old_stderr)
        os.close(devnull)

# 目录配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(STATIC_DIR, "uploads")         # 上传原图
VIDEO_DIR = os.path.join(STATIC_DIR, "video_upload")      # 上传原视频
RESULT_IMG_DIR = os.path.join(STATIC_DIR, "result_img")   # 图片检测结果
RESULT_VIDEO_DIR = os.path.join(STATIC_DIR, "result_video")  # 视频检测结果

# 确保目录存在
for d in [UPLOAD_DIR, VIDEO_DIR, RESULT_IMG_DIR, RESULT_VIDEO_DIR]:
    os.makedirs(d, exist_ok=True)

# YOLOv8模型字典（支持多模型）
_yolo_models = {}
_current_model_name = "ypbest.pt"  # 药片检测模型

# 摄像头检测全局状态
_camera_active = False

# 请求限流
_request_counts = {}
_MAX_CONCURRENT_REQUESTS = 5
_REQUEST_TIMEOUT = 5.0


def check_request_limit(user_id: int) -> bool:
    """检查用户并发请求数是否超限"""
    if user_id not in _request_counts:
        _request_counts[user_id] = {
            'count': 0,
            'last_reset': time.time()
        }
    
    info = _request_counts[user_id]
    
    if time.time() - info['last_reset'] > 60:
        info['count'] = 0
        info['last_reset'] = time.time()
    
    if info['count'] >= _MAX_CONCURRENT_REQUESTS:
        return False
    
    info['count'] += 1
    return True


def release_request(user_id: int):
    """释放请求计数"""
    if user_id in _request_counts:
        _request_counts[user_id]['count'] = max(0, _request_counts[user_id]['count'] - 1)


def get_yolo_model(model_name: str = None):
    """
    懒加载YOLOv8模型（支持多模型）
    - model_name: 指定模型名称，如 "best.pt", "yolov8n.pt"
    - 如果不指定，使用当前选中的模型 _current_model_name
    - 支持本地 weights/ 目录下的模型或预训练模型名
    """
    global _yolo_models, _current_model_name
    
    if model_name is None:
        model_name = _current_model_name
    
    # 如果模型已加载，直接返回
    if model_name in _yolo_models:
        return _yolo_models[model_name]
    
    # 尝试加载模型
    weights_path = os.path.join(BASE_DIR, "weights", model_name)
    if not os.path.exists(weights_path):
        # 如果本地没有，尝试作为预训练模型名
        weights_path = model_name
        print(f"[检测] 本地未找到 {model_name}，尝试作为预训练模型: {weights_path}")
    
    try:
        from ultralytics import YOLO
        _yolo_models[model_name] = YOLO(weights_path)
        print(f"[检测] YOLO模型加载成功: {model_name} ({weights_path})")
    except Exception as e:
        print(f"[检测] YOLO模型加载失败: {e}")
        raise RuntimeError(f"YOLO模型加载失败: {e}")
    
    return _yolo_models[model_name]


def clear_model_cache():
    """清除已加载的模型缓存"""
    global _yolo_models
    _yolo_models = {}
    print("[检测] 模型缓存已清除")


def run_detect(image_input, conf=0.25, model_name: str = None, user_id: int = None, source: str = "", detect_type: str = "image"):
    """
    执行YOLO推理
    - image_input: 文件路径(str) 或 numpy数组
    - conf: 置信度阈值
    - model_name: 指定使用的模型，None则使用当前选中模型
    - user_id: 用户ID，用于创建预警（可选）
    - source: 检测来源（可选）
    - detect_type: 检测类型(image/video)（可选）
    返回: (标注图numpy数组, 检测结果列表)
    """
    model = get_yolo_model(model_name)
    results = model(image_input, conf=conf, verbose=False)
    
    # 获取模型名称映射（兼容不同模型）
    model_names = getattr(model, 'names', {})
    if not model_names:
        # 尝试从模型获取names
        try:
            model_names = model.names
        except:
            model_names = {}

    all_detections = []
    for result in results:
        # 获取标注图
        annotated_frame = result.plot()

        # 解析检测框信息
        if result.boxes is not None:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                cls_name = model_names.get(cls_id, f"class_{cls_id}") if model_names else f"class_{cls_id}"
                confidence = float(box.conf[0])
                all_detections.append({
                    "class": cls_name,
                    "confidence": round(confidence, 4)
                })

    if user_id:
        trigger_alerts(user_id, all_detections, source, detect_type)

    return annotated_frame, all_detections


_last_alert_time = {}

def should_create_alert(user_id: int, category: str, detected_class: str) -> bool:
    """
    检查是否应该创建预警（去重逻辑）
    - 同一用户、同一类别、同一检测类别在60秒内只创建一次预警
    """
    key = f"{user_id}_{category}_{detected_class}"
    now = time.time()
    if key in _last_alert_time:
        if now - _last_alert_time[key] < 60:
            return False
    _last_alert_time[key] = now
    return True


def trigger_alerts(user_id: int, detections: list, source: str, detect_type: str, deduplicate: bool = True):
    """
    根据检测结果触发预警（带去重机制）
    - user_id: 用户ID
    - detections: 检测结果列表
    - source: 检测来源
    - detect_type: 检测类型(image/video)
    - deduplicate: 是否启用去重（默认启用）
    """
    GOOD_CLASSES = ['good', 'normal', 'ok']
    HIGH_RISK_CLASSES = ['missing', 'broken', 'contamination']
    MID_RISK_CLASSES = ['expired', 'wrong_type', 'crack', 'defect']
    HIGH_CONFIDENCE_THRESHOLD = 0.8
    MID_CONFIDENCE_THRESHOLD = 0.5
    LOW_CONFIDENCE_THRESHOLD = 0.3

    for det in detections:
        cls_name = det["class"].lower()
        confidence = det["confidence"]

        level = "low"
        category = "other"
        content = ""

        if cls_name in GOOD_CLASSES:
            if confidence < LOW_CONFIDENCE_THRESHOLD:
                level = "low"
                category = "low_confidence"
                content = f"疑似误判：检测到{cls_name}，但置信度较低({confidence:.2f})，建议复核"
            elif confidence < MID_CONFIDENCE_THRESHOLD:
                level = "low"
                category = "quality"
                content = f"检测到{cls_name}，置信度一般({confidence:.2f})"
            else:
                print(f"[检测] 正常状态: {cls_name}，置信度{confidence:.2f}")
                continue
        
        elif cls_name in HIGH_RISK_CLASSES:
            if confidence >= HIGH_CONFIDENCE_THRESHOLD:
                level = "high"
                category = cls_name
                if cls_name == "missing":
                    content = f"⚠️ 高危：检测到药片缺失，置信度: {confidence:.2f}"
                elif cls_name == "broken":
                    content = f"⚠️ 高危：检测到药片破损，置信度: {confidence:.2f}"
                elif cls_name == "contamination":
                    content = f"⚠️ 高危：检测到药片污染，置信度: {confidence:.2f}"
            elif confidence >= MID_CONFIDENCE_THRESHOLD:
                level = "mid"
                category = cls_name
                if cls_name == "missing":
                    content = f"⚠️ 中危：疑似药片缺失，置信度: {confidence:.2f}"
                elif cls_name == "broken":
                    content = f"⚠️ 中危：疑似药片破损，置信度: {confidence:.2f}"
                elif cls_name == "contamination":
                    content = f"⚠️ 中危：疑似药片污染，置信度: {confidence:.2f}"
            else:
                level = "low"
                category = "low_confidence"
                content = f"低置信度：可能{cls_name}，置信度: {confidence:.2f}"
        
        elif cls_name in MID_RISK_CLASSES:
            if confidence >= HIGH_CONFIDENCE_THRESHOLD:
                level = "mid"
                category = cls_name
                if cls_name == "expired":
                    content = f"⚠️ 中危：检测到药片过期，置信度: {confidence:.2f}"
                elif cls_name == "wrong_type":
                    content = f"⚠️ 中危：检测到药片错放，置信度: {confidence:.2f}"
                elif cls_name == "crack":
                    content = f"⚠️ 中危：检测到药片裂纹，置信度: {confidence:.2f}"
                elif cls_name == "defect":
                    content = f"⚠️ 中危：检测到药片缺陷，置信度: {confidence:.2f}"
            elif confidence >= MID_CONFIDENCE_THRESHOLD:
                level = "low"
                category = cls_name
                content = f"注意：可能{cls_name}，置信度: {confidence:.2f}"
        
        else:
            if confidence >= HIGH_CONFIDENCE_THRESHOLD:
                level = "mid"
                category = "quality"
                content = f"检测到{cls_name}，高置信度: {confidence:.2f}"
            elif confidence >= MID_CONFIDENCE_THRESHOLD:
                level = "low"
                category = "low_confidence"
                content = f"检测到{cls_name}，中等置信度: {confidence:.2f}"

        if content:
            if deduplicate and not should_create_alert(user_id, category, cls_name):
                continue
            try:
                create_alert(
                    user_id=user_id,
                    level=level,
                    category=category,
                    content=content,
                    source=source,
                    detect_type=detect_type,
                    confidence=confidence,
                    detected_class=cls_name
                )
            except Exception as e:
                print(f"[WARN] 创建预警失败: {e}")


# ===================== 模型管理接口 =====================

# 模型自定义名称配置文件
MODEL_NAMES_FILE = os.path.join(BASE_DIR, "weights", "model_names.json")

def load_model_names():
    """加载模型自定义名称配置"""
    if os.path.exists(MODEL_NAMES_FILE):
        try:
            with open(MODEL_NAMES_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_model_names(names_dict):
    """保存模型自定义名称配置"""
    with open(MODEL_NAMES_FILE, 'w') as f:
        json.dump(names_dict, f, indent=2)

def get_model_classes(model_name: str):
    """获取模型的类别数（不加载模型，若已缓存则直接读取）"""
    global _yolo_models
    if model_name in _yolo_models:
        return len(_yolo_models[model_name].names)
    try:
        model = get_yolo_model(model_name)
        return len(model.names)
    except:
        return 0

def detect_model_type(model_name: str) -> str:
    """
    根据模型文件名和内容检测模型类型
    - 优先根据文件名前缀检测
    - 如果文件名无法识别，尝试从模型文件内容的yaml配置中读取底模版本
    """
    name_lower = model_name.lower()
    
    # 根据文件名前缀检测（支持带v和不带v两种格式）
    if 'yolov26' in name_lower or 'yolo26' in name_lower:
        return 'YOLOv26'
    if 'yolov11' in name_lower or 'yolo11' in name_lower:
        return 'YOLOv11'
    if 'yolov10' in name_lower or 'yolo10' in name_lower:
        return 'YOLOv10'
    if 'yolov9' in name_lower or 'yolo9' in name_lower:
        return 'YOLOv9'
    if 'yolov8' in name_lower or 'yolo8' in name_lower:
        return 'YOLOv8'
    if 'yolov7' in name_lower or 'yolo7' in name_lower:
        return 'YOLOv7'
    if 'yolov6' in name_lower or 'yolo6' in name_lower:
        return 'YOLOv6'
    if 'yolov5' in name_lower or 'yolo5' in name_lower:
        return 'YOLOv5'
    if 'yolov4' in name_lower or 'yolo4' in name_lower:
        return 'YOLOv4'
    if 'yolov3' in name_lower or 'yolo3' in name_lower:
        return 'YOLOv3'
    if 'yolov2' in name_lower or 'yolo2' in name_lower:
        return 'YOLOv2'
    if 'yolov1' in name_lower or 'yolo1' in name_lower:
        return 'YOLOv1'
    
    # 尝试从模型文件内容检测底模版本
    fpath = os.path.join(BASE_DIR, "weights", model_name)
    if os.path.exists(fpath):
        try:
            # 方法1: 使用torch加载模型，读取yaml配置中的模型类型
            import torch
            model_dict = torch.load(fpath, map_location='cpu', weights_only=True)
            
            # 检查模型dict中的yaml或model字段
            if 'model' in model_dict:
                model = model_dict['model']
                if hasattr(model, 'yaml'):
                    yaml_content = model.yaml
                    if isinstance(yaml_content, dict):
                        # 检查yaml中的模型类型配置
                        if 'type' in yaml_content:
                            model_type_str = yaml_content['type']
                            if isinstance(model_type_str, str):
                                if 'yolov8' in model_type_str.lower():
                                    return 'YOLOv8'
                                if 'yolov11' in model_type_str.lower() or 'yolo11' in model_type_str.lower():
                                    return 'YOLOv11'
                                if 'yolov26' in model_type_str.lower() or 'yolo26' in model_type_str.lower():
                                    return 'YOLOv26'
                        # 检查backbone配置
                        if 'backbone' in yaml_content and isinstance(yaml_content['backbone'], list):
                            for layer in yaml_content['backbone']:
                                if isinstance(layer, dict) and 'type' in layer:
                                    layer_type = layer['type'].lower()
                                    if 'c2f' in layer_type or 'convnext' in layer_type:
                                        return 'YOLOv8'
                                    if 'c3' in layer_type:
                                        return 'YOLOv5'
                        # 检查head配置
                        if 'head' in yaml_content and isinstance(yaml_content['head'], list):
                            for layer in yaml_content['head']:
                                if isinstance(layer, dict) and 'type' in layer:
                                    layer_type = layer['type'].lower()
                                    if 'detect' in layer_type:
                                        # 检测头存在，结合其他特征判断
                                        if 'backbone' in yaml_content and isinstance(yaml_content['backbone'], list):
                                            for backbone_layer in yaml_content['backbone']:
                                                if isinstance(backbone_layer, dict) and 'type' in backbone_layer:
                                                    bb_type = backbone_layer['type'].lower()
                                                    if 'c2f' in bb_type:
                                                        return 'YOLOv8'
            
            # 方法2: 检查模型权重的key名称特征
            if isinstance(model_dict, dict):
                for key in model_dict.keys():
                    key_str = str(key).lower()
                    if 'model.0.' in key_str or 'model.1.' in key_str:
                        pass
                    elif 'yolov8' in key_str:
                        return 'YOLOv8'
            
        except Exception:
            pass
    
    # 默认返回YOLOv8（因为当前项目主要使用YOLOv8训练）
    return 'YOLOv8'


@router.get("/detect/models")
async def list_models(request: Request):
    """
    获取可用模型列表
    - 扫描 weights/ 目录下的 .pt 和 .onnx 文件
    - 返回模型列表、当前选中模型、每个模型的状态、类别数、模型类型
    - 支持自定义模型显示名称
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    weights_dir = os.path.join(BASE_DIR, "weights")
    os.makedirs(weights_dir, exist_ok=True)
    
    # 加载自定义名称配置
    custom_names = load_model_names()
    
    # 默认模型名称映射
    DEFAULT_DISPLAY_NAMES = {
        "ypbest.pt": "药片检测模型",
        "yolov8n.pt": "通用目标检测 (Nano)",
        "yolov8s.pt": "通用目标检测 (Small)",
        "yolov8m.pt": "通用目标检测 (Medium)",
        "yolov8l.pt": "通用目标检测 (Large)",
        "yolov8x.pt": "通用目标检测 (Extra)",
        "yolov11n.pt": "YOLOv11 Nano",
        "yolov11s.pt": "YOLOv11 Small",
        "yolov11m.pt": "YOLOv11 Medium",
        "yolov11l.pt": "YOLOv11 Large",
        "yolov11x.pt": "YOLOv11 Extra",
        "yolov26n.pt": "YOLOv26 Nano",
        "yolov26s.pt": "YOLOv26 Small",
        "yolov26m.pt": "YOLOv26 Medium",
        "yolov26l.pt": "YOLOv26 Large",
        "yolov26x.pt": "YOLOv26 Extra",
        "best.pt": "自定义模型"
    }
    
    models = []
    for f in os.listdir(weights_dir):
        if f.endswith(('.pt', '.onnx')):
            fpath = os.path.join(weights_dir, f)
            display_name = custom_names.get(f, DEFAULT_DISPLAY_NAMES.get(f, f.replace('.pt', '').replace('.onnx', '')))
            classes_count = get_model_classes(f)
            model_type = detect_model_type(f)
            models.append({
                "name": f,
                "display_name": display_name,
                "type": model_type,
                "size_mb": round(os.path.getsize(fpath) / 1024 / 1024, 1),
                "is_current": f == _current_model_name,
                "loaded": f in _yolo_models,
                "classes": classes_count
            })
    
    # 如果 weights 为空，加入预训练模型选项
    if not models:
        models.append({
            "name": "yolov8n.pt",
            "display_name": "通用目标检测 (Nano)",
            "type": "YOLOv8",
            "size_mb": 6.2,
            "is_current": True,
            "loaded": False,
            "is_preset": True,
            "classes": 80
        })
    
    return {"code": 200, "data": {"models": models, "current": _current_model_name}}


@router.post("/detect/models/rename")
async def rename_model(request: Request):
    """
    重命名模型显示名称（自定义命名）
    - 接收 model_name 和 display_name
    - 保存到配置文件中
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    body = await request.json()
    model_name = body.get("model_name")
    display_name = body.get("display_name")
    
    if not model_name or not display_name:
        raise HTTPException(status_code=400, detail="请提供模型名称和显示名称")
    
    # 加载并更新配置
    custom_names = load_model_names()
    custom_names[model_name] = display_name
    save_model_names(custom_names)
    
    return {"code": 200, "message": f"模型 {model_name} 已重命名为 {display_name}"}


@router.get("/detect/models/classes")
async def get_model_classes_list(model: str):
    """
    获取模型可检测的类别列表
    - 读取模型的类别信息
    - 返回类别名称列表
    """
    try:
        # 预设模型的COCO类别
        preset_models = ['yolo11n.pt', 'yolo11s.pt', 'yolov8n.pt', 'yolov8s.pt']
        if model in preset_models:
            coco_classes = ['person', 'bicycle', 'car', 'motorcycle', 'airplane', 'bus', 'train', 'truck', 'boat', 
                'traffic light', 'fire hydrant', 'stop sign', 'parking meter', 'bench', 'bird', 'cat', 'dog', 'horse', 
                'sheep', 'cow', 'elephant', 'bear', 'zebra', 'giraffe', 'backpack', 'umbrella', 'handbag', 'tie', 
                'suitcase', 'frisbee', 'skis', 'snowboard', 'sports ball', 'kite', 'baseball bat', 'baseball glove', 
                'skateboard', 'surfboard', 'tennis racket', 'bottle', 'wine glass', 'cup', 'fork', 'knife', 'spoon', 
                'bowl', 'banana', 'apple', 'sandwich', 'orange', 'broccoli', 'carrot', 'hot dog', 'pizza', 'donut', 
                'cake', 'chair', 'couch', 'potted plant', 'bed', 'dining table', 'toilet', 'tv', 'laptop', 'mouse', 
                'remote', 'keyboard', 'cell phone', 'microwave', 'oven', 'toaster', 'sink', 'refrigerator', 'book', 
                'clock', 'vase', 'scissors', 'teddy bear', 'hair drier', 'toothbrush']
            return {"code": 200, "data": {"classes": coco_classes, "count": 80}}
        
        # 自定义模型
        weights_path = os.path.join(BASE_DIR, "weights", model)
        if not os.path.exists(weights_path):
            return {"code": 404, "message": f"模型文件 {model} 不存在"}
        
        # 加载模型获取类别
        try:
            from ultralytics import YOLO
            yolo_model = YOLO(weights_path)
            classes = yolo_model.names if hasattr(yolo_model, 'names') else {}
            class_list = list(classes.values()) if isinstance(classes, dict) else list(classes)
            return {"code": 200, "data": {"classes": class_list, "count": len(class_list)}}
        except Exception as e:
            return {"code": 500, "message": f"读取模型类别失败: {str(e)}"}
            
    except Exception as e:
        return {"code": 500, "message": f"获取类别失败: {str(e)}"}


@router.post("/detect/models/switch")
async def switch_model(request: Request):
    """
    切换当前使用的模型
    - 接收 model_name
    - 验证模型存在后切换
    - 预加载新模型确保可用
    """
    global _current_model_name
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    body = await request.json()
    model_name = body.get("model_name")
    if not model_name:
        raise HTTPException(status_code=400, detail="请指定模型名称")
    
    # 验证模型是否存在（本地文件或预训练模型名）
    weights_path = os.path.join(BASE_DIR, "weights", model_name)
    if not os.path.exists(weights_path) and not model_name.endswith('.pt') and not model_name.endswith('.onnx'):
        raise HTTPException(status_code=404, detail=f"模型文件 {model_name} 不存在")
    
    old_model = _current_model_name
    _current_model_name = model_name
    
    # 预加载新模型（验证可用性）
    try:
        get_yolo_model(model_name)
    except Exception as e:
        _current_model_name = old_model  # 回滚
        raise HTTPException(status_code=500, detail=f"模型加载失败: {str(e)}")
    
    return {"code": 200, "data": {"current": _current_model_name}, "message": f"已切换到模型 {_current_model_name}"}


@router.post("/detect/models/upload")
async def upload_model(request: Request, file: UploadFile = File(...)):
    """
    上传新模型文件
    - 接收 .pt、.onnx、.h5、.tflite 格式的模型文件
    - 保存到 weights/ 目录
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    if not file.filename.endswith(('.pt', '.onnx')):
        raise HTTPException(status_code=400, detail="仅支持 .pt 和 .onnx 格式")
    
    weights_dir = os.path.join(BASE_DIR, "weights")
    os.makedirs(weights_dir, exist_ok=True)
    
    save_path = os.path.join(weights_dir, file.filename)
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)
    
    return {"code": 200, "message": f"模型 {file.filename} 上传成功"}


@router.post("/detect/models/clear-cache")
async def clear_cache(request: Request):
    """
    清除模型缓存
    - 释放已加载模型的内存占用
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    clear_model_cache()
    return {"code": 200, "message": "模型缓存已清除"}


# ===================== 图片检测 =====================

@router.post("/detect/image")
async def detect_image(request: Request, file: UploadFile = File(...), model_name: str = Form("ypbest.pt"), conf: str = Form("0.25")):
    """
    图片检测接口
    
    处理流程：
    1. 接收上传的图片文件
    2. 使用YOLO模型进行目标检测推理
    3. 在图片上绘制检测框和标签
    4. 保存原图到static/uploads/目录
    5. 保存结果图到static/result_img/目录
    6. 将检测记录存入数据库（包含完整detections数组）
    7. 根据检测结果自动触发预警信息
    
    参数：
    - file: 图片文件（支持jpg、png、bmp等格式）
    - model_name: 模型名称，默认ypbest.pt（药片检测模型）
    - conf: 置信度阈值，默认0.25
    
    返回：
    - code: 状态码（200成功，500失败）
    - data.orig_url: 原图访问URL
    - data.result_url: 检测结果图访问URL
    - data.detect_content: 检测内容描述（如"crack: 5个; contamination: 3个"）
    - data.detections: 完整检测结果列表（包含class、confidence、bbox）
    - data.total: 检测到的目标总数
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    # 解析置信度
    try:
        confidence = float(conf)
    except:
        confidence = 0.25

    # 生成唯一文件名
    ext = os.path.splitext(file.filename)[1] or ".jpg"
    file_id = uuid.uuid4().hex[:8]
    orig_name = f"orig_{file_id}{ext}"
    result_name = f"result_{file_id}{ext}"

    orig_path = os.path.join(UPLOAD_DIR, orig_name)
    result_path = os.path.join(RESULT_IMG_DIR, result_name)

    # 保存上传原图
    content = await file.read()
    with open(orig_path, "wb") as f:
        f.write(content)

    # YOLO推理
    try:
        annotated_img, detections = run_detect(orig_path, conf=confidence, model_name=model_name, 
                                                user_id=user_id, source=file.filename, detect_type="image")
        cv2.imwrite(result_path, annotated_img)
    except Exception as e:
        # 推理失败时清理文件
        if os.path.exists(orig_path):
            os.remove(orig_path)
        raise HTTPException(status_code=500, detail=f"检测失败: {str(e)}")

    # 统计检测类别
    class_count = {}
    for det in detections:
        cls = det["class"]
        class_count[cls] = class_count.get(cls, 0) + 1

    detect_content = "; ".join([f"{k}: {v}个" for k, v in class_count.items()])
    if not detect_content:
        detect_content = "未检测到目标"

    # 存入数据库（包含完整检测详情）
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO detect_img_record (user_id, orig_path, result_path, detect_content, detections) VALUES (?, ?, ?, ?, ?)",
        (user_id, orig_name, result_name, detect_content, json.dumps(detections))
    )
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("detect_img", f"图片检测({model_name}): {detect_content}")
    )
    conn.commit()
    conn.close()

    return {
        "code": 200,
        "data": {
            "orig_url": f"/api/file/uploads/{orig_name}",
            "result_url": f"/api/file/result_img/{result_name}",
            "detections": detections,
            "class_count": class_count,
            "total": len(detections),
            "detect_content": detect_content,
            "model_used": model_name
        }
    }


# ===================== 视频检测 =====================

@router.post("/detect/video")
async def detect_video(request: Request, file: UploadFile = File(...), 
                       model_name: str = Form(""), conf: str = Form("0.25"),
                       frontend_frames: str = Form(""), frontend_objects: str = Form(""),
                       frontend_avg_confidence: str = Form(""), frontend_class_count: str = Form("")):
    """
    视频文件检测接口
    
    处理流程：
    1. 接收上传的视频文件
    2. 如果前端已发送统计数据（frontend_frames等），直接使用前端数据生成检测记录
    3. 如果前端未发送统计数据，后端逐帧检测并编码输出
    4. 使用ffmpeg转码为H.264格式确保浏览器兼容
    5. 将检测记录存入数据库（包含frames_processed、duration、完整detections数组）
    6. 根据检测结果自动触发预警信息
    
    参数：
    - file: 视频文件（支持mp4、avi、webm等格式）
    - model_name: 模型名称，留空使用当前激活模型
    - conf: 置信度阈值，默认0.25
    - frontend_frames: 前端统计的帧数（可选，提供后跳过后端逐帧处理）
    - frontend_objects: 前端统计的检测目标数（可选）
    - frontend_avg_confidence: 前端计算的平均置信度（可选）
    - frontend_class_count: 前端统计的类别计数JSON（可选）
    
    返回：
    - code: 状态码（200成功，500失败）
    - data.orig_url: 原视频访问URL
    - data.result_url: 检测结果视频访问URL
    - data.detect_info: 检测信息（如"处理31帧，检测43个目标，平均置信度0.78，crack: 30次; contamination: 13次"）
    - data.duration: 视频时长（秒）
    - data.frames_processed: 处理帧数
    - data.class_count: 类别统计字典
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    try:
        confidence = float(conf)
    except:
        confidence = 0.25
    
    try:
        frontend_frame_count = int(frontend_frames) if frontend_frames else 0
    except:
        frontend_frame_count = 0
    try:
        frontend_obj_count = int(frontend_objects) if frontend_objects else 0
    except:
        frontend_obj_count = 0
    try:
        frontend_avg_conf = float(frontend_avg_confidence) if frontend_avg_confidence else 0
    except:
        frontend_avg_conf = 0
    try:
        frontend_class_counts = json.loads(frontend_class_count) if frontend_class_count else {}
    except:
        frontend_class_counts = {}
    
    use_frontend_stats = frontend_frame_count > 0 and frontend_obj_count > 0

    ext = os.path.splitext(file.filename)[1] or ".mp4"
    file_id = uuid.uuid4().hex[:8]
    orig_name = f"orig_{file_id}{ext}"
    result_name = f"result_{file_id}{ext}"

    orig_path = os.path.join(VIDEO_DIR, orig_name)
    result_path = os.path.join(RESULT_VIDEO_DIR, result_name)

    content = await file.read()
    with open(orig_path, "wb") as f:
        f.write(content)

    try:
        duration_sec = 0
        duration_str = "0.0s"
        
        if use_frontend_stats:
            print(f"[检测] 使用前端统计数据: frames={frontend_frame_count}, objects={frontend_obj_count}, avg_conf={frontend_avg_conf}, class_counts={frontend_class_counts}")
            
            try:
                import subprocess
                result = subprocess.run(
                    ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_entries', 'format=duration', orig_path],
                    capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL
                )
                info = json.loads(result.stdout)
                if 'format' in info and 'duration' in info['format']:
                    duration_sec = float(info['format']['duration'])
            except:
                pass
            
            duration_str = f"{duration_sec:.1f}s"
            
            display_frame_count = frontend_frame_count
            display_obj_count = frontend_obj_count
            display_avg_conf = frontend_avg_conf
            display_class_counts = frontend_class_counts
            
            class_str = "; ".join([f"{k}: {v}次" for k, v in display_class_counts.items()])
            if class_str:
                detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}，{class_str}"
            else:
                detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}"
            
            class_count = display_class_counts
            frame_count = display_frame_count
        
        with suppress_stderr():
            cap = cv2.VideoCapture(orig_path)
            if not cap.isOpened():
                raise RuntimeError(f"无法打开视频文件: {orig_path}")

            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            out_fps = fps if fps > 0 else 15.0

            fourcc_codes = ["mp4v", "H264", "avc1", "MJPG", "WMV2", "WMV1"]
            out = None
            for fourcc_code in fourcc_codes:
                try:
                    fourcc = cv2.VideoWriter_fourcc(*fourcc_code)
                    out = cv2.VideoWriter(result_path, fourcc, out_fps, (width, height))
                    if out.isOpened():
                        print(f"[检测] 使用编码器: {fourcc_code}")
                        break
                    else:
                        out.release()
                        out = None
                except Exception as e:
                    print(f"[检测] 编码器 {fourcc_code} 失败: {e}")
                    continue
            
            if not out or not out.isOpened():
                raise RuntimeError(f"无法创建视频写入器: {result_path}")

        all_detections = []
        frame_conf_sum = 0
        frame_det_count = 0

        with suppress_stderr():
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                try:
                    annotated_frame, detections = run_detect(frame, conf=confidence, model_name=model_name, 
                                                            user_id=user_id, source=f"{file.filename}_frame_{frame_count}", detect_type="video")
                    out.write(annotated_frame)
                    all_detections.extend(detections)
                    
                    if detections:
                        frame_confidence_sum = sum(d.get("confidence", 0) for d in detections)
                        frame_conf_sum += frame_confidence_sum / len(detections)
                        frame_det_count += 1
                    
                    frame_count += 1
                except Exception as e:
                    print(f"[检测] 帧{frame_count}检测失败: {e}")
                    frame_count += 1
                    continue

        cap.release()
        out.release()

        try:
            import subprocess
            temp_path = result_path + ".tmp"
            os.rename(result_path, temp_path)
            ffmpeg_cmd = [
                'ffmpeg', '-i', temp_path, '-c:v', 'libx264', 
                '-preset', 'fast', '-crf', '23', '-y', result_path
            ]
            result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
            if result.returncode == 0:
                os.remove(temp_path)
                print(f"[检测] FFmpeg转换成功: {result_path}")
            else:
                os.rename(temp_path, result_path)
                print(f"[检测] FFmpeg转换失败，使用原文件: {result.stderr}")
        except Exception as e:
            print(f"[检测] FFmpeg转换异常: {e}")

        if not use_frontend_stats:
            if duration_sec <= 0:
                duration_sec = total_frames / fps if fps > 0 else 0
            
            duration_str = f"{duration_sec:.1f}s"

            class_count = {}
            for det in all_detections:
                cls = det.get("class", "unknown")
                class_count[cls] = class_count.get(cls, 0) + 1
            
            print(f"[检测] 视频文件检测完成: 总帧数={frame_count}, 检测目标数={len(all_detections)}, 类别统计={class_count}")
            print(f"[检测] all_detections前5个: {all_detections[:5]}")
            print(f"[检测] 有效检测帧数={frame_det_count}, 逐帧平均置信度累计={frame_conf_sum:.4f}")

            display_frame_count = frame_count
            display_obj_count = len(all_detections)
            display_avg_conf = frame_conf_sum / frame_det_count if frame_det_count > 0 else 0
            display_class_counts = class_count

            class_str = "; ".join([f"{k}: {v}次" for k, v in display_class_counts.items()])
            if class_str:
                detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}，{class_str}"
            else:
                detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}"

    except Exception as e:
        if os.path.exists(orig_path):
            os.remove(orig_path)
        raise HTTPException(status_code=500, detail=f"视频检测失败: {str(e)}")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO detect_video_record (user_id, orig_path, result_path, detect_info, duration, detections, frames_processed) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, orig_name, result_name, detect_info, duration_str, json.dumps(all_detections), display_frame_count)
    )
    print(f"[检测] 数据库存储的detect_info: {detect_info}")
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("detect_video", f"视频检测({model_name}): {detect_info}, 时长{duration_str}")
    )
    conn.commit()
    conn.close()

    return {
        "code": 200,
        "data": {
            "result_url": f"/api/file/result_video/{result_name}",
            "class_count": display_class_counts,
            "total_detections": display_obj_count,
            "detect_info": detect_info,
            "duration": duration_str,
            "frames_processed": display_frame_count,
            "model_used": model_name,
            "detections": all_detections
        }
    }


# ===================== 摄像头实时检测 =====================

@router.post("/detect/camera/start")
async def camera_start(request: Request):
    """启动摄像头检测"""
    global _camera_active
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    _camera_active = True
    return {"code": 200, "message": "摄像头检测已启动"}


@router.post("/detect/camera/stop")
async def camera_stop(request: Request):
    """停止摄像头检测并保存记录"""
    global _camera_active
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    _camera_active = False

    # 查询本次摄像头检测时长（从日志中获取）
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO system_log (log_type, log_content) VALUES (?, ?)",
        ("detect_camera", "摄像头实时检测")
    )
    conn.commit()
    conn.close()

    return {"code": 200, "message": "摄像头检测已停止"}


@router.post("/detect/video-record")
async def save_video_record(request: Request, record_data: dict):
    """
    保存实时检测视频记录
    - 记录视频文件检测的统计信息
    - 包括帧数、检测数、运行时长、平均置信度、类别统计等
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    try:
        name = record_data.get("name", "")
        frames = record_data.get("frames", 0)
        detections = record_data.get("detections", 0)
        runtime = record_data.get("runtime", 0)
        fps = record_data.get("fps", 0)
        avg_confidence = record_data.get("avg_confidence", 0)
        class_count = record_data.get("class_count", {})
        detections_list = record_data.get("detections_list", [])

        detect_info = f"处理{frames}帧，检测{detections}个目标，平均置信度{avg_confidence:.2f}"
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO detect_video_record 
            (user_id, orig_path, result_path, detect_info, duration, frames_processed, detections)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, name, "", detect_info, f"{runtime}s", frames, json.dumps({
                "total": detections,
                "avg_confidence": avg_confidence,
                "class_count": class_count,
                "detections_list": detections_list
            }))
        )
        conn.commit()
        conn.close()

        return {"code": 200, "message": "检测记录已保存"}
    except Exception as e:
        print(f"[ERROR] 保存视频记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail="保存记录失败")


@router.post("/detect/camera/frame")
async def camera_detect_frame(request: Request, file: UploadFile = File(...), model_name: str = Form("best.pt")):
    """
    摄像头实时帧检测接口
    
    处理流程：
    1. 接收前端发送的摄像头帧（JPEG格式）
    2. 使用YOLO模型进行目标检测推理
    3. 在帧上绘制检测框和标签
    4. 将结果编码为base64格式返回
    5. 根据检测结果自动触发预警信息
    
    参数：
    - file: 摄像头帧图片（JPEG格式）
    - model_name: 模型名称，默认best.pt
    
    返回：
    - code: 状态码（200成功，500失败）
    - data.image: 标注后的图片（base64编码）
    - data.total: 检测到的目标总数
    - data.detections: 检测结果列表（包含class、confidence、bbox）
    - data.class_count: 类别统计字典
    - data.avg_confidence: 平均置信度
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    if not check_request_limit(user_id):
        return {"code": 429, "message": "请求过于频繁，请稍后再试"}

    try:
        content = await file.read()
        nparr = np.frombuffer(content, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return {"code": 400, "message": "无效的图像数据"}

        annotated_frame, detections = run_detect(frame, conf=0.3, model_name=model_name, 
                                                user_id=user_id, source="camera", detect_type="video")

        _, img_encode = cv2.imencode(".jpg", annotated_frame)
        import base64
        img_base64 = base64.b64encode(img_encode.tobytes()).decode('utf-8')

        class_count = {}
        total_confidence = 0
        detection_list = []
        
        for det in detections:
            class_name = det.get('class', 'unknown')
            confidence = det.get('confidence', 0)
            
            class_count[class_name] = class_count.get(class_name, 0) + 1
            total_confidence += confidence
            
            detection_list.append({
                'class': class_name,
                'confidence': confidence,
                'bbox': det.get('bbox', [])
            })
        
        avg_confidence = total_confidence / len(detections) if detections else 0

        return {
            "code": 200,
            "data": {
                "image": f"data:image/jpeg;base64,{img_base64}",
                "total": len(detections),
                "detections": detection_list,
                "class_count": class_count,
                "avg_confidence": avg_confidence
            }
        }
    except Exception as e:
        print(f"[ERROR] 摄像头帧检测失败: {str(e)}")
        return {"code": 500, "message": f"检测失败: {str(e)}"}
    finally:
        release_request(user_id)


def process_camera_video_sync(orig_path, result_path, model_name, confidence_val, user_id):
    """同步处理摄像头录制视频（在线程池中运行）"""
    actual_frame_count = 0
    detected_objects = []
    
    with suppress_stderr():
        video_cap = cv2.VideoCapture(orig_path)
    
    if not video_cap.isOpened():
        print(f"[检测] 无法打开录制视频文件: {orig_path}")
        return actual_frame_count, detected_objects
    
    try:
        with suppress_stderr():
            fps = video_cap.get(cv2.CAP_PROP_FPS) or 15
            width = int(video_cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
            height = int(video_cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
            
            fourcc_codes = ["mp4v", "H264", "avc1", "MJPG", "WMV2", "WMV1"]
            out = None
            for fourcc_code in fourcc_codes:
                try:
                    fourcc = cv2.VideoWriter_fourcc(*fourcc_code)
                    out = cv2.VideoWriter(result_path, fourcc, fps, (width, height))
                    if out.isOpened():
                        print(f"[检测] 摄像头录制使用编码器: {fourcc_code}")
                        break
                    else:
                        out.release()
                        out = None
                except Exception as e:
                    print(f"[检测] 摄像头录制编码器 {fourcc_code} 失败: {e}")
                    continue
            
            if not out or not out.isOpened():
                print(f"[检测] 无法创建视频写入器: {result_path}")
                video_cap.release()
                return actual_frame_count, detected_objects
        
        model = get_yolo_model(model_name if model_name else None)
        model_names = getattr(model, 'names', {})
        
        while True:
            with suppress_stderr():
                ret, frame = video_cap.read()
            if not ret:
                break
            
            results = model(frame, conf=confidence_val, verbose=False)
            annotated_frame = results[0].plot()
            
            for det in results[0].boxes:
                class_id = int(det.cls[0])
                class_name = model_names.get(class_id, f"class_{class_id}")
                conf = float(det.conf[0])
                detected_objects.append({
                    'class': class_name,
                    'confidence': conf
                })
            
            frame_detections = [{'class': det['class'], 'confidence': det['confidence']} for det in detected_objects[-len(results[0].boxes):]]
            trigger_alerts(user_id=user_id, detections=frame_detections, source='camera', detect_type='video')
            
            out.write(annotated_frame)
            actual_frame_count += 1
        
        video_cap.release()
        if out is not None:
            out.release()
    
        if os.path.exists(result_path):
            import subprocess
            temp_path = result_path + ".temp.mp4"
            os.rename(result_path, temp_path)
            try:
                subprocess.run([
                    'ffmpeg', '-y', '-i', temp_path,
                    '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                    result_path
                ], check=True, capture_output=True, timeout=120, stdin=subprocess.DEVNULL)
                os.remove(temp_path)
                print(f"[检测] 视频已转码为H.264: {result_path}")
            except Exception as e:
                print(f"[检测] ffmpeg转码失败，使用原始文件: {e}")
                os.rename(temp_path, result_path)
    except Exception as e:
        print(f"[检测] 摄像头录制视频处理异常: {e}")
        video_cap.release()
        if out is not None:
            out.release()
    
    return actual_frame_count, detected_objects


@router.post("/detect/camera/video-save")
async def save_camera_video(request: Request, file: UploadFile = File(...),
                          model_name: str = Form(""), conf: str = Form("0.25"),
                          frames: str = Form("0"), detections: str = Form("0"),
                          runtime: str = Form("0"), avg_confidence: str = Form("0"),
                          class_count: str = Form("{}")):
    """
    保存摄像头录制视频接口
    - 接收前端录制的实时检测视频
    - 保存原视频和检测记录到数据库
    - 自动触发预警信息
    """
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    try:
        confidence_val = float(conf)
    except:
        confidence_val = 0.25
    try:
        frame_count = int(frames)
    except:
        frame_count = 0
    try:
        det_count = int(detections)
    except:
        det_count = 0
    try:
        runtime_val = int(runtime)
    except:
        runtime_val = 0
    try:
        avg_conf_val = float(avg_confidence)
    except:
        avg_conf_val = 0
    try:
        class_counts = json.loads(class_count)
    except:
        class_counts = {}
    
    print(f"[检测] 摄像头录制保存: 前端class_counts={class_counts}, frame_count={frame_count}, det_count={det_count}")

    ext = os.path.splitext(file.filename)[1] or ".webm"
    file_id = uuid.uuid4().hex[:8]
    orig_name = f"camera_{file_id}{ext}"
    result_name = f"result_camera_{file_id}.mp4"

    orig_path = os.path.join(VIDEO_DIR, orig_name)
    result_path = os.path.join(RESULT_VIDEO_DIR, result_name)

    contents = await file.read()
    with open(orig_path, "wb") as f:
        f.write(contents)

    actual_frame_count, detected_objects = await asyncio.to_thread(
        process_camera_video_sync, orig_path, result_path, model_name, confidence_val, user_id
    )
    
    actual_duration = runtime_val
    
    if class_counts:
        actual_class_counts = class_counts
        display_frame_count = frame_count if frame_count > 0 else actual_frame_count
        display_obj_count = det_count if det_count > 0 else len(detected_objects)
        display_avg_conf = avg_conf_val if avg_conf_val > 0 else 0
        print(f"[检测] 摄像头录制 - 使用前端统计数据: frames={display_frame_count}, detections={display_obj_count}, avg_conf={display_avg_conf:.2f}, class_counts={actual_class_counts}")
    else:
        actual_class_counts = {}
        for det in detected_objects:
            cls = det.get("class", "unknown")
            actual_class_counts[cls] = actual_class_counts.get(cls, 0) + 1
        display_frame_count = actual_frame_count
        display_obj_count = len(detected_objects)
        display_avg_conf = avg_conf_val
        print(f"[检测] 摄像头录制 - 使用后端重新检测结果")
    
    print(f"[检测] 摄像头录制 - detected_objects数量={len(detected_objects)}, actual_class_counts={actual_class_counts}, class_counts={class_counts}")
    
    class_str = "; ".join([f"{k}: {v}次" for k, v in actual_class_counts.items()])
    print(f"[检测] 摄像头录制 - class_str={class_str}")
    
    if class_str:
        detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}，{class_str}"
    else:
        detect_info = f"处理{display_frame_count}帧，检测{display_obj_count}个目标，平均置信度{display_avg_conf:.2f}"
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO detect_video_record 
        (user_id, orig_path, result_path, detect_info, duration, frames_processed, detections)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, orig_name, result_name, detect_info, f"{actual_duration:.1f}s", actual_frame_count, json.dumps({
            "total": det_count,
            "avg_confidence": avg_conf_val,
            "class_count": class_counts,
            "detections_list": detected_objects
        }))
    )
    conn.commit()
    conn.close()
    
    print(f"[检测] 摄像头录制数据库存储的detect_info: {detect_info}")

    return {"code": 200, "message": "摄像头录制视频已保存", "data": {"detect_info": detect_info, "class_count": actual_class_counts}}


# ===================== 文件访问接口 =====================

@router.get("/file/uploads/{filename}")
def get_upload_file(filename: str):
    """获取上传的原图文件"""
    filepath = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(filepath, media_type="image/jpeg")


@router.get("/file/result_img/{filename}")
def get_result_img(filename: str):
    """获取图片检测结果文件"""
    filepath = os.path.join(RESULT_IMG_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(filepath, media_type="image/jpeg")


@router.get("/file/video_upload/{filename}")
def get_upload_video(filename: str):
    """获取上传的原视频文件"""
    filepath = os.path.join(VIDEO_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="文件不存在")
    ext = os.path.splitext(filename)[1].lower()
    media_type = "video/webm" if ext == ".webm" else "video/mp4"
    return FileResponse(filepath, media_type=media_type)


@router.get("/file/result_video/{filename}")
def get_result_video(filename: str):
    """获取视频检测结果文件"""
    filepath = os.path.join(RESULT_VIDEO_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="文件不存在")
    ext = os.path.splitext(filename)[1].lower()
    media_type = "video/webm" if ext == ".webm" else "video/mp4"
    return FileResponse(filepath, media_type=media_type)


# ===================== 历史记录接口 =====================

@router.get("/history/img")
def get_img_history(request: Request, page: int = 1, page_size: int = 1000, start_date: str = None, end_date: str = None):
    """获取图片检测历史记录（分页）- 自动清理文件已删除的记录及关联数据"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    base_query = "WHERE user_id=?"
    params = [user_id]
    
    if start_date:
        base_query += " AND DATE(create_time) >= ?"
        params.append(start_date)
    if end_date:
        base_query += " AND DATE(create_time) <= ?"
        params.append(end_date)

    cursor.execute(f"SELECT COUNT(*) FROM detect_img_record {base_query}", params)
    total = cursor.fetchone()[0]

    offset = (page - 1) * page_size
    cursor.execute(
        f"SELECT id, orig_path, result_path, detect_content, detections, create_time FROM detect_img_record {base_query} ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [page_size, offset]
    )
    records = []
    deleted_ids = []
    deleted_sources = []
    for row in cursor.fetchall():
        r = dict(row)
        orig_path = r.get("orig_path", "")
        result_path = r.get("result_path", "")
        
        # 检查原始图片和结果图片是否存在，任一不存在则删除记录
        orig_exists = os.path.exists(os.path.join(UPLOAD_DIR, os.path.basename(orig_path))) if orig_path else False
        result_exists = os.path.exists(os.path.join(RESULT_IMG_DIR, os.path.basename(result_path))) if result_path else False
        
        if not orig_exists or not result_exists:
            deleted_ids.append(r["id"])
            deleted_sources.append(os.path.basename(orig_path))
            continue
        
        # 从路径中提取文件名
        orig_filename = os.path.basename(orig_path)
        result_filename = os.path.basename(result_path)
        r["orig_url"] = f"/static/uploads/{orig_filename}"
        r["result_url"] = f"/static/result_img/{result_filename}" if result_path else ""
        # 解析detections JSON
        if r.get("detections"):
            try:
                r["detections"] = json.loads(r["detections"])
            except:
                r["detections"] = []
        else:
            r["detections"] = []
        records.append(r)
    
    if records:
        print(f"[History] 返回{len(records)}条记录, 第1条detect_info={records[0].get('detect_info', '无')}")

    # 清理文件已删除的记录及关联数据
    if deleted_ids:
        placeholders = ",".join("?" * len(deleted_ids))
        # 删除检测记录
        cursor.execute(f"DELETE FROM detect_img_record WHERE id IN ({placeholders})", deleted_ids)
        # 删除关联的预警记录（按source匹配）
        for source_name in deleted_sources:
            cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='image'", 
                         (user_id, f"%{source_name}%"))
        conn.commit()
        total -= len(deleted_ids)

    conn.close()
    return {"code": 200, "data": {"records": records, "total": total, "page": page, "page_size": page_size}}


@router.delete("/history/img/{record_id}")
async def delete_img_history(request: Request, record_id: int):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT orig_path, result_path FROM detect_img_record WHERE id=? AND user_id=?", (record_id, user_id))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="记录不存在")
        
        orig_path = row["orig_path"] if row and "orig_path" in row else ""
        result_path = row["result_path"] if row and "result_path" in row else ""
        
        print(f"[删除图片记录] ID: {record_id}, orig_path: {orig_path}, result_path: {result_path}")
        
        if orig_path:
            orig_file = os.path.join(UPLOAD_DIR, os.path.basename(orig_path))
            print(f"[删除图片记录] 尝试删除原文件: {orig_file}")
            if os.path.exists(orig_file):
                os.remove(orig_file)
                print(f"[删除图片记录] 原文件删除成功")
            else:
                print(f"[删除图片记录] 原文件不存在")
        
        if result_path:
            result_file = os.path.join(RESULT_IMG_DIR, os.path.basename(result_path))
            print(f"[删除图片记录] 尝试删除结果文件: {result_file}")
            if os.path.exists(result_file):
                os.remove(result_file)
                print(f"[删除图片记录] 结果文件删除成功")
            else:
                print(f"[删除图片记录] 结果文件不存在")
        
        cursor.execute("DELETE FROM detect_img_record WHERE id=? AND user_id=?", (record_id, user_id))
        
        orig_filename = os.path.basename(orig_path) if orig_path else ""
        cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='image'", 
                     (user_id, f"%{orig_filename}%"))
        
        conn.commit()
        print(f"[删除图片记录] 数据库删除成功")
    except Exception as e:
        print(f"[删除图片记录] 错误: {type(e).__name__}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
    finally:
        conn.close()
    
    return {"code": 200, "message": "删除成功"}


@router.get("/history/video")
def get_video_history(request: Request, page: int = 1, page_size: int = 1000, start_date: str = None, end_date: str = None):
    """获取视频检测历史记录（分页）- 自动清理文件已删除的记录及关联数据"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    conn = get_db()
    cursor = conn.cursor()

    base_query = "WHERE user_id=?"
    params = [user_id]
    
    if start_date:
        base_query += " AND DATE(create_time) >= ?"
        params.append(start_date)
    if end_date:
        base_query += " AND DATE(create_time) <= ?"
        params.append(end_date)

    cursor.execute(f"SELECT COUNT(*) FROM detect_video_record {base_query}", params)
    total = cursor.fetchone()[0]

    offset = (page - 1) * page_size
    cursor.execute(
        f"SELECT id, orig_path, result_path, detect_info, duration, detections, frames_processed, create_time FROM detect_video_record {base_query} ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [page_size, offset]
    )
    records = []
    deleted_ids = []
    deleted_sources = []
    for row in cursor.fetchall():
        r = dict(row)
        orig_path = r.get("orig_path", "")
        result_path = r.get("result_path", "")
        
        # 检查原始视频和结果视频是否存在，任一不存在则删除记录
        orig_exists = os.path.exists(os.path.join(VIDEO_DIR, os.path.basename(orig_path))) if orig_path else False
        result_exists = os.path.exists(os.path.join(RESULT_VIDEO_DIR, os.path.basename(result_path))) if result_path else False
        
        if not orig_exists or not result_exists:
            deleted_ids.append(r["id"])
            deleted_sources.append(os.path.basename(orig_path))
            continue
        
        # 从路径中提取文件名
        orig_filename = os.path.basename(orig_path)
        result_filename = os.path.basename(result_path)
        r["orig_url"] = f"/api/file/video_upload/{orig_filename}"
        r["result_url"] = f"/api/file/result_video/{result_filename}" if result_path else ""
        # 解析detections JSON
        if r.get("detections"):
            try:
                r["detections"] = json.loads(r["detections"])
            except:
                r["detections"] = []
        else:
            r["detections"] = []
        records.append(r)
    
    if records:
        print(f"[History] 返回{len(records)}条记录, 第1条detect_info={records[0].get('detect_info', '无')}")

    # 清理文件已删除的记录及关联数据
    if deleted_ids:
        placeholders = ",".join("?" * len(deleted_ids))
        # 删除检测记录
        cursor.execute(f"DELETE FROM detect_video_record WHERE id IN ({placeholders})", deleted_ids)
        # 删除关联的预警记录（按source匹配）
        for source_name in deleted_sources:
            cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='video'", 
                         (user_id, f"%{source_name}%"))
        conn.commit()
        total -= len(deleted_ids)

    conn.close()
    return {"code": 200, "data": {"records": records, "total": total, "page": page, "page_size": page_size}}


@router.delete("/history/video/{record_id}")
async def delete_video_history(request: Request, record_id: int):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT orig_path, result_path FROM detect_video_record WHERE id=? AND user_id=?", (record_id, user_id))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="记录不存在")
        
        orig_path = row["orig_path"] if row and "orig_path" in row else ""
        result_path = row["result_path"] if row and "result_path" in row else ""
        
        print(f"[删除视频记录] ID: {record_id}, orig_path: {orig_path}, result_path: {result_path}")
        
        if orig_path:
            orig_file = os.path.join(VIDEO_DIR, os.path.basename(orig_path))
            print(f"[删除视频记录] 尝试删除原文件: {orig_file}")
            if os.path.exists(orig_file):
                os.remove(orig_file)
                print(f"[删除视频记录] 原文件删除成功")
            else:
                print(f"[删除视频记录] 原文件不存在")
        
        if result_path:
            result_file = os.path.join(RESULT_VIDEO_DIR, os.path.basename(result_path))
            print(f"[删除视频记录] 尝试删除结果文件: {result_file}")
            if os.path.exists(result_file):
                os.remove(result_file)
                print(f"[删除视频记录] 结果文件删除成功")
            else:
                print(f"[删除视频记录] 结果文件不存在")
        
        cursor.execute("DELETE FROM detect_video_record WHERE id=? AND user_id=?", (record_id, user_id))
        
        orig_filename = os.path.basename(orig_path) if orig_path else ""
        cursor.execute("DELETE FROM alert_record WHERE user_id=? AND source LIKE ? AND detect_type='video'", 
                     (user_id, f"%{orig_filename}%"))
        
        conn.commit()
        print(f"[删除视频记录] 数据库删除成功")
    except Exception as e:
        print(f"[删除视频记录] 错误: {type(e).__name__}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")
    finally:
        conn.close()
    
    return {"code": 200, "message": "删除成功"}


# ===================== 模型删除接口 =====================

@router.delete("/detect/models/{model_name}")
async def delete_model(request: Request, model_name: str):
    """
    删除指定模型文件
    - 不允许删除当前正在使用的模型
    - 从 weights/ 目录删除文件
    - 同时清除已加载的缓存
    """
    global _current_model_name
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    if model_name == _current_model_name:
        raise HTTPException(status_code=400, detail="当前使用的模型无法删除，请先切换到其他模型")
    
    weights_path = os.path.join(BASE_DIR, "weights", model_name)
    if not os.path.exists(weights_path):
        raise HTTPException(status_code=404, detail=f"模型文件 {model_name} 不存在")
    
    # 清除缓存
    if model_name in _yolo_models:
        del _yolo_models[model_name]
    
    # 删除文件
    os.remove(weights_path)
    print(f"[检测] 模型已删除: {model_name}")
    
    return {"code": 200, "message": f"模型 {model_name} 已删除"}


# ===================== 实时检测视频记录保存 =====================

@router.post("/detect/video/save-record")
async def save_video_record(request: Request, file: UploadFile = File(None), 
                           name: str = Form("实时检测"), total_frames: int = Form(0),
                           total_objects: int = Form(0), duration: int = Form(0),
                           fps: int = Form(0), avg_confidence: float = Form(0),
                           class_count: str = Form("{}"), detections_list: str = Form("[]")):
    """保存实时视频检测记录（支持上传标注视频）"""
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")
    
    result_path = ""
    
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1] or ".webm"
        file_id = uuid.uuid4().hex[:8]
        result_name = f"result_{file_id}{ext}"
        result_path = os.path.join(RESULT_VIDEO_DIR, result_name)
        
        content = await file.read()
        with open(result_path, "wb") as f:
            f.write(content)
        result_path = result_name
    
    try:
        class_count_data = json.loads(class_count)
    except:
        class_count_data = {}
    
    try:
        detections_list_data = json.loads(detections_list)
    except:
        detections_list_data = []
    
    class_str = "; ".join([f"{k}: {v}次" for k, v in class_count_data.items()])
    if class_str:
        detect_info_str = f"处理{total_frames}帧，检测{total_objects}个目标，平均置信度{avg_confidence:.2f}，{class_str}"
    else:
        detect_info_str = f"处理{total_frames}帧，检测{total_objects}个目标，平均置信度{avg_confidence:.2f}"
    
    conn = get_db()
    conn.execute(
        """INSERT INTO detect_video_record (user_id, orig_path, result_path, detect_info, duration, frames_processed, detections, create_time)
           VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now', 'localtime'))""",
        (user_id, name, result_path,
         detect_info_str,
         f"{duration}s", total_frames, json.dumps({
             "total": total_objects,
             "avg_confidence": avg_confidence,
             "class_count": class_count_data,
             "detections_list": detections_list_data
         }))
    )
    conn.commit()
    record_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    
    return {"code": 200, "data": {"id": record_id}, "message": "检测记录已保存"}
