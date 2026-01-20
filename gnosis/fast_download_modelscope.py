#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JynHepta v3.1 魔搭 ModelScope 极速下载脚本
使用阿里云 ModelScope 内网高速下载 Qwen2.5-32B-Instruct-AWQ
"""

import os
import shutil
from pathlib import Path

try:
    from modelscope import snapshot_download
    print("✅ ModelScope 导入成功")
except ImportError:
    print("❌ ModelScope 未安装，请运行: pip install modelscope")
    exit(1)

# 配置路径
CACHE_ROOT = "/mnt/f/gnosis_project/models"
STANDARD_PATH = "/mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ"

print("=" * 60)
print("🚀 JynHepta v3.1 ModelScope 极速下载")
print("=" * 60)
print(f"📦 模型: Qwen/Qwen2.5-32B-Instruct-AWQ")
print(f"📁 缓存目录: {CACHE_ROOT}")
print(f"🎯 标准路径: {STANDARD_PATH}")
print("=" * 60)

# 确保目录存在
os.makedirs(CACHE_ROOT, exist_ok=True)

try:
    print("\n🔄 开始下载...")
    print("   ⏳ 预计时间: 10-30 分钟（取决于内网带宽）")

    # 下载模型（ModelScope 会自动利用阿里云内网加速）
    real_path = snapshot_download(
        'Qwen/Qwen2.5-32B-Instruct-AWQ',
        cache_dir=CACHE_ROOT,
        revision='master'
    )

    print(f"\n✅ 下载完成！")
    print(f"   📍 原始路径: {real_path}")

    # 路径标准化（移动到标准位置）
    if real_path != STANDARD_PATH:
        print(f"\n📦 标准化路径...")
        print(f"   从: {real_path}")
        print(f"   到: {STANDARD_PATH}")

        # 如果标准路径已存在，先删除
        if os.path.exists(STANDARD_PATH):
            print(f"   ⚠️  删除旧版本...")
            shutil.rmtree(STANDARD_PATH)

        # 移动到标准路径
        shutil.move(real_path, STANDARD_PATH)
        print(f"   ✅ 路径标准化完成")

    # 验证模型文件
    print(f"\n🔍 验证模型文件...")
    model_files = list(Path(STANDARD_PATH).glob("*"))
    print(f"   📂 文件数量: {len(model_files)}")

    # 显示关键文件
    key_files = ['config.json', 'model.safetensors', 'tokenizer.json']
    for key_file in key_files:
        file_path = Path(STANDARD_PATH) / key_file
        if file_path.exists():
            size_mb = file_path.stat().st_size / (1024**2)
            print(f"   ✅ {key_file}: {size_mb:.1f} MB")
        else:
            # 检查是否有分片文件
            if key_file == 'model.safetensors':
                shards = list(Path(STANDARD_PATH).glob("model-*.safetensors"))
                if shards:
                    total_size = sum(f.stat().st_size for f in shards)
                    print(f"   ✅ model-*.safetensors: {len(shards)} 分片, {total_size/(1024**3):.2f} GB")
                else:
                    print(f"   ⚠️  {key_file}: 未找到")
            else:
                print(f"   ⚠️  {key_file}: 未找到")

    print("\n" + "=" * 60)
    print("🎉 模型下载并验证完成！")
    print(f"📍 模型路径: {STANDARD_PATH}")
    print("✅ 可以开始推理了")
    print("=" * 60)

except Exception as e:
    print(f"\n❌ 下载失败: {e}")
    import traceback
    traceback.print_exc()
    exit(1)
