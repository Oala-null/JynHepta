#!/usr/bin/env python3
"""
修复字段名不匹配问题

问题:
- medical_semantic_matcher.py使用 'consumption_index'
- 但实际费用数据使用 'fee_index'
- 导致backward_links的键(consumption_index)与实际数据(fee_index)无法匹配

解决: 统一使用 'fee_index'
"""

import re

file_path = "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/medical_semantic_matcher.py"

# 读取文件
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 备份
import shutil
backup_path = file_path + '.before_field_fix'
shutil.copy(file_path, backup_path)
print(f"已备份到: {backup_path}")

# 替换所有 'consumption_index' 为 'fee_index'
# 但保留变量名 consumption_indices (复数形式)
new_content = content

# 1. 在字典键中的替换
new_content = re.sub(
    r"'consumption_index':\s*int\(idx\)",
    "'fee_index': int(idx)",
    new_content
)

# 2. 在列表推导式中提取键的替换
new_content = re.sub(
    r"\['consumption_index'\]",
    "['fee_index']",
    new_content
)

# 写回文件
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("✅ 字段名修复完成:")
print("   'consumption_index' → 'fee_index' (在匹配结果字典中)")
print("   变量名 consumption_indices 保持不变(代码可读性)")
