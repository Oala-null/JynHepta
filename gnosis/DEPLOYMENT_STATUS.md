# JynHepta v3.1 分布式部署状态报告

**部署时间**: 2025-12-19
**状态**: ✅ 本地ETL完成，远程环境准备就绪

---

## 📊 部署进度

### ✅ 已完成的阶段

#### 🟢 第一阶段：本地 ETL 数据清洗
- **脚本**: `local_etl.py`
- **输出**: `processed_inference_data.json` (70 MB)
- **统计**:
  - 患者数: 3,061
  - 平均文本长度: 6,916 字符
  - 有效患者筛选: 从 3,308 个费用记录中提取
  - 文书记录: 357,253 条（跨5个CSV文件）

#### 🟡 第二阶段：远程环境准备
- **远程服务器**: 192.168.31.196 (Windows Server + WSL)
- **工作目录**: `/mnt/f/gnosis_project/` (F盘)
- **目录结构**:
  ```
  /mnt/f/gnosis_project/
  ├── data/
  │   └── processed_inference_data.json (✅ 已上传, 70 MB)
  ├── output/ (✅ 已创建)
  ├── models/ (✅ 已创建，模型下载中)
  ├── remote_runner.py (✅ 已上传)
  ├── download_model_f.py (✅ 已上传)
  └── test_remote_setup.py (✅ 已上传)
  ```

#### 🔵 第三阶段：模型准备
- **模型**: Qwen2.5-32B-Instruct-AWQ
- **下载状态**: 🔄 后台运行中
- **下载脚本**: `download_model_f.py`
- **目标路径**: `/mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ`
- **预计大小**: ~20 GB

#### 🔴 第四阶段：远程推理脚本
- **脚本**: `remote_runner.py`
- **状态**: ✅ 已编写并上传
- **功能**:
  - vLLM 批量推理 (batch_size=16)
  - GPU 内存利用率: 90%
  - 最大上下文长度: 8192 tokens
  - 自动 JSON 三元组解析
  - 结果保存到 `/mnt/f/gnosis_project/output/`

---

## 🛠️ 远程环境配置

### Python 环境
- **路径**: `/mnt/c/Users/Administrator/gnosis_env`
- **Python 版本**: 3.12.3
- **已安装的包**:
  - vllm: 0.12.0 ✅
  - huggingface_hub ✅
  - torch (CUDA支持)

### 激活命令
```bash
source /mnt/c/Users/Administrator/gnosis_env/bin/activate
```

---

## 🚀 下一步操作

### 1. 检查模型下载状态

```bash
# 方式1: 查看下载日志
ssh Administrator@192.168.31.196 'wsl cat /mnt/f/gnosis_project/download_model.log'

# 方式2: 检查模型目录
ssh Administrator@192.168.31.196 'wsl ls -lh /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ'

# 方式3: 查看下载进程
ssh Administrator@192.168.31.196 'wsl -e bash -c "ps aux | grep download_model_f"'
```

### 2. 模型下载完成后，执行推理

```bash
# 激活环境并运行推理
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 remote_runner.py"'

# 或者后台运行（推荐，因为推理时间很长）
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && nohup python3 remote_runner.py > inference.log 2>&1 &"'
```

### 3. 监控推理进度

```bash
# 查看实时日志
ssh Administrator@192.168.31.196 'wsl tail -f /mnt/f/gnosis_project/inference.log'

# 检查输出文件
ssh Administrator@192.168.31.196 'wsl ls -lh /mnt/f/gnosis_project/output/'
```

### 4. 下载结果到本地

```bash
# 推理完成后，下载结果
scp Administrator@192.168.31.196:/mnt/f/gnosis_project/output/final_graph_triples_*.json ./output/
```

---

## 📋 关键文件清单

### 本地文件 (`/home/oala/ProjectShi_RAG/JynHepta/gnosis/`)
- `local_etl.py` - 本地数据清洗脚本
- `remote_runner.py` - 远程推理脚本
- `download_model_f.py` - 模型下载脚本
- `test_remote_setup.py` - 环境测试脚本
- `processed_inference_data.json` - 推理输入数据 (70 MB)

### 远程文件 (`/mnt/f/gnosis_project/`)
- `data/processed_inference_data.json` - 推理输入
- `remote_runner.py` - 推理执行器
- `download_model_f.py` - 模型下载器
- `test_remote_setup.py` - 环境测试
- `models/Qwen2.5-32B-Instruct-AWQ/` - 模型（下载中）
- `output/` - 推理结果输出目录

---

## ⚙️ 推理配置参数

```python
VLLM_CONFIG = {
    "model": "/mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ",
    "quantization": "awq",
    "gpu_memory_utilization": 0.9,
    "max_model_len": 8192,
    "trust_remote_code": True,
    "dtype": "float16"
}

SAMPLING_PARAMS = {
    "temperature": 0.1,
    "top_p": 0.9,
    "max_tokens": 2048,
    "batch_size": 16
}
```

---

## 📊 预期输出格式

推理完成后，`final_graph_triples_*.json` 格式：

```json
[
  {
    "custom_id": "J66252",
    "triples": [
      {
        "head": "甲状腺癌根治术",
        "head_type": "PROCEDURE",
        "relation": "USES",
        "tail": "超声刀",
        "tail_type": "MATERIAL"
      },
      ...
    ],
    "triple_count": 42,
    "raw_output": "..."
  },
  ...
]
```

---

## 🔧 故障排查

### 问题1: 模型下载失败
**解决**:
```bash
# 手动重启下载
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 download_model_f.py"'
```

### 问题2: GPU 内存不足
**解决**: 修改 `remote_runner.py` 中的配置
```python
VLLM_CONFIG["gpu_memory_utilization"] = 0.7  # 降低到70%
SAMPLING_PARAMS["batch_size"] = 8  # 减小批次
```

### 问题3: 推理速度慢
**预计**: 3,061 个患者，batch_size=16，预计推理时间约 **2-4 小时**（取决于GPU性能）

---

## 📞 联系信息

**项目**: JynHepta v3.1 分布式知识图谱构建
**部署者**: Claude Code
**文档版本**: 1.0
**最后更新**: 2025-12-19 16:15
