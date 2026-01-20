# WSL2 CUDA 配置报告

**时间**: 2025-12-19 17:36
**方案**: B1 - WSL2 + CUDA on WSL2
**状态**: 🔄 配置进行中

---

## 📋 问题回顾

### Windows 原生 vLLM 失败原因
```python
ModuleNotFoundError: No module named 'vllm._C'
```

**根本原因**: vLLM 在 Windows 上需要从源码编译 C++ 扩展，pip 安装的二进制包不完整。

**解决方案**: 使用 WSL2 + CUDA on WSL2（Linux 环境，vLLM 官方支持）

---

## ✅ 环境验证

### 1. WSL2 版本
```
WSL 版本: 2.4.12.0
内核版本: 5.15.167.4-1
```
✅ 支持 CUDA

### 2. NVIDIA 驱动
```
Driver Version: 572.83
CUDA Version: 12.8
```
✅ 驱动版本 >= 510.x，支持 CUDA on WSL2

### 3. GPU 硬件
```
GPU: NVIDIA RTX 5880 Ada Generation
显存: 49GB
```
✅ 硬件正常

---

## 🔧 配置步骤

### 步骤 1: 检查现有环境 ✅
- WSL2: ✅ 2.4.12.0
- NVIDIA 驱动: ✅ 572.83
- GPU: ✅ RTX 5880

### 步骤 2: 安装 CUDA Toolkit 🔄
```bash
# 1. 下载并安装 NVIDIA keyring
wget https://developer.download.nvidia.com/compute/cuda/repos/wsl-ubuntu/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb

# 2. 更新软件源
sudo apt-get update

# 3. 安装 CUDA Toolkit 12.8
sudo apt-get install -y cuda-toolkit-12-8
```

**状态**: 🔄 进行中
**预计时间**: 5-10 分钟
**下载大小**: ~3 GB

### 步骤 3: 配置环境变量 ⏸️
```bash
# 添加到 ~/.bashrc
export PATH=/usr/local/cuda-12.8/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/cuda-12.8/lib64:$LD_LIBRARY_PATH
```

### 步骤 4: 验证 CUDA 可用性 ⏸️
```bash
# 测试 nvidia-smi
nvidia-smi

# 测试 PyTorch CUDA
python3 -c "import torch; print('CUDA:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0))"
```

**预期输出**:
```
CUDA: True
GPU: NVIDIA RTX 5880 Ada Generation
```

### 步骤 5: 运行推理 ⏸️
```bash
source /mnt/c/Users/Administrator/gnosis_env/bin/activate
cd /mnt/f/gnosis_project
nohup python3 remote_runner.py > inference.log 2>&1 &
```

---

## 📊 进度追踪

| 步骤 | 状态 | 预计时间 |
|------|------|---------|
| 检查环境 | ✅ 完成 | - |
| 下载 keyring | ✅ 完成 | 10 秒 |
| 更新软件源 | ✅ 完成 | 30 秒 |
| 安装 CUDA Toolkit | 🔄 进行中 | 5-10 分钟 |
| 配置环境变量 | ⏸️ 待执行 | 1 分钟 |
| 验证 GPU | ⏸️ 待执行 | 1 分钟 |
| 启动推理 | ⏸️ 待执行 | - |

---

## 🔍 验证命令

### 检查 CUDA Toolkit 安装进度
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "dpkg -l | grep cuda-toolkit"'
```

### 检查 CUDA 版本
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "nvcc --version"'
```

### 测试 GPU 可见性
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "nvidia-smi"'
```

---

## ⚠️ 已知问题与解决

### 问题 1: PyTorch 版本不匹配
**现状**: WSL2 中 PyTorch 是 2.9.0+cu128
**CUDA Toolkit**: 安装 12.8
**兼容性**: ✅ 匹配

### 问题 2: `/usr/lib/wsl/lib` 不存在
**说明**: 这是正常的，CUDA 库会安装到 `/usr/local/cuda-12.8/`
**解决**: 通过环境变量 `LD_LIBRARY_PATH` 指向

### 问题 3: nvidia-smi 不可用
**原因**: 需要安装 CUDA Toolkit 后才可用
**状态**: 🔄 安装中

---

## 🎯 安装完成后的验证流程

### 1. 配置环境变量
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "
echo '\''export PATH=/usr/local/cuda-12.8/bin:\$PATH'\'' >> ~/.bashrc
echo '\''export LD_LIBRARY_PATH=/usr/local/cuda-12.8/lib64:\$LD_LIBRARY_PATH'\'' >> ~/.bashrc
source ~/.bashrc
"'
```

### 2. 验证 CUDA
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source ~/.bashrc && nvcc --version"'
```

### 3. 验证 GPU
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source ~/.bashrc && nvidia-smi"'
```

### 4. 验证 PyTorch
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && source ~/.bashrc && python3 -c \"import torch; print(torch.cuda.is_available())\""'
```

### 5. 启动推理
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && nohup python3 remote_runner.py > inference.log 2>&1 &"'
```

### 6. 监控进度
```bash
ssh Administrator@192.168.31.196 'wsl tail -f /mnt/f/gnosis_project/inference.log'
```

---

## 🔄 替代方案（如果安装失败）

### 方案 B1-A: 使用 NVIDIA Container Toolkit
```bash
# 在 WSL2 中安装 Docker + NVIDIA Container Toolkit
# 在容器中运行 vLLM
```

### 方案 B1-B: 直接使用 PyTorch CUDA
```bash
# 跳过 vLLM，使用 transformers + PyTorch
# 速度较慢但兼容性好
```

---

## 📈 预期结果

### CUDA Toolkit 安装完成后
```bash
$ nvcc --version
nvcc: NVIDIA (R) Cuda compiler driver
Release 12.8, V12.8.89

$ nvidia-smi
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 572.83                 Driver Version: 572.83         CUDA Version: 12.8     |
```

### PyTorch CUDA 测试
```python
import torch
print(torch.cuda.is_available())  # True
print(torch.cuda.get_device_name(0))  # NVIDIA RTX 5880 Ada Generation
```

---

## 📞 快速检查命令

### 一键检查 CUDA Toolkit 安装状态
```bash
ssh Administrator@192.168.31.196 'wsl bash -c "
echo \"=== CUDA Toolkit ===\"
dpkg -l | grep cuda-toolkit | head -5

echo \"\"
echo \"=== CUDA Compiler ===\"
which nvcc

echo \"\"
echo \"=== nvidia-smi ===\"
which nvidia-smi
"'
```

---

**文档版本**: v1.0
**最后更新**: 2025-12-19 17:40
**下一步**: 等待 CUDA Toolkit 安装完成（5-10 分钟）
