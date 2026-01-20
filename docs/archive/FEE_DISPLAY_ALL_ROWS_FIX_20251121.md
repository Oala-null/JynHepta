# Fee表显示所有原始行修复 - 2025-11-21

## 最终需求

用户要求显示**所有原始行**，包括负数行（退费记录），**不进行分组合并**。

## 修复方案

### 修改文件
`backend/jynhepta/jynhepta_assembler.py` - `_assemble_consumption_timeline()` 方法

### 核心改动

```python
# 🔥 不进行分组，直接展示所有原始行（包括负数）
timeline_events = []
total_amount = 0.0

for idx, event in enumerate(consumption_events):
    event_name = event.get("消费项目", "未命名项目")
    event_time = event.get("费用发生时间", "") or event.get("整合时间", "")
    category = event.get("类别", "其他")
    quantity = float(event.get("数量", 0))
    unit_price = float(event.get("单价", 0))
    amount = float(event.get("金额", 0))

    # 🔥 优先使用原始fee表的acord_dept_name（执行科室）
    department = fee_dept_map.get(event_name, event.get("开单科室", ""))
    doctor = event.get("开单医生", "")
    detail_id = event.get("明细ID", f"DETAIL_{idx+1}")

    # 🔥 保留所有行，包括负数和零金额
    timeline_events.append({
        "event_id": f"E{idx+1:04d}",
        "event_time": str(event_time),
        "event_name": event_name,
        "category": category,
        "quantity": quantity,
        "unit_price": unit_price,
        "amount": round(amount, 2),
        "department": department,
        "doctor": doctor,
        "detail_id": str(detail_id)
    })

    total_amount += amount
```

### 关键特性

1. ✅ **显示所有22行**：不过滤，不跳过
2. ✅ **包含负数金额**：退费记录完整保留
3. ✅ **使用acord_dept_name**：执行科室字段
4. ✅ **保持原始顺序**：按时间排序
5. ✅ **总金额正确**：包含负数加和 = ¥11,191.98

## 验证结果 (J40485患者)

### 完整的22行数据

```
序号  时间                项目名称                      金额        数量    科室
====================================================================================
1   2024-10-16 00:00:00  住院诊疗费                    ¥50.00     1.00   甲状腺乳腺科病房
2   2024-10-16 00:00:00  三级C等床位费（58元/日）         ¥58.00     1.00   甲状腺乳腺科病房
3   2024-10-16 00:00:00  颈部血管超声检查                ¥240.00    1.00   甲状腺乳腺科病房
4   2024-10-16 00:00:00  临床操作彩超引导（术中）           ¥200.00    1.00   甲状腺乳腺科病房
5   2024-10-16 00:00:00  局部浸润麻醉                   ¥25.00     1.00   甲状腺乳腺科病房
6   2024-10-16 00:00:00  甲状腺穿刺活检术                ¥552.00    1.00   甲状腺乳腺科病房
7   2024-10-16 00:00:00  穿刺活检针(德迈特进口)            ¥440.00    1.00   甲状腺乳腺科病房
8   2024-10-16 00:00:00  细针穿刺细胞学检查与诊断           ¥160.00    1.00   甲状腺乳腺科病房
9   2024-10-16 00:00:00  肿瘤消融治疗技术（射频、微波）       ¥1000.00   1.00   甲状腺乳腺科病房
10  2024-10-16 00:00:00  自粘性外科敷料（美敷）            ¥4.18      2.00   甲状腺乳腺科病房
11  2024-10-16 00:00:00  一次性微波消融针                ¥8500.00   1.00   甲状腺乳腺科病房
12  2024-10-16 00:00:00  (集)(基)盐酸利多卡因注射液        ¥13.50     5.00   甲状腺乳腺科病房
13  2024-10-16 00:00:00  (基)0.9%氯化钠注射液(软袋)      ¥2.90      1.00   甲状腺乳腺科病房
14  2024-10-16 00:00:00  (基)0.9%氯化钠注射液(软袋)      ¥2.90      1.00   甲状腺乳腺科病房
15  2024-10-16 00:00:00  住院诊疗费                    ¥-50.00*   -1.00  甲状腺乳腺科病房  ← 退费
16  2024-10-16 00:00:00  住院诊疗费                    ¥25.00     0.50   甲状腺乳腺科病房
17  2024-10-16 00:00:00  二级护理                     ¥45.00     1.00   甲状腺乳腺科病房
18  2024-10-16 00:00:00  三级C等床位费（58元/日）         ¥-58.00*   -1.00  甲状腺乳腺科病房  ← 退费
19  2024-10-16 00:00:00  三级C等床位费（58元/日）         ¥29.00     0.50   甲状腺乳腺科病房
20  2024-10-16 00:00:00  二级护理                     ¥-45.00*   -1.00  甲状腺乳腺科病房  ← 退费
21  2024-10-16 00:00:00  二级护理                     ¥22.50     0.50   甲状腺乳腺科病房
22  2024-10-16 00:00:00  局部浸润麻醉                   ¥-25.00*   -1.00  甲状腺乳腺科病房  ← 退费
====================================================================================
总计: 22行，总金额: ¥11,191.98 (包含4条退费记录)
```

### 数据分析

**退费记录 (4条)**:
- 第15行: 住院诊疗费 退费 ¥-50.00
- 第18行: 三级C等床位费 退费 ¥-58.00
- 第20行: 二级护理 退费 ¥-45.00
- 第22行: 局部浸润麻醉 退费 ¥-25.00

**总金额计算**:
```
正数总和: ¥11,369.98
负数总和: ¥-178.00
净额: ¥11,191.98 ✓
```

## JSON输出格式

```json
{
  "consumption_timeline": {
    "events": [
      {
        "event_id": "E0001",
        "event_time": "2024-10-16 00:00:00",
        "event_name": "住院诊疗费",
        "category": "其他",
        "quantity": 1.0,
        "unit_price": 50.0,
        "amount": 50.0,
        "department": "甲状腺乳腺科病房",
        "doctor": "张云",
        "detail_id": "35435781"
      },
      // ... 第2-14行（正数金额）
      {
        "event_id": "E0015",
        "event_time": "2024-10-16 00:00:00",
        "event_name": "住院诊疗费",
        "category": "其他",
        "quantity": -1.0,
        "unit_price": 50.0,
        "amount": -50.0,  // 负数金额
        "department": "甲状腺乳腺科病房",
        "doctor": "张云",
        "detail_id": "35435795"
      },
      // ... 第16-22行（包含其他3条退费）
    ],
    "total_count": 22,
    "total_amount": 11191.98
  }
}
```

## 前端显示建议

### Auditor视图表格

在 `JynHepta_Viewer.html` 中可以这样显示：

```javascript
// 渲染表格时，对负数金额特殊标记
function renderAmount(amount) {
    if (amount < 0) {
        return `<span style="color: red;">¥${amount.toFixed(2)} (退费)</span>`;
    }
    return `¥${amount.toFixed(2)}`;
}
```

### 总览卡片

```
📊 消费时间树总览
• 总记录数: 22条
• 退费记录: 4条
• 总金额: ¥11,191.98
```

## 对比总结

| 项目 | 修复前 | 第一次修复 | 最终修复 |
|------|--------|----------|---------|
| 显示行数 | 18行（跳过负数） | 13项（合并） | 22行（全部） |
| 负数显示 | ❌ 跳过 | ✅ 计算但合并 | ✅ 完整显示 |
| 数据组织 | 独立行 | 分组合并 | 独立行 |
| 科室字段 | bilg_dept_name | acord_dept_name | acord_dept_name |
| 总金额 | ¥11,369.98 | ¥11,191.98 | ¥11,191.98 |

## 修改历史

1. **2025-11-20 首次修复**: 按medins_list_name分组求和，显示合并后13项
2. **2025-11-21 最终修复**: 显示所有22条原始行，不进行分组

## 测试命令

```bash
# 重新生成分析
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J40485 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

# 查看结果
ls -lt /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_*.json | head -1
```

## 关键文件

| 文件 | 说明 |
|------|------|
| `backend/jynhepta/jynhepta_assembler.py` | 修改了`_assemble_consumption_timeline()`方法 |
| `JynHepta_Analysis_J40485_20251121_093805.json` | 最新生成的JSON文件（22行完整数据） |

## 验证清单

- ✅ 显示所有22行原始数据
- ✅ 包含4条负数退费记录
- ✅ 使用acord_dept_name作为科室列
- ✅ 总金额¥11,191.98正确
- ✅ 不进行任何分组或合并
- ✅ 保持原始时间顺序

---

**最后更新**: 2025-11-21
**状态**: ✅ 完成
**生成的JSON**: `JynHepta_Analysis_J40485_20251121_093805.json`
