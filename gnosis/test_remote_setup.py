#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试远程环境配置
检查所有依赖和路径是否正确
"""

import sys
import json
from pathlib import Path

print("=" * 60)
print("🔍 远程环境配置检查")
print("=" * 60)

# 1. Python 版本
print(f"\n1️⃣ Python 版本:")
print(f"   {sys.version}")

# 2. 检查依赖
print(f"\n2️⃣ 检查依赖包:")
packages = ['vllm', 'huggingface_hub', 'torch']
for pkg in packages:
    try:
        module = __import__(pkg)
        version = getattr(module, '__version__', 'unknown')
        print(f"   ✅ {pkg}: {version}")
    except ImportError:
        print(f"   ❌ {pkg}: 未安装")

# 3. 检查路径
print(f"\n3️⃣ 检查路径:")
paths = {
    "数据目录": Path("/mnt/f/gnosis_project/data"),
    "输出目录": Path("/mnt/f/gnosis_project/output"),
    "模型目录": Path("/mnt/f/gnosis_project/models"),
    "推理数据": Path("/mnt/f/gnosis_project/data/processed_inference_data.json"),
    "推理脚本": Path("/mnt/f/gnosis_project/remote_runner.py")
}

for name, path in paths.items():
    if path.exists():
        if path.is_file():
            size = path.stat().st_size / (1024**2)
            print(f"   ✅ {name}: {path} ({size:.1f} MB)")
        else:
            print(f"   ✅ {name}: {path}")
    else:
        print(f"   ❌ {name}: {path} (不存在)")

# 4. 数据验证
print(f"\n4️⃣ 数据验证:")
data_file = Path("/mnt/f/gnosis_project/data/processed_inference_data.json")
if data_file.exists():
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"   ✅ 推理任务数: {len(data)}")
        if len(data) > 0:
            print(f"   ✅ 第一个任务患者ID: {data[0]['custom_id']}")
            print(f"   ✅ 第一个任务文本长度: {len(data[0]['text'])} 字符")
    except Exception as e:
        print(f"   ❌ 数据加载失败: {e}")

# 5. GPU 检查
print(f"\n5️⃣ GPU 检查:")
try:
    import torch
    if torch.cuda.is_available():
        print(f"   ✅ CUDA 可用")
        print(f"   ✅ GPU 数量: {torch.cuda.device_count()}")
        for i in range(torch.cuda.device_count()):
            print(f"   ✅ GPU {i}: {torch.cuda.get_device_name(i)}")
            mem = torch.cuda.get_device_properties(i).total_memory / (1024**3)
            print(f"      显存: {mem:.1f} GB")
    else:
        print(f"   ⚠️  CUDA 不可用")
except Exception as e:
    print(f"   ❌ GPU 检查失败: {e}")

print("\n" + "=" * 60)
print("✅ 环境检查完成")
print("=" * 60)
