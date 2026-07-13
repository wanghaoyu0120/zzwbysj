"""
模型训练API
支持CPU训练、实时进度显示、自动模型上传
"""
import os
import json
import uuid
import threading
import zipfile
import shutil
import re
import psutil
from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from typing import List, Optional, Dict
from pydantic import BaseModel

router = APIRouter(prefix="/api/train", tags=["train"])

TRAIN_DIR = "static/train_runs"
WEIGHTS_DIR = "weights"
os.makedirs(TRAIN_DIR, exist_ok=True)
os.makedirs(WEIGHTS_DIR, exist_ok=True)

TRAIN_DB = "train_db.json"

def load_train_db():
    if os.path.exists(TRAIN_DB):
        with open(TRAIN_DB, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_train_db(db):
    with open(TRAIN_DB, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

training_status: Dict[str, Dict] = {}
training_logs: Dict[str, List[str]] = {}

class TrainConfig(BaseModel):
    dataset_id: str
    dataset_path: str
    pretrained_model: str = "yolov8n.pt"
    epochs: int = 10
    batch_size: int = 8
    image_size: int = 320
    learning_rate: float = 0.01
    device: str = "cpu"
    project_name: str
    classes: List[str] = []

class PresetParams(BaseModel):
    name: str
    epochs: int
    batch_size: int
    learning_rate: float
    image_size: int
    description: str

PRESET_PARAMS = {
    "快速训练": {"epochs": 10, "batch_size": 8, "learning_rate": 0.01, "image_size": 320, "description": "快速验证模型，适合小数据集"},
    "小数据集": {"epochs": 20, "batch_size": 4, "learning_rate": 0.001, "image_size": 320, "description": "样本数少于300的场景，防止过拟合"},
    "通用检测": {"epochs": 50, "batch_size": 8, "learning_rate": 0.01, "image_size": 416, "description": "适用于通用目标检测"},
    "高精度模式": {"epochs": 100, "batch_size": 4, "learning_rate": 0.001, "image_size": 512, "description": "追求高精度"},
    "微调模式": {"epochs": 30, "batch_size": 8, "learning_rate": 0.0001, "image_size": 640, "description": "已有模型微调"},
}

@router.get("/presets")
async def get_presets():
    presets = []
    for name, params in PRESET_PARAMS.items():
        presets.append({
            "name": name,
            "epochs": params["epochs"],
            "batch_size": params["batch_size"],
            "learning_rate": params["learning_rate"],
            "image_size": params["image_size"],
            "description": params["description"]
        })
    return {"success": True, "presets": presets}

@router.get("/models")
async def get_pretrained_models():
    models = [
        {"name": "yolov8n.pt", "display_name": "YOLOv8 Nano (最快)", "size_mb": 6.2},
        {"name": "yolov8s.pt", "display_name": "YOLOv8 Small (均衡)", "size_mb": 22.5},
        {"name": "yolov8m.pt", "display_name": "YOLOv8 Medium (精度)", "size_mb": 52.4},
        {"name": "ypbest.pt", "display_name": "药片检测模型", "size_mb": 5.9},
    ]
    
    if os.path.exists(WEIGHTS_DIR):
        for f in os.listdir(WEIGHTS_DIR):
            if f.endswith('.pt') and f not in [m["name"] for m in models]:
                size_mb = os.path.getsize(os.path.join(WEIGHTS_DIR, f)) / (1024 * 1024)
                models.append({
                    "name": f,
                    "display_name": f,
                    "size_mb": round(size_mb, 1)
                })
    
    return {"success": True, "models": models}

@router.get("/dataset/{dataset_id}/classes")
async def get_dataset_classes(dataset_id: str):
    dataset_db_path = "dataset_db.json"
    if os.path.exists(dataset_db_path):
        with open(dataset_db_path, 'r', encoding='utf-8') as f:
            dataset_db = json.load(f)
        
        if dataset_id in dataset_db:
            dataset_info = dataset_db[dataset_id]
            dataset_path = dataset_info.get('path', '')
            classes = dataset_info.get('classes', [])
            
            if classes:
                return {"success": True, "classes": classes, "all_classes": classes}
            
            if dataset_path:
                parsed_classes = parse_dataset_classes(dataset_path)
                return {"success": True, "classes": parsed_classes, "all_classes": parsed_classes}
    
    return {"success": False, "message": "数据集不存在", "classes": [], "all_classes": []}

def parse_dataset_classes(dataset_path: str) -> List[str]:
    classes = []
    
    if os.path.exists(dataset_path):
        classes_file = os.path.join(dataset_path, 'classes.txt')
        if os.path.exists(classes_file):
            with open(classes_file, 'r', encoding='utf-8') as f:
                classes = [line.strip() for line in f.readlines() if line.strip()]
            return classes
        
        yaml_file = os.path.join(dataset_path, 'data.yaml')
        if os.path.exists(yaml_file):
            with open(yaml_file, 'r', encoding='utf-8') as f:
                content = f.read()
                names_match = re.search(r'names:\s*\[(.*?)\]', content, re.DOTALL)
                if names_match:
                    names_str = names_match.group(1)
                    names = re.findall(r"'([^']*)'", names_str)
                    if names:
                        classes = names
                else:
                    names_section = re.search(r'names:\s*\n(.*?)(?:\n\n|\n[a-z])', content, re.DOTALL)
                    if names_section:
                        names_lines = names_section.group(1)
                        for line in names_lines.split('\n'):
                            match = re.search(r'-\s*["\']?([^"\']*)["\']?', line)
                            if match:
                                classes.append(match.group(1).strip())
        
        if not classes:
            labels_dir = os.path.join(dataset_path, 'labels')
            if os.path.exists(labels_dir):
                class_ids = set()
                for label_file in os.listdir(labels_dir):
                    if label_file.endswith('.txt'):
                        with open(os.path.join(labels_dir, label_file), 'r') as f:
                            for line in f:
                                parts = line.strip().split()
                                if parts:
                                    class_ids.add(int(parts[0]))
                
                for i in sorted(class_ids):
                    classes.append(f"class_{i}")
    
    return classes

@router.post("/start")
async def start_training(config: TrainConfig):
    task_id = str(uuid.uuid4())
    
    task_info = {
        "id": task_id,
        "name": config.project_name,
        "status": "pending",
        "progress": 0.0,
        "message": "等待启动...",
        "config": config.dict(),
        "create_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "start_time": None,
        "end_time": None,
        "results": None,
        "current_epoch": 0,
        "total_epochs": config.epochs,
        "loss": {},
    }
    
    db = load_train_db()
    db[task_id] = task_info
    save_train_db(db)
    
    training_status[task_id] = task_info
    training_logs[task_id] = []
    
    start_training_thread(task_id, config)
    
    return {"success": True, "message": "训练任务已启动", "task_id": task_id}

def prepare_dataset_yaml(dataset_path: str, classes: List[str], task_id: str) -> str:
    images_dir = None
    labels_dir = None
    
    for root, dirs, files in os.walk(dataset_path):
        if 'images' in dirs:
            images_dir = os.path.join(root, 'images')
        if 'labels' in dirs:
            labels_dir = os.path.join(root, 'labels')
    
    if not images_dir or not labels_dir:
        all_images = []
        all_labels = []
        
        for root, dirs, files in os.walk(dataset_path):
            for f in files:
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                    all_images.append(os.path.join(root, f))
                elif f.endswith('.txt') and f.lower() not in ('classes.txt', 'readme.txt', 'data.yaml'):
                    all_labels.append(os.path.join(root, f))
        
        if all_images:
            task_data_dir = os.path.join(TRAIN_DIR, task_id, "data")
            os.makedirs(task_data_dir, exist_ok=True)
            
            images_dir = os.path.join(task_data_dir, "images")
            labels_dir = os.path.join(task_data_dir, "labels")
            os.makedirs(images_dir, exist_ok=True)
            os.makedirs(labels_dir, exist_ok=True)
            
            for img_path in all_images:
                shutil.copy(img_path, os.path.join(images_dir, os.path.basename(img_path)))
            
            for label_path in all_labels:
                shutil.copy(label_path, os.path.join(labels_dir, os.path.basename(label_path)))
    
    if not images_dir:
        images_dir = os.path.join(dataset_path, "images")
    if not labels_dir:
        labels_dir = os.path.join(dataset_path, "labels")
    
    yaml_path = os.path.join(TRAIN_DIR, task_id, "data.yaml")
    os.makedirs(os.path.dirname(yaml_path), exist_ok=True)
    
    if not classes:
        class_ids = set()
        if os.path.exists(labels_dir):
            for label_file in os.listdir(labels_dir):
                if label_file.endswith('.txt'):
                    with open(os.path.join(labels_dir, label_file), 'r') as f:
                        for line in f:
                            parts = line.strip().split()
                            if parts:
                                class_ids.add(int(parts[0]))
        classes = [f"class_{i}" for i in sorted(class_ids)]
    
    yaml_content = f"""path: {os.path.dirname(images_dir) if 'data' in images_dir else dataset_path}
train: images
val: images

nc: {len(classes)}
names: {classes}
"""
    
    with open(yaml_path, 'w', encoding='utf-8') as f:
        f.write(yaml_content)
    
    return yaml_path

def copy_trained_model_to_weights(task_id: str) -> dict:
    result = {"success": False, "model_name": None, "message": ""}
    
    possible_paths = [
        os.path.join("runs", "detect", TRAIN_DIR, task_id, "train", "weights"),
        os.path.join(TRAIN_DIR, task_id, "train", "weights"),
        os.path.join("runs", "detect", task_id, "train", "weights"),
    ]
    
    weights_result_dir = None
    for path in possible_paths:
        if os.path.exists(path):
            weights_result_dir = path
            break
    
    if weights_result_dir:
        best_pt = os.path.join(weights_result_dir, "best.pt")
        if os.path.exists(best_pt):
            db = load_train_db()
            task_name = db.get(task_id, {}).get("name", "trained_model")
            safe_name = re.sub(r'[^\w\-]', '_', task_name)
            model_name = f"{safe_name}_best.pt"
            
            target_path = os.path.join(WEIGHTS_DIR, model_name)
            shutil.copy(best_pt, target_path)
            
            result["success"] = True
            result["model_name"] = model_name
            result["message"] = f"模型 {model_name} 已上传到模型管理"
            
            names_file = os.path.join(WEIGHTS_DIR, "model_names.json")
            custom_names = {}
            if os.path.exists(names_file):
                with open(names_file, 'r', encoding='utf-8') as f:
                    custom_names = json.load(f)
            custom_names[model_name] = task_name
            with open(names_file, 'w', encoding='utf-8') as f:
                json.dump(custom_names, f, ensure_ascii=False, indent=2)
        else:
            result["message"] = "未找到best.pt文件"
    else:
        result["message"] = "训练权重目录不存在"
    
    return result

def start_training_thread(task_id: str, config: TrainConfig):
    def run_training():
        try:
            update_status(task_id, "running", 0, "准备数据集...")
            
            dataset_path = config.dataset_path
            if not dataset_path:
                dataset_db_path = "dataset_db.json"
                if os.path.exists(dataset_db_path):
                    with open(dataset_db_path, 'r', encoding='utf-8') as f:
                        dataset_db = json.load(f)
                    if config.dataset_id in dataset_db:
                        dataset_path = dataset_db[config.dataset_id].get("path", "")
            
            if not dataset_path or not os.path.exists(dataset_path):
                update_status(task_id, "failed", 0, "数据集路径不存在")
                return
            
            yaml_path = prepare_dataset_yaml(dataset_path, config.classes, task_id)
            
            update_status(task_id, "running", 0, "加载模型...")
            
            from ultralytics import YOLO
            
            pretrained_path = os.path.join(WEIGHTS_DIR, config.pretrained_model)
            if os.path.exists(pretrained_path):
                model = YOLO(pretrained_path)
            else:
                model = YOLO(config.pretrained_model)
            
            update_status(task_id, "running", 0, "开始训练...")
            
            project_dir = os.path.join(TRAIN_DIR, task_id)
            
            device = config.device if config.device else "cpu"
            
            add_log(task_id, f"训练开始 - 设备: {device}, 模型: {config.pretrained_model}")
            add_log(task_id, f"参数: epochs={config.epochs}, batch={config.batch_size}, imgsz={config.image_size}")
            
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            env["KMP_DUPLICATE_LIB_OK"] = "TRUE"
            
            import os as os_module
            os_module.environ.update(env)
            
            class TrainingCallback:
                def __init__(self, task_id, total_epochs):
                    self.task_id = task_id
                    self.total_epochs = total_epochs
                    self.last_progress = 0
                    self.current_epoch = 0
                    self.current_iter = 0
                    self.total_iter = 0
                    self.batch_counter = 0
                
                def on_train_start(self, trainer):
                    try:
                        if hasattr(trainer, 'train_loader'):
                            self.total_iter = len(trainer.train_loader)
                        elif hasattr(trainer, 'trainset'):
                            self.total_iter = trainer.trainset.n // trainer.batch_size + 1
                        else:
                            self.total_iter = 100
                    except:
                        self.total_iter = 100
                
                def on_train_epoch_start(self, trainer):
                    self.current_epoch = trainer.epoch + 1
                    self.batch_counter = 0
                    epoch_pct = ((self.current_epoch - 1) / self.total_epochs) * 100
                    self.last_progress = epoch_pct
                    add_log(self.task_id, f"Epoch {self.current_epoch}/{self.total_epochs} 开始")
                    update_status(self.task_id, "running", epoch_pct,
                        f"Epoch {self.current_epoch}/{self.total_epochs}",
                        self.current_epoch, self.total_epochs, 0, self.total_iter)
                
                def on_train_log(self, trainer):
                    try:
                        log_dict = trainer.metrics
                        if log_dict:
                            items = []
                            for k, v in log_dict.items():
                                if isinstance(v, (int, float)):
                                    items.append(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}")
                            if items:
                                log_str = f"Epoch {self.current_epoch} [{self.batch_counter}/{self.total_iter}] - {', '.join(items)}"
                                add_log(self.task_id, log_str)
                    except:
                        pass
                
                def on_train_batch_end(self, trainer):
                    self.batch_counter += 1
                    self.current_iter = self.batch_counter
                    if self.total_iter > 0:
                        iter_pct = (self.current_iter / self.total_iter) * 100
                        epoch_base_pct = ((self.current_epoch - 1) / self.total_epochs) * 100
                        total_pct = epoch_base_pct + (iter_pct / self.total_epochs)
                        if total_pct > self.last_progress:
                            self.last_progress = total_pct
                            update_status(self.task_id, "running", total_pct,
                                f"Epoch {self.current_epoch}/{self.total_epochs}",
                                self.current_epoch, self.total_epochs, self.current_iter, self.total_iter)
                
                def on_train_epoch_end(self, trainer):
                    epoch_pct = (self.current_epoch / self.total_epochs) * 100
                    self.last_progress = epoch_pct
                    try:
                        val_metrics = trainer.metrics
                        if val_metrics:
                            items = []
                            for k, v in val_metrics.items():
                                if isinstance(v, (int, float)):
                                    items.append(f"{k}={v:.4f}" if isinstance(v, float) else f"{k}={v}")
                            if items:
                                log_str = f"Epoch {self.current_epoch}/{self.total_epochs} 完成 - {', '.join(items)}"
                                add_log(self.task_id, log_str)
                    except:
                        add_log(self.task_id, f"Epoch {self.current_epoch}/{self.total_epochs} 完成")
                    update_status(self.task_id, "running", epoch_pct,
                        f"Epoch {self.current_epoch}/{self.total_epochs}",
                        self.current_epoch, self.total_epochs, self.current_iter, self.total_iter)
            
            callback = TrainingCallback(task_id, config.epochs)
            
            model.add_callback("on_train_start", callback.on_train_start)
            model.add_callback("on_train_epoch_start", callback.on_train_epoch_start)
            model.add_callback("on_train_log", callback.on_train_log)
            model.add_callback("on_train_batch_end", callback.on_train_batch_end)
            model.add_callback("on_train_epoch_end", callback.on_train_epoch_end)
            
            add_log(task_id, "开始执行训练...")
            
            try:
                results = model.train(
                    data=yaml_path,
                    epochs=config.epochs,
                    batch=config.batch_size,
                    imgsz=config.image_size,
                    lr0=config.learning_rate,
                    device=device,
                    project=project_dir,
                    name="train",
                    exist_ok=True,
                    verbose=False
                )
                
                add_log(task_id, "训练完成")
            except Exception as e:
                add_log(task_id, f"训练异常: {str(e)}")
                update_status(task_id, "failed", 0, f"训练异常: {str(e)}")
                return
            
            update_status(task_id, "completed", 100, "训练完成，正在保存模型...",
                config.epochs, config.epochs)
            
            upload_result = copy_trained_model_to_weights(task_id)
            
            db = load_train_db()
            if task_id in db:
                results_info = {
                    "model_name": upload_result.get("model_name"),
                    "upload_success": upload_result.get("success"),
                    "message": upload_result.get("message"),
                }
                db[task_id]["results"] = results_info
                save_train_db(db)
            
            if upload_result["success"]:
                update_status(task_id, "completed", 100, 
                    f"训练完成！模型已自动上传：{upload_result['model_name']}",
                    config.epochs, config.epochs)
            else:
                update_status(task_id, "completed", 100, 
                    f"训练完成（{upload_result['message']}）",
                    config.epochs, config.epochs)
            
        except Exception as e:
            error_msg = f"训练异常: {str(e)}"
            update_status(task_id, "failed", 0, error_msg)
            add_log(task_id, f"ERROR: {error_msg}")
            print(f"[训练错误] {task_id}: {error_msg}")
    
    thread = threading.Thread(target=run_training)
    thread.daemon = True
    thread.start()

def update_status(task_id: str, status: str, progress: float, message: str, 
                  current_epoch: int = 0, total_epochs: int = 0, 
                  current_iter: int = 0, total_iter: int = 0):
    db = load_train_db()
    if task_id in db:
        db[task_id]["status"] = status
        db[task_id]["progress"] = round(progress, 1)
        db[task_id]["message"] = message
        db[task_id]["current_epoch"] = current_epoch
        db[task_id]["total_epochs"] = total_epochs
        db[task_id]["current_iter"] = current_iter
        db[task_id]["total_iter"] = total_iter
        if status == "running" and not db[task_id]["start_time"]:
            db[task_id]["start_time"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        if status in ("completed", "failed"):
            db[task_id]["end_time"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        save_train_db(db)
    
    if task_id in training_status:
        training_status[task_id]["status"] = status
        training_status[task_id]["progress"] = round(progress, 1)
        training_status[task_id]["message"] = message
        training_status[task_id]["current_epoch"] = current_epoch
        training_status[task_id]["total_epochs"] = total_epochs
        training_status[task_id]["current_iter"] = current_iter
        training_status[task_id]["total_iter"] = total_iter

def add_log(task_id: str, message: str):
    if task_id in training_logs:
        training_logs[task_id].append(message)
        if len(training_logs[task_id]) > 100:
            training_logs[task_id] = training_logs[task_id][-100:]

@router.get("/status/{task_id}")
async def get_training_status(task_id: str):
    db = load_train_db()
    if task_id not in db:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    
    task = db[task_id]
    logs = training_logs.get(task_id, [])[-50:]
    
    return {"success": True, "task": task, "logs": logs}

@router.get("/list")
async def list_training_tasks():
    db = load_train_db()
    tasks = []
    for task_id, info in db.items():
        tasks.append({
            "id": info.get("id", task_id),
            "name": info.get("name", "未知"),
            "status": info.get("status", "pending"),
            "progress": info.get("progress", 0.0),
            "message": info.get("message", ""),
            "create_time": info.get("create_time", ""),
            "start_time": info.get("start_time"),
            "end_time": info.get("end_time"),
            "current_epoch": info.get("current_epoch", 0),
            "total_epochs": info.get("total_epochs", 0),
            "current_iter": info.get("current_iter", 0),
            "total_iter": info.get("total_iter", 0)
        })
    
    return {"success": True, "tasks": tasks}

@router.post("/stop/{task_id}")
async def stop_training(task_id: str):
    db = load_train_db()
    if task_id not in db:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    
    db[task_id]["status"] = "stopped"
    db[task_id]["message"] = "用户手动停止"
    db[task_id]["end_time"] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    save_train_db(db)
    
    return {"success": True, "message": "训练任务已停止"}

def delete_task_directories(task_id: str):
    """删除训练任务相关的所有目录"""
    possible_paths = [
        os.path.join("runs", "detect", TRAIN_DIR, task_id),
        os.path.join(TRAIN_DIR, task_id),
        os.path.join("runs", "detect", task_id),
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            shutil.rmtree(path, ignore_errors=True)
            print(f"[训练] 删除目录: {path}")


@router.delete("/delete/{task_id}")
async def delete_training_task(task_id: str):
    db = load_train_db()
    if task_id not in db:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    
    delete_task_directories(task_id)
    
    del db[task_id]
    save_train_db(db)
    
    return {"success": True, "message": "训练任务已删除"}


@router.delete("/clear-all")
async def clear_all_training_tasks():
    db = load_train_db()
    
    for task_id in list(db.keys()):
        task = db[task_id]
        if task.get("status") == "running":
            process_id = task.get("process_id")
            if process_id:
                try:
                    os.kill(process_id, 9)
                except (OSError, ProcessLookupError):
                    pass
        
        delete_task_directories(task_id)
    
    db.clear()
    save_train_db(db)
    
    return {"success": True, "message": "所有训练任务已清空"}


@router.get("/results/{task_id}")
async def get_training_results(task_id: str):
    db = load_train_db()
    if task_id not in db:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    
    task = db[task_id]
    results = {}
    
    possible_train_dirs = [
        os.path.join("runs", "detect", TRAIN_DIR, task_id, "train"),
        os.path.join(TRAIN_DIR, task_id, "train"),
        os.path.join("runs", "detect", task_id, "train"),
    ]
    
    train_dir = None
    for path in possible_train_dirs:
        if os.path.exists(path):
            train_dir = path
            break
    
    if train_dir:
        weights_dir = os.path.join(train_dir, "weights")
        if os.path.exists(weights_dir):
            weights_files = []
            for f in os.listdir(weights_dir):
                if f.endswith('.pt'):
                    weights_files.append({
                        "name": f,
                        "path": os.path.join(weights_dir, f),
                        "url": f"/api/train/download/{task_id}/{f}"
                    })
            results["weights"] = weights_files
        
        result_images = []
        for f in os.listdir(train_dir):
            if f.endswith(('.png', '.jpg')):
                result_images.append({
                    "name": f,
                    "url": f"/api/train/download/{task_id}/{f}"
                })
        results["images"] = result_images
    
    return {"success": True, "task": task, "results": results}

@router.get("/resources")
async def get_system_resources():
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    memory_percent = memory.percent
    
    gpu_percent = 0
    try:
        import subprocess
        result = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'], 
                               capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            gpu_usages = [float(line.strip()) for line in result.stdout.strip().split('\n') if line.strip()]
            if gpu_usages:
                gpu_percent = sum(gpu_usages) / len(gpu_usages)
    except:
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu_percent = sum(gpu.load * 100 for gpu in gpus) / len(gpus)
        except:
            pass
    
    return {"success": True, "resources": {"cpu": cpu_percent, "memory": memory_percent, "gpu": gpu_percent}}

@router.get("/download/{task_id}/{file_name}")
async def download_training_file(task_id: str, file_name: str):
    db = load_train_db()
    if task_id not in db:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    
    possible_paths = [
        os.path.join("runs", "detect", TRAIN_DIR, task_id, "train", "weights", file_name),
        os.path.join(TRAIN_DIR, task_id, "train", "weights", file_name),
        os.path.join("runs", "detect", task_id, "train", "weights", file_name),
        os.path.join("runs", "detect", TRAIN_DIR, task_id, "train", file_name),
        os.path.join(TRAIN_DIR, task_id, "train", file_name),
        os.path.join("runs", "detect", task_id, "train", file_name),
    ]
    
    file_path = None
    for path in possible_paths:
        if os.path.exists(path):
            file_path = path
            break
    
    if not file_path:
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(file_path, filename=file_name, media_type='application/octet-stream')

@router.get("/download-weights/{model_name}")
async def download_weights_model(model_name: str):
    weight_path = os.path.join(WEIGHTS_DIR, model_name)
    if not os.path.exists(weight_path):
        raise HTTPException(status_code=404, detail="模型文件不存在")
    
    return FileResponse(weight_path, filename=model_name, media_type='application/octet-stream')

@router.get("/status")
async def get_all_training_status():
    db = load_train_db()
    tasks = []
    for task_id, info in db.items():
        tasks.append({
            "id": info.get("id", task_id),
            "name": info.get("name", "未知"),
            "status": info.get("status", "pending"),
            "progress": info.get("progress", 0.0),
            "message": info.get("message", ""),
            "create_time": info.get("create_time", ""),
            "start_time": info.get("start_time"),
            "end_time": info.get("end_time"),
            "config": info.get("config", {}),
            "current_epoch": info.get("current_epoch", 0),
            "total_epochs": info.get("total_epochs", 0),
            "current_iter": info.get("current_iter", 0),
            "total_iter": info.get("total_iter", 0)
        })
    
    cpu_percent = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    memory_percent = memory.percent
    
    gpu_percent = 0
    try:
        import subprocess
        result = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'], 
                               capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            gpu_usages = [float(line.strip()) for line in result.stdout.strip().split('\n') if line.strip()]
            if gpu_usages:
                gpu_percent = sum(gpu_usages) / len(gpu_usages)
    except:
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu_percent = sum(gpu.load * 100 for gpu in gpus) / len(gpus)
        except:
            pass
    
    return {"success": True, "tasks": tasks, "resource": {"cpu": cpu_percent, "memory": memory_percent, "gpu": gpu_percent}}
