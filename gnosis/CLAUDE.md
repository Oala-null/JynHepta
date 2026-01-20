# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**项目**: Gnosis - 医疗知识图谱构建器
**版本**: v3.1 (分布式部署版)
**语言**: 中文开发
**状态**: 🔄 远程推理部署中

---

## 项目概述

Gnosis 是 JynHepta 的子项目，使用 LLM 从临床文书自动提取医疗三元组，构建交互式知识图谱。

**核心流程**:
```
临床文书 → LLM三元组提取 → NetworkX图构建 → 费用数据融合 → Pyvis可视化
```

**v3.1 新增特性**:
- 🚀 分布式推理架构：本地 ETL + 远程 GPU 推理
- 🔧 双环境支持：Windows 原生 + WSL2 混合部署
- 📊 大规模处理：3,061 患者批量推理
- ⚡ vLLM 加速：Qwen2.5-32B-Instruct-AWQ 量化模型

---

## 快速运行命令

### 方式一: 单机图谱构建 (原 v1.1)

```bash
# 1. 进入gnosis目录
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis

# 2. 启动Jupyter Notebook
jupyter notebook Gnosis_KG_Builder.ipynb

# 3. 在浏览器中: Kernel → Restart & Run All
# 适用场景: 小规模数据 (单患者或少量患者)
```

### 方式二: 分布式推理 (v3.1)

#### 1️⃣ 本地 ETL 数据清洗

```bash
# 清洗原始数据（已完成，输出 70MB JSON）
python3 local_etl.py
```

#### 2️⃣ 验证远程环境并启动推理

```bash
# 自动验证并启动（推荐）
bash auto_verify_and_launch.sh

# 或手动执行验证
ssh Administrator@192.168.31.196 'powershell.exe -Command "python -c \"import torch; print(torch.cuda.is_available())\""'

# 启动推理（前台）
ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; python remote_runner_windows.py"'

# 启动推理（后台，推荐）
bash start_inference.sh
```

#### 3️⃣ 监控推理进度

```bash
# 实时日志监控
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 30 -Wait"'

# 检查进程
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Process python"'

# 检查输出文件
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-ChildItem F:\gnosis_project\output\*.json"'
```

#### 4️⃣ 下载推理结果

```bash
# 下载到本地
scp Administrator@192.168.31.196:F:/gnosis_project/output/final_graph_triples_*.json ./output/

# 或通过管道
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\output\final_graph_triples_*.json"' > ./output/final_graph_triples.json
```

---

## 核心架构

### 分布式架构 (v3.1)

```
┌─────────────────────────────────────────────────────────┐
│  本地环境 (WSL Ubuntu)                                  │
│  /home/oala/ProjectShi_RAG/JynHepta/gnosis/             │
│                                                          │
│  1. local_etl.py                                        │
│     ├─ 读取: db_normalized/ (临床文书+费用数据)        │
│     ├─ 清洗: 3,061 患者 × 平均 6,916 字符              │
│     └─ 输出: processed_inference_data.json (70 MB)     │
│                                                          │
│  2. SSH 上传                                            │
│     └─> 192.168.31.196 (Windows Server)                │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│  远程环境 (Windows Server + WSL2)                       │
│  F:\gnosis_project\                                     │
│                                                          │
│  3. remote_runner_windows.py (Windows 原生)            │
│     ├─ 读取: data/processed_inference_data.json        │
│     ├─ 模型: Qwen2.5-32B-Instruct-AWQ (~18 GB)         │
│     ├─ 推理: vLLM (batch_size=16, RTX 5880 49GB)       │
│     └─ 输出: output/final_graph_triples_*.json         │
│                                                          │
│  GPU: NVIDIA RTX 5880 Ada (49GB 显存)                  │
│  CUDA: 12.8                                             │
│  Python: 3.12                                           │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│  本地环境 (后处理)                                      │
│                                                          │
│  4. 构建知识图谱                                        │
│     ├─ NetworkX 图构建                                 │
│     ├─ 费用数据融合                                    │
│     └─ Pyvis 交互式可视化                              │
└─────────────────────────────────────────────────────────┘
```

### 传统架构 (v1.1)

```
1. 数据准备
   /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json
   → 复制到 gnosis/data/jynhepta_analysis.json

2. LLM提取
   临床文书 → MedGemma (http://192.168.31.196:11434)
   → 三元组: (主体, 关系, 客体)

3. 图构建
   NetworkX.DiGraph()
   → 节点: 实体 (PROCEDURE/MATERIAL/DRUG/ANATOMY/CONCEPT)
   → 边: 关系 (USES/REQUIRES/PERFORMED_ON/ACTS_ON)

4. 费用融合
   data/fees_core.csv → FEE_ITEM节点
   → POSSIBLE_MATCH关系

5. 可视化
   Pyvis → HTML (vis.js) → 交互式图谱
```

---

## 关键文件说明

### 核心脚本

| 文件 | 用途 | 版本 | 状态 |
|-----|------|------|------|
| `Gnosis_KG_Builder.ipynb` | 单机图谱构建 (Jupyter) | v1.1 | ✅ 稳定 |
| `knowledge_graph.py` | 图谱管理器 (Neo4j-Ready) | v3.0 | ✅ 生产级 |
| `local_etl.py` | 本地数据清洗 | v3.1 | ✅ 已完成 |
| `remote_runner_windows.py` | 远程推理 (Windows) | v3.1 | 🔄 部署中 |
| `remote_runner.py` | 远程推理 (WSL, 已弃用) | v3.1 | ⚠️ GPU不可用 |

### 自动化脚本

| 文件 | 用途 |
|-----|------|
| `auto_verify_and_launch.sh` | 自动验证环境并启动推理（推荐） |
| `start_inference.sh` | 快速启动推理（后台运行） |
| `monitor_and_launch.sh` | 监控模型下载并自动启动 |
| `cuda_mirror_install.sh` | CUDA 依赖安装（清华源） |

### 工具脚本

| 文件 | 用途 |
|-----|------|
| `fix_existing_json.py` | 修复 label 重复问题 |
| `generate_html_from_json.py` | 从 JSON 生成 HTML 可视化 |
| `quick_test_add_node_fix.py` | 单元测试 add_node 修复 |
| `test_label_fix.py` | 完整验证脚本 |
| `test_remote_setup.py` | 远程环境测试 |
| `download_model_f.py` | 模型下载 (HuggingFace) |
| `fast_download_modelscope.py` | 模型下载 (ModelScope, 更快) |

### 文档

| 文件 | 内容 |
|-----|------|
| `README.md` | 完整项目文档 |
| `QUICKSTART.md` | 5分钟快速启动 (v1.1) |
| `QUICK_START_GUIDE.md` | 快速启动指南 (v3.1) |
| `DEPLOYMENT_STATUS.md` | 部署状态报告 |
| `WINDOWS_DEPLOYMENT_GUIDE.md` | Windows 原生部署指南 |
| `PYTORCH_CUDA_FIX.md` | PyTorch CUDA 修复 |
| `WSL2_CUDA_SETUP.md` | WSL2 CUDA 配置 |
| `DEDUPLICATION_FIX.md` | Label 重复修复详解 |
| `MODEL_FIX.md` | MedGemma 模型名称修复 |
| `VISUALIZATION_FIX.md` | Pyvis 可视化修复 |
| `KG_CONSTRUCTION_LOGIC.md` | 知识图谱构建逻辑 |

### 输出文件

| 文件 | 说明 | 使用优先级 |
|-----|------|----------|
| `output/j66252_knowledge_graph_FIXED.html` | 修复后可视化 | ⭐⭐⭐ 推荐使用 |
| `output/knowledge_schema_FIXED.json` | 修复后JSON | ⭐⭐⭐ 推荐使用 |
| `output/final_graph_triples_*.json` | 远程推理结果 | ⭐⭐⭐ v3.1 输出 |
| `processed_inference_data.json` | ETL 清洗数据 (70 MB) | 🔧 中间文件 |

---

## 开发约束

### 必须遵守的规则

1. **远程推理必须使用 Windows 原生 Python**:
   - ✅ 使用: `remote_runner_windows.py` + PowerShell
   - ❌ 避免: `remote_runner.py` + WSL (GPU 不可用)

2. **路径转换规则**:
   ```
   WSL: /mnt/f/gnosis_project/
   Windows: F:\gnosis_project\ 或 F:/gnosis_project/
   ```

3. **修改 Notebook 时必须备份**:
   ```bash
   cp Gnosis_KG_Builder.ipynb Gnosis_KG_Builder_backup_$(date +%Y%m%d).ipynb
   ```

4. **修改推理脚本后必须重新上传**:
   ```bash
   cat remote_runner_windows.py | ssh Administrator@192.168.31.196 'powershell.exe -Command "$input | Out-File -FilePath F:\gnosis_project\remote_runner_windows.py -Encoding UTF8"'
   ```

5. **使用修复后的文件**:
   - ✅ 使用: `*_FIXED.html` 和 `*_FIXED.json`
   - ❌ 避免: 原始的 `*.html` 和 `*.json`（有 label 重复问题）

### 数据依赖

#### 本地环境
- **必需**: 原始数据库 (`/home/oala/Medgemma_Again/nightingale/shi/db_normalized/`)
- **输出**: `processed_inference_data.json` (70 MB, 3,061 患者)

#### 远程环境
- **必需**: Windows Python 3.12
- **必需**: PyTorch (CUDA 支持)
- **必需**: vLLM 0.12.0+
- **必需**: Qwen2.5-32B-Instruct-AWQ 模型 (~18 GB)
- **必需**: NVIDIA GPU (推荐 >40GB 显存)

---

## 常见任务

### 检查远程环境状态

```bash
# 一键验证所有组件
ssh Administrator@192.168.31.196 'powershell.exe -Command "
Write-Host \"Python:\"; python --version;
Write-Host \"`nGPU:\"; nvidia-smi --query-gpu=name,memory.total --format=csv;
Write-Host \"`nvLLM:\"; python -c \"import vllm; print(vllm.__version__)\";
Write-Host \"`nCUDA:\"; python -c \"import torch; print(torch.cuda.is_available())\"
"'
```

### 调整推理参数

编辑 `remote_runner_windows.py`:

```python
# GPU 内存利用率 (0.7-0.9)
VLLM_CONFIG = {
    "gpu_memory_utilization": 0.9,  # 降低可减少 OOM 风险
    "max_model_len": 8192,
    ...
}

# 批次大小 (8-32)
batch_size = 16  # 降低可减少显存占用

# 温度 (0.0-1.0)
SAMPLING_PARAMS = {
    "temperature": 0.1,  # 越低越保守
    ...
}
```

### 停止推理进程

```bash
# 查找进程
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Process python"'

# 停止所有 Python 进程
ssh Administrator@192.168.31.196 'powershell.exe -Command "Stop-Process -Name python -Force"'
```

### 重新安装 vLLM (清华源)

```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install vllm torch transformers accelerate -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn"'
```

### 查看可视化

```bash
# 方式1: 直接在浏览器打开
file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph_FIXED.html

# 方式2: 启动HTTP服务器
cd output
python3 -m http.server 8080
# 访问: http://localhost:8080/j66252_knowledge_graph_FIXED.html
```

---

## 故障排查

### 问题1: WSL2 无法访问 GPU

**症状**: `libcuda.so.1: cannot open shared object file`

**根因**: WSL2 CUDA 驱动问题（已知 Windows 11 bug）

**解决**: 使用 Windows 原生 Python 环境
```bash
# 运行 Windows 版本推理脚本
bash auto_verify_and_launch.sh
```

---

### 问题2: PyTorch CUDA 不可用

**症状**: `torch.cuda.is_available()` 返回 `False`

**解决**:
```bash
# 重新安装 CUDA 版本的 PyTorch
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121 -i https://pypi.tuna.tsinghua.edu.cn/simple"'
```

---

### 问题3: vLLM 导入失败

**症状**: `ModuleNotFoundError: No module named 'vllm'`

**解决**:
```bash
# 使用清华源重新安装
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install vllm -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn"'
```

---

### 问题4: GPU 内存不足

**症状**: `OutOfMemoryError` 或 `CUDA out of memory`

**解决**:
1. 降低 GPU 利用率 (`gpu_memory_utilization: 0.9 → 0.7`)
2. 减小批次大小 (`batch_size: 16 → 8`)
3. 限制上下文长度 (`max_model_len: 8192 → 4096`)

---

### 问题5: 推理速度慢

**预期性能**:
- 单批次 (16 患者): 30-60 秒
- 总时长 (3,061 患者): 2-4 小时

**优化**:
- 增大批次 (`batch_size: 16 → 32`, 需要更多显存)
- 使用更激进的量化 (AWQ → GPTQ)
- 减少最大生成 tokens (`max_tokens: 2048 → 1024`)

---

### 问题6: 模型下载失败

**解决**:
```bash
# 方式 A: 使用 ModelScope (国内镜像, 更快)
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 fast_download_modelscope.py"'

# 方式 B: 使用 HuggingFace (可能需要魔法)
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 download_model_f.py"'
```

---

### 问题7: 节点 label 重复 (v1.1 已修复)

**症状**: 162个节点中159个 label 重复

**验证**:
```bash
python3 test_label_fix.py
```

**修复**:
```bash
python3 fix_existing_json.py
python3 generate_html_from_json.py
```

---

## 技术栈

| 组件 | 技术 | 版本 |
|------|------|------|
| 图结构 | NetworkX | 3.0+ |
| 可视化 | vis.js (通过Pyvis) | 9.1.2 |
| LLM (单机) | MedGemma | 27B |
| LLM (分布式) | Qwen2.5-Instruct-AWQ | 32B |
| 推理引擎 | vLLM | 0.12.0+ |
| 数据处理 | Pandas | 2.0+ |
| Notebook | Jupyter | 最新 |
| 远程服务器 | Windows Server 2022 | - |
| GPU | NVIDIA RTX 5880 Ada | 49GB |
| CUDA | NVIDIA CUDA Toolkit | 12.8 |

---

## 预期统计数据

### v1.1 单患者图谱
- **节点**: 150-170个 (费用117, 概念27, 手术15)
- **边**: 40-50条 (POSSIBLE_MATCH 95, USES 42)
- **唯一 label**: >80%

### v3.1 批量推理
- **患者数**: 3,061
- **总字符数**: 21,171,976 (平均 6,916/患者)
- **预期三元组**: 30,000-50,000 条
- **输出文件**: 100-200 MB JSON
- **推理时间**: 2-4 小时 (RTX 5880, batch_size=16)

---

## Claude Code 操作注意事项

### 修改代码时

1. **单机图谱构建**: 修改 `Gnosis_KG_Builder.ipynb`
2. **分布式推理**: 修改 `remote_runner_windows.py` 并重新上传
3. **测试修改**: 先在本地测试，再上传远程

### 调试时

#### 本地调试
```bash
# 验证 label 唯一性
python3 test_label_fix.py

# 查看节点
python3 -c "import networkx as nx; import json; kg=json.load(open('output/knowledge_schema_FIXED.json')); print(f'节点: {len(kg[\"nodes\"])}')"
```

#### 远程调试
```bash
# 查看实时日志
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 50 -Wait"'

# 检查 GPU 状态
ssh Administrator@192.168.31.196 'powershell.exe -Command "nvidia-smi"'

# 检查进程
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Process python"'
```

### 生成新功能时

- 遵循现有的类方法命名约定（snake_case）
- 添加类型注解
- 添加中文文档字符串
- 保持与 NetworkX API 的一致性
- 考虑分布式架构的兼容性

---

## 快速命令索引

### 环境验证
```bash
bash auto_verify_and_launch.sh
```

### 启动推理
```bash
bash start_inference.sh
```

### 监控进度
```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 30 -Wait"'
```

### 下载结果
```bash
scp Administrator@192.168.31.196:F:/gnosis_project/output/final_graph_triples_*.json ./output/
```

### 单机图谱
```bash
jupyter notebook Gnosis_KG_Builder.ipynb
```

### 修复 label
```bash
python3 fix_existing_json.py && python3 generate_html_from_json.py
```

---

**文档版本**: v3.1
**最后更新**: 2025-12-19
**维护者**: Claude Code
**下一步**: 等待远程推理完成，构建大规模知识图谱
