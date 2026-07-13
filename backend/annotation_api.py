# =============================================
# 数据标注API - 图片上传、标注保存、AI预标注、数据增强、视频拆帧
# =============================================

import os
import json
import uuid
import zipfile
import io
import cv2
import numpy as np
from PIL import Image, ImageEnhance
from datetime import datetime
from typing import List, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

router = APIRouter(prefix="/api/annotation", tags=["数据标注"])

# 目录配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
ANNOTATION_DIR = os.path.join(STATIC_DIR, "annotation")
UPLOAD_DIR = os.path.join(ANNOTATION_DIR, "uploads")
RESULT_DIR = os.path.join(ANNOTATION_DIR, "results")
AUGMENT_DIR = os.path.join(ANNOTATION_DIR, "augmented")

# 确保目录存在
for d in [ANNOTATION_DIR, UPLOAD_DIR, RESULT_DIR, AUGMENT_DIR]:
    os.makedirs(d, exist_ok=True)

# 数据模型
class AnnotationData(BaseModel):
    type: str  # rect / polygon
    categoryId: int
    x: float = None
    y: float = None
    width: float = None
    height: float = None
    points: List[Dict[str, float]] = None

class SaveRequest(BaseModel):
    image_id: str
    annotations: List[AnnotationData]

class AIDetectRequest(BaseModel):
    image_id: str
    model: str = "yolov8n.pt"
    confidence: float = 0.5
    mode: str = "replace"  # replace / append

class AugmentRequest(BaseModel):
    image_id: str
    annotations: List[AnnotationData]
    options: Dict[str, Any]

class ExportRequest(BaseModel):
    images: List[Dict[str, Any]]
    categories: List[Dict[str, Any]] = []

# 标注数据存储（JSON文件）
ANNOTATIONS_DB = os.path.join(ANNOTATION_DIR, "annotations.json")

def load_annotations_db():
    if os.path.exists(ANNOTATIONS_DB):
        with open(ANNOTATIONS_DB, 'r') as f:
            return json.load(f)
    return {}

def save_annotations_db(data):
    with open(ANNOTATIONS_DB, 'w') as f:
        json.dump(data, f, indent=2)

# ========== 预设类别 ==========
# 数据标注页面支持的预设类别
PRESET_CATEGORIES = [
    {"id": 0, "name": "person", "color": "#FF6B6B", "label": "人"},
    {"id": 1, "name": "car", "color": "#4ECDC4", "label": "汽车"},
    {"id": 2, "name": "bicycle", "color": "#45B7D1", "label": "自行车"},
    {"id": 3, "name": "motorbike", "color": "#96CEB4", "label": "摩托车"},
    {"id": 4, "name": "bus", "color": "#FFEAA7", "label": "公交车"},
    {"id": 5, "name": "truck", "color": "#DDA0DD", "label": "卡车"},
    {"id": 6, "name": "dog", "color": "#98D8C8", "label": "狗"},
    {"id": 7, "name": "cat", "color": "#F7DC6F", "label": "猫"},
    {"id": 8, "name": "bird", "color": "#BB8FCE", "label": "鸟"},
    {"id": 9, "name": "helmet", "color": "#85C1E9", "label": "安全帽"},
    {"id": 10, "name": "mask", "color": "#F8B500", "label": "口罩"},
    {"id": 11, "name": "pill", "color": "#E74C3C", "label": "药片"},
    {"id": 12, "name": "bottle", "color": "#3498DB", "label": "瓶子"},
    {"id": 13, "name": "chair", "color": "#27AE60", "label": "椅子"},
    {"id": 14, "name": "table", "color": "#8E44AD", "label": "桌子"},
    {"id": 15, "name": "laptop", "color": "#F39C12", "label": "笔记本电脑"},
    {"id": 16, "name": "phone", "color": "#1ABC9C", "label": "手机"},
    {"id": 17, "name": "book", "color": "#D35400", "label": "书"},
    {"id": 18, "name": "cup", "color": "#16A085", "label": "杯子"},
    {"id": 19, "name": "plate", "color": "#C0392B", "label": "盘子"},
]

# ========== 获取预设类别 ==========
@router.get("/categories")
async def get_categories():
    """获取数据标注预设类别列表"""
    return {
        "success": True,
        "categories": PRESET_CATEGORIES,
        "names": [cat["name"] for cat in PRESET_CATEGORIES]
    }

# ========== 图片上传 ==========
@router.post("/upload-image")
async def upload_image(image: UploadFile = File(...)):
    """上传图片"""
    image_id = str(uuid.uuid4())
    ext = os.path.splitext(image.filename)[1] or ".jpg"
    filename = f"{image_id}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    # 保存图片
    content = await image.read()
    with open(filepath, 'wb') as f:
        f.write(content)
    
    # 初始化标注数据
    db = load_annotations_db()
    db[image_id] = {
        "id": image_id,
        "filename": image.filename,
        "filepath": filepath,
        "annotations": [],
        "created_at": datetime.now().isoformat()
    }
    save_annotations_db(db)
    
    return {
        "success": True,
        "id": image_id,
        "url": f"/static/annotation/uploads/{filename}",
        "filename": image.filename
    }

# ========== 标注保存 ==========
@router.post("/save")
async def save_annotations(req: SaveRequest):
    """保存标注数据"""
    db = load_annotations_db()
    if req.image_id not in db:
        raise HTTPException(status_code=404, detail="图片不存在")
    
    annotations_data = [ann.dict() for ann in req.annotations]
    db[req.image_id]["annotations"] = annotations_data
    db[req.image_id]["updated_at"] = datetime.now().isoformat()
    save_annotations_db(db)
    
    return {"success": True, "message": "标注已保存"}

# ========== AI辅助标注 ==========
@router.post("/ai-detect")
async def ai_detect(req: AIDetectRequest):
    """AI预标注 - 使用YOLO模型检测目标"""
    db = load_annotations_db()
    if req.image_id not in db:
        raise HTTPException(status_code=404, detail="图片不存在")
    
    filepath = db[req.image_id]["filepath"]
    
    # 尝试加载YOLO模型
    try:
        from ultralytics import YOLO
        
        # 根据请求选择模型
        model_name = req.model
        
        # 检查本地weights目录
        weights_path = os.path.join(BASE_DIR, "weights", model_name)
        if os.path.exists(weights_path):
            model = YOLO(weights_path)
        else:
            # 检查static目录
            static_weights = os.path.join(STATIC_DIR, "weights", model_name)
            if os.path.exists(static_weights):
                model = YOLO(static_weights)
            else:
                # 尝试直接使用模型名（会自动下载）
                model = YOLO(model_name)
        
        # 运行检测
        results = model(filepath, conf=req.confidence)
        detections = []
        
        for r in results:
            boxes = r.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                label = model.names[cls_id]
                bbox = box.xyxy[0].tolist()  # [x1, y1, x2, y2]
                conf = float(box.conf[0])
                
                # 只保留置信度高于阈值的结果
                if conf >= req.confidence:
                    detections.append({
                        "label": label,
                        "bbox": [bbox[0], bbox[1], bbox[2] - bbox[0], bbox[3] - bbox[1]],
                        "confidence": conf
                    })
        
        return {"success": True, "detections": detections}
        
    except Exception as e:
        print(f"YOLO detection error: {e}")
        return {"success": True, "detections": [], "error": str(e)}

# ========== 数据增强 ==========
@router.post("/augment-preview")
async def augment_preview(req: AugmentRequest):
    """预览数据增强效果"""
    db = load_annotations_db()
    if req.image_id not in db:
        raise HTTPException(status_code=404, detail="图片不存在")
    
    filepath = db[req.image_id]["filepath"]
    options = req.options
    
    # 读取图片
    img = Image.open(filepath)
    
    # 应用增强选项
    if options.get("horizontalFlip"):
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    
    if options.get("verticalFlip"):
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
    
    if options.get("brightness"):
        enhancer = ImageEnhance.Brightness(img)
        factor = 1 + options.get("brightnessValue", 0) / 100
        img = enhancer.enhance(factor)
    
    if options.get("contrast"):
        enhancer = ImageEnhance.Contrast(img)
        factor = 1 + options.get("contrastValue", 0) / 100
        img = enhancer.enhance(factor)
    
    if options.get("saturation"):
        enhancer = ImageEnhance.Color(img)
        factor = 1 + options.get("saturationValue", 0) / 100
        img = enhancer.enhance(factor)
    
    if options.get("rotation"):
        angle = options.get("rotationRange", 15)
        import random
        img = img.rotate(random.uniform(-angle, angle), expand=True)
    
    if options.get("scale"):
        scale = options.get("scaleRange", 100) / 100
        w, h = img.size
        new_size = (int(w * scale), int(h * scale))
        img = img.resize(new_size)
    
    # 保存预览图
    preview_id = str(uuid.uuid4())
    preview_path = os.path.join(AUGMENT_DIR, f"preview_{preview_id}.jpg")
    img.save(preview_path)
    
    return {
        "success": True,
        "preview_url": f"/static/annotation/augmented/preview_{preview_id}.jpg"
    }

@router.post("/augment")
async def apply_augment(req: AugmentRequest):
    """应用数据增强，生成多张增强图片"""
    db = load_annotations_db()
    if req.image_id not in db:
        raise HTTPException(status_code=404, detail="图片不存在")
    
    filepath = db[req.image_id]["filepath"]
    options = req.options
    count = options.get("count", 3)
    annotations = req.annotations
    
    new_images = []
    
    for i in range(count):
        # 读取原图
        img = Image.open(filepath)
        aug_annotations = []
        
        # 随机应用增强选项
        import random
        
        if options.get("horizontalFlip") and random.random() > 0.5:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
            # 翻转标注坐标
            w, h = img.size
            for ann in annotations:
                if ann["type"] == "rect":
                    aug_ann = ann.copy()
                    aug_ann["x"] = w - ann["x"] - ann["width"]
                    aug_annotations.append(aug_ann)
                elif ann["type"] == "polygon":
                    aug_ann = ann.copy()
                    aug_ann["points"] = [{"x": w - p["x"], "y": p["y"]} for p in ann["points"]]
                    aug_annotations.append(aug_ann)
        else:
            aug_annotations = [ann.copy() for ann in annotations]
        
        if options.get("verticalFlip") and random.random() > 0.5:
            img = img.transpose(Image.FLIP_TOP_BOTTOM)
            w, h = img.size
            for ann in aug_annotations:
                if ann["type"] == "rect":
                    ann["y"] = h - ann["y"] - ann["height"]
                elif ann["type"] == "polygon":
                    ann["points"] = [{"x": p["x"], "y": h - p["y"]} for p in ann["points"]]
        
        if options.get("brightness"):
            enhancer = ImageEnhance.Brightness(img)
            factor = 1 + random.uniform(-options.get("brightnessValue", 30), options.get("brightnessValue", 30)) / 100
            img = enhancer.enhance(factor)
        
        if options.get("contrast"):
            enhancer = ImageEnhance.Contrast(img)
            factor = 1 + random.uniform(-options.get("contrastValue", 30), options.get("contrastValue", 30)) / 100
            img = enhancer.enhance(factor)
        
        if options.get("saturation"):
            enhancer = ImageEnhance.Color(img)
            factor = 1 + random.uniform(-options.get("saturationValue", 30), options.get("saturationValue", 30)) / 100
            img = enhancer.enhance(factor)
        
        if options.get("rotation"):
            angle = random.uniform(-options.get("rotationRange", 15), options.get("rotationRange", 15))
            img = img.rotate(angle, expand=True)
            # 旋转标注坐标（需要复杂的变换）
        
        if options.get("scale"):
            scale = random.uniform(options.get("scaleRange", 100) - 10, options.get("scaleRange", 100) + 10) / 100
            w, h = img.size
            new_size = (int(w * scale), int(h * scale))
            img = img.resize(new_size)
            # 缩放标注坐标
            for ann in aug_annotations:
                if ann["type"] == "rect":
                    ann["x"] *= scale
                    ann["y"] *= scale
                    ann["width"] *= scale
                    ann["height"] *= scale
                elif ann["type"] == "polygon":
                    ann["points"] = [{"x": p["x"] * scale, "y": p["y"] * scale} for p in ann["points"]]
        
        # 保存增强图片
        aug_id = str(uuid.uuid4())
        aug_filename = f"aug_{req.image_id}_{i}.jpg"
        aug_path = os.path.join(AUGMENT_DIR, aug_filename)
        img.save(aug_path)
        
        # 记录到数据库
        db[aug_id] = {
            "id": aug_id,
            "filename": aug_filename,
            "filepath": aug_path,
            "annotations": aug_annotations,
            "created_at": datetime.now().isoformat(),
            "source": req.image_id,
            "augment_index": i
        }
        
        new_images.append({
            "id": aug_id,
            "name": aug_filename,
            "url": f"/static/annotation/augmented/{aug_filename}",
            "annotations": aug_annotations
        })
    
    save_annotations_db(db)
    
    return {"success": True, "new_images": new_images}

# ========== 视频拆帧 ==========
@router.post("/extract-frames")
async def extract_frames(
    video: UploadFile = File(...),
    mode: str = Form("fps"),
    fps: int = Form(5),
    total: int = Form(10)
):
    """从视频中提取关键帧"""
    # 保存临时视频
    video_id = str(uuid.uuid4())
    temp_video_path = os.path.join(UPLOAD_DIR, f"temp_{video_id}.mp4")
    
    content = await video.read()
    with open(temp_video_path, 'wb') as f:
        f.write(content)
    
    # 使用OpenCV提取帧
    cap = cv2.VideoCapture(temp_video_path)
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    frames = []
    db = load_annotations_db()
    
    if mode == "fps":
        # 按指定帧率提取
        interval = video_fps / fps
        frame_count = int(total_frames / interval)
    else:
        # 按总帧数提取
        interval = total_frames / total
        frame_count = total
    
    for i in range(frame_count):
        frame_pos = int(i * interval)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
        ret, frame = cap.read()
        
        if ret:
            frame_id = str(uuid.uuid4())
            frame_filename = f"frame_{video_id}_{i}.jpg"
            frame_path = os.path.join(UPLOAD_DIR, frame_filename)
            cv2.imwrite(frame_path, frame)
            
            db[frame_id] = {
                "id": frame_id,
                "filename": frame_filename,
                "filepath": frame_path,
                "annotations": [],
                "created_at": datetime.now().isoformat(),
                "source_video": video.filename,
                "frame_index": i
            }
            
            frames.append({
                "id": frame_id,
                "name": f"{video.filename}_帧{i+1}",
                "url": f"/static/annotation/uploads/{frame_filename}"
            })
    
    cap.release()
    
    # 删除临时视频
    os.remove(temp_video_path)
    
    save_annotations_db(db)
    
    return {"success": True, "frames": frames}

# ========== 导出数据集 ==========
@router.post("/export")
async def export_dataset(req: ExportRequest):
    """导出标注数据集为YOLO格式"""
    db = load_annotations_db()
    
    # 创建ZIP文件
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        # 创建目录结构
        images_dir = "images"
        labels_dir = "labels"
        
        # 类别映射
        categories = req.categories or []
        class_names = [cat.get("name", f"class_{i}") for i, cat in enumerate(categories)]
        
        # 创建data.yaml文件
        yaml_content = f"""# YOLO Dataset Configuration
path: .
train: images
val: images

# Classes
nc: {len(class_names)}
names: {class_names}
"""
        zf.writestr("data.yaml", yaml_content)
        
        # 创建classes.txt文件
        classes_content = "\n".join(class_names)
        zf.writestr("classes.txt", classes_content)
        
        for img_data in req.images:
            image_id = img_data.get("id")
            if not image_id or image_id not in db:
                continue
            
            info = db[image_id]
            filepath = info.get("filepath")
            
            if not filepath or not os.path.exists(filepath):
                continue
            
            # 添加图片文件
            filename = info.get("filename", f"{image_id}.jpg")
            zf.write(filepath, f"{images_dir}/{filename}")
            
            # 创建YOLO标注文件
            annotations = img_data.get("annotations", [])
            if not annotations:
                annotations = info.get("annotations", [])
            
            img = Image.open(filepath)
            img_w, img_h = img.size
            
            label_content = ""
            for ann in annotations:
                ann_type = ann.get("type", "rect")
                if ann_type == "rect":
                    # YOLO格式：class x_center y_center width height（归一化）
                    x = ann.get("x", 0)
                    y = ann.get("y", 0)
                    w = ann.get("width", 0)
                    h = ann.get("height", 0)
                    cat_id = ann.get("categoryId", 0)
                    
                    x_center = (x + w / 2) / img_w
                    y_center = (y + h / 2) / img_h
                    w_norm = w / img_w
                    h_norm = h / img_h
                    
                    # 确保值在合理范围内
                    x_center = max(0, min(1, x_center))
                    y_center = max(0, min(1, y_center))
                    w_norm = max(0, min(1, w_norm))
                    h_norm = max(0, min(1, h_norm))
                    
                    label_content += f"{cat_id} {x_center:.6f} {y_center:.6f} {w_norm:.6f} {h_norm:.6f}\n"
            
            label_filename = os.path.splitext(filename)[0] + ".txt"
            zf.writestr(f"{labels_dir}/{label_filename}", label_content)
    
    zip_buffer.seek(0)
    
    # 保存ZIP文件
    export_id = str(uuid.uuid4())
    export_path = os.path.join(RESULT_DIR, f"dataset_{export_id}.zip")
    with open(export_path, 'wb') as f:
        f.write(zip_buffer.getvalue())
    
    return {
        "success": True,
        "download_url": f"/static/annotation/results/dataset_{export_id}.zip",
        "export_id": export_id
    }

# ========== 获取标注列表 ==========
@router.get("/list")
async def get_annotation_list():
    """获取所有标注图片列表"""
    db = load_annotations_db()
    images = []
    
    for image_id, info in db.items():
        if info.get("frame_index") is None:  # 只返回原始图片，不返回拆帧
            images.append({
                "id": image_id,
                "name": info["filename"],
                "url": f"/static/annotation/uploads/{info['filename']}",
                "annotations": info.get("annotations", [])
            })
    
    return {"success": True, "images": images}

# ========== 获取单个标注 ==========
@router.get("/get/{image_id}")
async def get_annotation(image_id: str):
    """获取单个图片的标注数据"""
    db = load_annotations_db()
    if image_id not in db:
        raise HTTPException(status_code=404, detail="图片不存在")
    
    info = db[image_id]
    return {
        "success": True,
        "id": image_id,
        "name": info["filename"],
        "url": f"/static/annotation/uploads/{info['filename']}",
        "annotations": info.get("annotations", [])
    }