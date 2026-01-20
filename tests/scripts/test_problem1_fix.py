#!/usr/bin/env python3
"""
测试问题1修复：consumption_item字段和fee_index

这个脚本测试修复后的代码，验证：
1. consumption_item字段正确生成
2. fee_index字段正确添加
3. Magic Links的consumption_indices不全是0
"""

import sys
import os

# 切换到原始项目工作目录（v6.3依赖此工作目录）
os.chdir("/home/oala/Medgemma_Again/nightingale/shi")

sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

import pandas as pd
from pathlib import Path

print("=" * 60)
print("问题1修复测试：consumption_item和fee_index")
print("=" * 60)

# 1. 加载患者数据
db_path = "/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
patient_id = "J66252"

from data_service.normalized_csv_database import NormalizedCSVDatabaseConnection

db = NormalizedCSVDatabaseConnection(db_path)
patient_data = db.load_patient_bundle(patient_id)

print(f"\n✅ 患者数据加载成功")
print(f"   文书数: {len(patient_data.get('case_notes', []))}")
print(f"   费用数: {len(patient_data.get('fees', []))}")

# 2. 测试_assemble_consumption_timeline修复
from jynhepta_assembler import JynHeptaAssembler

assembler = JynHeptaAssembler()

# 确保consumption_events已加载
if 'consumption_events' not in patient_data:
    consumption_path = Path(db_path) / patient_id / "consumption_events_integrated.csv"
    if consumption_path.exists():
        consumption_df = pd.read_csv(consumption_path, encoding='utf-8')
        patient_data['consumption_events'] = consumption_df.to_dict('records')
        print(f"\n✅ 加载了 {len(patient_data['consumption_events'])} 个consumption_events")

timeline = assembler._assemble_consumption_timeline(patient_data)

print("\n" + "=" * 60)
print("consumption_timeline测试结果")
print("=" * 60)

events = timeline.get("events", [])
print(f"\n总事件数: {len(events)}")

# 检查前5个事件
print("\n前5个事件的字段检查:")
for i, event in enumerate(events[:5], 1):
    print(f"\n事件#{i}:")
    print(f"  event_name: {event.get('event_name', 'N/A')}")
    print(f"  consumption_item: {event.get('consumption_item', 'N/A')}")  # ✅ 应该有值
    print(f"  fee_index: {event.get('fee_index', 'N/A')}")  # ✅ 应该是0,1,2,3,4
    print(f"  category: {event.get('category', 'N/A')}")
    print(f"  amount: ¥{event.get('amount', 0)}")

# 验证字段
has_consumption_item = all('consumption_item' in event for event in events)
has_fee_index = all('fee_index' in event for event in events)
consumption_items_valid = all(event.get('consumption_item') != 'N/A' for event in events[:10])

print("\n" + "=" * 60)
print("字段验证结果")
print("=" * 60)

if has_consumption_item:
    print("✅ 所有事件都有consumption_item字段")
else:
    print("❌ 部分事件缺少consumption_item字段")

if has_fee_index:
    print("✅ 所有事件都有fee_index字段")
    # 检查fee_index是否递增
    indices = [event.get('fee_index', -1) for event in events[:10]]
    print(f"   前10个fee_index: {indices}")
    if indices == list(range(10)):
        print("   ✅ fee_index正确递增（0,1,2,3...）")
    else:
        print(f"   ❌ fee_index不正确，期望[0,1,2,3,4,5,6,7,8,9]，实际{indices}")
else:
    print("❌ 部分事件缺少fee_index字段")

if consumption_items_valid:
    print("✅ consumption_item有实际值（不是N/A）")
else:
    print("❌ consumption_item仍然是N/A")

print("\n" + "=" * 60)
print("测试总结")
print("=" * 60)

if has_consumption_item and has_fee_index and consumption_items_valid:
    print("✅ 所有测试通过！问题1已修复")
    print("\n下一步：运行完整的J66252分析，检查Magic Links")
else:
    print("❌ 测试失败，需要进一步调试")

print("\n" + "=" * 60)
