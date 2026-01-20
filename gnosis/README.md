# 🧠 Gnosis - 医疗知识图谱构建器

**项目名称**: Gnosis (希腊语: γνῶσις, 意为"知识")
**版本**: v1.0.0
**创建日期**: 2025-12-05

---

## 📖 项目简介

Gnosis 是一个基于 LLM 的医疗知识图谱自动构建系统,能够从临床文书中提取实体与关系,构建可视化的医疗知识网络。

### 核心功能
- 🤖 **LLM驱动**: 使用 MedGemma 自动提取医疗三元组
- 📊 **知识图谱**: 基于 NetworkX 构建医疗实体关系网络
- 🎨 **交互可视化**: 使用 Pyvis 生成可拖拽、可缩放的图谱界面
- 💰 **费用融合**: 自动关联临床实体与费用项目
- 🔗 **集成接口**: 导出 GraphML 和 JSON 格式供 JynHepta 集成

---

## 🏗️ 项目结构

```
gnosis/
├── Gnosis_KG_Builder.ipynb    # 主Notebook (一键运行)
├── README.md                   # 本文档
├── data/                       # 数据目录 (自动创建)
│   ├── jynhepta_analysis.json  # JynHepta分析数据
│   └── fees_core.csv           # 费用数据
└── output/                     # 输出目录 (自动创建)
    ├── j66252_knowledge_graph.html    # 交互式可视化
    ├── graph_export.graphml           # 图数据库格式
    └── knowledge_schema.json          # 轻量级JSON格式
```

---

## 🚀 快速开始

### 前置条件
1. **Python环境**: Python 3.9+
2. **MedGemma服务**: Ollama运行在 `http://192.168.31.196:11434`
3. **数据准备**: 已运行 JynHepta 生成 J66252 患者分析JSON

### 一键运行

```bash
# 1. 进入gnosis目录
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis

# 2. 启动Jupyter Notebook
jupyter notebook Gnosis_KG_Builder.ipynb

# 3. 点击 "Run All" 或逐个运行Cell
```

**预计耗时**: 2-5分钟 (取决于LLM响应速度)

---

## 📊 知识图谱Schema

### 节点类型 (Node Types)

| 类型 | 说明 | 颜色 | 形状 | 示例 |
|------|------|------|------|------|
| `PROCEDURE` | 手术/操作 | 🔴 红色 | 方框 | 甲状腺癌根治术 |
| `MATERIAL` | 耗材/器械 | 🔵 蓝色 | 椭圆 | 超声刀、缝线 |
| `DRUG` | 药物 | 🟣 紫色 | 菱形 | 丙泊酚、血凝酶 |
| `ANATOMY` | 解剖部位 | 🟢 绿色 | 三角 | 甲状腺、颈白线 |
| `CONCEPT` | 概念/动作 | 🔵 青色 | 圆点 | 切开、止血、缝合 |
| `FEE_ITEM` | 费用项目 | 🟡 橙色 | 星形 | 手术费、材料费 |

### 关系类型 (Relation Types)

| 关系 | 说明 | 颜色 | 样式 | 示例 |
|------|------|------|------|------|
| `REQUIRES` | 需要/依赖 | 🔴 红色 | 实线 | 手术 REQUIRES 麻醉 |
| `USES` | 使用 | 🔵 蓝色 | 实线 | 手术 USES 超声刀 |
| `PERFORMED_ON` | 作用于 | 🟣 紫色 | 实线 | 手术 PERFORMED_ON 甲状腺 |
| `ACTS_ON` | 操作 | 🟠 橙色 | 实线 | 切开 ACTS_ON 颈白线 |
| `HAS_PART` | 包含 | 🟢 绿色 | 实线 | 甲状腺 HAS_PART 左叶 |
| `POSSIBLE_MATCH` | 可能匹配 | ⚪ 灰色 | 虚线 | 超声刀 ↔ 超声刀头(费用) |

---

## 🎯 核心功能详解

### 1. 自动数据迁移

```python
def setup_data_directory():
    """
    自动从输出目录寻找最新JynHepta JSON
    自动复制费用数据
    """
```

**功能**:
- 查找 `/home/oala/ProjectShi_RAG/output/` 下最新的JSON
- 复制到 `gnosis/data/`
- 加载费用数据 `fees_core.csv`

### 2. LLM三元组提取

```python
def extract_triples_with_llm(text: str, context: str):
    """
    使用MedGemma提取【主体-关系-客体】三元组

    输入: "使用超声刀切开甲状腺"
    输出: [
        ("手术", "USES", "超声刀"),
        ("切开", "ACTS_ON", "甲状腺")
    ]
    """
```

**Prompt设计**:
```
你是一个医疗知识图谱专家。请从以下临床文书中提取【实体-关系-实体】三元组。

提取规则:
1. 识别医疗实体: 手术名称、器械、药物、解剖部位、医疗动作
2. 识别关系: USES(使用), PERFORMED_ON(作用于), REQUIRES(需要)
3. 返回JSON格式: {"triples": [["主体", "关系", "客体"], ...]}

示例:
- "使用超声刀切开甲状腺" → ["手术", "USES", "超声刀"], ["切开", "ACTS_ON", "甲状腺"]
```

### 3. 费用数据融合

```python
def integrate_fees(fees_df: pd.DataFrame):
    """
    将费用项目添加到图谱
    自动匹配临床实体与费用项目
    """
```

**匹配策略**:
- 字符串包含: "超声刀" ↔ "超声刀头"
- Jaccard相似度: 计算字符集合交并比
- 阈值: 0.5 (可调整)

### 4. 交互式可视化

```python
def visualize_knowledge_graph(graph, output_path):
    """
    生成HTML交互式图谱

    功能:
    - 拖拽节点
    - 滚轮缩放
    - 悬停查看详情
    - 调整物理引擎参数
    """
```

**物理引擎配置**:
- 使用 ForceAtlas2 算法
- 引力常数: -50
- 弹簧长度: 200
- 稳定迭代: 1000次

---

## 📤 导出格式

### 1. GraphML (通用格式)

```xml
<graphml>
  <node id="甲状腺癌根治术" label="PROCEDURE">
    <data key="color">#ef4444</data>
  </node>
  <edge source="手术" target="超声刀" label="USES"/>
</graphml>
```

**用途**: 导入 Neo4j, Gephi, Cytoscape 等图数据库/分析工具

### 2. JSON Schema (轻量级)

```json
{
  "metadata": {
    "project": "Gnosis",
    "patient_id": "J66252",
    "total_nodes": 150,
    "total_edges": 200
  },
  "nodes": [
    {
      "id": "甲状腺癌根治术",
      "label": "甲状腺癌根治术",
      "type": "PROCEDURE"
    }
  ],
  "edges": [
    {
      "source": "手术",
      "target": "超声刀",
      "relation": "USES"
    }
  ]
}
```

**用途**: JynHepta主系统集成、前端可视化

---

## 🔗 集成到JynHepta

### 步骤1: 导入知识图谱数据

```python
import json

# 读取Gnosis导出的JSON
with open('gnosis/output/knowledge_schema.json', 'r') as f:
    kg_data = json.load(f)

# 在JynHepta中使用
nodes = kg_data['nodes']
edges = kg_data['edges']
```

### 步骤2: 添加第4个视图

在 `JynHepta_Viewer.html` 中添加:

```html
<button class="view-tab" data-view="knowledge">
    🧠 知识图谱视图<br><small>实体关系网络</small>
</button>

<div id="knowledgeView" class="view">
    <iframe src="../gnosis/output/j66252_knowledge_graph.html"
            width="100%" height="800px"></iframe>
</div>
```

### 步骤3: 未来升级 (Neo4j)

```bash
# 导入到Neo4j
neo4j-admin import --nodes=gnosis/output/graph_export.graphml

# Cypher查询示例
MATCH (p:PROCEDURE)-[:USES]->(m:MATERIAL)
WHERE p.label CONTAINS '甲状腺'
RETURN p, m
```

---

## 📊 预期输出

运行完成后,你将看到:

```
========================================
📊 Gnosis 知识图谱统计
========================================

总节点数: 150
总边数: 200
图密度: 0.0089
平均度数: 2.67

节点类型分布:
  手术/操作    : 45
  耗材        : 38
  费用项目    : 30
  概念/动作    : 20
  药物        : 12
  解剖部位    :  5

关系类型分布:
  使用        : 85
  需要        : 45
  作用于      : 35
  可能匹配    : 25
  包含        : 10
```

**可视化效果**:
- 彩色节点按类型分布
- 箭头清晰显示关系方向
- 可拖拽调整布局
- 悬停显示节点详情

---

## 🐛 常见问题

### 问题1: MedGemma连接失败

**错误**: `⚠️ LLM调用失败: Connection refused`

**解决方案**:
```bash
# 检查Ollama服务
curl http://192.168.31.196:11434/api/tags

# 如果未启动,修改Notebook中的URL
ollama_url='http://localhost:11434'  # 改为本地
```

### 问题2: JSON文件未找到

**错误**: `❌ 未找到JynHepta JSON文件`

**解决方案**:
```bash
# 先运行JynHepta生成数据
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh

# 或手动指定JSON路径
json_path = Path('/path/to/your/json')
```

### 问题3: 可视化图谱为空

**原因**: LLM提取失败或返回格式错误

**调试**:
```python
# 在Notebook中检查
print(f"提取的三元组数量: {len(kg_builder.triples)}")

# 查看原始LLM响应
# 在extract_triples_with_llm中添加: print(result)
```

### 问题4: 内存不足

**解决方案**:
```python
# 限制处理的文书数量
surgery_notes = surgery_notes[:3]  # 只处理前3个手术记录

# 或分批处理
for i in range(0, len(notes), 10):
    batch = notes[i:i+10]
    kg_builder.extract_from_notes(batch)
```

---

## 🎯 未来优化方向

### 短期 (v1.1)
- [ ] 优化LLM Prompt提升提取准确率
- [ ] 添加实体消歧 (Entity Disambiguation)
- [ ] 支持多患者知识图谱合并
- [ ] 添加图谱查询接口 (类似Cypher)

### 中期 (v2.0)
- [ ] 集成到JynHepta主界面
- [ ] 支持实时更新 (新增文书自动扩展图谱)
- [ ] 添加图谱推理功能 (路径查询、模式识别)
- [ ] 优化可视化 (分层布局、社区检测)

### 长期 (v3.0)
- [ ] 迁移到Neo4j图数据库
- [ ] 构建跨患者通用医疗知识图谱
- [ ] 支持更多关系类型 (CAUSES, TREATS, DIAGNOSES)
- [ ] 集成外部医学知识库 (UMLS, SNOMED CT)

---

## 📚 技术栈

| 组件 | 技术 | 版本 | 说明 |
|------|------|------|------|
| 图结构 | NetworkX | 3.0+ | 图数据结构和算法 |
| 可视化 | Pyvis | 0.3+ | 交互式网络图 |
| LLM | MedGemma | 27B | 医疗领域大模型 |
| 数据处理 | Pandas | 2.0+ | 结构化数据处理 |
| 接口 | Ollama API | - | LLM推理接口 |

---

## 👥 贡献指南

欢迎提交Issue和Pull Request!

**开发流程**:
1. Fork本项目
2. 创建特性分支: `git checkout -b feature/新功能`
3. 提交更改: `git commit -m 'Add 新功能'`
4. 推送分支: `git push origin feature/新功能`
5. 提交PR

---

## 📄 许可证

MIT License

---

## 📞 联系方式

- **项目**: JynHepta / Gnosis
- **创建**: 2025-12-05
- **文档**: README.md

---

**开始构建你的医疗知识图谱吧!** 🚀
