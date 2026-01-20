# 关键词驱动的双向链接四源分析系统 - 设计方案

**设计日期**: 2025-11-21
**版本**: v1.0

---

## 📋 需求分析

### 当前问题

1. **粒度不当**: 为每个消费项目（22个）做四源分析 → "用力过猛"
   - 例如：为"住院诊疗费 ¥50"、"住院诊疗费 ¥-50"、"住院诊疗费 ¥25" 各做一次四源分析

2. **缺少关键词提取**: 关键词来自消费表，而非文书
   - 应该从文书中提取临床关键词（如"甲状腺肿瘤消融术"、"局麻"）

3. **缺少双向链接**:
   - 文书 → 消费：无法从文书关键词跳转到相关消费项目
   - 消费 → 文书：无法从消费项目反向查找相关文书描述

### 核心需求

1. **从文书中提取关键词**（临床操作、诊断、治疗）
2. **以关键词为单位做四源分析**（而非消费项目）
3. **双向链接映射**:
   - 文书视图：关键词 → 高亮链接 → 跳转到Auditor视图相关消费
   - Auditor视图：消费项目 → 反向链接 → 跳转回文书关键词

---

## 🏗️ 整体架构

### 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     临床文书 (131行CSV)                      │
│                                                               │
│  "患者5年前体检发现甲状腺结节，现拟行甲状腺肿瘤消融术..."  │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
        ┌─────────────────────┐
        │  关键词提取引擎       │
        │  (NER + 医学词典)    │
        └─────────┬───────────┘
                  │
                  ▼
    ┌─────────────────────────────┐
    │  临床关键词列表 (Entities)   │
    │                              │
    │  1. "甲状腺肿瘤消融术"        │
    │  2. "局部麻醉"               │
    │  3. "甲状腺结节"             │
    │  4. "颈部血管超声检查"        │
    │  5. "穿刺活检"               │
    └───┬────────────┬─────────────┘
        │            │
        │            └────────────────────────┐
        ▼                                     ▼
┌──────────────────┐              ┌──────────────────────┐
│  四源分析引擎     │              │  消费项目映射引擎     │
│                  │              │                      │
│  为每个关键词:    │              │  关键词 → 消费项目    │
│  • 指南要求       │              │  "甲状腺肿瘤消融术"  │
│  • 标准清单       │              │  ├→ 肿瘤消融治疗...  │
│  • 实际费用       │              │  ├→ 一次性微波消融针  │
│  • 文书证据       │              │  └→ 局部浸润麻醉     │
└───┬──────────────┘              └───┬──────────────────┘
    │                                   │
    │                                   │
    └───────────────┬───────────────────┘
                    ▼
        ┌────────────────────────┐
        │   双向链接索引          │
        │                        │
        │  Forward Links:        │
        │  关键词 → [消费项目ID] │
        │                        │
        │  Backward Links:       │
        │  消费项目ID → [关键词] │
        └────────┬───────────────┘
                 │
                 ▼
    ┌────────────────────────────────┐
    │  JynHepta Analysis JSON        │
    │                                │
    │  • clinical_notes (带Magic Link)│
    │  • consumption_timeline         │
    │  • keyword_map (四源分析)       │
    │  • bidirectional_links          │
    └────────────────────────────────┘
```

---

## 🔑 核心模块设计

### 模块1: 关键词提取引擎 (Keyword Extractor)

**输入**: 131行文书CSV
**输出**: 临床关键词列表

**实现方案**:

#### 方案A: 基于医学词典匹配（推荐）

```python
class MedicalKeywordExtractor:
    def __init__(self):
        self.medical_dict = self._load_medical_dictionary()
        # 医学词典: 手术、操作、检查、药品、诊断

    def extract_keywords(self, notes_df):
        keywords = []
        for _, row in notes_df.iterrows():
            content = row['内容']
            # 使用AC自动机或Trie树快速匹配
            matched = self._match_dictionary(content)
            keywords.extend(matched)

        # 去重 + 按重要性排序
        return self._deduplicate_and_rank(keywords)
```

**医学词典来源**:
1. 从消费项目名称提取（medins_list_name）
2. 从手术名称提取（surgeries表）
3. 扩展ICD-10诊断词典
4. 扩展医疗操作术语

#### 方案B: 使用本地NER模型（可选）

```python
# 使用医疗领域预训练模型（如BioBERT、PubMedBERT）
from transformers import AutoTokenizer, AutoModelForTokenClassification

class NERKeywordExtractor:
    def __init__(self):
        self.model = AutoModelForTokenClassification.from_pretrained(
            "path/to/medical-ner-model"
        )

    def extract_entities(self, text):
        # NER标注: [PROCEDURE], [DIAGNOSIS], [MEDICATION], [TEST]
        entities = self.model.predict(text)
        return entities
```

**推荐**: **方案A（词典匹配）+ 方案B（NER补充）**

---

### 模块2: 消费项目映射引擎 (Consumption Mapper)

**目标**: 将关键词映射到相关的消费项目

```python
class ConsumptionMapper:
    def map_keyword_to_consumptions(self, keyword, consumption_events):
        """
        映射策略:
        1. 精确匹配: 关键词 == 消费项目名称
        2. 模糊匹配: 关键词包含在消费项目名称中
        3. 语义匹配: 计算相似度（可选）
        """
        matched_items = []

        for event in consumption_events:
            event_name = event['event_name']

            # 策略1: 精确匹配
            if keyword == event_name:
                matched_items.append({
                    'event': event,
                    'match_type': 'exact',
                    'confidence': 1.0
                })

            # 策略2: 包含匹配
            elif keyword in event_name or event_name in keyword:
                matched_items.append({
                    'event': event,
                    'match_type': 'contains',
                    'confidence': 0.8
                })

        return matched_items
```

**示例映射**:
```
关键词: "甲状腺肿瘤消融术"
  ├→ 肿瘤消融治疗技术（射频、微波） [contains, 0.8]
  ├→ 一次性微波消融针 [semantic, 0.7]
  ├→ 局部浸润麻醉 [procedure, 0.6]
  └→ 临床操作彩超引导（术中） [procedure, 0.5]
```

---

### 模块3: 四源分析引擎（重构）

**改动**: 从"消费项目驱动" → "关键词驱动"

```python
class KeywordDrivenFourSourceAnalyzer:
    def analyze_keyword(self, keyword, patient_data):
        """
        为单个关键词执行四源分析
        """
        return {
            "keyword": keyword,
            "ai_summary": self._generate_ai_summary(keyword),

            # Source 1: 指南要求
            "source_1_guideline": self._extract_guideline(keyword),

            # Source 2: 标准清单
            "source_2_standard": self._match_standard_list(keyword),

            # Source 3: 实际费用（通过映射获取）
            "source_3_actual_fees": self._map_consumptions(keyword),

            # Source 4: 文书证据
            "source_4_note_evidence": self._retrieve_notes(keyword)
        }
```

---

### 模块4: 双向链接索引 (Bidirectional Link Index)

```python
class BidirectionalLinkIndex:
    def build_index(self, keywords, consumption_events):
        """
        构建双向索引
        """
        forward_links = {}   # keyword -> [consumption_ids]
        backward_links = {}  # consumption_id -> [keywords]

        for keyword in keywords:
            # 正向链接: 关键词 → 消费项目
            matched_consumptions = self.mapper.map(keyword, consumption_events)
            forward_links[keyword] = [c['event']['detail_id'] for c in matched_consumptions]

            # 反向链接: 消费项目 → 关键词
            for consumption in matched_consumptions:
                detail_id = consumption['event']['detail_id']
                if detail_id not in backward_links:
                    backward_links[detail_id] = []
                backward_links[detail_id].append(keyword)

        return {
            "forward_links": forward_links,
            "backward_links": backward_links
        }
```

---

## 📊 JSON输出格式（新版）

```json
{
  "project_name": "JynHepta",
  "patient_id": "J40485",
  "generated_at": "2025-11-21T10:00:00",

  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N001",
        "title": "手术知情同意书",
        "content": "...",
        "keywords_found": ["甲状腺肿瘤消融术", "局麻"],
        "magic_links": [
          {
            "keyword": "甲状腺肿瘤消融术",
            "offset": [120, 135],
            "linked_consumptions": ["35435789", "35435791", "35435785"]
          }
        ]
      }
    ],
    "total_count": 16
  },

  "consumption_timeline": {
    "events": [
      {
        "event_id": "E0001",
        "event_name": "肿瘤消融治疗技术（射频、微波）",
        "detail_id": "35435789",
        "amount": 1000.00,
        "linked_keywords": ["甲状腺肿瘤消融术", "微波消融"],
        "highlight": true
      }
    ],
    "total_count": 22,
    "total_amount": 11191.98
  },

  "keyword_map": {
    "甲状腺肿瘤消融术": {
      "keyword": "甲状腺肿瘤消融术",
      "category": "手术操作",
      "ai_summary": "甲状腺肿瘤微波消融术是一种微创治疗方法...",

      "source_1_guideline": [
        "《甲状腺结节和甲状腺癌诊治指南》推荐消融治疗..."
      ],

      "source_2_standard": {
        "核心码名称": "肿瘤消融治疗",
        "必要性等级": "【推荐项目】",
        "类别": "治疗性操作"
      },

      "source_3_actual_fees": [
        {
          "fee_index": "35435789",
          "项目名称": "肿瘤消融治疗技术（射频、微波）",
          "金额": 1000.00
        },
        {
          "fee_index": "35435791",
          "项目名称": "一次性微波消融针",
          "金额": 8500.00
        }
      ],

      "source_4_note_evidence": [
        {
          "note_id": "N003",
          "note_title": "手术知情同意书",
          "evidence": "拟定手术名称：甲状腺肿瘤消融术...",
          "relevance_score": 0.95
        }
      ]
    }
  },

  "bidirectional_links": {
    "forward_links": {
      "甲状腺肿瘤消融术": ["35435789", "35435791", "35435785"],
      "局部麻醉": ["35435785", "35435798"],
      "颈部血管超声检查": ["35435783"]
    },

    "backward_links": {
      "35435789": ["甲状腺肿瘤消融术", "微波消融"],
      "35435791": ["甲状腺肿瘤消融术", "一次性耗材"],
      "35435785": ["局部麻醉", "甲状腺肿瘤消融术"]
    }
  }
}
```

---

## 🔄 数据流

### 后端处理流程

```
1. 加载患者数据
   ↓
2. 关键词提取引擎
   - 从131行文书提取临床关键词
   - 输出: ~10-20个关键词（自动过滤低频词）
   ↓
3. 消费项目映射
   - 为每个关键词匹配相关消费项目
   - 构建双向链接索引
   ↓
4. 四源分析
   - 以关键词为单位（而非消费项目）
   - 调用MedGemma生成AI推理
   - 每个关键词 → 1次四源分析
   ↓
5. 文书增强
   - 在文书内容中标记关键词位置
   - 添加magic_links元数据
   ↓
6. 消费增强
   - 为每个消费项目添加linked_keywords
   - 标记是否需要高亮
   ↓
7. 输出JynHepta JSON
```

### 前端交互流程

#### 临床医师视图

```
1. 渲染16张文书卡片
   ↓
2. 解析magic_links
   - 将关键词渲染为蓝色下划线超链接
   - 例如: "拟行<a href="#keyword:甲状腺肿瘤消融术">甲状腺肿瘤消融术</a>"
   ↓
3. 用户点击关键词
   ↓
4. 弹出四源分析模态框
   - 显示keyword_map[关键词]的四源数据
   - 显示关联的消费项目列表（可点击跳转）
   ↓
5. 用户点击"查看相关费用"
   ↓
6. 切换到Auditor视图
   - 自动滚动到相关消费项目
   - 高亮显示（黄色背景）
```

#### Auditor视图

```
1. 渲染22行消费时间树
   ↓
2. 检查linked_keywords
   - 如果有关联关键词，项目名称渲染为超链接
   - 添加标签显示关联的关键词数量
   ↓
3. 用户点击消费项目
   ↓
4. 显示反向链接菜单
   - "相关临床操作: 甲状腺肿瘤消融术, 微波消融"
   - 点击关键词跳转到文书视图
   ↓
5. 切换到临床医师视图
   - 自动滚动到包含该关键词的文书卡片
   - 高亮显示关键词
```

---

## 🎯 实施计划

### Phase 1: 关键词提取引擎（1-2天）

**任务**:
1. 构建医学词典（从消费表、手术表提取）
2. 实现基于词典的快速匹配（AC自动机）
3. 添加关键词去重和排序逻辑

**产出**: `medical_keyword_extractor.py`

### Phase 2: 消费映射引擎（1天）

**任务**:
1. 实现关键词→消费项目的映射逻辑
2. 支持精确匹配、包含匹配、模糊匹配
3. 计算匹配置信度

**产出**: `consumption_mapper.py`

### Phase 3: 四源分析重构（1-2天）

**任务**:
1. 修改四源分析入口：从消费驱动改为关键词驱动
2. 为每个关键词调用MedGemma生成AI推理
3. 整合消费映射结果到source_3

**产出**: 修改`jynhepta_assembler.py`

### Phase 4: 双向链接索引（1天）

**任务**:
1. 构建正向索引：关键词→消费ID列表
2. 构建反向索引：消费ID→关键词列表
3. 在文书中添加magic_links元数据
4. 在消费中添加linked_keywords元数据

**产出**: `bidirectional_link_builder.py`

### Phase 5: 前端交互实现（2天）

**任务**:
1. 文书视图：渲染Magic Links超链接
2. 消费视图：渲染反向链接标签
3. 实现视图切换和自动滚动
4. 实现高亮显示

**产出**: 修改`JynHepta_Viewer.html`

---

## 💡 技术选型

### 关键词提取

| 方案 | 优点 | 缺点 | 推荐 |
|------|------|------|------|
| 词典匹配 | 快速、可控 | 需要维护词典 | ⭐⭐⭐⭐⭐ |
| NER模型 | 泛化能力强 | 需要模型、慢 | ⭐⭐⭐ |
| 混合方案 | 准确率高 | 复杂度高 | ⭐⭐⭐⭐ |

**推荐**: 词典匹配（快速迭代） + 未来可扩展NER

### 消费映射

| 方案 | 实现 | 准确率 |
|------|------|--------|
| 精确匹配 | `keyword == event_name` | 高但覆盖低 |
| 包含匹配 | `keyword in event_name` | 中等 |
| 编辑距离 | Levenshtein距离 | 中等 |
| 语义相似度 | Sentence-BERT | 高但慢 |

**推荐**: 精确 + 包含匹配（快速且实用）

### AI推理

**现有**: MedGemma 27B (Ollama)
**改进**: 批量推理 + Prompt优化

```python
# 批量生成（减少推理次数）
keywords_batch = ["甲状腺肿瘤消融术", "局部麻醉", "颈部超声"]
prompts = [self._build_prompt(kw) for kw in keywords_batch]
results = self.ai.batch_generate(prompts)  # 一次调用
```

---

## 📈 性能优化

### 关键词提取优化

```python
# 使用AC自动机加速词典匹配
from pyahocorasick import Automaton

class FastDictMatcher:
    def __init__(self, dictionary):
        self.automaton = Automaton()
        for word in dictionary:
            self.automaton.add_word(word, word)
        self.automaton.make_automaton()

    def match(self, text):
        # O(n + m) 复杂度，n=文本长度，m=匹配数
        return [match for _, match in self.automaton.iter(text)]
```

### 消费映射缓存

```python
from functools import lru_cache

class ConsumptionMapper:
    @lru_cache(maxsize=128)
    def map_keyword_to_consumptions(self, keyword, consumption_tuple):
        # 缓存映射结果，避免重复计算
        ...
```

---

## ✅ 验收标准

### 功能验收

- [ ] 从文书中提取10-20个临床关键词
- [ ] 每个关键词映射到1-5个相关消费项目
- [ ] 关键词数量 << 消费项目数量（减少AI推理次数）
- [ ] 文书视图中关键词渲染为超链接
- [ ] 点击关键词弹出四源分析模态框
- [ ] 消费视图中项目显示反向链接标签
- [ ] 点击消费项目可跳转回文书

### 性能验收

- [ ] 关键词提取 < 2秒
- [ ] 消费映射 < 1秒
- [ ] AI推理时间 = 关键词数 × 单次推理时间
- [ ] 前端渲染 < 1秒

### 数据验收

**J40485示例**:
```
提取关键词: ~15个
  1. 甲状腺肿瘤消融术 → 3个消费项目
  2. 局部麻醉 → 2个消费项目
  3. 颈部血管超声检查 → 1个消费项目
  4. 穿刺活检 → 2个消费项目
  ...

AI推理次数: 15次（而非22次消费项目）
```

---

## 🚀 扩展计划

### 未来增强

1. **智能分组**: 将相关关键词合并（如"甲状腺消融" + "微波消融"）
2. **时间轴视图**: 将关键词按时间顺序排列
3. **关键词权重**: 根据临床重要性排序
4. **多模态链接**: 支持影像检查→费用→文书三向链接

---

## 📝 总结

| 维度 | 当前方案 | 新方案 |
|------|---------|--------|
| 四源分析单位 | 消费项目（22个） | 临床关键词（~15个） |
| AI推理次数 | 22次 | 15次 ⬇️30% |
| 临床意义 | 低（包含退费等杂项） | 高（聚焦临床操作） |
| 文书→消费链接 | ❌ 无 | ✅ 双向链接 |
| 用户体验 | 割裂 | 无缝跳转 |

**核心优势**:
1. ✅ 减少无意义的四源分析（如退费、耗材）
2. ✅ 以临床关键词为中心，更符合医生思维
3. ✅ 双向链接实现文书↔消费的无缝导航
4. ✅ 性能提升30%（减少AI推理次数）

---

**最后更新**: 2025-11-21
**状态**: 设计完成，待评审
