#!/bin/bash
# CUDA Toolkit 清华镜像安装脚本

echo "=========================================="
echo "CUDA Toolkit 12.8 安装（清华镜像）"
echo "=========================================="

echo ""
echo "[1/5] 配置清华 CUDA 镜像源..."
ssh Administrator@192.168.31.196 'wsl sudo bash -c "
echo '\''deb https://mirrors.tuna.tsinghua.edu.cn/nvidia-cuda/wsl-ubuntu/x86_64/ /'\'' > /etc/apt/sources.list.d/cuda.list
"'

echo ""
echo "[2/5] 导入 GPG 密钥..."
ssh Administrator@192.168.31.196 'wsl bash -c "wget -qO - https://mirrors.tuna.tsinghua.edu.cn/nvidia-cuda/wsl-ubuntu/x86_64/3bf863cc.pub | sudo apt-key add -"'

echo ""
echo "[3/5] 更新软件源..."
ssh Administrator@192.168.31.196 'wsl sudo apt-get update'

echo ""
echo "[4/5] 搜索可用的 CUDA 包..."
ssh Administrator@192.168.31.196 'wsl apt-cache search cuda-toolkit | head -10'

echo ""
echo "[5/5] 安装 CUDA Toolkit 12.8..."
ssh Administrator@192.168.31.196 'wsl sudo apt-get install -y cuda-toolkit-12-8'

echo ""
echo "=========================================="
echo "安装完成，验证..."
echo "=========================================="

echo ""
echo "检查 nvcc..."
ssh Administrator@192.168.31.196 'wsl bash -c "export PATH=/usr/local/cuda-12.8/bin:\$PATH && nvcc --version"'

echo ""
echo "检查 nvidia-smi..."
ssh Administrator@192.168.31.196 'wsl bash -c "export PATH=/usr/local/cuda-12.8/bin:\$PATH && nvidia-smi"'

echo "=========================================="
