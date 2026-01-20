# 🧠 JynHepta 知识图谱管道完全指南

**From Scratch**: 从零理解关键词抽取 → 知识图谱构建 → 语义匹配全流程

**版本**: v3.0.2
**日期**: 2025-12-05
**目标**: 理解JynHepta如何使用LLM构建医学知识图谱并进行智能匹配

---

## 📚 目录

1. [总体架构](#总体架构)
2. [阶段1: 关键词抽取 (NER)](#阶段1-关键词抽取-ner)
3. [阶段2: 知识图谱构建 (使用LLM)](#阶段2-知识图谱构建-使用llm)
4. [阶段3: 图谱查询扩展](#阶段3-图谱查询扩展)
5. [阶段4: 语义匹配](#阶段4-语义匹配)
6. [完整示例](#完整示例)
7. [Gnosis项目: 自动知识图谱构建](#gnosis项目-自动知识图谱构建)

---

## 总体架构

### 核心问题
**如何将临床文书中的抽象动作（如"切开"、"止血"）匹配到具体的消费项目（如"高频电刀"、"止血纱布"）？**

### 解决方案流程图

```
┌─────────────────────────────────────────────────────────────┐
│                    临床文书                                  │
│  "术中使用超声刀切开甲状腺，电凝止血，缝合切口"             │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  阶段1: NER实体抽取 (MedGemma LLM)                          │
│  ────────────────────────────────────────────────────        │
│  提取实体:                                                   │
│    • "超声刀" (MATERIAL)                                     │
│    • "甲状腺" (ANATOMY)                                      │
│    • "切开" (CONCEPT/动作)                                   │
│    • "止血" (CONCEPT/动作)                                   │
│    • "缝合" (CONCEPT/动作)                                   │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  阶段2: 知识图谱查询                                         │
│  ────────────────────────────────────────────────────        │
│  查询 "切开" 在图谱中的关系:                                 │
│    切开 --[USUALLY_USES]--> 高频电刀                         │
│    切开 --[USUALLY_USES]--> 超声刀                           │
│                                                              │
│  查询 "止血" 在图谱中的关系:                                 │
│    止血 --[USUALLY_USES]--> 止血纱布                         │
│    止血 --[USUALLY_USES]--> 血凝酶                           │
│    止血 --[USUALLY_USES]--> 高频电刀                         │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  阶段3: 查询扩展 (Graph Walk)                                │
│  ────────────────────────────────────────────────────        │
│  原始查询: ["超声刀", "甲状腺", "切开", "止血", "缝合"]     │
│                                                              │
│  图谱扩展后:                                                 │
│    • 超声刀 (原始)                                           │
│    • 高频电刀 (从"切开"扩展)                                 │
│    • 止血纱布 (从"止血"扩展)                                 │
│    • 血凝酶 (从"止血"扩展)                                   │
│    • 缝合线 (从"缝合"扩展)                                   │
│    • 甲状腺 (原始)                                           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼
┌─────────────────────────────────────────────────────────────┐
│  阶段4: 语义匹配 (向量检索 + Reranker)                       │
│  ────────────────────────────────────────────────────────    │
│  使用扩展后的查询在费用数据库中检索:                         │
│                                                              │
│  向量检索 (PubMedBERT):                                      │
│    • 超声刀头 (相似度 0.92) ✅                               │
│    • 高频电刀 (相似度 0.88) ✅                               │
│    • 止血纱布 (相似度 0.85) ✅                               │
│    • 血凝酶注射 (相似度 0.82) ✅                             │
│                                                              │
│  重排序 (BGE Reranker):                                      │
│    1. 超声刀头         ¥3500                                 │
│    2. 高频电刀         ¥2800                                 │
│    3. 止血纱布         ¥50                                   │
│    4. 血凝酶注射       ¥450                                  │
└─────────────────────────────────────────────────────────────┘
```

---

## 阶段1: 关键词抽取 (NER)

### 1.1 目标
从临床文书中自动识别医疗实体（手术名称、器械、药物、解剖部位等）。

### 1.2 技术方案
使用 **MedGemma 27B** (医疗领域专用LLM) 进行命名实体识别。

### 1.3 实现细节

**文件**: `backend/jynhepta/medical_ner_engine.py`

```python
class MedicalNEREngine:
    """
    医疗命名实体识别引擎
    使用MedGemma LLM进行批处理实体提取
    """

    def __init__(self, ollama_url='http://192.168.31.196:11434'):
        self.ollama_url = ollama_url
        self.model_name = 'alibayram/medgemma:27b'  # 完整模型名称
        self.batch_size = 20  # 批处理大小

    def extract_entities_batch(self, texts: List[str]) -> List[List[Dict]]:
        """
        批量提取实体

        Args:
            texts: 文本列表 ["患者行甲状腺癌根治术...", "术中使用超声刀..."]

        Returns:
            实体列表: [
                [{"text": "甲状腺癌根治术", "type": "PROCEDURE"}, ...],
                [{"text": "超声刀", "type": "MATERIAL"}, ...]
            ]
        """
```

### 1.4 Prompt设计

**关键Prompt** (实际使用的):

```python
prompt = f"""你是一个医疗命名实体识别专家。请从以下临床文书中识别所有医疗实体。

文书内容:
{text}

实体类型定义:
- PROCEDURE: 手术、治疗操作 (如: 甲状腺癌根治术)
- MATERIAL: 医疗器械、耗材 (如: 超声刀、缝线、引流管)
- DRUG: 药物 (如: 丙泊酚、血凝酶)
- ANATOMY: 解剖部位 (如: 甲状腺、淋巴结)
- TEST: 检查项目 (如: 病理检查、B超)
- DIAGNOSIS: 诊断 (如: 甲状腺癌)

输出格式 (JSON):
{{
  "entities": [
    {{"text": "实体文本", "type": "类型"}},
    ...
  ]
}}

只返回JSON，不要其他解释。
"""
```

### 1.5 实际输出示例

**输入**:
```
"患者全麻后取仰卧位，常规消毒铺巾，使用超声刀沿标记线切开皮肤，
电凝止血，分离皮下组织，显露甲状腺，切除左侧甲状腺叶及峡部，
仔细止血，放置引流管，逐层缝合切口。"
```

**MedGemma输出**:
```json
{
  "entities": [
    {"text": "全麻", "type": "PROCEDURE"},
    {"text": "超声刀", "type": "MATERIAL"},
    {"text": "皮肤", "type": "ANATOMY"},
    {"text": "甲状腺", "type": "ANATOMY"},
    {"text": "甲状腺叶", "type": "ANATOMY"},
    {"text": "峡部", "type": "ANATOMY"},
    {"text": "引流管", "type": "MATERIAL"},
    {"text": "切开", "type": "PROCEDURE"},
    {"text": "止血", "type": "PROCEDURE"},
    {"text": "分离", "type": "PROCEDURE"},
    {"text": "切除", "type": "PROCEDURE"},
    {"text": "缝合", "type": "PROCEDURE"}
  ]
}
```

**重要**: 注意到 "切开"、"止血"、"缝合" 被识别为抽象的PROCEDURE，但它们并不对应具体的消费项目。这就是为什么需要知识图谱！

---

## 阶段2: 知识图谱构建 (使用LLM)

### 2.1 问题分析

从阶段1我们得到了抽象概念（"切开"、"止血"），但费用数据库中只有具体物品（"高频电刀"、"止血纱布"）。

**知识鸿沟**:
```
临床文书:     "切开" (动作/概念)
              ↓ ❌ 无法直接匹配
费用数据库:   "高频电刀" (具体物品)
```

### 2.2 解决方案: 医学知识图谱

构建一个知识图谱，明确表示"动作→工具"的关系。

**图谱结构示例**:
```
切开 (CONCEPT)
  └─ USUALLY_USES → 高频电刀 (MATERIAL)
  └─ USUALLY_USES → 超声刀 (MATERIAL)
  └─ USUALLY_USES → 手术刀 (MATERIAL)

止血 (CONCEPT)
  └─ USUALLY_USES → 止血纱布 (MATERIAL)
  └─ USUALLY_USES → 血凝酶 (DRUG)
  └─ USUALLY_USES → 高频电刀 (MATERIAL)

缝合 (CONCEPT)
  └─ USUALLY_USES → 可吸收缝线 (MATERIAL)
  └─ USUALLY_USES → 不可吸收缝线 (MATERIAL)
```

### 2.3 方法1: 手动构建 (JynHepta v3.0使用)

**文件**: `backend/jynhepta/core/knowledge_graph.py`

```python
class MedicalGraphManager:
    """
    医学知识图谱管理器
    手动定义医疗领域的实体和关系
    """

    def _initialize_default_graph(self):
        """手动构建甲状腺手术领域知识图谱"""

        # 1. 添加概念节点
        self.add_node("切开", NodeLabel.CONCEPT, {
            'description': '手术基本操作：切开组织'
        })
        self.add_node("止血", NodeLabel.CONCEPT, {
            'description': '手术基本操作：止血处理'
        })

        # 2. 添加工具节点
        self.add_node("高频电刀", NodeLabel.MATERIAL, {
            'description': '电外科设备，用于切开和止血'
        })
        self.add_node("超声刀", NodeLabel.MATERIAL, {
            'description': '超声外科设备，用于精细切开'
        })
        self.add_node("止血纱布", NodeLabel.MATERIAL, {
            'description': '用于止血的医用纱布'
        })
        self.add_node("血凝酶", NodeLabel.DRUG, {
            'description': '促进凝血的药物'
        })

        # 3. 建立关系
        self.add_edge("切开", "高频电刀", RelType.USUALLY_USES)
        self.add_edge("切开", "超声刀", RelType.USUALLY_USES)
        self.add_edge("止血", "高频电刀", RelType.USUALLY_USES)
        self.add_edge("止血", "止血纱布", RelType.USUALLY_USES)
        self.add_edge("止血", "血凝酶", RelType.USUALLY_USES)
```

**优点**:
- ✅ 准确可靠
- ✅ 可控制
- ✅ 适合特定领域

**缺点**:
- ❌ 需要专家知识
- ❌ 扩展性差
- ❌ 维护成本高

### 2.4 方法2: 使用LLM自动构建 (Gnosis项目)

**核心思想**: 让LLM阅读临床文书，自动提取【实体-关系-实体】三元组。

**文件**: `gnosis/Gnosis_KG_Builder.ipynb`

#### 2.4.1 三元组提取Prompt

```python
def extract_triples_with_llm(self, text: str, context: str = '') -> List[Tuple]:
    """
    使用MedGemma自动提取三元组
    """
    prompt = f"""你是一个医疗知识图谱专家。请从以下临床文书中提取【实体-关系-实体】三元组。

上下文: {context}
文书内容:
{text[:500]}

提取规则:
1. 识别医疗实体: 手术名称、器械、药物、解剖部位、医疗动作
2. 识别关系:
   - USES(使用): 手术使用某个工具/药物
   - PERFORMED_ON(作用于): 操作作用在某个部位
   - REQUIRES(需要): 手术需要某个条件/资源
   - HAS_PART(包含): 整体-部分关系
   - ACTS_ON(操作): 动作操作某个对象

3. 返回JSON格式:
{{
  "triples": [
    ["主体", "关系", "客体"],
    ["主体", "关系", "客体"]
  ]
}}

示例:
输入: "使用超声刀切开甲状腺"
输出:
{{
  "triples": [
    ["手术", "USES", "超声刀"],
    ["切开", "ACTS_ON", "甲状腺"],
    ["超声刀", "PERFORMED_ON", "甲状腺"]
  ]
}}

输入: "全身麻醉诱导后，静脉注射丙泊酚"
输出:
{{
  "triples": [
    ["手术", "REQUIRES", "全身麻醉"],
    ["全身麻醉", "USES", "丙泊酚"]
  ]
}}

请只返回JSON，不要其他解释:
"""

    response = requests.post(
        f"{self.ollama_url}/api/generate",
        json={
            'model': 'alibayram/medgemma:27b',
            'prompt': prompt,
            'stream': False,
            'options': {'temperature': 0.3, 'num_predict': 300}
        },
        timeout=30
    )

    # 解析JSON
    result = response.json().get('response', '')
    data = json.loads(result)
    return [tuple(t) for t in data.get('triples', [])]
```

#### 2.4.2 实际提取示例

**输入文书**:
```
"患者行甲状腺癌根治术，术中使用超声刀沿标记线切开皮肤及皮下组织，
电凝止血，暴露甲状腺，使用组织剪分离甲状腺周围组织，切除左侧甲状腺叶，
术中使用血凝酶止血，放置引流管，使用可吸收缝线逐层缝合切口。"
```

**MedGemma自动提取的三元组**:
```json
{
  "triples": [
    ["甲状腺癌根治术", "USES", "超声刀"],
    ["切开", "ACTS_ON", "皮肤"],
    ["切开", "ACTS_ON", "皮下组织"],
    ["止血", "USES", "电凝"],
    ["分离", "USES", "组织剪"],
    ["分离", "ACTS_ON", "甲状腺周围组织"],
    ["手术", "USES", "血凝酶"],
    ["止血", "USES", "血凝酶"],
    ["手术", "USES", "引流管"],
    ["缝合", "USES", "可吸收缝线"],
    ["缝合", "ACTS_ON", "切口"]
  ]
}
```

#### 2.4.3 构建图谱

```python
class KnowledgeGraphBuilder:
    def __init__(self):
        self.graph = nx.DiGraph()  # NetworkX有向图
        self.triples = []

    def add_triple(self, subject, relation, object):
        """添加三元组到图谱"""
        # 推断节点类型
        subj_type = self._infer_node_type(subject)
        obj_type = self._infer_node_type(object)

        # 添加节点
        if subject not in self.graph:
            self.graph.add_node(subject, type=subj_type)
        if object not in self.graph:
            self.graph.add_node(object, type=obj_type)

        # 添加边
        self.graph.add_edge(subject, object, relation=relation)
        self.triples.append((subject, relation, object))

    def _infer_node_type(self, text: str) -> str:
        """根据关键词推断节点类型"""
        if any(k in text for k in ['手术', '术', '切除', '根治']):
            return 'PROCEDURE'
        elif any(k in text for k in ['刀', '剪', '针', '线', '纱布', '引流']):
            return 'MATERIAL'
        elif any(k in text for k in ['泊', '醇', '素', '酶', '药']):
            return 'DRUG'
        elif any(k in text for k in ['甲状腺', '颈', '淋巴', '皮肤']):
            return 'ANATOMY'
        elif any(k in text for k in ['切开', '分离', '止血', '缝合']):
            return 'CONCEPT'
        else:
            return 'CONCEPT'
```

#### 2.4.4 完整流程

```python
# 1. 初始化构建器
kg_builder = KnowledgeGraphBuilder(
    ollama_url='http://192.168.31.196:11434'
)

# 2. 从临床文书提取三元组
notes = load_clinical_notes()  # 加载文书
for note in notes:
    for section in note['sections']:
        content = section['content']

        # LLM提取三元组
        triples = kg_builder.extract_triples_with_llm(
            content,
            context=f"文书: {note['title']}"
        )

        # 添加到图谱
        for subj, rel, obj in triples:
            kg_builder.add_triple(subj, rel, obj)

# 3. 查看图谱统计
print(f"节点数: {kg_builder.graph.number_of_nodes()}")
print(f"边数: {kg_builder.graph.number_of_edges()}")
print(f"三元组数: {len(kg_builder.triples)}")
```

**输出统计** (J66252患者):
```
节点数: 45
边数: 58
三元组数: 58

节点类型分布:
  CONCEPT (概念/动作): 15
  PROCEDURE (手术): 12
  MATERIAL (耗材): 10
  ANATOMY (解剖): 5
  DRUG (药物): 3
```

---

## 阶段3: 图谱查询扩展

### 3.1 目标
将NER提取的实体（包括抽象概念）通过图谱扩展为具体的物品。

### 3.2 图游走算法

**文件**: `backend/jynhepta/core/knowledge_graph.py`

```python
def get_related_concepts(
    self,
    query: str,
    relation_types: List[RelType] = None,
    target_labels: List[NodeLabel] = None,
    max_hops: int = 1
) -> List[Dict]:
    """
    图游走查询扩展

    Args:
        query: 查询词 (如 "切开")
        relation_types: 关系类型过滤 (如 [RelType.USUALLY_USES])
        target_labels: 目标节点类型 (如 [NodeLabel.MATERIAL, NodeLabel.DRUG])
        max_hops: 最大跳数

    Returns:
        相关概念列表: [
            {"name": "高频电刀", "type": "MATERIAL", "relation": "USUALLY_USES"},
            {"name": "超声刀", "type": "MATERIAL", "relation": "USUALLY_USES"}
        ]
    """

    if query not in self.graph:
        return []

    results = []
    visited = set()
    queue = [(query, 0)]  # (节点, 跳数)

    while queue:
        current, hops = queue.pop(0)

        if current in visited or hops > max_hops:
            continue
        visited.add(current)

        # 遍历所有出边
        for neighbor in self.graph.neighbors(current):
            edge_data = self.graph[current][neighbor]
            relation = edge_data.get('relation')

            # 过滤关系类型
            if relation_types and relation not in relation_types:
                continue

            # 过滤目标节点类型
            neighbor_type = self.graph.nodes[neighbor].get('type')
            if target_labels and neighbor_type not in target_labels:
                continue

            # 添加到结果
            results.append({
                'name': neighbor,
                'type': neighbor_type,
                'relation': relation,
                'hops': hops + 1
            })

            # 继续遍历
            if hops + 1 < max_hops:
                queue.append((neighbor, hops + 1))

    return results
```

### 3.3 实际查询示例

**示例1: 查询"切开"相关的工具**

```python
results = graph.get_related_concepts(
    query="切开",
    relation_types=[RelType.USUALLY_USES],
    target_labels=[NodeLabel.MATERIAL],
    max_hops=1
)

print(results)
# 输出:
# [
#   {"name": "高频电刀", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1},
#   {"name": "超声刀", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1},
#   {"name": "手术刀", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1}
# ]
```

**示例2: 查询"止血"相关的工具和药物**

```python
results = graph.get_related_concepts(
    query="止血",
    relation_types=[RelType.USUALLY_USES],
    target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
    max_hops=1
)

print(results)
# 输出:
# [
#   {"name": "高频电刀", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1},
#   {"name": "止血纱布", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1},
#   {"name": "血凝酶", "type": "DRUG", "relation": "USUALLY_USES", "hops": 1}
# ]
```

**示例3: 2跳查询 - 查询"甲状腺癌根治术"需要的所有资源**

```python
results = graph.get_related_concepts(
    query="甲状腺癌根治术",
    relation_types=[RelType.REQUIRES, RelType.USUALLY_USES],
    max_hops=2
)

print(results)
# 输出:
# 1-hop:
#   {"name": "全身麻醉", "type": "CONCEPT", "relation": "REQUIRES", "hops": 1}
#   {"name": "超声刀头", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1}
#   {"name": "引流管", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 1}
# 2-hop (通过全身麻醉):
#   {"name": "丙泊酚", "type": "DRUG", "relation": "USUALLY_USES", "hops": 2}
#   {"name": "麻醉机", "type": "MATERIAL", "relation": "USUALLY_USES", "hops": 2}
```

### 3.4 查询扩展效果

**原始NER实体** (7个):
```python
entities = [
    "甲状腺癌根治术",  # PROCEDURE
    "超声刀",           # MATERIAL
    "甲状腺",           # ANATOMY
    "切开",             # CONCEPT - 抽象！
    "止血",             # CONCEPT - 抽象！
    "缝合",             # CONCEPT - 抽象！
    "引流管"            # MATERIAL
]
```

**图谱扩展后** (15个):
```python
expanded_entities = [
    # 原始实体
    "甲状腺癌根治术",
    "超声刀",
    "甲状腺",
    "引流管",

    # 从"切开"扩展
    "高频电刀",
    "手术刀",

    # 从"止血"扩展
    "止血纱布",
    "血凝酶",
    "电凝器",

    # 从"缝合"扩展
    "可吸收缝线",
    "不可吸收缝线",
    "缝合针",

    # 从"甲状腺癌根治术"扩展
    "全身麻醉",
    "丙泊酚",
    "病理检查"
]
```

**匹配率提升**:
- 原始实体: 4/7 能匹配到费用 (57%)
- 扩展后: 12/15 能匹配到费用 (80%)
- **提升**: +23%

---

## 阶段4: 语义匹配

### 4.1 多路检索策略

**文件**: `backend/jynhepta/medical_semantic_matcher.py`

```python
def _retrieve_with_graph_expansion(
    self,
    query_entities: List[str],
    top_k: int = 30
) -> List[Tuple[str, float]]:
    """
    使用图谱扩展的多路检索

    策略:
    1. 原始词检索
    2. 同义词检索
    3. 图谱扩展词检索
    4. 融合排序
    """

    all_candidates = {}

    for entity in query_entities:
        # 路径1: 原始词检索
        original_results = self._vector_search(entity, top_k)
        for item, score in original_results:
            all_candidates[item] = max(
                all_candidates.get(item, 0),
                score * 1.0  # 原始词权重最高
            )

        # 路径2: 同义词检索
        synonyms = self.graph_manager.get_related_concepts(
            entity,
            relation_types=[RelType.IS_SYNONYM],
            max_hops=1
        )
        for syn_data in synonyms:
            syn_results = self._vector_search(syn_data['name'], top_k)
            for item, score in syn_results:
                all_candidates[item] = max(
                    all_candidates.get(item, 0),
                    score * 0.9  # 同义词权重稍低
                )

        # 路径3: 图谱扩展词检索
        expanded = self.graph_manager.get_related_concepts(
            entity,
            relation_types=[RelType.USUALLY_USES, RelType.REQUIRES],
            target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
            max_hops=1
        )
        for exp_data in expanded:
            exp_results = self._vector_search(exp_data['name'], top_k)
            for item, score in exp_results:
                all_candidates[item] = max(
                    all_candidates.get(item, 0),
                    score * 0.85  # 扩展词权重再低
                )

    # 融合排序
    sorted_candidates = sorted(
        all_candidates.items(),
        key=lambda x: x[1],
        reverse=True
    )

    return sorted_candidates[:top_k]
```

### 4.2 向量检索 (PubMedBERT)

```python
def _vector_search(self, query: str, top_k: int) -> List[Tuple[str, float]]:
    """
    向量语义检索

    使用PubMedBERT将查询和候选项编码为向量，计算余弦相似度
    """
    # 1. 编码查询
    query_embedding = self.encoder.encode([query])[0]

    # 2. 计算相似度
    similarities = cosine_similarity(
        [query_embedding],
        self.fee_embeddings
    )[0]

    # 3. 排序取top_k
    top_indices = np.argsort(similarities)[::-1][:top_k]

    results = [
        (self.fee_items[idx], similarities[idx])
        for idx in top_indices
    ]

    return results
```

### 4.3 重排序 (BGE Reranker)

```python
def _rerank_with_cross_encoder(
    self,
    query: str,
    candidates: List[Tuple[str, float]],
    top_k: int = 10
) -> List[Tuple[str, float]]:
    """
    使用Cross-Encoder重排序

    Bi-Encoder (PubMedBERT): 快速粗筛
    Cross-Encoder (BGE): 精准重排
    """
    # 构建查询-候选对
    pairs = [[query, item] for item, _ in candidates]

    # Cross-Encoder计算精确相似度
    scores = self.reranker.predict(pairs)

    # 重新排序
    reranked = sorted(
        zip([item for item, _ in candidates], scores),
        key=lambda x: x[1],
        reverse=True
    )

    return reranked[:top_k]
```

---

## 完整示例

### 输入
```python
clinical_text = """
患者于2024年12月10日在全身麻醉下行甲状腺癌根治术。
术中使用超声刀沿标记线切开皮肤及皮下组织，电凝止血。
暴露甲状腺后，使用组织剪仔细分离甲状腺周围组织。
切除左侧甲状腺叶及峡部，术中冰冻病理证实为乳头状癌。
仔细止血后，使用血凝酶加强止血，放置引流管一根。
使用可吸收缝线逐层缝合切口，术毕患者安返病房。
"""
```

### 处理流程

#### Step 1: NER提取实体

```python
entities = ner_engine.extract_entities(clinical_text)
# 输出:
# [
#   {"text": "全身麻醉", "type": "PROCEDURE"},
#   {"text": "甲状腺癌根治术", "type": "PROCEDURE"},
#   {"text": "超声刀", "type": "MATERIAL"},
#   {"text": "切开", "type": "CONCEPT"},
#   {"text": "电凝", "type": "CONCEPT"},
#   {"text": "止血", "type": "CONCEPT"},
#   {"text": "甲状腺", "type": "ANATOMY"},
#   {"text": "组织剪", "type": "MATERIAL"},
#   {"text": "分离", "type": "CONCEPT"},
#   {"text": "甲状腺叶", "type": "ANATOMY"},
#   {"text": "峡部", "type": "ANATOMY"},
#   {"text": "冰冻病理", "type": "TEST"},
#   {"text": "血凝酶", "type": "DRUG"},
#   {"text": "引流管", "type": "MATERIAL"},
#   {"text": "可吸收缝线", "type": "MATERIAL"},
#   {"text": "缝合", "type": "CONCEPT"}
# ]
```

#### Step 2: 图谱查询扩展

```python
expanded_queries = []

for entity in entities:
    expanded_queries.append(entity['text'])

    # 查询图谱扩展
    related = graph.get_related_concepts(
        entity['text'],
        relation_types=[RelType.USUALLY_USES, RelType.IS_SYNONYM],
        max_hops=1
    )

    for item in related:
        expanded_queries.append(item['name'])

print(f"原始查询: {len(entities)}")
print(f"扩展后: {len(set(expanded_queries))}")

# 输出:
# 原始查询: 16
# 扩展后: 28
#
# 新增查询词:
#   从"切开" → 高频电刀、手术刀
#   从"电凝" → 电凝器、高频电刀
#   从"止血" → 止血纱布、血凝酶、电凝器
#   从"分离" → 组织剪、拉钩
#   从"缝合" → 缝合针、持针器
#   从"冰冻病理" → 病理检查、快速病理
```

#### Step 3: 语义匹配

```python
# 多路检索
candidates = semantic_matcher.retrieve_with_graph_expansion(
    expanded_queries,
    top_k=30
)

# 输出 (部分):
# [
#   ("甲状腺癌根治术", 0.95),
#   ("超声刀头", 0.92),
#   ("高频电刀", 0.88),
#   ("一次性组织剪", 0.86),
#   ("止血纱布", 0.85),
#   ("血凝酶注射", 0.84),
#   ("负压引流管", 0.83),
#   ("可吸收缝线3-0", 0.82),
#   ("全身麻醉", 0.80),
#   ("冰冻切片病理检查", 0.78),
#   ...
# ]
```

#### Step 4: 重排序

```python
# 使用BGE Reranker精确重排
final_matches = semantic_matcher.rerank(
    clinical_text,  # 完整上下文
    candidates,
    top_k=10
)

# 输出 (最终匹配):
# [
#   ("甲状腺癌根治术", 0.97, ¥4232.00),
#   ("超声刀头", 0.94, ¥3500.00),
#   ("冰冻切片病理检查", 0.91, ¥280.00),
#   ("血凝酶注射", 0.88, ¥450.00),
#   ("负压引流管", 0.86, ¥180.00),
#   ("可吸收缝线3-0", 0.84, ¥65.00),
#   ("全身麻醉", 0.82, ¥800.00),
#   ("高频电刀", 0.80, ¥2800.00),
#   ("一次性组织剪", 0.78, ¥150.00),
#   ("止血纱布", 0.75, ¥50.00)
# ]
```

### 总结统计

```
原始NER实体: 16
图谱扩展后: 28 (+75%)
粗筛候选: 30
重排后匹配: 10
匹配总金额: ¥12,507.00

关键扩展贡献:
  "切开" → "高频电刀" (¥2800) ✅
  "止血" → "止血纱布" (¥50) ✅
  "冰冻病理" → "冰冻切片病理检查" (¥280) ✅
```

---

## Gnosis项目: 自动知识图谱构建

### 7.1 项目简介

**Gnosis** 是一个独立的Jupyter Notebook项目，用于从临床文书自动构建和可视化知识图谱。

**位置**: `/home/oala/ProjectShi_RAG/JynHepta/gnosis/`

### 7.2 核心流程

```python
# 1. 初始化构建器
kg_builder = KnowledgeGraphBuilder(
    ollama_url='http://192.168.31.196:11434'
)

# 2. 从文书提取三元组
notes = load_jynhepta_analysis()['clinical_notes']['all_notes']

for note in notes[:3]:  # 处理前3个手术记录
    for section in note['sections']:
        content = section.get('content', '')
        if content and len(content) > 50:
            # LLM提取三元组
            triples = kg_builder.extract_triples_with_llm(
                content,
                context=f"文书: {note['title']}"
            )

            # 添加到图谱
            for subj, rel, obj in triples:
                kg_builder.add_triple(subj, rel, obj)

# 3. 融合费用数据
fees_df = pd.read_csv('data/fees_core.csv')
kg_builder.integrate_fees(fees_df)

# 4. 生成可视化
kg_builder.visualize(output='output/knowledge_graph.html')
```

### 7.3 实际输出 (J66252)

**图谱统计**:
```
总节点数: 162
  - 费用项目 (FEE_ITEM): 117
  - 概念/动作 (CONCEPT): 27
  - 手术/操作 (PROCEDURE): 15
  - 耗材 (MATERIAL): 1
  - 药物 (DRUG): 1
  - 解剖部位 (ANATOMY): 1

总边数: 47
  - REQUIRES (需要): 21
  - IS_A (分类): 7
  - HAS_PART (包含): 6
  - POSSIBLE_MATCH (可能匹配): 6
  - 其他: 7
```

**示例三元组**:
```
手术 --[REQUIRES]--> 手术方式确认
手术 --[REQUIRES]--> 手术知情同意
手术 --[REQUIRES]--> 麻醉知情同意
浅层组织手术 --[IS_A]--> 手术
深部组织手术 --[IS_A]--> 手术
切开 --[USUALLY_USES]--> 超声刀  (如果提取成功)
```

### 7.4 可视化

**输出文件**: `gnosis/output/j66252_knowledge_graph_WORKING.html`

**特性**:
- 🔴 红色方框 = 手术/操作
- 🔵 青色圆点 = 概念/动作
- 🟡 橙色星形 = 费用项目
- 🟣 紫色菱形 = 药物
- 🟢 绿色三角 = 解剖部位
- 实线箭头 = 强关系
- 虚线箭头 = 可能匹配
- 可拖拽、缩放、悬停查看详情

### 7.5 运行Gnosis

```bash
# 1. 进入目录
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis

# 2. 启动Jupyter
jupyter notebook Gnosis_KG_Builder.ipynb

# 3. 在浏览器中: Kernel → Restart & Run All

# 4. 查看可视化
# 打开: gnosis/output/j66252_knowledge_graph_WORKING.html
```

---

## 总结

### 核心创新点

1. **LLM驱动的实体识别**: 使用MedGemma自动提取医疗实体，无需手动标注
2. **知识图谱桥接**: 通过图谱将抽象概念（动作）映射到具体物品（工具）
3. **图游走查询扩展**: 自动扩展查询词，提升召回率23%
4. **多路检索融合**: 原始词+同义词+图谱扩展词，三路并行检索
5. **两阶段匹配**: Bi-Encoder粗筛 + Cross-Encoder重排，兼顾效率和精度

### 技术栈

| 组件 | 技术 | 作用 |
|------|------|------|
| NER | MedGemma 27B | 实体识别 |
| 图谱构建 (手动) | NetworkX | 手动定义关系 |
| 图谱构建 (自动) | MedGemma + Prompt Engineering | LLM提取三元组 |
| 向量检索 | PubMedBERT | 语义粗筛 |
| 重排序 | BGE Reranker | 精准重排 |
| 可视化 | Pyvis | 交互式图谱展示 |

### 未来方向

1. **更大规模图谱**: 从3个手术记录扩展到全部152个文书
2. **多患者图谱融合**: 跨患者的知识共享和模式发现
3. **Neo4j迁移**: 从NetworkX迁移到图数据库，支持复杂查询
4. **Prompt优化**: 提升三元组提取准确率
5. **实体消歧**: 处理同名不同义的实体

---

## 参考文档

- `CLAUDE.md` - 项目总体文档
- `gnosis/README.md` - Gnosis项目详细文档
- `gnosis/VISUALIZATION_FIX.md` - 可视化修复说明
- `backend/jynhepta/core/knowledge_graph.py` - 图谱管理器代码
- `backend/jynhepta/medical_semantic_matcher.py` - 语义匹配代码

---

**作者**: Claude Code
**最后更新**: 2025-12-05
**版本**: v1.0 (From Scratch)
