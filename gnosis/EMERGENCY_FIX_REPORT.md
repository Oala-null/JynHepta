# JynHepta v3.1 紧急修复报告

**时间**: 2025-12-19 16:40
**状态**: 🔄 ModelScope 下载进行中

---

## 📋 问题诊断

### 原始问题
- ❌ HuggingFace Hub 下载挂起（`download_model.log` 为空）
- ❌ 内网无法访问 HuggingFace
- ❌ 下载进程卡死

### 根本原因
网络问题导致 HuggingFace 镜像站无法访问

---

## 🛠️ 修复措施

### ✅ 步骤 A: 清理现场
```bash
# 1. 终止挂起进程
pkill -f download_model; pkill -f huggingface

# 2. 清理损坏文件
rm -rf /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ
rm -rf /mnt/f/gnosis_project/models/temp
```

**结果**: ✅ 清理完成

### ✅ 步骤 B: 切换 ModelScope 源
```bash
# 1. 安装 modelscope
pip install modelscope

# 2. 创建下载脚本
# fast_download_modelscope.py
```

**关键代码**:
```python
from modelscope import snapshot_download

real_path = snapshot_download(
    'Qwen/Qwen2.5-32B-Instruct-AWQ',
    cache_dir="/mnt/f/gnosis_project/models",
    revision='master'
)
```

**结果**: ✅ ModelScope 已安装

### 🔄 步骤 C: 执行下载
```bash
source /mnt/c/Users/Administrator/gnosis_env/bin/activate
cd /mnt/f/gnosis_project
python3 fast_download_modelscope.py
```

**下载进度** (当前):
- 模型分片: 5/5 已创建（但未完整下载）
- 下载速度: 15-17 MB/s（最高速度）
- 存储路径: `/mnt/f/gnosis_project/models/._____temp/Qwen/Qwen2.5-32B-Instruct-AWQ/`

**当前文件大小**:
```
model-00001-of-00005.safetensors:  75 MB  (应为 3.67 GB)
model-00002-of-00005.safetensors: 162 MB  (应为 3.71 GB)
model-00003-of-00005.safetensors: 206 MB  (应为 3.68 GB)
model-00004-of-00005.safetensors: 162 MB  (应为 3.71 GB)
model-00005-of-00005.safetensors: 181 MB  (应为 3.24 GB)
```

**完成度**: ~5% (786 MB / 18 GB)

### ✅ 步骤 D: 修正推理脚本
```python
VLLM_CONFIG = {
    "model": "/mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ",  # F盘路径
    "quantization": "awq",
    "gpu_memory_utilization": 0.9,  # RTX 5880 48G 显存充足
    "max_model_len": 8192,
    "trust_remote_code": True,
    "tensor_parallel_size": 1
}
```

**结果**: ✅ 推理脚本已更新并上传

---

## 🚀 下一步操作

### 1. 继续下载（手动监控）

```bash
# 前台运行（推荐，可见进度）
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 fast_download_modelscope.py"'
```

**预计时间**: 20-30 分钟（剩余 ~17 GB，15 MB/s速度）

### 2. 验证下载完成

```bash
# 检查模型文件
ssh Administrator@192.168.31.196 'wsl bash -c "ls -lh /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/"'

# 应看到 15 个文件，包括：
# - 5 个 .safetensors 文件（每个 ~3.6 GB）
# - config.json, tokenizer.json, model.safetensors.index.json 等配置文件
```

### 3. 启动推理

#### 方式 A: 前台运行
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 remote_runner.py"'
```

#### 方式 B: 后台运行（推荐）
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && nohup python3 remote_runner.py > inference.log 2>&1 &"'

# 监控日志
ssh Administrator@192.168.31.196 'wsl tail -f /mnt/f/gnosis_project/inference.log'
```

---

## 📊 关键文件清单

### 本地文件
- `local_etl.py` - ETL 数据清洗（✅ 已完成）
- `processed_inference_data.json` - 推理输入（70 MB, 3061 患者）
- `fast_download_modelscope.py` - ModelScope 下载脚本（✅ 已上传）
- `remote_runner.py` - 推理执行脚本（✅ 已修正并上传）
- `monitor_and_launch.sh` - 监控脚本
- `start_inference.sh` - 启动脚本

### 远程文件 (F盘)
- `/mnt/f/gnosis_project/data/processed_inference_data.json` (✅ 70 MB)
- `/mnt/f/gnosis_project/fast_download_modelscope.py` (✅)
- `/mnt/f/gnosis_project/remote_runner.py` (✅)
- `/mnt/f/gnosis_project/models/._____temp/Qwen/...` (🔄 下载中)

---

## ⚠️ 注意事项

### 下载问题排查
如果下载再次中断：

```bash
# 1. 检查进程
ssh Administrator@192.168.31.196 'wsl bash -c "ps aux | grep python"'

# 2. 检查网络
ssh Administrator@192.168.31.196 'wsl bash -c "ping -c 3 www.modelscope.cn"'

# 3. 重新下载（modelscope 支持断点续传）
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 fast_download_modelscope.py"'
```

### 推理问题排查
如果推理失败：

```bash
# 1. 检查模型路径
ssh Administrator@192.168.31.196 'wsl bash -c "ls -lh /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/"'

# 2. 检查数据文件
ssh Administrator@192.168.31.196 'wsl bash -c "ls -lh /mnt/f/gnosis_project/data/processed_inference_data.json"'

# 3. 检查 GPU
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && python3 -c \"import torch; print(torch.cuda.is_available())\""'
```

---

## 📈 预期结果

### 推理完成后
- **输出文件**: `/mnt/f/gnosis_project/output/final_graph_triples_*.json`
- **文件大小**: ~100-200 MB
- **三元组数量**: 30,000-50,000 条
- **患者数**: 3,061
- **推理时间**: 2-4 小时

### 下载完成后
```bash
# 下载结果到本地
ssh Administrator@192.168.31.196 'wsl cat /mnt/f/gnosis_project/output/final_graph_triples_*.json' > ./output/final_graph_triples.json
```

---

## ✅ 修复总结

| 任务 | 状态 | 备注 |
|------|------|------|
| 清理挂起进程 | ✅ | 进程已终止 |
| 安装 ModelScope | ✅ | v1.33.0 |
| 切换下载源 | ✅ | 使用阿里云镜像 |
| 模型下载 | 🔄 | 进行中（~5%） |
| 修正推理脚本 | ✅ | F盘路径 |
| 准备启动脚本 | ✅ | 可用 |

**当前瓶颈**: 模型下载（预计20-30分钟）

**建议**: 等待模型下载完成后，使用后台方式启动推理

---

**报告时间**: 2025-12-19 16:45
**下次更新**: 模型下载完成后
