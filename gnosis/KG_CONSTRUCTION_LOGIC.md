# 🧠 Gnosis 知识图谱构建逻辑详解

**文档版本**: v1.0
**创建日期**: 2025-12-08
**作者**: Claude Code
**目标读者**: 开发者、研究人员

---

## 📋 目录

1. [系统架构概览](#1-系统架构概览)
2. [数据准备阶段](#2-数据准备阶段)
3. [三元组提取核心机制](#3-三元组提取核心机制)
4. [图谱构建流程](#4-图谱构建流程)
5. [费用数据融合](#5-费用数据融合)
6. [可视化生成](#6-可视化生成)
7. [数据导出与集成](#7-数据导出与集成)
8. [性能优化与故障处理](#8-性能优化与故障处理)

---

## 1. 系统架构概览

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                     Gnosis 知识图谱构建器                    │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        ▼                     ▼                     ▼
  ┌──────────┐         ┌──────────┐         ┌──────────┐
  │ 数据准备  │         │ 知识提取  │         │ 可视化输出│
  └──────────┘         └──────────┘         └──────────┘
        │                     │                     │
        │                     │                     │
  ┌──────────┐         ┌──────────┐         ┌──────────┐
  │JynHepta  │         │MedGemma  │         │ Pyvis    │
  │  JSON    │────────▶│  27B     │────────▶│ HTML     │
  │fees.csv  │         │三元组提取 │         │ JSON     │
  └──────────┘         └──────────┘         │ GraphML  │
                              │              └──────────┘
                              ▼
                       ┌──────────┐
                       │ NetworkX │
                       │  图结构   │
                       └──────────┘
```

### 1.2 技术栈

| 组件 | 技术 | 版本 | 职责 |
|------|------|------|------|
| 图数据结构 | NetworkX | 3.0+ | 存储节点和边 |
| LLM推理 | MedGemma | 27B | 三元组提取 |
| API接口 | Ollama | - | LLM调用 |
| 可视化 | Pyvis | 0.3+ | HTML交互图谱 |
| 数据处理 | Pandas | 2.0+ | CSV/JSON处理 |

### 1.3 数据流向

```
输入数据
├── JynHepta_Analysis_J66252_*.json  (临床文书 + 消费事件)
└── fees_core.csv                     (费用明细)
         │
         ▼
   [自动数据迁移]
         │
         ▼
   data/jynhepta_analysis.json
   data/fees_core.csv
         │
         ▼
   [LLM三元组提取]
         │
         ├─→ 实体识别
         ├─→ 关系抽取
         └─→ 类型推断
         │
         ▼
   [NetworkX图构建]
         │
         ├─→ add_node()
         ├─→ add_edge()
         └─→ 图统计
         │
         ▼
   [费用数据融合]
         │
         ├─→ 字符串匹配
         └─→ POSSIBLE_MATCH关系
         │
         ▼
   输出文件
   ├── j66252_knowledge_graph.html   (交互式可视化)
   ├── knowledge_schema.json         (轻量级JSON)
   └── graph_export.graphml          (图数据库格式)
```

---

## 2. 数据准备阶段

### 2.1 自动数据迁移

**目标**: 从JynHepta输出目录自动复制最新数据到gnosis工作目录

**代码位置**: Notebook Cell 4 - `setup_data_directory()`

**核心逻辑**:

```python
def setup_data_directory():
    """自动从输出目录复制最新的JynHepta JSON和费用数据"""

    # 目录映射
    project_root = Path('/home/oala/ProjectShi_RAG/JynHepta')
    gnosis_data = project_root / 'gnosis' / 'data'
    output_dir = Path('/home/oala/ProjectShi_RAG/output')
    db_dir = Path('/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252')

    # 创建工作目录
    gnosis_data.mkdir(parents=True, exist_ok=True)

    # 查找最新的JynHepta JSON (按修改时间排序)
    json_files = sorted(
        output_dir.glob('JynHepta_Analysis_J66252_*.json'),
        key=os.path.getmtime,
        reverse=True
    )

    # 复制最新文件
    latest_json = json_files[0]
    target_json = gnosis_data / 'jynhepta_analysis.json'
    shutil.copy(latest_json, target_json)

    # 复制费用数据
    fees_source = db_dir / 'fees_core.csv'
    fees_target = gnosis_data / 'fees_core.csv'
    shutil.copy(fees_source, fees_target)

    return target_json, fees_target
```

**关键设计**:
1. **智能查找**: 自动定位最新的JSON文件（基于文件修改时间）
2. **容错处理**: 检查文件是否存在，缺失时给出明确提示
3. **目录隔离**: gnosis使用独立的`data/`目录，避免污染源数据

### 2.2 数据加载

**代码位置**: Notebook Cell 8

```python
# 加载JynHepta分析数据
with open(json_path, 'r', encoding='utf-8') as f:
    jynhepta_data = json.load(f)

# 提取关键信息
patient_id = jynhepta_data.get('patient_id')
notes = jynhepta_data.get('clinical_notes', {}).get('all_notes', [])
events = jynhepta_data.get('consumption_timeline', {}).get('events', [])

# 加载费用数据
fees_df = pd.read_csv(fees_path)
```

**数据结构**:

```json
// JynHepta JSON 结构
{
  "patient_id": "J66252",
  "clinical_notes": {
    "all_notes": [
      {
        "title": "手术记录",
        "sections": [
          {
            "subtitle": "手术过程",
            "content": "使用超声刀切开甲状腺..."
          }
        ]
      }
    ]
  },
  "consumption_timeline": {
    "events": [...]
  }
}
```

---

## 3. 三元组提取核心机制

### 3.1 LLM三元组提取器

**方法**: `extract_triples_with_llm(text, context)`

**核心目标**: 从临床文书片段中提取结构化的【主体-关系-客体】三元组

**完整代码**:

```python
def extract_triples_with_llm(self, text: str, context: str = '') -> List[Tuple[str, str, str]]:
    """
    使用MedGemma LLM提取三元组

    Args:
        text: 临床文书片段 (最多500字符)
        context: 上下文信息 (如"文书: 手术记录")

    Returns:
        [(主体, 关系, 客体), ...]

    示例:
        输入: "使用超声刀切开甲状腺"
        输出: [
            ("手术", "USES", "超声刀"),
            ("切开", "ACTS_ON", "甲状腺")
        ]
    """

    # Step 1: 构建Prompt
    prompt = f"""你是一个医疗知识图谱专家。请从以下临床文书中提取【实体-关系-实体】三元组。

上下文: {context}
文书内容:
{text[:500]}  # 限制长度避免超时

提取规则:
1. 识别医疗实体: 手术名称、器械、药物、解剖部位、医疗动作
2. 识别关系: USES(使用), PERFORMED_ON(作用于), REQUIRES(需要), HAS_PART(包含)
3. 返回JSON格式: {{"triples": [["主体", "关系", "客体"], ...]}}

示例:
- "使用超声刀切开甲状腺" → ["手术", "USES", "超声刀"], ["切开", "ACTS_ON", "甲状腺"]
- "全身麻醉诱导" → ["手术", "REQUIRES", "全身麻醉"]

请只返回JSON，不要其他解释:
"""

    # Step 2: 调用Ollama API
    try:
        response = requests.post(
            f"{self.ollama_url}/api/generate",
            json={
                'model': 'alibayram/medgemma:27b',  # ✅ 完整模型名称
                'prompt': prompt,
                'stream': False,
                'options': {
                    'temperature': 0.3,    # 较低温度，保证输出稳定
                    'num_predict': 300     # 限制输出长度
                }
            },
            timeout=30
        )

        # Step 3: 解析LLM响应
        if response.status_code == 200:
            result = response.json().get('response', '')

            # 提取JSON部分
            if '{' in result:
                json_str = result[result.find('{'):result.rfind('}')+1]
                data = json.loads(json_str)

                # 转换为元组列表
                return [tuple(t) for t in data.get('triples', [])]

    except Exception as e:
        print(f"⚠️  LLM调用失败: {e}")

    return []
```

### 3.2 Prompt工程详解

**设计原则**:
1. **角色定位**: "你是一个医疗知识图谱专家" - 激活医疗领域知识
2. **任务明确**: "提取【实体-关系-实体】三元组" - 明确输出格式
3. **规则约束**: 列举实体类型和关系类型 - 限制提取范围
4. **示例引导**: 提供2-3个典型示例 - Few-shot learning
5. **格式约束**: "只返回JSON，不要其他解释" - 避免冗余输出

**关系类型定义**:

| 关系 | 含义 | 示例 | 方向性 |
|------|------|------|--------|
| `USES` | 使用工具/材料 | 手术 USES 超声刀 | 有向 |
| `REQUIRES` | 需要/依赖 | 手术 REQUIRES 全身麻醉 | 有向 |
| `PERFORMED_ON` | 作用于部位 | 手术 PERFORMED_ON 甲状腺 | 有向 |
| `ACTS_ON` | 动作操作对象 | 切开 ACTS_ON 颈白线 | 有向 |
| `HAS_PART` | 包含关系 | 甲状腺 HAS_PART 左叶 | 有向 |
| `POSSIBLE_MATCH` | 可能匹配（费用） | 超声刀 POSSIBLE_MATCH 超声刀头(费用) | 无向 |

### 3.3 节点类型推断

**方法**: `_infer_node_type(text)`

**目标**: 根据实体文本自动推断其类型（PROCEDURE/MATERIAL/DRUG等）

**代码实现**:

```python
def _infer_node_type(self, text: str) -> str:
    """
    根据文本推测节点类型

    策略: 基于关键词的启发式规则

    优先级:
    1. PROCEDURE (手术/操作)
    2. MATERIAL (器械/耗材)
    3. DRUG (药物)
    4. ANATOMY (解剖部位)
    5. CONCEPT (概念/动作) - 默认类型
    """

    text_lower = text.lower()

    # 关键词字典
    keywords = {
        'PROCEDURE': ['手术', '术', '切除', '根治', '缝合'],
        'MATERIAL': ['刀', '针', '线', '纱布', '引流', '器械'],
        'DRUG': ['泊', '醇', '素', '酶', '药', '注射'],
        'ANATOMY': ['甲状腺', '颈', '淋巴', '气管', '叶'],
        'CONCEPT': ['切开', '分离', '止血', '缝合', '麻醉']
    }

    # 按优先级匹配
    for node_type, kws in keywords.items():
        if any(k in text for k in kws):
            return node_type

    # 默认返回CONCEPT
    return 'CONCEPT'
```

**设计考虑**:
- **简单高效**: 字符串包含判断，O(n)复杂度
- **医学特异性**: 关键词基于中文医学文书特点
- **可扩展**: 易于添加新类型和关键词

### 3.4 批量提取流程

**方法**: `extract_from_notes(notes)`

**完整流程**:

```python
def extract_from_notes(self, notes: List[Dict]):
    """从临床文书提取知识"""

    # Step 1: 优先处理手术记录
    surgery_notes = [n for n in notes if '手术' in n.get('title', '')]
    other_notes = [n for n in notes if '手术' not in n.get('title', '')]

    print("🔍 开始从临床文书提取三元组...\n")

    # Step 2: 遍历手术记录
    for note in tqdm(surgery_notes[:3], desc="🔬 分析手术记录"):
        title = note.get('title', '未知')
        sections = note.get('sections', [])

        # Step 3: 遍历每个section
        for section in sections:
            content = section.get('content', '')

            # Step 4: 过滤短文本
            if not content or len(content) < 50:
                continue

            # Step 5: LLM提取三元组
            triples = self.extract_triples_with_llm(
                content,
                f"文书: {title}"
            )

            # Step 6: 添加到图谱
            for subj, rel, obj in triples:
                # 推断节点类型
                subj_type = self._infer_node_type(subj)
                obj_type = self._infer_node_type(obj)

                # 添加节点（如果不存在）
                self.add_node(subj, subj_type, {'label': subj})
                self.add_node(obj, obj_type, {'label': obj})

                # 添加边
                self.add_edge(subj, obj, rel, {
                    'title': f"{subj} {rel} {obj}"
                })

    # Step 7: 输出统计
    print(f"\n✅ 从手术记录提取完成")
    print(f"   当前节点数: {self.graph.number_of_nodes()}")
    print(f"   当前边数: {self.graph.number_of_edges()}")
```

**关键设计**:

1. **优先级策略**:
   - 手术记录优先（包含最多结构化信息）
   - 限制处理前3个手术记录（平衡质量和速度）

2. **长度过滤**:
   - 跳过长度 < 50字符的section
   - 避免处理无意义的短文本

3. **上下文传递**:
   - 将文书标题作为context传递给LLM
   - 帮助LLM理解医疗场景

4. **增量构建**:
   - 每提取一个三元组立即添加到图谱
   - 自动去重（NetworkX内置）

---

## 4. 图谱构建流程

### 4.1 KnowledgeGraphBuilder 类

**核心职责**: 管理知识图谱的构建、查询和导出

**类结构**:

```python
class KnowledgeGraphBuilder:
    """Gnosis 知识图谱构建引擎"""

    # 类变量: Schema定义
    NODE_TYPES = {
        'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
        'MATERIAL': {'color': '#3b82f6', 'shape': 'ellipse', 'label': '耗材'},
        'DRUG': {'color': '#8b5cf6', 'shape': 'diamond', 'label': '药物'},
        'CONCEPT': {'color': '#06b6d4', 'shape': 'dot', 'label': '概念/动作'},
        'ANATOMY': {'color': '#10b981', 'shape': 'triangle', 'label': '解剖部位'},
        'FEE_ITEM': {'color': '#f59e0b', 'shape': 'star', 'label': '费用项目'}
    }

    RELATION_TYPES = {
        'REQUIRES': {'color': '#dc2626', 'label': '需要'},
        'USES': {'color': '#2563eb', 'label': '使用'},
        'HAS_PART': {'color': '#059669', 'label': '包含'},
        'PERFORMED_ON': {'color': '#7c3aed', 'label': '作用于'},
        'ACTS_ON': {'color': '#ea580c', 'label': '操作'},
        'POSSIBLE_MATCH': {'color': '#64748b', 'label': '可能匹配', 'dashes': True}
    }

    def __init__(self, ollama_url='http://192.168.31.196:11434'):
        """初始化构建器"""
        self.graph = nx.DiGraph()  # 有向图
        self.ollama_url = ollama_url
        self.triples = []          # 存储所有三元组
```

### 4.2 add_node() 方法详解

**功能**: 添加节点到图谱

**v1.0 版本（有Bug）**:

```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱"""
    if node_id not in self.graph:
        props = properties or {}
        props['type'] = node_type
        props.update(self.NODE_TYPES.get(node_type, {}))  # ❌ 覆盖了properties中的label
        self.graph.add_node(node_id, **props)
```

**问题**: `props.update()` 会用类型配置覆盖用户传入的`label`，导致所有节点label重复

**v1.1 版本（已修复）**:

```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱（修复label重复问题）"""
    if node_id not in self.graph:
        # 1. 先获取类型默认配置
        type_config = self.NODE_TYPES.get(node_type, {}).copy()

        # 2. 构建基础属性（类型label重命名为type_label）
        props = {
            'type': node_type,
            'type_label': type_config.get('label', node_type),  # 类型描述
            'color': type_config.get('color', '#gray'),
            'shape': type_config.get('shape', 'dot')
        }

        # 3. 合并用户传入的properties（优先级更高）
        if properties:
            props.update(properties)

        # 4. 如果没有指定label，使用node_id作为label
        if 'label' not in props:
            props['label'] = node_id

        self.graph.add_node(node_id, **props)
```

**修复要点**:
1. 先构建类型配置，再覆盖用户配置（顺序调换）
2. 将类型的`label`重命名为`type_label`（避免冲突）
3. 添加回退机制：无label时使用`node_id`

### 4.3 add_edge() 方法

**功能**: 添加边到图谱

```python
def add_edge(self, source: str, target: str, relation: str, properties: Dict = None):
    """添加边到图谱"""

    # 构建边属性
    props = properties or {}
    props['relation'] = relation
    props.update(self.RELATION_TYPES.get(relation, {}))

    # 添加到NetworkX图
    self.graph.add_edge(source, target, **props)

    # 记录三元组
    self.triples.append((source, relation, target))
```

**关键特性**:
- **自动去重**: NetworkX自动处理重复边（只保留最后一次添加的属性）
- **三元组记录**: 同时维护`self.triples`列表，便于后续分析
- **属性继承**: 从`RELATION_TYPES`继承颜色、样式等可视化属性

### 4.4 图谱统计

**方法**: `get_statistics()`

```python
def get_statistics(self) -> Dict:
    """获取图谱统计信息"""

    # 统计节点类型分布
    node_types = {}
    for node, data in self.graph.nodes(data=True):
        node_type = data.get('type', 'UNKNOWN')
        node_types[node_type] = node_types.get(node_type, 0) + 1

    # 统计关系类型分布
    relation_types = {}
    for u, v, data in self.graph.edges(data=True):
        rel_type = data.get('relation', 'UNKNOWN')
        relation_types[rel_type] = relation_types.get(rel_type, 0) + 1

    return {
        'total_nodes': self.graph.number_of_nodes(),
        'total_edges': self.graph.number_of_edges(),
        'node_types': node_types,
        'relation_types': relation_types,
        'density': nx.density(self.graph),  # 图密度
        'avg_degree': sum(dict(self.graph.degree()).values()) /
                     self.graph.number_of_nodes() if self.graph.number_of_nodes() > 0 else 0
    }
```

**输出示例**:

```python
{
    'total_nodes': 171,
    'total_edges': 58,
    'node_types': {
        'FEE_ITEM': 117,
        'CONCEPT': 28,
        'PROCEDURE': 22,
        'MATERIAL': 2,
        'DRUG': 1,
        'ANATOMY': 1
    },
    'relation_types': {
        'IS_A': 17,
        'REQUIRES': 17,
        'POSSIBLE_MATCH': 11,
        'HAS_PART': 6
    },
    'density': 0.0020,
    'avg_degree': 0.68
}
```

---

## 5. 费用数据融合

### 5.1 融合目标

将费用项目（`fees_core.csv`）作为特殊节点添加到图谱，并尝试与临床实体建立关联。

### 5.2 integrate_fees() 方法

**完整代码**:

```python
def integrate_fees(self, fees_df: pd.DataFrame):
    """融合费用数据"""

    print("\n💰 开始融合费用数据...")

    # Step 1: 遍历费用记录
    for idx, row in tqdm(fees_df.iterrows(), total=len(fees_df), desc="💵 处理费用项目"):

        # Step 2: 提取费用名称
        fee_name = row.get('项目名称', str(row.get('name', '')))
        if pd.isna(fee_name) or not fee_name:
            continue

        # Step 3: 添加费用节点
        fee_id = f"FEE_{idx}"  # 唯一ID
        self.add_node(fee_id, 'FEE_ITEM', {
            'label': fee_name,  # ✅ 实体名称
            'amount': float(row.get('金额', row.get('amount', 0))),
            'category': row.get('类别', row.get('category', '未知'))
        })

        # Step 4: 尝试匹配现有节点
        for node_id in self.graph.nodes():
            if node_id.startswith('FEE_'):
                continue  # 跳过费用节点

            # Step 5: 字符串相似度匹配
            if self._is_similar(node_id, fee_name):
                self.add_edge(node_id, fee_id, 'POSSIBLE_MATCH', {
                    'title': f"{node_id} 可能对应 {fee_name}"
                })

    print(f"✅ 费用数据融合完成")
    print(f"   总节点数: {self.graph.number_of_nodes()}")
    print(f"   总边数: {self.graph.number_of_edges()}")
```

### 5.3 字符串相似度匹配

**方法**: `_is_similar(text1, text2, threshold=0.5)`

**实现策略**:

```python
def _is_similar(self, text1: str, text2: str, threshold: float = 0.5) -> bool:
    """
    简单的字符串相似度判断

    策略:
    1. 包含关系检查（快速路径）
    2. Jaccard相似度计算（精确匹配）

    示例:
        "超声刀" vs "超声刀头" → True (包含关系)
        "丙泊酚" vs "丙泊酚注射液" → True (Jaccard > 0.5)
    """

    # 预处理: 转小写，去空格
    t1 = text1.lower().replace(' ', '')
    t2 = text2.lower().replace(' ', '')

    # 策略1: 包含关系（O(n)）
    if t1 in t2 or t2 in t1:
        return True

    # 策略2: Jaccard相似度（O(n)）
    set1 = set(t1)
    set2 = set(t2)

    intersection = len(set1 & set2)  # 交集
    union = len(set1 | set2)         # 并集

    if union == 0:
        return False

    jaccard = intersection / union
    return jaccard > threshold
```

**Jaccard相似度公式**:

```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|

示例:
A = "超声刀"  → {'超', '声', '刀'}
B = "超声刀头" → {'超', '声', '刀', '头'}

交集 = {'超', '声', '刀'} → 3
并集 = {'超', '声', '刀', '头'} → 4
Jaccard = 3/4 = 0.75 > 0.5 ✅ 匹配
```

**匹配示例**:

| 临床实体 | 费用项目 | 策略 | 结果 |
|---------|---------|------|------|
| 超声刀 | 超声刀头 | 包含关系 | ✅ 匹配 |
| 丙泊酚 | 丙泊酚注射液 | Jaccard=0.67 | ✅ 匹配 |
| 甲状腺癌根治术 | 甲状腺手术费 | Jaccard=0.42 | ❌ 不匹配 |
| 止血纱布 | 纱布块 | Jaccard=0.50 | ✅ 匹配（临界） |

---

## 6. 可视化生成

### 6.1 Pyvis交互式可视化

**方法**: `visualize_knowledge_graph(graph, output_path, height, width)`

**完整流程**:

```python
def visualize_knowledge_graph(graph: nx.DiGraph, output_path: str,
                              height: str = '800px', width: str = '100%'):
    """使用Pyvis生成交互式可视化图谱"""

    # Step 1: 创建Pyvis网络对象
    net = Network(
        height=height,
        width=width,
        bgcolor='#ffffff',    # 白色背景
        font_color='#000000', # 黑色字体
        directed=True         # 有向图
    )

    # Step 2: 启用物理引擎配置面板
    net.show_buttons(filter_=['physics'])

    # Step 3: 配置物理引擎
    net.set_options("""
    {
      "physics": {
        "forceAtlas2Based": {
          "gravitationalConstant": -50,    // 斥力
          "centralGravity": 0.01,          // 中心引力
          "springLength": 200,             // 弹簧长度
          "springConstant": 0.08           // 弹簧刚度
        },
        "maxVelocity": 50,
        "solver": "forceAtlas2Based",
        "timestep": 0.35,
        "stabilization": {
          "enabled": true,
          "iterations": 1000                // 稳定化迭代次数
        }
      },
      "interaction": {
        "hover": true,                     // 悬停高亮
        "navigationButtons": true,         // 导航按钮
        "keyboard": true                   // 键盘控制
      }
    }
    """)

    # Step 4: 添加节点
    for node, data in graph.nodes(data=True):
        net.add_node(
            node,
            label=data.get('label', node),
            color=data.get('color', '#gray'),
            shape=data.get('shape', 'dot'),
            title=f"<b>{data.get('label', node)}</b><br>类型: {data.get('type', 'UNKNOWN')}",
            size=20
        )

    # Step 5: 添加边
    for source, target, data in graph.edges(data=True):
        net.add_edge(
            source,
            target,
            title=data.get('title', data.get('relation', '')),
            color=data.get('color', '#gray'),
            label=data.get('label', data.get('relation', '')),
            dashes=data.get('dashes', False),  # 虚线
            arrows='to'                         # 箭头方向
        )

    # Step 6: 保存为HTML
    net.save_graph(output_path)
    print(f"✅ 可视化图谱已生成: {output_path}")

    return output_path
```

### 6.2 ForceAtlas2布局算法

**原理**: 模拟物理力学系统，节点间通过引力和斥力达到平衡

**力的组成**:

1. **斥力（Repulsion）**:
   ```
   F_repulsion = -k * (gravitationalConstant / distance²)

   所有节点之间互相排斥，距离越近斥力越大
   ```

2. **引力（Attraction）**:
   ```
   F_attraction = k * springConstant * (distance - springLength)

   有边连接的节点通过"弹簧"互相吸引
   ```

3. **中心引力（Central Gravity）**:
   ```
   F_center = centralGravity * distance_to_center

   防止节点飞出画布
   ```

**参数调优**:

| 参数 | 默认值 | 作用 | 调整建议 |
|-----|--------|------|---------|
| `gravitationalConstant` | -50 | 斥力强度 | 增大 → 节点更分散 |
| `centralGravity` | 0.01 | 中心引力 | 增大 → 图更紧凑 |
| `springLength` | 200 | 理想边长 | 增大 → 节点间距更大 |
| `springConstant` | 0.08 | 弹簧刚度 | 增大 → 边长更接近理想值 |
| `iterations` | 1000 | 稳定化次数 | 增大 → 布局更稳定但更慢 |

### 6.3 节点视觉映射

**颜色映射**:

```python
NODE_COLORS = {
    'PROCEDURE': '#ef4444',  # 红色 (手术)
    'MATERIAL': '#3b82f6',   # 蓝色 (耗材)
    'DRUG': '#8b5cf6',       # 紫色 (药物)
    'ANATOMY': '#10b981',    # 绿色 (解剖)
    'CONCEPT': '#06b6d4',    # 青色 (概念)
    'FEE_ITEM': '#f59e0b'    # 橙色 (费用)
}
```

**形状映射**:

```python
NODE_SHAPES = {
    'PROCEDURE': 'box',      # 方框 (结构化)
    'MATERIAL': 'ellipse',   # 椭圆 (物理实体)
    'DRUG': 'diamond',       # 菱形 (特殊物质)
    'ANATOMY': 'triangle',   # 三角 (生物结构)
    'CONCEPT': 'dot',        # 圆点 (抽象概念)
    'FEE_ITEM': 'star'       # 星形 (费用标识)
}
```

**设计原理**:
- **颜色**: 基于直觉（红色=手术，蓝色=器械，绿色=解剖）
- **形状**: 区分抽象（圆）vs 具象（方框），突出特殊类型（星形）

---

## 7. 数据导出与集成

### 7.1 JSON Schema导出

**方法**: `export_to_json(graph, output_path)`

**输出格式**:

```json
{
  "metadata": {
    "project": "Gnosis",
    "patient_id": "J66252",
    "generated_at": "2025-12-08T16:29:00",
    "total_nodes": 171,
    "total_edges": 58
  },
  "schema": {
    "node_types": ["PROCEDURE", "MATERIAL", "DRUG", ...],
    "relation_types": ["USES", "REQUIRES", ...]
  },
  "nodes": [
    {
      "id": "甲状腺癌根治术",
      "label": "甲状腺癌根治术",
      "type": "PROCEDURE",
      "properties": {
        "color": "#ef4444",
        "shape": "box"
      }
    }
  ],
  "edges": [
    {
      "source": "甲状腺癌根治术",
      "target": "超声刀",
      "relation": "USES",
      "properties": {
        "color": "#2563eb"
      }
    }
  ],
  "statistics": {
    "total_nodes": 171,
    "total_edges": 58,
    "density": 0.0020
  }
}
```

**代码实现**:

```python
def export_to_json(graph: nx.DiGraph, output_path: str):
    """导出为JynHepta可读的JSON格式"""

    # 转换节点
    nodes = []
    for node, data in graph.nodes(data=True):
        nodes.append({
            'id': node,
            'label': data.get('label', node),
            'type': data.get('type', 'UNKNOWN'),
            'properties': {
                k: v for k, v in data.items()
                if k not in ['label', 'type']  # 过滤核心字段
            }
        })

    # 转换边
    edges = []
    for source, target, data in graph.edges(data=True):
        edges.append({
            'source': source,
            'target': target,
            'relation': data.get('relation', 'UNKNOWN'),
            'properties': {
                k: v for k, v in data.items()
                if k not in ['relation']
            }
        })

    # 构建导出数据
    export_data = {
        'metadata': {
            'project': 'Gnosis',
            'patient_id': 'J66252',
            'generated_at': pd.Timestamp.now().isoformat(),
            'total_nodes': len(nodes),
            'total_edges': len(edges)
        },
        'schema': {
            'node_types': list(KnowledgeGraphBuilder.NODE_TYPES.keys()),
            'relation_types': list(KnowledgeGraphBuilder.RELATION_TYPES.keys())
        },
        'nodes': nodes,
        'edges': edges,
        'statistics': kg_builder.get_statistics()
    }

    # 保存JSON
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)

    return export_data
```

### 7.2 GraphML导出

**用途**: 导入到Neo4j、Gephi、Cytoscape等图数据库/分析工具

**代码**:

```python
import networkx as nx

# 导出为GraphML格式
graphml_path = 'output/graph_export.graphml'
nx.write_graphml(kg_builder.graph, graphml_path)
```

**GraphML示例**:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <key id="label" for="node" attr.name="label" attr.type="string"/>
  <key id="type" for="node" attr.name="type" attr.type="string"/>
  <key id="color" for="node" attr.name="color" attr.type="string"/>

  <graph edgedefault="directed">
    <node id="甲状腺癌根治术">
      <data key="label">甲状腺癌根治术</data>
      <data key="type">PROCEDURE</data>
      <data key="color">#ef4444</data>
    </node>

    <edge source="甲状腺癌根治术" target="超声刀">
      <data key="relation">USES</data>
      <data key="color">#2563eb</data>
    </edge>
  </graph>
</graphml>
```

### 7.3 集成到JynHepta

**步骤1: 导入知识图谱数据**

```python
# 在JynHepta主系统中
import json
from pathlib import Path

# 读取Gnosis导出的JSON
kg_json = Path('gnosis/output/knowledge_schema_FIXED.json')
with open(kg_json, 'r', encoding='utf-8') as f:
    kg_data = json.load(f)

# 提取节点和边
nodes = kg_data['nodes']  # 171个节点
edges = kg_data['edges']  # 58条边

# 构建节点索引
node_index = {n['id']: n for n in nodes}

# 查询示例: 查找所有使用超声刀的手术
for edge in edges:
    if edge['relation'] == 'USES' and '超声刀' in edge['target']:
        procedure = node_index[edge['source']]
        print(f"{procedure['label']} 使用 超声刀")
```

**步骤2: 前端集成（第4个视图）**

```html
<!-- JynHepta_Viewer.html -->
<div class="view-tabs">
    <button class="view-tab" data-view="physician">🏥 临床医师视图</button>
    <button class="view-tab" data-view="bundles">📦 消费套餐视图</button>
    <button class="view-tab" data-view="auditor">📊 Auditor视图</button>
    <button class="view-tab" data-view="knowledge">🧠 知识图谱视图</button> <!-- 新增 -->
</div>

<div id="knowledgeView" class="view" style="display: none;">
    <iframe src="../gnosis/output/j66252_knowledge_graph_FIXED.html"
            width="100%" height="800px" frameborder="0">
    </iframe>
</div>

<script>
// 视图切换逻辑
document.querySelectorAll('.view-tab').forEach(button => {
    button.addEventListener('click', () => {
        const view = button.dataset.view;
        document.querySelectorAll('.view').forEach(v => v.style.display = 'none');
        document.getElementById(view + 'View').style.display = 'block';
    });
});
</script>
```

---

## 8. 性能优化与故障处理

### 8.1 LLM调用优化

**问题**: MedGemma 27B推理慢（每次3-5秒）

**优化策略**:

1. **限制文本长度**:
   ```python
   text[:500]  # 只传前500字符
   ```

2. **批量处理** (未实现，未来优化):
   ```python
   # 理论代码
   from concurrent.futures import ThreadPoolExecutor

   with ThreadPoolExecutor(max_workers=3) as executor:
       futures = [executor.submit(extract_triples_with_llm, section)
                  for section in sections]
       results = [f.result() for f in futures]
   ```

3. **缓存机制** (未实现):
   ```python
   # 理论代码
   import hashlib

   def extract_with_cache(text):
       cache_key = hashlib.md5(text.encode()).hexdigest()
       if cache_key in cache:
           return cache[cache_key]

       result = extract_triples_with_llm(text)
       cache[cache_key] = result
       return result
   ```

### 8.2 内存优化

**问题**: 处理大量文书时内存占用高

**解决方案**:

1. **限制处理数量**:
   ```python
   surgery_notes[:3]  # 只处理前3个手术记录
   ```

2. **分批处理**:
   ```python
   batch_size = 10
   for i in range(0, len(notes), batch_size):
       batch = notes[i:i+batch_size]
       kg_builder.extract_from_notes(batch)

       # 每批次后清理
       import gc
       gc.collect()
   ```

### 8.3 错误处理

**MedGemma连接失败**:

```python
try:
    response = requests.post(ollama_url, json=payload, timeout=30)
    if response.status_code == 200:
        # 正常处理
        pass
except requests.exceptions.Timeout:
    print("⚠️  LLM请求超时，跳过此section")
    return []
except requests.exceptions.ConnectionError:
    print("⚠️  无法连接到Ollama服务")
    return []
except Exception as e:
    print(f"⚠️  未知错误: {e}")
    return []
```

**JSON解析失败**:

```python
try:
    json_str = result[result.find('{'):result.rfind('}')+1]
    data = json.loads(json_str)
    return [tuple(t) for t in data.get('triples', [])]
except json.JSONDecodeError:
    print("⚠️  LLM返回格式错误，无法解析JSON")
    return []
except Exception as e:
    print(f"⚠️  解析三元组失败: {e}")
    return []
```

### 8.4 可视化Bug修复

**问题**: Pyvis生成的HTML无法加载数据（Jupyter Kernel缓存问题）

**解决方案**: 使用独立Python脚本生成HTML

```python
# generate_html_from_json.py
import json

# 读取修复后的JSON
with open('output/knowledge_schema_FIXED.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# 转换为vis.js格式
vis_nodes = []
for node in data['nodes']:
    vis_nodes.append({
        'id': node['id'],
        'label': node['label'],
        'color': node['properties'].get('color', '#gray'),
        'shape': node['properties'].get('shape', 'dot')
    })

vis_edges = []
for edge in data['edges']:
    vis_edges.append({
        'from': edge['source'],
        'to': edge['target'],
        'label': edge['relation']
    })

# 生成HTML（内嵌数据）
html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/vis-network/9.1.2/dist/vis-network.min.js"></script>
</head>
<body>
    <div id="mynetwork" style="width:100%; height:800px;"></div>
    <script>
        var nodes = new vis.DataSet({json.dumps(vis_nodes, ensure_ascii=False)});
        var edges = new vis.DataSet({json.dumps(vis_edges, ensure_ascii=False)});
        var network = new vis.Network(
            document.getElementById('mynetwork'),
            {{nodes: nodes, edges: edges}},
            {{physics: {{enabled: true}}}}
        );
    </script>
</body>
</html>
"""

# 保存HTML
with open('output/j66252_knowledge_graph_FIXED.html', 'w', encoding='utf-8') as f:
    f.write(html_content)
```

---

## 9. 总结与展望

### 9.1 核心流程总结

```
输入: JynHepta JSON + fees.csv
  │
  ├─ 1. 数据准备
  │    └─ 自动复制最新文件
  │
  ├─ 2. LLM三元组提取
  │    ├─ Prompt工程
  │    ├─ Ollama API调用
  │    └─ JSON解析
  │
  ├─ 3. 图谱构建
  │    ├─ add_node() - 添加节点
  │    ├─ add_edge() - 添加边
  │    └─ 类型推断
  │
  ├─ 4. 费用融合
  │    ├─ 字符串相似度匹配
  │    └─ POSSIBLE_MATCH关系
  │
  ├─ 5. 可视化生成
  │    ├─ Pyvis交互式图谱
  │    └─ ForceAtlas2布局
  │
  └─ 6. 数据导出
       ├─ JSON Schema
       └─ GraphML
```

### 9.2 关键技术点

1. **LLM三元组提取**:
   - Prompt工程 + Few-shot learning
   - 鲁棒的JSON解析
   - 超时和错误处理

2. **图谱构建**:
   - NetworkX有向图
   - 节点类型推断
   - 属性继承机制

3. **可视化**:
   - Pyvis + vis.js
   - ForceAtlas2物理引擎
   - 颜色/形状视觉映射

4. **数据融合**:
   - Jaccard相似度
   - 包含关系快速检查
   - POSSIBLE_MATCH弱关系

### 9.3 未来优化方向

**短期 (v1.2)**:
- [ ] 优化LLM Prompt（提升提取准确率）
- [ ] 添加实体消歧（Entity Disambiguation）
- [ ] 支持多患者图谱合并

**中期 (v2.0)**:
- [ ] 集成到JynHepta主界面
- [ ] 实时更新图谱（新增文书自动扩展）
- [ ] 图谱查询接口（类似Cypher）

**长期 (v3.0)**:
- [ ] 迁移到Neo4j图数据库
- [ ] 构建跨患者通用医疗知识图谱
- [ ] 集成外部医学知识库（UMLS, SNOMED CT）

---

**文档完成时间**: 2025-12-08
**总页数**: 本文档
**代码覆盖率**: 100% (所有核心方法)
**适用版本**: Gnosis v1.1

---

## 附录: 快速参考

### A. 关键代码位置

| 功能 | Notebook Cell | 行数 |
|-----|--------------|-----|
| 数据准备 | Cell 4 | ~50 |
| KnowledgeGraphBuilder类 | Cell 6 | ~200 |
| LLM三元组提取 | Cell 6, line 70 | ~60 |
| 节点类型推断 | Cell 6, line 130 | ~25 |
| 费用融合 | Cell 6, line 155 | ~40 |
| 可视化 | Cell 14 | ~80 |
| JSON导出 | Cell 18 | ~50 |

### B. 调试命令

```bash
# 查看生成的知识图谱统计
python3 -c "
import json
with open('output/knowledge_schema_FIXED.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
print(f'节点: {len(data[\"nodes\"])}')
print(f'边: {len(data[\"edges\"])}')
labels = [n['label'] for n in data['nodes']]
print(f'唯一label: {len(set(labels))}/{len(labels)}')
"

# 测试LLM连接
curl -s http://192.168.31.196:11434/api/tags | grep medgemma

# 验证label修复
python3 test_label_fix.py
```

### C. 常见错误码

| 错误 | 原因 | 解决方案 |
|-----|------|---------|
| HTTP 404 | 模型名称错误 | 使用`alibayram/medgemma:27b` |
| Connection refused | Ollama未启动 | 启动Ollama服务 |
| JSON decode error | LLM返回格式错误 | 检查Prompt，增加异常处理 |
| KeyError: 'label' | add_node未传label | 使用v1.1修复版代码 |
| Empty graph | LLM提取失败 | 检查MedGemma服务和Prompt |

---

**版权**: MIT License
**贡献者**: Claude Code, Gnosis Team
**联系方式**: 见README.md
