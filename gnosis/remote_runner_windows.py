#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JynHepta v3.1 Windows 原生推理执行器
使用 vLLM 批量推理，提取医疗知识图谱三元组
"""

import json
import os
from pathlib import Path
from typing import List, Dict
from datetime import datetime

# 环境检查
try:
    from vllm import LLM, SamplingParams
    print("✅ vLLM 导入成功")
except ImportError as e:
    print(f"❌ vLLM 导入失败: {e}")
    print("请确保已安装: pip install vllm")
    exit(1)

# Windows 路径配置（使用正斜杠或双反斜杠）
DATA_DIR = Path("F:/gnosis_project/data")
OUTPUT_DIR = Path("F:/gnosis_project/output")
MODEL_DIR = Path("F:/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ")

INPUT_FILE = DATA_DIR / "processed_inference_data.json"
OUTPUT_FILE = OUTPUT_DIR / f"final_graph_triples_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

# vLLM 配置（Windows 原生路径）
VLLM_CONFIG = {
    "model": str(MODEL_DIR),  # 自动转换为 Windows 路径
    "quantization": "awq",
    "gpu_memory_utilization": 0.9,  # RTX 5880 48G 显存充足
    "max_model_len": 8192,
    "trust_remote_code": True,
    "dtype": "float16",
    "tensor_parallel_size": 1  # 单卡推理
}

SAMPLING_PARAMS = {
    "temperature": 0.1,
    "top_p": 0.9,
    "max_tokens": 2048,
    "stop": ["</s>", "<|endoftext|>"]
}

def load_inference_data() -> List[Dict]:
    """
    加载推理数据
    """
    print(f"📂 加载推理数据: {INPUT_FILE}")

    if not INPUT_FILE.exists():
        print(f"❌ 数据文件不存在: {INPUT_FILE}")
        exit(1)

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"   ✅ 加载 {len(data)} 个推理任务")
    return data

def initialize_llm():
    """
    初始化 vLLM 模型
    """
    print("=" * 60)
    print("🚀 初始化 vLLM 模型...")
    print(f"📁 模型路径: {VLLM_CONFIG['model']}")
    print(f"🔧 量化方式: {VLLM_CONFIG['quantization']}")
    print(f"💾 GPU 内存利用率: {VLLM_CONFIG['gpu_memory_utilization']}")
    print(f"📏 最大上下文长度: {VLLM_CONFIG['max_model_len']}")
    print("=" * 60)

    # 验证模型路径
    if not MODEL_DIR.exists():
        print(f"❌ 模型目录不存在: {MODEL_DIR}")
        print("请确保模型已下载完成")
        exit(1)

    # 检查关键文件
    config_file = MODEL_DIR / "config.json"
    if not config_file.exists():
        print(f"❌ 模型配置文件不存在: {config_file}")
        print("模型可能未完全下载")
        exit(1)

    try:
        llm = LLM(**VLLM_CONFIG)
        print("✅ 模型初始化成功！")
        return llm
    except Exception as e:
        print(f"❌ 模型初始化失败: {e}")
        import traceback
        traceback.print_exc()
        raise

def batch_inference(llm: LLM, prompts: List[str], batch_size: int = 16) -> List:
    """
    批量推理
    """
    print(f"\n🔄 开始批量推理...")
    print(f"   总任务数: {len(prompts)}")
    print(f"   批次大小: {batch_size}")

    sampling_params = SamplingParams(**SAMPLING_PARAMS)

    all_outputs = []
    total_batches = (len(prompts) + batch_size - 1) // batch_size

    for i in range(0, len(prompts), batch_size):
        batch = prompts[i:i+batch_size]
        batch_num = i // batch_size + 1

        print(f"   处理批次 {batch_num}/{total_batches} ({len(batch)} 个任务)...", end=" ", flush=True)

        try:
            outputs = llm.generate(batch, sampling_params)
            all_outputs.extend(outputs)
            print("✅")
        except Exception as e:
            print(f"❌ 批次 {batch_num} 失败: {e}")
            # 继续处理下一批次
            all_outputs.extend([None] * len(batch))

    print(f"✅ 推理完成！共生成 {len(all_outputs)} 个结果")
    return all_outputs

def parse_json_output(text: str) -> List[Dict]:
    """
    解析 JSON 输出
    """
    try:
        # 尝试查找 JSON 数组
        start_idx = text.find('[')
        end_idx = text.rfind(']') + 1

        if start_idx == -1 or end_idx == 0:
            return []

        json_str = text[start_idx:end_idx]
        return json.loads(json_str)
    except Exception:
        return []

def process_results(inference_data: List[Dict], outputs: List) -> List[Dict]:
    """
    处理推理结果
    """
    print("\n📊 处理推理结果...")

    results = []
    valid_count = 0
    empty_count = 0

    for i, (data_item, output) in enumerate(zip(inference_data, outputs)):
        if output is None:
            empty_count += 1
            continue

        patient_id = data_item['custom_id']
        generated_text = output.outputs[0].text.strip()

        # 解析 JSON
        triples = parse_json_output(generated_text)

        if triples:
            valid_count += 1
            results.append({
                "custom_id": patient_id,
                "triples": triples,
                "triple_count": len(triples),
                "raw_output": generated_text[:500]  # 保留前500字符用于调试
            })
        else:
            empty_count += 1

    print(f"   ✅ 有效结果: {valid_count} 个")
    print(f"   ⚠️  空结果: {empty_count} 个")
    print(f"   📈 成功率: {valid_count / len(inference_data) * 100:.1f}%")

    return results

def save_results(results: List[Dict]):
    """
    保存结果
    """
    print(f"\n💾 保存结果到: {OUTPUT_FILE}")

    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"   ✅ 保存成功！")
    print(f"   📁 输出文件: {OUTPUT_FILE}")

    # 统计信息
    if results:
        total_triples = sum(r['triple_count'] for r in results)
        print(f"\n📊 最终统计:")
        print(f"   - 患者数: {len(results)}")
        print(f"   - 三元组总数: {total_triples}")
        print(f"   - 平均三元组/患者: {total_triples / len(results):.1f}")
    else:
        print("\n⚠️  没有生成任何结果")

def main():
    print("=" * 60)
    print("🚀 JynHepta v3.1 Windows 原生推理执行器")
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    # Step 1: 加载数据
    inference_data = load_inference_data()

    # Step 2: 初始化模型
    llm = initialize_llm()

    # Step 3: 提取 prompts
    prompts = [item['text'] for item in inference_data]

    # Step 4: 批量推理
    outputs = batch_inference(llm, prompts, batch_size=16)

    # Step 5: 处理结果
    results = process_results(inference_data, outputs)

    # Step 6: 保存结果
    save_results(results)

    print("\n" + "=" * 60)
    print("✅ 推理任务完成！")
    print(f"⏰ 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

if __name__ == "__main__":
    main()
