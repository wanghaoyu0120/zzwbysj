"""
数据集管理API
支持上传ZIP格式数据集，自动解析YOLO格式标注
"""
import os
import json
import zipfile
import shutil
import uuid
import asyncio
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/api/dataset", tags=["dataset"])

# 数据集存储目录
DATASET_DIR = "static/datasets"
UPLOAD_DIR = "static/uploads"

# 确保目录存在
os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# 数据集数据库（使用JSON文件存储）
DATASET_DB = "dataset_db.json"

def load_dataset_db():
    """加载数据集数据库"""
    if os.path.exists(DATASET_DB):
        with open(DATASET_DB, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_dataset_db(db):
    """保存数据集数据库"""
    with open(DATASET_DB, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

class DatasetInfo(BaseModel):
    id: str
    name: str
    path: str
    image_count: int = 0
    label_count: int = 0
    size: int = 0
    create_time: str
    classes: List[str] = []
    images: List[dict] = []

class DatasetUploadResponse(BaseModel):
    success: bool
    message: str
    dataset: Optional[DatasetInfo] = None

@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """上传ZIP格式数据集"""
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="只支持ZIP格式文件")
    
    # 生成唯一ID
    dataset_id = str(uuid.uuid4())
    dataset_name = file.filename.replace('.zip', '')
    
    # 保存上传文件
    zip_path = os.path.join(UPLOAD_DIR, f"{dataset_id}.zip")
    with open(zip_path, 'wb') as f:
        content = await file.read()
        f.write(content)
    
    # 解压数据集
    extract_dir = os.path.join(DATASET_DIR, dataset_id)
    os.makedirs(extract_dir, exist_ok=True)
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(extract_dir)
        
        # 解析数据集
        dataset_info = parse_yolo_dataset(extract_dir, dataset_id, dataset_name, len(content))
        
        # 保存到数据库
        db = load_dataset_db()
        db[dataset_id] = dataset_info.dict()
        save_dataset_db(db)
        
        # 删除临时ZIP文件
        os.remove(zip_path)
        
        return {
            "success": True,
            "message": "数据集上传成功",
            "dataset_id": dataset_id,
            "image_count": dataset_info.image_count,
            "label_count": dataset_info.label_count,
            "classes_count": len(dataset_info.classes)
        }
    except Exception as e:
        # 清理
        shutil.rmtree(extract_dir, ignore_errors=True)
        if os.path.exists(zip_path):
            os.remove(zip_path)
        raise HTTPException(status_code=500, detail=f"数据集解析失败: {str(e)}")

def parse_yolo_dataset(extract_dir: str, dataset_id: str, dataset_name: str, file_size: int) -> DatasetInfo:
    """解析YOLO格式数据集"""
    image_count = 0
    label_count = 0
    classes = []
    images = []
    
    # 查找images和labels目录
    images_dir = None
    labels_dir = None
    
    # 支持多种目录结构
    for root, dirs, files in os.walk(extract_dir):
        if 'images' in dirs:
            images_dir = os.path.join(root, 'images')
        if 'labels' in dirs:
            labels_dir = os.path.join(root, 'labels')
        
        # 直接在根目录查找
        if not images_dir:
            for f in files:
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    images_dir = root
                    break
    
    # 查找classes文件
    classes_file = None
    for root, dirs, files in os.walk(extract_dir):
        for f in files:
            if f.lower() in ('classes.txt', 'obj.names', 'names.txt'):
                classes_file = os.path.join(root, f)
                break
    
    # 解析类别
    if classes_file and os.path.exists(classes_file):
        with open(classes_file, 'r', encoding='utf-8') as f:
            classes = [line.strip() for line in f.readlines() if line.strip()]
    
    # 计算图片和标注数量
    if images_dir:
        for root, dirs, files in os.walk(images_dir):
            for f in files:
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    image_count += 1
                    
                    # 添加图片信息
                    img_path = os.path.join(root, f)
                    rel_path = os.path.relpath(img_path, extract_dir)
                    
                    images.append({
                        'name': f,
                        'path': rel_path,
                        'url': f'/static/datasets/{dataset_id}/{rel_path}'
                    })
    
    # 计算标注数量
    if labels_dir:
        for root, dirs, files in os.walk(labels_dir):
            for f in files:
                if f.lower().endswith('.txt'):
                    label_file = os.path.join(root, f)
                    with open(label_file, 'r') as lf:
                        label_count += len([line for line in lf.readlines() if line.strip()])
    
    # 如果没有找到目录结构，尝试直接解析
    if image_count == 0:
        for root, dirs, files in os.walk(extract_dir):
            for f in files:
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    image_count += 1
                    img_path = os.path.join(root, f)
                    rel_path = os.path.relpath(img_path, extract_dir)
                    images.append({
                        'name': f,
                        'path': rel_path,
                        'url': f'/static/datasets/{dataset_id}/{rel_path}'
                    })
                elif f.lower().endswith('.txt') and f.lower() not in ('classes.txt', 'readme.txt'):
                    label_file = os.path.join(root, f)
                    try:
                        with open(label_file, 'r') as lf:
                            label_count += len([line for line in lf.readlines() if line.strip()])
                    except:
                        pass
    
    return DatasetInfo(
        id=dataset_id,
        name=dataset_name,
        path=extract_dir,
        image_count=image_count,
        label_count=label_count,
        size=file_size,
        create_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        classes=classes,
        images=images[:20]  # 只保存前20张图片信息用于预览
    )

@router.get("/list")
async def list_datasets():
    """获取数据集列表"""
    db = load_dataset_db()
    datasets = []
    for dataset_id, info in db.items():
        datasets.append({
            'id': info.get('id', dataset_id),
            'name': info.get('name', '未知'),
            'image_count': info.get('image_count', 0),
            'label_count': info.get('label_count', 0),
            'classes_count': len(info.get('classes', [])),
            'size': info.get('size', 0),
            'create_time': info.get('create_time', ''),
            'classes': info.get('classes', []),
            'path': info.get('path', '')
        })
    
    return {
        'success': True,
        'datasets': datasets
    }

@router.get("/{dataset_id}")
async def get_dataset_detail(dataset_id: str):
    """获取数据集详情"""
    db = load_dataset_db()
    if dataset_id not in db:
        raise HTTPException(status_code=404, detail="数据集不存在")
    
    info = db[dataset_id]
    
    # 动态获取图片URL列表
    extract_dir = info.get('path', os.path.join(DATASET_DIR, dataset_id))
    images = []
    if os.path.exists(extract_dir):
        for root, dirs, files in os.walk(extract_dir):
            for f in files:
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    img_path = os.path.join(root, f)
                    rel_path = os.path.relpath(img_path, extract_dir)
                    
                    # 计算该图片的标注数
                    label_count = 0
                    # 尝试查找对应的标注文件
                    label_name = os.path.splitext(f)[0] + '.txt'
                    for label_root, _, label_files in os.walk(extract_dir):
                        if label_name in label_files:
                            label_file = os.path.join(label_root, label_name)
                            try:
                                with open(label_file, 'r') as lf:
                                    label_count = len([line for line in lf.readlines() if line.strip()])
                            except:
                                pass
                            break
                    
                    images.append({
                        'name': f,
                        'path': rel_path,
                        'url': f'/static/datasets/{dataset_id}/{rel_path}',
                        'label_count': label_count
                    })
    
    return {
        'success': True,
        'dataset': {
            'id': info.get('id', dataset_id),
            'name': info.get('name', '未知'),
            'image_count': info.get('image_count', 0),
            'label_count': info.get('label_count', 0),
            'size': info.get('size', 0),
            'create_time': info.get('create_time', ''),
            'classes': info.get('classes', []),
            'images': images[:50],
            'path': info.get('path', '')
        }
    }

@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: str):
    """删除数据集"""
    db = load_dataset_db()
    if dataset_id not in db:
        raise HTTPException(status_code=404, detail="数据集不存在")
    
    info = db[dataset_id]
    
    # 删除数据集目录
    extract_dir = info.get('path', os.path.join(DATASET_DIR, dataset_id))
    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir, ignore_errors=True)
    
    # 从数据库删除
    del db[dataset_id]
    save_dataset_db(db)
    
    return {
        'success': True,
        'message': '数据集已删除'
    }

class BatchDeleteRequest(BaseModel):
    ids: List[str]

@router.post("/batch-delete")
async def batch_delete_datasets(req: BatchDeleteRequest):
    """批量删除数据集"""
    db = load_dataset_db()
    
    success_count = 0
    failed_count = 0
    failed_list = []
    
    for dataset_id in req.ids:
        if dataset_id not in db:
            failed_count += 1
            failed_list.append(f"数据集 {dataset_id} 不存在")
            continue
        
        try:
            info = db[dataset_id]
            extract_dir = info.get('path', os.path.join(DATASET_DIR, dataset_id))
            
            # 删除数据集目录
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir, ignore_errors=True)
            
            # 从数据库删除
            del db[dataset_id]
            success_count += 1
        except Exception as e:
            failed_count += 1
            failed_list.append(f"删除 {dataset_id} 失败: {str(e)}")
    
    # 保存数据库
    save_dataset_db(db)
    
    return {
        'success': True,
        'success_count': success_count,
        'failed_count': failed_count,
        'failed_list': failed_list,
        'message': f'成功删除 {success_count} 个，失败 {failed_count} 个'
    }

@router.get("/export/{dataset_id}")
async def export_dataset(dataset_id: str):
    """导出数据集"""
    db = load_dataset_db()
    if dataset_id not in db:
        raise HTTPException(status_code=404, detail="数据集不存在")
    
    info = db[dataset_id]
    extract_dir = info.get('path', os.path.join(DATASET_DIR, dataset_id))
    
    # 创建临时ZIP文件
    zip_path = os.path.join(UPLOAD_DIR, f"{dataset_id}_export.zip")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(extract_dir):
            for f in files:
                file_path = os.path.join(root, f)
                arcname = os.path.relpath(file_path, extract_dir)
                zf.write(file_path, arcname)
    
    return FileResponse(
        zip_path,
        media_type='application/zip',
        filename=f"{info.get('name', 'dataset')}.zip"
    )

@router.get("/classes/{dataset_id}")
async def get_dataset_classes(dataset_id: str):
    """获取数据集类别"""
    db = load_dataset_db()
    if dataset_id not in db:
        raise HTTPException(status_code=404, detail="数据集不存在")
    
    info = db[dataset_id]
    return {
        'success': True,
        'classes': info.get('classes', [])
    }


@router.get("/image-with-labels/{dataset_id}/{image_name}")
async def get_image_with_labels(dataset_id: str, image_name: str):
    """获取带标注的图片"""
    db = load_dataset_db()
    if dataset_id not in db:
        raise HTTPException(status_code=404, detail="数据集不存在")
    
    info = db[dataset_id]
    extract_dir = info.get('path', os.path.join(DATASET_DIR, dataset_id))
    
    import cv2
    import numpy as np
    
    img_path = None
    for root, dirs, files in os.walk(extract_dir):
        if image_name in files:
            img_path = os.path.join(root, image_name)
            break
    
    if not img_path or not os.path.exists(img_path):
        raise HTTPException(status_code=404, detail="图片不存在")
    
    img = cv2.imread(img_path)
    if img is None:
        raise HTTPException(status_code=500, detail="图片读取失败")
    
    label_name = os.path.splitext(image_name)[0] + '.txt'
    label_path = None
    for root, dirs, files in os.walk(extract_dir):
        if label_name in files:
            label_path = os.path.join(root, label_name)
            break
    
    if label_path and os.path.exists(label_path):
        classes = info.get('classes', [])
        with open(label_path, 'r') as lf:
            for line in lf.readlines():
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) < 5:
                    continue
                
                cls_id = int(parts[0])
                x_center = float(parts[1])
                y_center = float(parts[2])
                width = float(parts[3])
                height = float(parts[4])
                
                img_height, img_width = img.shape[:2]
                
                x_min = int((x_center - width / 2) * img_width)
                y_min = int((y_center - height / 2) * img_height)
                x_max = int((x_center + width / 2) * img_width)
                y_max = int((y_center + height / 2) * img_height)
                
                x_min = max(0, x_min)
                y_min = max(0, y_min)
                x_max = min(img_width, x_max)
                y_max = min(img_height, y_max)
                
                colors = [
                    (0, 0, 255),    # red
                    (0, 255, 0),    # green
                    (255, 0, 0),    # blue
                    (0, 255, 255),  # yellow
                    (255, 0, 255),  # magenta
                    (255, 255, 0),  # cyan
                    (128, 0, 128),  # purple
                    (0, 128, 128),  # teal
                    (128, 128, 0),  # olive
                    (192, 192, 192) # silver
                ]
                
                color = colors[cls_id % len(colors)]
                
                cv2.rectangle(img, (x_min, y_min), (x_max, y_max), color, 2)
                
                cls_name = str(cls_id)
                if cls_id < len(classes):
                    cls_name = classes[cls_id]
                
                label_size, _ = cv2.getTextSize(cls_name, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                label_width, label_height = label_size
                
                cv2.rectangle(img, (x_min, y_min - label_height - 10), 
                            (x_min + label_width + 10, y_min), color, -1)
                cv2.putText(img, cls_name, (x_min + 5, y_min - 5), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
    
    _, img_encoded = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    
    from fastapi.responses import Response
    return Response(content=img_encoded.tobytes(), media_type='image/jpeg')