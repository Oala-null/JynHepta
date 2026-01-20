# Magic Links 四源匹配集成方案

**日期**: 2025-11-25
**目标**: 在每个 Magic Link 上添加四源匹配推理内容 + 反向跳转功能

---

## 📋 需求分析

### 当前 Magic Links 结构
```json
{
  "magic_links": {
    "forward_links": {
      "超声检查": [
        {
          "fee_index": 15,
          "match_score": 0.85,
          "match_type": "semantic"
        }
      ]
    },
    "backward_links": {
      "15": ["超声检查", "术前评估"]
    }
  }
}
```

### 目标 Magic Links 结构（增强版）
```json
{
  "magic_links": {
    "forward_links": {
      "超声检查": [
        {
          "fee_index": 15,
          "match_score": 0.85,
          "match_type": "semantic",

          // 🆕 四源匹配内容
          "four_source_analysis": {
            "source_1_guideline": {
              "推荐等级": "必做项目",
              "指南描述": "术前必须进行超声检查以评估甲状腺结节..."
            },
            "source_2_standard": {
              "标准名称": "甲状腺超声检查",
              "标准费用": 120.00,
              "类别": "检查"
            },
            "source_3_actual": {
              "项目名称": "甲状腺超声检查",
              "实际费用": 120.00,
              "执行时间": "2024-07-02 09:30",
              "执行科室": "超声科"
            },
            "source_4_note_evidence": [
              {
                "content": "甲状腺超声检查显示左叶低回声结节，边界不清...",
                "category": "辅助检查",
                "time": "2024-07-02",
                "note_index": 5
              }
            ],
            "ai_summary": "该超声检查符合指南要求，费用标准合理，文书记录完整。"
          }
        }
      ]
    },

    "backward_links": {
      "15": {
        "entity_refs": ["超声检查", "术前评估"],

        // 🆕 反向跳转信息
        "note_references": [
          {
            "note_index": 5,
            "note_title": "辅助检查记录",
            "excerpt": "甲状腺超声检查显示左叶低回声结节...",
            "highlight_keywords": ["超声检查", "甲状腺"]
          }
        ]
      }
    }
  }
}
```

---

## 🏗️ 实现方案

### 方案选择

由于 RAG v3.7 是**按阶段分析**（13个临床阶段），而 Magic Links 是**按实体匹配**，我们需要一个**轻量级的四源匹配方法**，而不是完整调用 RAG v3.7：

**简化方案**（推荐）:
1. **指南要求**: 从 v3.7 的 `load_thyroid_clinical_guideline_v3_6()` 提取
2. **标准清单**: 从 v3.7 的 `load_thyroid_fee_standard_v3_6()` 提取
3. **实际消费**: 直接从 `consumption_df` 中的 `fee_index` 对应行提取
4. **文书证据**: 使用 v3.7 的 `ClinicalNotesRAGRetriever` 进行检索

---

## 📝 实现步骤

### Step 1: 在后端添加四源匹配函数

**文件**: `backend/jynhepta/magic_links_four_source_enricher.py` (新建)

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Magic Links 四源匹配增强器
==========================

为每个 Magic Link 添加四源匹配分析：
1. 指南要求 (Guideline)
2. 标准清单 (Standard)
3. 实际消费 (Actual Fees)
4. 文书证据 (Note Evidence)
"""

import sys
sys.path.insert(0, "/home/oala/Jyn_Hepta/v3.7_stable")

from configs.guideline_rag_v3_6_prompt import (
    load_thyroid_clinical_guideline_v3_6,
    load_thyroid_fee_standard_v3_6
)
from utils.clinical_notes_rag_retriever import ClinicalNotesRAGRetriever
import pandas as pd
from typing import Dict, List, Any


class MagicLinksFourSourceEnricher:
    """Magic Links 四源匹配增强器"""

    def __init__(self):
        # 加载指南和标准
        self.guideline_steps = load_thyroid_clinical_guideline_v3_6()
        self.standard_fees = load_thyroid_fee_standard_v3_6()

        # 初始化文书检索器
        self.notes_retriever = ClinicalNotesRAGRetriever()

    def enrich_magic_links(
        self,
        magic_links: Dict,
        consumption_df: pd.DataFrame,
        clinical_notes: List[Dict],
        patient_id: str
    ) -> Dict:
        """
        为 Magic Links 添加四源匹配内容

        参数:
            magic_links: 原始 Magic Links 数据
            consumption_df: 消费项目 DataFrame
            clinical_notes: 临床文书列表
            patient_id: 患者ID

        返回:
            增强后的 Magic Links (包含四源分析)
        """
        # 构建文书向量索引
        categorized_notes = self._categorize_notes(clinical_notes)
        self.notes_retriever.build_index(categorized_notes, show_progress=False)

        enriched_links = magic_links.copy()

        # 增强 forward_links
        for entity, matches in enriched_links.get('forward_links', {}).items():
            for match in matches:
                fee_index = match['fee_index']

                # 获取消费项目详情
                fee_row = consumption_df.iloc[fee_index]

                # 构建四源分析
                match['four_source_analysis'] = self._build_four_source_analysis(
                    entity=entity,
                    fee_row=fee_row,
                    fee_index=fee_index
                )

        # 增强 backward_links (添加反向跳转信息)
        for fee_idx, entity_refs in enriched_links.get('backward_links', {}).items():
            fee_index = int(fee_idx)
            fee_row = consumption_df.iloc[fee_index]

            # 添加文书引用
            note_refs = self._find_note_references(
                item_name=str(fee_row.get('项目名称', fee_row.get('消费项目', ''))),
                entities=entity_refs if isinstance(entity_refs, list) else []
            )

            enriched_links['backward_links'][fee_idx] = {
                'entity_refs': entity_refs if isinstance(entity_refs, list) else [],
                'note_references': note_refs
            }

        return enriched_links

    def _build_four_source_analysis(
        self,
        entity: str,
        fee_row: pd.Series,
        fee_index: int
    ) -> Dict[str, Any]:
        """构建四源分析"""

        item_name = str(fee_row.get('项目名称', fee_row.get('消费项目', '')))
        item_category = str(fee_row.get('项目类别', fee_row.get('类别', '')))

        return {
            # Source 1: 指南要求
            "source_1_guideline": self._get_guideline_requirement(entity, item_name),

            # Source 2: 标准清单
            "source_2_standard": self._get_standard_fee(item_name, item_category),

            # Source 3: 实际消费
            "source_3_actual": {
                "项目名称": item_name,
                "实际费用": float(fee_row.get('金额', fee_row.get('费用金额', 0.0))),
                "执行时间": str(fee_row.get('消费时间', fee_row.get('发生时间', ''))),
                "执行科室": str(fee_row.get('科室', '')),
                "数量": float(fee_row.get('数量', 1.0)),
                "单价": float(fee_row.get('单价', 0.0))
            },

            # Source 4: 文书证据
            "source_4_note_evidence": self._retrieve_note_evidence(entity, item_name),

            # AI总结 (简化版，不调用MedGemma)
            "ai_summary": self._generate_simple_summary(entity, item_name, item_category)
        }

    def _get_guideline_requirement(self, entity: str, item_name: str) -> Dict:
        """获取指南要求"""
        # 简化实现：匹配指南中的相关项目
        for stage_steps in self.guideline_steps.values():
            for step in stage_steps:
                # 检查是否匹配
                if entity in step.get('操作', '') or item_name in step.get('操作', ''):
                    return {
                        "推荐等级": step.get('必要性', '未指定'),
                        "指南描述": step.get('操作', ''),
                        "注意事项": step.get('注意事项', '')
                    }

        return {
            "推荐等级": "未在指南中明确提及",
            "指南描述": "",
            "注意事项": ""
        }

    def _get_standard_fee(self, item_name: str, item_category: str) -> Dict:
        """获取标准费用"""
        # 简化实现：匹配标准清单
        for category, items in self.standard_fees.items():
            for item in items:
                if item_name in item.get('名称', '') or item.get('名称', '') in item_name:
                    return {
                        "标准名称": item.get('名称', ''),
                        "标准费用": item.get('费用', 0.0),
                        "类别": category
                    }

        return {
            "标准名称": "未找到标准项目",
            "标准费用": 0.0,
            "类别": item_category
        }

    def _retrieve_note_evidence(self, entity: str, item_name: str) -> List[Dict]:
        """检索文书证据"""
        # 使用 RAG 检索相关文书
        query = f"{entity} {item_name}"
        hits = self.notes_retriever.retrieve(query, top_k=3)

        evidence = []
        for hit in hits:
            evidence.append({
                "content": hit['content'][:200] + "...",  # 截取前200字符
                "category": hit['category'],
                "time": hit.get('time', ''),
                "score": hit['score']
            })

        return evidence

    def _find_note_references(self, item_name: str, entities: List[str]) -> List[Dict]:
        """查找文书引用（用于反向跳转）"""
        query = f"{item_name} {' '.join(entities[:2])}"  # 使用项目名+前2个实体
        hits = self.notes_retriever.retrieve(query, top_k=5)

        references = []
        for i, hit in enumerate(hits):
            references.append({
                "note_index": i,
                "note_title": hit['category'],
                "excerpt": hit['content'][:150] + "...",
                "highlight_keywords": entities[:3],
                "score": hit['score']
            })

        return references

    def _categorize_notes(self, notes: List[Dict]) -> Dict[str, List[Dict]]:
        """将文书分类"""
        categorized = {}
        for note in notes:
            category = note.get('子阶段', note.get('category', '其他'))
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(note)
        return categorized

    def _generate_simple_summary(self, entity: str, item_name: str, category: str) -> str:
        """生成简单总结（不调用MedGemma）"""
        return f"实体'{entity}'匹配到消费项目'{item_name}'（类别：{category}）。"
```

---

### Step 2: 在主流程中调用增强器

**文件**: `backend/jynhepta/guideline_rag_v6_3_jynhepta.py`

在生成 Magic Links 后，调用增强器：

```python
# 在 main() 函数中，生成 Magic Links 之后
if magic_links_data:
    print("\n🔍 增强 Magic Links（添加四源匹配内容）...")

    from magic_links_four_source_enricher import MagicLinksFourSourceEnricher

    enricher = MagicLinksFourSourceEnricher()

    # 增强 Magic Links
    enriched_magic_links = enricher.enrich_magic_links(
        magic_links=magic_links_data,
        consumption_df=consumption_df,
        clinical_notes=clinical_notes_list,  # 需要从文书DataFrame转换
        patient_id=patient_id
    )

    # 替换原有的 magic_links_data
    magic_links_data = enriched_magic_links

    print(f"✅ Magic Links 增强完成")
```

---

### Step 3: 前端显示四源匹配内容

**文件**: `frontend/JynHepta_Viewer.html`

修改 Magic Link 点击事件，显示四源分析模态框：

```javascript
// 修改 showMagicLinkDetails 函数
function showMagicLinkDetails(entity, feeIndex) {
    const match = magicLinksData.forward_links[entity].find(m => m.fee_index === feeIndex);

    if (!match || !match.four_source_analysis) {
        // 回退到原有逻辑
        showBasicDetails(entity, feeIndex);
        return;
    }

    const fourSource = match.four_source_analysis;

    // 构建四源分析HTML
    const modalContent = `
        <div class="four-source-modal">
            <h3>Magic Link 详情：${entity} → 消费项目</h3>

            <!-- Source 1: 指南要求 -->
            <div class="source-section">
                <h4>📖 Source 1: 指南要求</h4>
                <p><strong>推荐等级：</strong>${fourSource.source_1_guideline.推荐等级}</p>
                <p><strong>指南描述：</strong>${fourSource.source_1_guideline.指南描述 || '无'}</p>
            </div>

            <!-- Source 2: 标准清单 -->
            <div class="source-section">
                <h4>📋 Source 2: 标准清单</h4>
                <p><strong>标准名称：</strong>${fourSource.source_2_standard.标准名称}</p>
                <p><strong>标准费用：</strong>¥${fourSource.source_2_standard.标准费用}</p>
                <p><strong>类别：</strong>${fourSource.source_2_standard.类别}</p>
            </div>

            <!-- Source 3: 实际消费 -->
            <div class="source-section">
                <h4>💰 Source 3: 实际消费</h4>
                <p><strong>项目名称：</strong>${fourSource.source_3_actual.项目名称}</p>
                <p><strong>实际费用：</strong>¥${fourSource.source_3_actual.实际费用}</p>
                <p><strong>执行时间：</strong>${fourSource.source_3_actual.执行时间}</p>
                <p><strong>执行科室：</strong>${fourSource.source_3_actual.执行科室}</p>
            </div>

            <!-- Source 4: 文书证据 -->
            <div class="source-section">
                <h4>📝 Source 4: 文书证据</h4>
                ${fourSource.source_4_note_evidence.map(note => `
                    <div class="note-evidence">
                        <p><strong>${note.category}</strong> (${note.time})</p>
                        <p>${note.content}</p>
                    </div>
                `).join('')}
            </div>

            <!-- AI总结 -->
            <div class="ai-summary">
                <h4>🤖 AI总结</h4>
                <p>${fourSource.ai_summary}</p>
            </div>
        </div>
    `;

    // 显示模态框
    showModal(modalContent);
}
```

---

### Step 4: 前端实现反向跳转

**新增函数**: 从消费项目跳转到文书段落

```javascript
function jumpToNoteFromConsumption(feeIndex) {
    const backwardLink = magicLinksData.backward_links[feeIndex];

    if (!backwardLink || !backwardLink.note_references) {
        alert('未找到相关文书引用');
        return;
    }

    // 显示文书引用列表
    const modalContent = `
        <div class="note-references-modal">
            <h3>相关文书段落</h3>
            ${backwardLink.note_references.map((ref, idx) => `
                <div class="note-ref" onclick="highlightNote(${ref.note_index})">
                    <h4>${ref.note_title}</h4>
                    <p>${ref.excerpt}</p>
                    <p class="keywords">关键词: ${ref.highlight_keywords.join(', ')}</p>
                    <button>跳转到此文书</button>
                </div>
            `).join('')}
        </div>
    `;

    showModal(modalContent);
}

function highlightNote(noteIndex) {
    // 关闭模态框
    closeModal();

    // 滚动到对应的文书卡片
    const noteCard = document.querySelectorAll('.note-card')[noteIndex];
    if (noteCard) {
        noteCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
        noteCard.classList.add('highlighted');

        // 3秒后移除高亮
        setTimeout(() => {
            noteCard.classList.remove('highlighted');
        }, 3000);
    }
}
```

---

## 📊 测试计划

### 测试步骤

1. **运行增强后的分析**:
   ```bash
   cd /home/oala/Medgemma_Again/nightingale/shi
   source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

   python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
     --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
     --out /home/oala/ProjectShi_RAG/output
   ```

2. **检查 JSON 输出**:
   - 验证 `forward_links` 中是否包含 `four_source_analysis` 字段
   - 验证 `backward_links` 中是否包含 `note_references` 字段

3. **前端测试**:
   - 打开 `frontend/JynHepta_Viewer.html`
   - 上传生成的 JSON 文件
   - 点击蓝色 Magic Link，查看四源分析模态框
   - 从 Auditor 视图点击消费项目，测试反向跳转

---

## 🎯 预期效果

### 用户体验提升

1. **正向链接**（文书实体 → 消费项目）:
   - 点击蓝色链接后，不仅看到匹配的消费项目
   - 还能看到：指南要求、标准费用、实际费用、相关文书证据
   - 快速了解该消费项目的合理性和完整性

2. **反向链接**（消费项目 → 文书段落）:
   - 在 Auditor 视图中点击消费项目
   - 跳转到临床文书中提到该项目的段落
   - 快速找到文书证据，进行审核验证

---

**最后更新**: 2025-11-25
**状态**: 📝 方案文档完成，等待实施
**维护者**: Claude Code
