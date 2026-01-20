# JynHepta v3.1 Windows 原生部署指南

**时间**: 2025-12-19
**方案**: 方案 A - Windows 原生运行
**状态**: 🔄 部署进行中

---

## 📋 问题与解决方案

### 原始问题
- ❌ WSL2 无法访问 NVIDIA GPU
- ❌ vLLM 检测不到 CUDA 驱动
- ❌ `libcuda.so.1: cannot open shared object file`

### 解决方案
- ✅ 使用 Windows 原生 Python 环境
- ✅ 直接访问 GPU（RTX 5880 Ada, 49GB 显存）
- ✅ 路径转换: `/mnt/f/` → `F:/`

---

## 🚀 部署步骤

### 步骤 1: 安装依赖（进行中）

```bash
# 从本地执行
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install vllm torch transformers accelerate -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn"'
```

**预计时间**: 5-10 分钟

**验证安装**:
```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "python -c \"import vllm; print(vllm.__version__)\""'
```

---

### 步骤 2: 验证 GPU 可用性

```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "python -c \"import torch; print('\''CUDA:'\'', torch.cuda.is_available()); print('\''GPU:'\'', torch.cuda.get_device_name(0) if torch.cuda.is_available() else '\''N/A'\'')\""'
```

**预期输出**:
```
CUDA: True
GPU: NVIDIA RTX 5880 Ada Generation
```

---

### 步骤 3: 上传脚本到 Windows

```bash
# 方式 A: 通过 SCP (推荐)
scp remote_runner_windows.py Administrator@192.168.31.196:F:/gnosis_project/

# 方式 B: 通过管道
cat remote_runner_windows.py | ssh Administrator@192.168.31.196 'powershell.exe -Command "$input | Out-File -FilePath F:\gnosis_project\remote_runner_windows.py -Encoding UTF8"'
```

---

### 步骤 4: 验证环境

```bash
# 检查文件是否上传
ssh Administrator@192.168.31.196 'powershell.exe -Command "Test-Path F:\gnosis_project\remote_runner_windows.py"'

# 检查数据文件
ssh Administrator@192.168.31.196 'powershell.exe -Command "Test-Path F:\gnosis_project\data\processed_inference_data.json"'

# 检查模型目录
ssh Administrator@192.168.31.196 'powershell.exe -Command "Test-Path F:\gnosis_project\models\Qwen2.5-32B-Instruct-AWQ"'
```

---

### 步骤 5: 启动推理

#### 方式 A: 前台运行（可见进度）

```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; python remote_runner_windows.py"'
```

**优势**: 实时查看进度，出错立即发现
**缺点**: 不能关闭终端

---

#### 方式 B: 后台运行（推荐）

```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; Start-Process -NoNewWindow -RedirectStandardOutput inference.log -RedirectStandardError inference_error.log python -ArgumentList remote_runner_windows.py"'
```

**优势**: 可关闭终端，推理继续运行
**缺点**: 需要手动查看日志

---

### 步骤 6: 监控进度

#### 查看实时日志

```bash
# 方式 A: 持续监控（类似 tail -f）
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 30 -Wait"'

# 方式 B: 查看最后 50 行
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 50"'
```

#### 检查进程

```bash
# 查看 Python 进程
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Process python -ErrorAction SilentlyContinue"'
```

#### 检查输出文件

```bash
# 列出输出文件
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-ChildItem F:\gnosis_project\output\*.json"'
```

---

### 步骤 7: 下载结果

```bash
# 推理完成后，下载到本地
scp Administrator@192.168.31.196:F:/gnosis_project/output/final_graph_triples_*.json ./output/

# 或使用 cat 查看
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\output\final_graph_triples_*.json"' > ./output/final_graph_triples.json
```

---

## 📊 关键配置对比

| 配置项 | WSL2 版本（失败） | Windows 版本（成功） |
|--------|------------------|---------------------|
| 执行环境 | `wsl bash` | `powershell.exe` |
| Python 路径 | WSL Python | Windows Python 3.12 |
| 数据路径 | `/mnt/f/gnosis_project/` | `F:\gnosis_project\` 或 `F:/gnosis_project/` |
| GPU 访问 | ❌ 不可用 | ✅ 可用 (RTX 5880) |
| CUDA 驱动 | ❌ libcuda.so.1 缺失 | ✅ CUDA 12.8 |
| vLLM 安装 | WSL 虚拟环境 | Windows 全局 |

---

## 📁 文件路径映射

| 用途 | WSL2 路径 | Windows 路径 |
|------|----------|-------------|
| 数据目录 | `/mnt/f/gnosis_project/data/` | `F:\gnosis_project\data\` |
| 模型目录 | `/mnt/f/gnosis_project/models/` | `F:\gnosis_project\models\` |
| 输出目录 | `/mnt/f/gnosis_project/output/` | `F:\gnosis_project\output\` |
| 推理脚本 | `/mnt/f/gnosis_project/remote_runner.py` | `F:\gnosis_project\remote_runner_windows.py` |
| 日志文件 | `/mnt/f/gnosis_project/inference.log` | `F:\gnosis_project\inference.log` |

---

## 🔧 故障排查

### 问题 1: vLLM 安装失败

**症状**: `ModuleNotFoundError: No module named 'vllm'`

**解决**:
```bash
# 重新安装（清华源）
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install vllm -i https://pypi.tuna.tsinghua.edu.cn/simple --trusted-host pypi.tuna.tsinghua.edu.cn"'
```

---

### 问题 2: CUDA 不可用

**症状**: `torch.cuda.is_available()` 返回 `False`

**解决**:
```bash
# 检查 PyTorch CUDA 版本
ssh Administrator@192.168.31.196 'powershell.exe -Command "python -c \"import torch; print(torch.version.cuda)\""'

# 如果为 None，重新安装 CUDA 版本的 PyTorch
ssh Administrator@192.168.31.196 'powershell.exe -Command "pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121"'
```

---

### 问题 3: 模型文件不完整

**症状**: `FileNotFoundError` 或 `模型配置文件不存在`

**检查**:
```bash
# 列出模型文件
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-ChildItem F:\gnosis_project\models\Qwen2.5-32B-Instruct-AWQ"'

# 应该包含:
# - 5 个 .safetensors 文件 (每个 3-4 GB)
# - config.json, tokenizer.json, model.safetensors.index.json
```

**解决**: 重新运行 ModelScope 下载（WSL 中）:
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 fast_download_modelscope.py"'
```

---

### 问题 4: 内存不足

**症状**: `OutOfMemoryError` 或 `CUDA out of memory`

**解决**: 降低 GPU 利用率
```python
# 修改 remote_runner_windows.py
VLLM_CONFIG = {
    ...
    "gpu_memory_utilization": 0.7,  # 从 0.9 降到 0.7
    ...
}
```

或降低批次大小:
```python
# 修改 main() 函数
outputs = batch_inference(llm, prompts, batch_size=8)  # 从 16 降到 8
```

---

## 📈 预期性能

| 指标 | 预期值 |
|------|--------|
| 模型加载时间 | 3-5 分钟 |
| 单批次推理时间 | 30-60 秒 (16 患者) |
| 总推理时间 | 2-4 小时 (3061 患者) |
| GPU 显存占用 | 35-42 GB |
| 输出文件大小 | 100-200 MB |
| 三元组数量 | 30,000-50,000 条 |

---

## ✅ 检查清单

### 部署前检查
- [ ] Windows Python 3.12 已安装
- [ ] vLLM 已安装（清华源）
- [ ] GPU 可用（nvidia-smi 正常）
- [ ] 数据文件已上传 (70 MB)
- [ ] 模型已下载完成 (~18 GB)
- [ ] 推理脚本已上传

### 运行中检查
- [ ] 进程正常运行
- [ ] 日志持续更新
- [ ] GPU 利用率 > 80%
- [ ] 显存占用正常

### 完成后检查
- [ ] 输出文件已生成
- [ ] JSON 格式正确
- [ ] 三元组数量合理
- [ ] 成功率 > 80%

---

## 🎯 快速命令汇总

### 一键验证环境
```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "
Write-Host \"Python:\"; python --version;
Write-Host \"`nGPU:\"; nvidia-smi --query-gpu=name,memory.total --format=csv;
Write-Host \"`nvLLM:\"; python -c \"import vllm; print(vllm.__version__)\";
Write-Host \"`nCUDA:\"; python -c \"import torch; print(torch.cuda.is_available())\"
"'
```

### 一键启动推理
```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; Start-Process -NoNewWindow -RedirectStandardOutput inference.log python -ArgumentList remote_runner_windows.py"'
```

### 一键监控进度
```bash
ssh Administrator@192.168.31.196 'powershell.exe -Command "Get-Content F:\gnosis_project\inference.log -Tail 30 -Wait"'
```

---

**文档版本**: v1.0
**最后更新**: 2025-12-19 17:10
**下一步**: 等待 vLLM 安装完成，然后验证 GPU 并启动推理
