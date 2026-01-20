# Fee表项目分组修复 - 2025-11-20

## 问题描述

用户发现在显示fee表数据时，系统忽略了数值为负数的条目（退费记录），导致：
1. **负数条目被跳过**：退费记录未被统计
2. **重复项目未合并**：同名项目（medins_list_name）应该按加和显示，而不是多条记录
3. **科室字段不正确**：应使用`acord_dept_name`（执行科室），而非`bilg_dept_name`（开单科室）
4. **条目数量不准确**：应显示原始条目数（包含负数），而非合并后的数量

## 数据示例

### 原始数据 (J40485患者)

```
消费项目                  | 金额    | 数量   | 说明
住院诊疗费                | 50.00   | 1.0    | 首次收费
住院诊疗费                | -50.00  | -1.0   | 退费
住院诊疗费                | 25.00   | 0.5    | 调整后收费
三级C等床位费（58元/日）    | 58.00   | 1.0    | 首次收费
三级C等床位费（58元/日）    | -58.00  | -1.0   | 退费
三级C等床位费（58元/日）    | 29.00   | 0.5    | 调整后收费
```

**总条目数**: 22条（包含4条负数记录）

### 修复前的输出

- **显示条目数**: 18条（跳过了负数）
- **住院诊疗费**: 显示为2条独立记录（50.00 + 25.00）
- **总金额**: ¥11369.98（仅正数之和）
- **科室**: 使用bilg_dept_name（开单科室）

### 修复后的输出

- **原始条目数 (raw_count)**: 22条
- **显示条目数 (total_count)**: 13项（合并后）
- **住院诊疗费**: 1条合并记录，净额¥25.00（50.00 - 50.00 + 25.00）
- **三级C等床位费**: 1条合并记录，净额¥29.00（58.00 - 58.00 + 29.00）
- **局部浸润麻醉**: 净额¥0.00，跳过显示（完全退费）
- **总金额**: ¥11191.98（所有记录加和，包含负数）
- **科室**: 使用acord_dept_name（执行科室）

## 修复方案

### 1. 修改 `jynhepta_assembler.py`

#### 1.1 添加科室映射加载方法

```python
def _load_fee_department_mapping(self, patient_data: Dict[str, Any]) -> Dict[str, str]:
    """
    从原始fee表加载 medins_list_name -> acord_dept_name 的映射
    """
    import csv
    from pathlib import Path

    dept_map = {}
    patient_id = patient_data.get("basic_info", {}).get("住院号", "")
    raw_fee_path = Path(f"/home/oala/Medgemma_Again/nightingale/shi/db_normalized/{patient_id}/_fee_raw_subset.csv")

    with open(raw_fee_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            medins_list_name = row.get('medins_list_name', '').strip()
            acord_dept_name = row.get('acord_dept_name', '').strip()
            if medins_list_name and acord_dept_name:
                if medins_list_name not in dept_map:
                    dept_map[medins_list_name] = acord_dept_name

    return dept_map
```

#### 1.2 修改 `_assemble_consumption_timeline()` 方法

**核心改动**:

1. **按消费项目分组**：使用字典`grouped_events`存储同名项目
2. **累加金额和数量**：包含负数退费记录
3. **记录原始条目数**：`total_raw_count = len(consumption_events)`
4. **使用acord_dept_name**：通过`fee_dept_map`获取执行科室
5. **过滤净额为0的项目**：完全退费的项目不显示

```python
# 按消费项目分组，计算加和
grouped_events = {}
total_raw_count = len(consumption_events)  # 原始条目数（包含负数）

for idx, event in enumerate(consumption_events):
    event_name = event.get("消费项目", "未命名项目")
    amount = float(event.get("金额", 0))

    # 🔥 优先使用原始fee表的acord_dept_name（执行科室）
    department = fee_dept_map.get(event_name, event.get("开单科室", ""))

    if event_name not in grouped_events:
        grouped_events[event_name] = {
            "event_name": event_name,
            "total_amount": 0.0,
            "total_quantity": 0.0,
            "department": department,
            "item_count": 0
        }

    # 累加金额和数量（包含负数）
    grouped_events[event_name]["total_amount"] += amount
    grouped_events[event_name]["total_quantity"] += quantity
    grouped_events[event_name]["item_count"] += 1
```

### 2. JSON输出格式更新

```json
{
  "consumption_timeline": {
    "events": [
      {
        "event_id": "E0001",
        "event_name": "住院诊疗费",
        "amount": 25.00,
        "department": "甲状腺乳腺科病房",
        "raw_item_count": 3
      }
    ],
    "total_count": 13,
    "raw_count": 22,
    "total_amount": 11191.98
  }
}
```

**新增字段**:
- `raw_count`: 原始条目数（包含负数）
- `raw_item_count`: 每个事件的原始记录数

## 验证结果

### J40485患者数据验证

```
=== 关键项目验证 ===

住院诊疗费:
  原始记录: 3条 [50.00, -50.00, 25.00]
  加和: ¥25.00 ✓

三级C等床位费（58元/日）:
  原始记录: 3条 [58.00, -58.00, 29.00]
  加和: ¥29.00 ✓

二级护理:
  原始记录: 3条 [45.00, -45.00, 22.50]
  加和: ¥22.50 ✓

局部浸润麻醉:
  原始记录: 2条 [25.00, -25.00]
  加和: ¥0.00 (跳过显示) ✓

=== 汇总 ===
原始条目数: 22条
合并后显示: 13项
总金额: ¥11191.98 ✓
科室字段: acord_dept_name ✓
```

## 前端显示建议

在`JynHepta_Viewer.html`的Auditor视图中，可以显示：

```
📊 消费时间树总览
• 原始记录数: 22条（包含4条退费）
• 合并后显示: 13项
• 总金额: ¥11,191.98
```

表格中可以添加"原始条目数"列，显示每个项目的合并情况：

```
| 消费项目           | 原始条目数 | 净金额   | 科室           |
|-------------------|----------|---------|---------------|
| 住院诊疗费         | 3        | ¥25.00  | 甲状腺乳腺科病房 |
| 三级C等床位费      | 3        | ¥29.00  | 甲状腺乳腺科病房 |
```

## 关键文件

| 文件 | 修改内容 |
|------|---------|
| `backend/jynhepta/jynhepta_assembler.py` | 添加`_load_fee_department_mapping()`方法<br>修改`_assemble_consumption_timeline()`逻辑 |
| `output/JynHepta_Analysis_J40485_*.json` | 新增`raw_count`字段<br>新增`raw_item_count`字段 |

## 测试命令

```bash
# 重新生成J40485分析
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J40485 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

# 验证JSON输出
python3 << 'EOF'
import json
json_file = '/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_20251120_180454.json'
with open(json_file, 'r') as f:
    data = json.load(f)
timeline = data['consumption_timeline']
print(f"原始条目数: {timeline['raw_count']}")
print(f"合并后条目数: {timeline['total_count']}")
print(f"总金额: ¥{timeline['total_amount']:.2f}")
EOF
```

## 影响范围

- ✅ **Auditor视图**: 显示正确的合并数据和原始条目数
- ✅ **总金额计算**: 包含退费，显示真实净额
- ✅ **科室字段**: 使用执行科室（acord_dept_name）
- ⚠️ **event_map**: 不受影响（event_map仍按原逻辑构建）

## 最后更新

- **日期**: 2025-11-20
- **修复者**: Claude Code
- **验证状态**: ✅ 通过
- **生成的测试文件**: `JynHepta_Analysis_J40485_20251120_180454.json`
