# 双向跳转功能诊断报告

**生成时间**: 2025-12-05
**版本**: JynHepta v3.0.1
**问题**: 使用 `test_bundle_refs_data.json` 无法实现双向跳转

---

## 问题根因分析

### 1. **测试JSON缺少关键字段**

你的测试JSON (`test_bundle_refs_data.json`) **缺少了 `magic_links` 字段**:

```json
"clinical_notes": {
  "all_notes": [
    {
      "note_id": "N001",
      "title": "手术记录",
      "sections": [...],
      // ❌ 缺少 "magic_links" 字段!
    }
  ]
}
```

**前端依赖的数据结构** (JynHepta_Viewer.html:956-978):
```javascript
if (note && note.magic_links && note.magic_links.length > 0) {
    note.magic_links.forEach(link => {
        // 需要 link.entity_text, link.entity_type, link.consumption_indices
    });
}
```

### 2. **后端生成逻辑依赖完整流程**

后端的 `_add_magic_links_to_notes()` 函数 (jynhepta_assembler.py:772-830) 依赖于:
- ✅ `entities`: NER实体提取结果
- ✅ `forward_links`: 实体→消费项目的映射
- ⚠️ `entity.source_stages`: 实体来源的文书阶段

**关键代码** (line 798-801):
```python
for entity in entities:
    source_stages = entity.get('source_stages', [])  # 需要这个字段!
    for stage in source_stages:
        stage_to_entities[stage].append(entity)
```

**问题**: 手动构造的测试JSON很难完整复现这些字段。

---

## 修复方案

### 方案A: 使用后端生成的真实JSON (推荐) ✅

**优点**:
- 保证数据结构100%正确
- 测试真实的数据流
- 无需手动维护复杂字段

**步骤**:
```bash
# 1. 运行真实患者数据生成JSON
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
export TRANSFORMERS_OFFLINE=1 && export HF_DATASETS_OFFLINE=1 && export HF_HUB_OFFLINE=1

python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

# 2. 使用最新生成的JSON
ls -lt /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1
```

**验证JSON包含magic_links**:
```bash
LATEST=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)
python3 -c "
import json
data = json.load(open('$LATEST'))
notes = data.get('clinical_notes', {}).get('all_notes', [])
for note in notes[:3]:
    magic_links = note.get('magic_links', [])
    print(f\"{note.get('title')}: {len(magic_links)} magic links\")
    for link in magic_links[:2]:
        print(f\"  - {link.get('entity_text')} ({link.get('entity_type')})\")
"
```

### 方案B: 使用修复版测试JSON (临时调试用)

我已创建 `test_bundle_refs_data_FIXED.json`,包含了必要的 `magic_links` 字段。

**使用方法**:
```bash
# Windows WSL路径
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html

# 加载: test_bundle_refs_data_FIXED.json
```

---

## 前端修复内容 (已完成) ✅

**文件**: `frontend/JynHepta_Viewer.html`

**修改点**:
1. **createMagicLinks函数** (line 949-1046):
   - 新增 `bundleRefs` 提取逻辑 (line 961-970)
   - 通过 `consumption_indices` 反查 `bundle_refs`
   - 优先调用 `jumpToBundleInView()` (line 1022-1023)

**修复后的逻辑流**:
```
临床医师视图:
  实体文本 (例: "甲状腺癌根治术")
    ↓ 读取 note.magic_links
    ↓ 提取 consumption_indices: [0]
    ↓ 反查 consumption_timeline.events[0].bundle_refs: ["ctx_0"]
    ↓ 点击实体
    ↓ 调用 jumpToBundleInView(["ctx_0"])
    ↓ 切换到消费套餐视图
    ↓ 滚动并高亮 ctx_0 上下文块 ✨
```

---

## 测试验证步骤

### 1. 临床医师视图 → 消费套餐视图

**操作**:
1. 打开前端,加载JSON
2. 进入 🏥 临床医师视图
3. 找到蓝色高亮实体 "甲状腺癌根治术"
4. 悬停查看tooltip: "实体: PROCEDURE, 跳转到: 1个关联上下文块"
5. 点击实体

**预期结果**:
- 自动切换到 📦 消费套餐视图
- 滚动到包含 "甲状腺癌根治术" 的上下文块
- 上下文块出现**黄色高亮动画** (3秒后消失)

### 2. Auditor视图 → 消费套餐视图

**操作**:
1. 进入 📊 Auditor视图
2. 找到消费项目 "甲状腺癌根治术" (蓝色下划线链接)
3. 悬停查看tooltip: "点击跳转到消费套餐视图 (1个关联上下文)"
4. 点击链接

**预期结果**:
- 自动切换到 📦 消费套餐视图
- 滚动到 ctx_0 上下文块
- 上下文块出现**黄色高亮动画** + 边框脉冲

---

## 当前文件状态

| 文件 | 状态 | 说明 |
|------|------|------|
| `frontend/JynHepta_Viewer.html` | ✅ 已修复 | createMagicLinks支持bundle_refs |
| `test_bundle_refs_data.json` | ❌ 缺少字段 | 缺少magic_links |
| `test_bundle_refs_data_FIXED.json` | ✅ 可用 | 包含magic_links |
| `backend/jynhepta_assembler.py` | ✅ 正常 | 已正确生成magic_links |

---

## 后续建议

1. **优先使用方案A**: 使用真实患者数据测试,而非手动JSON
2. **验证后端生成**: 确认最新JSON中 `magic_links` 字段正确
3. **完整测试**: 测试3个跳转路径:
   - 临床医师 → 消费套餐 (实体点击)
   - Auditor → 消费套餐 (bundle_refs点击)
   - Auditor → 临床医师 (entity_refs点击, 已有功能)

---

## 附录: 数据结构参考

### 完整的 magic_links 结构
```json
{
  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N001",
        "title": "手术记录",
        "sections": [...],
        "magic_links": [
          {
            "entity_text": "甲状腺癌根治术",
            "entity_type": "PROCEDURE",
            "frequency": 1,
            "consumption_indices": [0]
          }
        ]
      }
    ]
  },
  "consumption_timeline": {
    "events": [
      {
        "fee_index": 0,
        "consumption_item": "甲状腺癌根治术",
        "entity_refs": ["甲状腺癌根治术"],
        "bundle_refs": ["ctx_0"]
      }
    ]
  },
  "context_bundles": [
    {
      "context_id": "ctx_0",
      "note_title": "手术记录",
      "consumption_bundle": [...]
    }
  ]
}
```

---

**下一步行动**: 使用方案A生成真实JSON并测试双向跳转功能。
