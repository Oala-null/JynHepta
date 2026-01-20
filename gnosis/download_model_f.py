#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
远程服务器 F 盘模型下载脚本
下载 Qwen2.5-32B-Instruct-AWQ 到 F 盘
"""

import os
from huggingface_hub import snapshot_download

# 设置镜像站点
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

# 目标路径（F 盘）
MODEL_NAME = "Qwen/Qwen2.5-32B-Instruct-AWQ"
LOCAL_DIR = "/mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ"

print("=" * 60)
print(f"🚀 开始下载模型: {MODEL_NAME}")
print(f"📁 目标路径: {LOCAL_DIR}")
print(f"🌐 使用镜像: {os.environ['HF_ENDPOINT']}")
print("=" * 60)

try:
    snapshot_download(
        repo_id=MODEL_NAME,
        local_dir=LOCAL_DIR,
        local_dir_use_symlinks=False,
        resume_download=True
    )
    print("\n✅ 模型下载完成！")
    print(f"📍 模型位置: {LOCAL_DIR}")
except Exception as e:
    print(f"\n❌ 下载失败: {e}")
    raise
