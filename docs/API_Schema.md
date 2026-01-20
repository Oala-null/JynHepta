# JynHepta Analysis JSON - API Schema 完整文档

**版本**: 1.0
**更新日期**: 2025-11-14

---

## 概述

JynHepta Analysis JSON 是事件驱动临床路径分析的核心数据格式。本文档定义了完整的数据结构、字段说明和使用约束。

---

## 顶层结构

```json
{
  "project_name": string,
  "project_version": string,
  "patient_id": string,
  "generated_at": string (ISO 8601),
  "overall_summary": OverallSummary,
  "clinical_notes": ClinicalNotesSection,
  "event_map": EventMap
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `project_name` | string | ✅ | 固定值: "JynHepta" |
| `project_version` | string | ✅ | 版本标识,如 "1.0 (Based on RAG v6.3)" |
| `patient_id` | string | ✅ | 患者住院号/病案账户号 |
| `generated_at` | string | ✅ | 生成时间,ISO 8601格式 |
| `overall_summary` | OverallSummary | ✅ | 全局AI推理摘要 |
| `clinical_notes` | ClinicalNotesSection | ✅ | 临床文书集合 |
| `event_map` | EventMap | ✅ | 事件地图(核心数据结构) |

---

## OverallSummary (全局摘要)

```json
{
  "ai_reasoning_text": string
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `ai_reasoning_text` | string | ✅ | 全局综合评估推理,200-300字中文 |

### 示例

```json
{
  "ai_reasoning_text": "患者K03341的临床路径整体符合率为82.5%,已完成152项标准项目,缺失32项,额外项目3项。主要优势在于术前检查完整,手术操作规范。主要不足体现在部分术后随访项目缺失,建议加强长期随访管理,定期复查甲状腺功能和肿瘤标志物。"
}
```

---

## ClinicalNotesSection (临床文书部分)

```json
{
  "all_notes": [ClinicalNote],
  "total_count": integer
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `all_notes` | ClinicalNote[] | ✅ | 所有文书的数组 |
| `total_count` | integer | ✅ | 文书总数 |

---

## ClinicalNote (单个文书)

```json
{
  "note_id": string,
  "subtitle": string,
  "content": string,
  "signature_time": string,
  "author": string,
  "department": string
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `note_id` | string | ✅ | 文书ID,格式: "N001", "N002"... |
| `subtitle` | string | ✅ | 文书名称,用于前端排序 |
| `content` | string | ✅ | 完整文书内容 |
| `signature_time` | string | ❌ | 签名时间 |
| `author` | string | ❌ | 医生姓名 |
| `department` | string | ❌ | 科室名称 |

### subtitle字段约束

**关键作用**: 前端按此字段排序,确保文书按时间顺序展示

**推荐排序**:
1. "入院记录"
2. "病程记录"
3. "手术记录"
4. "出院小结"

### 示例

```json
{
  "note_id": "N001",
  "subtitle": "入院记录",
  "content": "患者,女性,45岁,因"发现甲状腺结节1月余"入院...",
  "signature_time": "2025-10-20 14:30:00",
  "author": "张医生",
  "department": "甲状腺外科"
}
```

---

## EventMap (事件地图 - 核心)

**数据类型**: `Record<string, EventData>`

**说明**: 以事件名称为键,EventData为值的字典

**键(Key)**: 187个标准清单项目名称,如:
- "甲状腺功能测定"
- "甲状腺超声检查"
- "细针穿刺细胞学检查"
- ...

**值(Value)**: EventData对象(四源数据)

---

## EventData (单个事件的四源数据)

```json
{
  "event_name": string,
  "ai_summary": string,
  "source_1_guideline": [GuidelineItem],
  "source_2_standard": StandardItem,
  "source_3_actual_fees": [FeeItem],
  "source_4_note_evidence": [EvidenceItem]
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `event_name` | string | ✅ | 事件名称 |
| `ai_summary` | string | ✅ | AI推理摘要,200-300字 |
| `source_1_guideline` | GuidelineItem[] | ✅ | 指南要求列表(可为空) |
| `source_2_standard` | StandardItem | ✅ | 标准清单匹配结果 |
| `source_3_actual_fees` | FeeItem[] | ✅ | 实际费用列表(可为空) |
| `source_4_note_evidence` | EvidenceItem[] | ✅ | 文书证据列表(可为空) |

---

## GuidelineItem (指南要求)

```json
{
  "id": string,
  "content": string,
  "necessity": string,
  "evidence_level": string,
  "source": string
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `id` | string | ✅ | 要求ID,如 "GD001" |
| `content` | string | ✅ | 指南要求内容 |
| `necessity` | string | ✅ | 必需性: "必须"/"推荐"/"可选" |
| `evidence_level` | string | ✅ | 证据等级: "1A"/"1B"/"2A"/"2B"... |
| `source` | string | ✅ | 指南来源 |

### 示例

```json
{
  "id": "GD001",
  "content": "术前必须进行甲状腺功能测定,评估患者甲状腺功能状态",
  "necessity": "必须",
  "evidence_level": "1A",
  "source": "中国甲状腺癌诊疗指南2022"
}
```

---

## StandardItem (标准清单项)

```json
{
  "item_name": string,
  "necessity": string,
  "category": string,
  "status": string
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `item_name` | string | ✅ | 项目名称 |
| `necessity` | string | ✅ | 必要性等级 |
| `category` | string | ✅ | 项目类别 |
| `status` | string | ✅ | 完成状态 |

### necessity 枚举值

- `"【必做项目】"` - 13个必做项
- `"【推荐项目】"` - 1个推荐项
- `"【可选项目】"` - 173个可选项

### category 枚举值

- `"术前检查"`
- `"手术阶段"`
- `"术后管理"`

### status 枚举值

- `"已完成"` - 患者已完成该项目
- `"缺失"` - 患者未完成该必需/推荐项目
- `"额外项"` - 患者完成了清单外的额外项目

### 示例

```json
{
  "item_name": "甲状腺功能测定",
  "necessity": "【必做项目】",
  "category": "术前检查",
  "status": "已完成"
}
```

---

## FeeItem (费用项目)

```json
{
  "fee_index": string,
  "name": string,
  "amount": number,
  "time": string,
  "quantity": number,
  "unit_price": number
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `fee_index` | string | ✅ | 费用索引,可追溯到原始CSV |
| `name` | string | ✅ | 项目名称 |
| `amount` | number | ✅ | 总金额 |
| `time` | string | ✅ | 费用发生时间 |
| `quantity` | number | ❌ | 数量,默认1 |
| `unit_price` | number | ❌ | 单价 |

### fee_index 格式约束

**关键字段**: 必须包含,确保数据可追溯性

**格式建议**: `FEE_{RowNumber}_{Timestamp}`

**示例**: `"FEE_357_20251020_143000"`

### 示例

```json
{
  "fee_index": "FEE_357_20251020_143000",
  "name": "甲状腺功能五项",
  "amount": 280.00,
  "time": "2025-10-20 14:30:00",
  "quantity": 1,
  "unit_price": 280.00
}
```

---

## EvidenceItem (文书证据)

```json
{
  "content": string,
  "similarity": number,
  "source": string,
  "note_id": string
}
```

### 字段说明

| 字段 | 类型 | 必需 | 说明 |
|-----|------|-----|-----|
| `content` | string | ✅ | 文书片段内容 |
| `similarity` | number | ✅ | 相似度评分,范围 0.0-1.0 |
| `source` | string | ✅ | 来源文书名称 |
| `note_id` | string | ✅ | 来源文书ID |

### similarity 约束

- **范围**: 0.0 - 1.0
- **推荐阈值**: ≥ 0.6 (PubMedBERT相似度)
- **典型值**: 0.6-0.9

### 示例

```json
{
  "content": "完善术前检查,甲状腺功能测定结果示TSH 2.3 mIU/L,FT3 4.8 pmol/L,FT4 15.2 pmol/L,均在正常范围内",
  "similarity": 0.87,
  "source": "术前病程记录",
  "note_id": "N002"
}
```

---

## 完整示例

```json
{
  "project_name": "JynHepta",
  "project_version": "1.0 (Based on RAG v6.3)",
  "patient_id": "K03341",
  "generated_at": "2025-11-14T10:30:15.123456",

  "overall_summary": {
    "ai_reasoning_text": "患者K03341的临床路径整体符合率为82.5%,已完成152项标准项目,缺失32项。主要优势在于术前检查完整,手术操作规范。建议加强术后随访管理。"
  },

  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N001",
        "subtitle": "入院记录",
        "content": "患者,女性,45岁,因"发现甲状腺结节1月余"入院...",
        "signature_time": "2025-10-20 14:30:00",
        "author": "张医生",
        "department": "甲状腺外科"
      },
      {
        "note_id": "N002",
        "subtitle": "术前病程记录",
        "content": "完善术前检查,甲状腺功能测定结果示...",
        "signature_time": "2025-10-21 09:15:00",
        "author": "李医生",
        "department": "甲状腺外科"
      }
    ],
    "total_count": 2
  },

  "event_map": {
    "甲状腺功能测定": {
      "event_name": "甲状腺功能测定",
      "ai_summary": "该患者术前已完成甲状腺功能测定,结果显示TSH、FT3、FT4均在正常范围内,符合手术指征。指南要求术前必须进行甲状腺功能评估,本次检查完全符合1A级证据要求。费用发生于入院第二天,时间节点合理。文书记录详细,包含具体数值,证据充分。",

      "source_1_guideline": [
        {
          "id": "GD001",
          "content": "术前必须进行甲状腺功能测定,评估患者甲状腺功能状态",
          "necessity": "必须",
          "evidence_level": "1A",
          "source": "中国甲状腺癌诊疗指南2022"
        }
      ],

      "source_2_standard": {
        "item_name": "甲状腺功能测定",
        "necessity": "【必做项目】",
        "category": "术前检查",
        "status": "已完成"
      },

      "source_3_actual_fees": [
        {
          "fee_index": "FEE_357_20251020_143000",
          "name": "甲状腺功能五项",
          "amount": 280.00,
          "time": "2025-10-20 14:30:00",
          "quantity": 1,
          "unit_price": 280.00
        }
      ],

      "source_4_note_evidence": [
        {
          "content": "完善术前检查,甲状腺功能测定结果示TSH 2.3 mIU/L,FT3 4.8 pmol/L,FT4 15.2 pmol/L,均在正常范围内",
          "similarity": 0.87,
          "source": "术前病程记录",
          "note_id": "N002"
        }
      ]
    }
  }
}
```

---

## 数据验证规则

### 必需字段验证

```python
def validate_jynhepta_json(data: dict) -> bool:
    # 顶层必需字段
    required_top = ["project_name", "project_version", "patient_id",
                    "generated_at", "overall_summary", "clinical_notes", "event_map"]
    for field in required_top:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")

    # project_name 必须是 "JynHepta"
    if data["project_name"] != "JynHepta":
        raise ValueError("project_name must be 'JynHepta'")

    # event_map 每个事件必须有四源数据
    for event_name, event_data in data["event_map"].items():
        required_sources = ["source_1_guideline", "source_2_standard",
                           "source_3_actual_fees", "source_4_note_evidence"]
        for source in required_sources:
            if source not in event_data:
                raise ValueError(f"Event {event_name} missing {source}")

    # 费用项必须有 fee_index
    for event_name, event_data in data["event_map"].items():
        for fee in event_data.get("source_3_actual_fees", []):
            if "fee_index" not in fee:
                raise ValueError(f"Fee in {event_name} missing fee_index")

    return True
```

### 数据一致性检查

```python
def check_data_consistency(data: dict):
    # 检查 event_map 的键与 event_name 字段一致
    for key, event_data in data["event_map"].items():
        if key != event_data["event_name"]:
            print(f"Warning: Key {key} != event_name {event_data['event_name']}")

    # 检查 note_id 引用一致性
    note_ids = {note["note_id"] for note in data["clinical_notes"]["all_notes"]}
    for event_name, event_data in data["event_map"].items():
        for evidence in event_data.get("source_4_note_evidence", []):
            if evidence["note_id"] not in note_ids:
                print(f"Warning: Event {event_name} references non-existent note_id {evidence['note_id']}")
```

---

## 扩展性设计

### 添加新数据源 (例如: Source 5 - 影像检查)

**步骤**:

1. **修改EventData结构**:
```json
{
  "event_name": "...",
  "ai_summary": "...",
  "source_1_guideline": [...],
  "source_2_standard": {...},
  "source_3_actual_fees": [...],
  "source_4_note_evidence": [...],
  "source_5_imaging": [ImageItem]  // 新增
}
```

2. **定义ImageItem**:
```json
{
  "exam_type": string,  // 检查类型: "CT"/"MRI"/"超声"
  "exam_time": string,
  "finding": string,    // 检查所见
  "conclusion": string, // 检查结论
  "image_id": string    // 影像ID
}
```

3. **更新前端HTML**:
```html
<div class="source-section">
    <div class="source-title">🔬 Source 5: 影像检查</div>
    <div class="source-content">
        <!-- 渲染 ImageItem 列表 -->
    </div>
</div>
```

---

## 版本控制

### 版本号规则

**格式**: `MAJOR.MINOR (Based on XXX)`

- **MAJOR**: 架构级别变更 (如增加新数据源)
- **MINOR**: 功能级别变更 (如字段增加)
- **Based on XXX**: 标识底层技术栈版本

**示例**:
- `"1.0 (Based on RAG v6.3)"` - 首个稳定版本
- `"1.1 (Based on RAG v6.3)"` - 新增字段
- `"2.0 (Based on RAG v7.0)"` - 七源架构升级

---

## 性能指标

### JSON文件大小估算

**单患者典型大小**:
- 事件数: 100-150个
- 文书数: 10-20个
- 费用项: 300-500条
- **总大小**: 500KB - 2MB (未压缩)

### 前端加载性能

**Magic Links生成**:
- 187个事件名称匹配
- 单个文书(5000字): ~50ms
- 15个文书总计: ~750ms

**建议优化**:
- 文书内容超过10000字时,考虑分页加载
- Magic Links可增加缓存机制

---

## 相关文档

- [用户指南](./User_Guide.md)
- [开发者指南](./Developer_Guide.md)
- [JynHepta README](../README.md)
