# 🚀 Gnosis 快速启动指南

5分钟内构建你的第一个医疗知识图谱!

---

## ⚡ 一键运行

```bash
# 1. 进入gnosis目录
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis

# 2. 启动Jupyter Notebook
jupyter notebook Gnosis_KG_Builder.ipynb
```

然后在浏览器中点击 **"Run All"** (或 Cell → Run All)

**就这么简单!** 🎉

---

## 📊 你将看到什么?

### 步骤1: 数据准备 (10秒)
```
✅ 依赖导入成功
📂 目录结构创建完成
✅ 复制最新JSON: JynHepta_Analysis_J66252_20251205_172519.json
   大小: 232.0 KB
✅ 复制费用数据: fees_core.csv
   费用记录: 117 条
```

### 步骤2: 知识提取 (1-2分钟)
```
🔍 开始从临床文书提取三元组...
🔬 分析手术记录: 100%|██████████| 3/3
✅ 从手术记录提取完成
   当前节点数: 45
   当前边数: 58
```

### 步骤3: 费用融合 (30秒)
```
💰 开始融合费用数据...
💵 处理费用项目: 100%|██████████| 117/117
✅ 费用数据融合完成
   总节点数: 162
   总边数: 178
```

### 步骤4: 图谱统计
```
============================================================
📊 Gnosis 知识图谱统计
============================================================

总节点数: 162
总边数: 178
图密度: 0.0068
平均度数: 2.20

节点类型分布:
  费用项目    : 117
  手术/操作   :  18
  耗材        :  15
  概念/动作   :   8
  药物        :   3
  解剖部位    :   1

关系类型分布:
  可能匹配    :  95
  使用        :  42
  需要        :  28
  作用于      :  13
```

### 步骤5: 交互式可视化

在Notebook底部你会看到一个**可拖拽的彩色知识图谱**:

- 🔴 **红色方框** = 甲状腺癌根治术 (手术)
- 🔵 **蓝色椭圆** = 超声刀、缝线 (耗材)
- 🟣 **紫色菱形** = 丙泊酚、血凝酶 (药物)
- 🟡 **橙色星形** = 手术费、材料费 (费用)

**交互功能**:
- 🖱️ 拖拽节点移动
- 🔍 滚轮缩放图谱
- 💡 悬停查看详情
- ⚙️ 右上角调整物理引擎

---

## 📁 生成的文件

```
gnosis/
├── data/
│   ├── jynhepta_analysis.json    ← 自动复制
│   └── fees_core.csv              ← 自动复制
└── output/
    ├── j66252_knowledge_graph.html    ← 🎨 交互式可视化
    ├── graph_export.graphml           ← 📊 图数据库格式
    └── knowledge_schema.json          ← 🔗 JynHepta集成
```

---

## 🎯 预期结果

你将看到一个展示了以下关系的知识图谱:

```
甲状腺癌根治术 (PROCEDURE)
    ├─ USES ────→ 超声刀 (MATERIAL)
    │                └─ POSSIBLE_MATCH ──→ 超声刀头 (FEE_ITEM: ¥3500)
    ├─ REQUIRES ─→ 全身麻醉 (CONCEPT)
    │                └─ USES ──→ 丙泊酚 (DRUG)
    │                              └─ POSSIBLE_MATCH ──→ 丙泊酚注射 (FEE_ITEM: ¥150)
    └─ PERFORMED_ON ──→ 甲状腺 (ANATOMY)
```

---

## 🐛 遇到问题?

### 问题1: Jupyter无法启动

```bash
# 安装Jupyter
pip install jupyter notebook

# 或使用conda
conda install jupyter
```

### 问题2: 依赖安装失败

```bash
# 手动安装所有依赖
pip install networkx pyvis pandas tqdm requests
```

### 问题3: MedGemma连接失败

```
⚠️ LLM调用失败: Connection refused
```

**解决方案**:
1. 检查Ollama是否运行: `curl http://192.168.31.196:11434/api/tags`
2. 如果失败,图谱仍会生成,只是三元组提取会被跳过
3. 可以使用规则提取作为备选方案

### 问题4: 可视化图谱为空

**原因**: 可能LLM提取失败

**检查**:
```python
# 在Notebook中运行
print(f"节点数: {kg_builder.graph.number_of_nodes()}")
print(f"边数: {kg_builder.graph.number_of_edges()}")
```

如果都是0,说明提取失败,请检查MedGemma服务。

---

## 💡 进阶使用

### 查看提取的三元组

```python
# 在Notebook最后添加新Cell
for subject, relation, object in kg_builder.triples[:10]:
    print(f"{subject} --[{relation}]--> {object}")
```

### 导出特定节点类型

```python
# 只导出手术相关节点
procedures = [n for n, d in kg_builder.graph.nodes(data=True)
              if d.get('type') == 'PROCEDURE']
print(f"手术节点: {procedures}")
```

### 查询特定关系

```python
# 查找所有USES关系
for u, v, d in kg_builder.graph.edges(data=True):
    if d.get('relation') == 'USES':
        print(f"{u} 使用 {v}")
```

---

## 🎨 自定义配置

### 修改节点颜色

在Notebook中修改:

```python
KnowledgeGraphBuilder.NODE_TYPES['PROCEDURE']['color'] = '#ff0000'  # 改为纯红色
```

### 调整LLM参数

```python
kg_builder = KnowledgeGraphBuilder(
    ollama_url='http://localhost:11434',  # 使用本地Ollama
)

# 在extract_triples_with_llm中修改:
'options': {'temperature': 0.1, 'num_predict': 500}  # 更保守/更多输出
```

### 限制处理文书数量

```python
# 只处理前5个手术记录
surgery_notes = surgery_notes[:5]
```

---

## 📈 性能优化

### 加速LLM调用

```python
# 减少每次处理的文本长度
text[:200]  # 从500改为200

# 并行处理 (需要修改代码)
from concurrent.futures import ThreadPoolExecutor
```

### 减少内存占用

```python
# 分批处理文书
batch_size = 10
for i in range(0, len(notes), batch_size):
    batch = notes[i:i+batch_size]
    kg_builder.extract_from_notes(batch)
```

---

## 🔗 下一步

### 集成到JynHepta

1. 复制 `output/j66252_knowledge_graph.html` 到前端目录
2. 在 `JynHepta_Viewer.html` 中添加新视图
3. 加载 `knowledge_schema.json` 到主系统

### 扩展到更多患者

```python
# 修改患者ID
patient_ids = ['J66252', 'J40485', 'K03341']

for patient_id in patient_ids:
    # 加载该患者的JSON
    # 构建知识图谱
    # 合并到总图谱
```

### 导出到Neo4j

```bash
# 使用生成的graphml文件
neo4j-admin import --nodes=output/graph_export.graphml

# Cypher查询示例
MATCH (p:PROCEDURE)-[:USES]->(m:MATERIAL)
RETURN p.label, m.label
```

---

## ✅ 检查清单

运行前确认:
- [ ] Jupyter Notebook已安装
- [ ] 依赖包已安装 (networkx, pyvis, pandas, tqdm)
- [ ] JynHepta JSON文件存在于 `/home/oala/ProjectShi_RAG/output/`
- [ ] MedGemma服务运行中 (可选,不影响基本功能)

运行后验证:
- [ ] 看到彩色的知识图谱可视化
- [ ] `output/` 目录下有3个输出文件
- [ ] 图谱节点数 > 100
- [ ] 可以拖拽节点并缩放图谱

---

## 🎉 完成!

现在你已经拥有了一个**交互式的医疗知识图谱**!

你可以:
- 📊 探索临床实体之间的关系
- 💰 追溯费用项目到临床行为
- 🔍 发现隐藏的医疗模式
- 🔗 集成到JynHepta主系统

**Have fun exploring!** 🚀

---

需要帮助? 参考完整文档: `README.md`
