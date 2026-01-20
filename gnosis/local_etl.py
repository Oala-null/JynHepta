#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JynHepta v3.1 本地 ETL 数据清洗模块
功能：
1. 解析临床指南构建 System Prompt
2. 筛选有效患者（从费用数据）
3. 聚合文书内容
4. 构造推理 Prompt
"""

import pandas as pd
import json
from pathlib import Path
from typing import Set, Dict, List

# 文件路径配置
DATA_DIR = Path("./data")
GUIDELINE_FILE = DATA_DIR / "甲状腺癌治疗指南.xlsx"
FEE_FILE = DATA_DIR / "shi_fee.csv"
NOTE_FILES = [
    DATA_DIR / "医保竞赛用数据_文书1.csv",
    DATA_DIR / "医保竞赛用数据_文书2.csv",
    DATA_DIR / "医保竞赛用数据_文书3.csv",
    DATA_DIR / "医保竞赛用数据_文书4.csv",
    DATA_DIR / "医保竞赛用数据_文书5.csv"
]
OUTPUT_FILE = Path("./processed_inference_data.json")

def extract_guideline_context() -> str:
    """
    解析临床指南文件，提取标准术语作为 System Prompt 上下文
    """
    print("🔍 [1/4] 解析临床指南...")
    try:
        # 读取 Excel 文件
        df = pd.read_excel(GUIDELINE_FILE, sheet_name=0)

        # 将所有内容合并为一段文本
        guideline_texts = []
        for col in df.columns:
            col_data = df[col].dropna().astype(str).tolist()
            guideline_texts.extend(col_data)

        guideline_context = " ".join(guideline_texts)
        print(f"   ✅ 指南文本长度: {len(guideline_context)} 字符")
        return guideline_context
    except Exception as e:
        print(f"   ⚠️  无法读取指南文件，使用默认上下文: {e}")
        return "甲状腺癌治疗涉及手术、放疗、化疗等多种手段，需要规范化管理。"

def extract_valid_patient_ids() -> Set[str]:
    """
    从费用数据中提取有效患者住院号
    清洗规则：bah 列格式为 "Pre-123456"，提取 "-" 后的数字部分
    """
    print("🔍 [2/4] 筛选有效患者...")
    try:
        df = pd.read_csv(FEE_FILE, encoding='utf-8')

        # 清洗 bah 列
        valid_ids = set()
        for val in df['bah'].dropna().unique():
            if '-' in str(val):
                patient_id = str(val).split('-')[-1].strip()
                valid_ids.add(patient_id)

        print(f"   ✅ 有效患者数: {len(valid_ids)}")
        return valid_ids
    except Exception as e:
        print(f"   ❌ 读取费用文件失败: {e}")
        raise

def aggregate_patient_notes(valid_patient_ids: Set[str]) -> Dict[str, str]:
    """
    聚合文书内容
    规则：
    - 文书 CSV 使用逗号分隔，但内容中也可能有逗号
    - 第一列为住院号，后续列合并为文本内容
    - 仅保留住院号在 valid_patient_ids 中的记录
    - 同一住院号的所有文书合并为一段长文本
    """
    print("🔍 [3/4] 聚合患者文书...")
    patient_notes = {}

    for note_file in NOTE_FILES:
        if not note_file.exists():
            print(f"   ⚠️  文件不存在，跳过: {note_file.name}")
            continue

        try:
            # 逐行读取，手动解析
            with open(note_file, 'r', encoding='utf-8', errors='ignore') as f:
                line_count = 0
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    # 分割第一列（住院号）和其余内容
                    parts = line.split(',', 1)
                    if len(parts) < 2:
                        continue

                    patient_id = parts[0].strip()
                    content = parts[1].strip()

                    # 过滤有效患者
                    if patient_id not in valid_patient_ids:
                        continue

                    # 聚合文书
                    if patient_id in patient_notes:
                        patient_notes[patient_id] += " " + content
                    else:
                        patient_notes[patient_id] = content

                    line_count += 1

                print(f"   ✅ 已处理: {note_file.name} ({line_count} 条记录)")

        except Exception as e:
            print(f"   ❌ 处理文件失败 {note_file.name}: {e}")

    print(f"   ✅ 共聚合 {len(patient_notes)} 个患者的文书")
    return patient_notes

def construct_inference_prompts(guideline_context: str, patient_notes: Dict[str, str]) -> List[Dict]:
    """
    构造推理 Prompt
    格式：
    {
      "custom_id": "住院号",
      "text": "System: ...\nUser: ...\nRequirement: ..."
    }
    """
    print("🔍 [4/4] 构造推理 Prompt...")

    system_prompt = f"""你是一个医疗知识图谱构建专家。请基于以下临床指南标准术语：
【指南内容】
{guideline_context[:500]}...（已截断）

你的任务是从病历文本中提取医疗三元组，构建知识图谱。"""

    user_template = """请从以下病历中提取医疗实体和关系，输出三元组列表：

【病历内容】
{notes}

【要求】
1. 提取实体类型：
   - PROCEDURE（手术/操作）：如"甲状腺癌根治术"
   - MATERIAL（耗材/器械）：如"超声刀"、"止血纱布"
   - ACTION（动作）：如"切开"、"缝合"、"止血"
   - DRUG（药物）：如"丙泊酚"
   - ANATOMY（解剖部位）：如"甲状腺左叶"

2. 提取关系类型：
   - USES（使用）：手术使用器械
   - REQUIRES（需要）：手术需要麻醉
   - ACTS_ON（作用于）：药物作用于部位

3. 输出格式为纯 JSON 列表：
[
  {{"head": "实体1", "head_type": "类型", "relation": "关系", "tail": "实体2", "tail_type": "类型"}},
  ...
]

只输出 JSON，不要有其他文字。"""

    inference_data = []
    for patient_id, notes in patient_notes.items():
        # 限制文本长度，避免超过模型上下文
        notes_truncated = notes[:6000] if len(notes) > 6000 else notes

        full_prompt = f"{system_prompt}\n\n{user_template.format(notes=notes_truncated)}"

        inference_data.append({
            "custom_id": patient_id,
            "text": full_prompt
        })

    print(f"   ✅ 已构造 {len(inference_data)} 个推理任务")
    return inference_data

def main():
    print("=" * 60)
    print("🚀 JynHepta v3.1 本地 ETL 数据清洗")
    print("=" * 60)

    # Step 1: 解析指南
    guideline_context = extract_guideline_context()

    # Step 2: 筛选有效患者
    valid_patient_ids = extract_valid_patient_ids()

    # Step 3: 聚合文书
    patient_notes = aggregate_patient_notes(valid_patient_ids)

    # Step 4: 构造 Prompt
    inference_data = construct_inference_prompts(guideline_context, patient_notes)

    # 保存输出
    print("\n💾 保存推理数据...")
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(inference_data, f, ensure_ascii=False, indent=2)

    print(f"   ✅ 已保存到: {OUTPUT_FILE}")
    print(f"   📊 数据统计:")
    print(f"      - 患者数: {len(inference_data)}")
    if len(inference_data) > 0:
        print(f"      - 平均文本长度: {sum(len(d['text']) for d in inference_data) / len(inference_data):.0f} 字符")
    else:
        print(f"      ⚠️  未生成任何推理数据")

    print("\n" + "=" * 60)
    print("✅ ETL 完成！可以开始远程推理。")
    print("=" * 60)

if __name__ == "__main__":
    main()
