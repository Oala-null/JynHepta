# HTML可视化文件问题诊断报告

**问题**: 打开 `j66252_knowledge_graph.html` 后什么都不显示或显示重复节点
**诊断时间**: 2025-12-08
**状态**: ✅ 原因已确认，需要重新生成

---

## 🔍 问题诊断

### 1. HTML文件检查

**文件**: `/home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph.html`

**检查结果**:
```bash
$ wc -l j66252_knowledge_graph.html
233 j66252_knowledge_graph.html  # 文件存在且有内容
```

### 2. 数据内容分析

**问题确认**: HTML文件中的节点数据使用了**修复前的旧版本label**

查看第177行的nodes数据:
```javascript
nodes = new vis.DataSet([
  {"id": "手术", "label": "手术/操作", ...},          // ❌ 通用label
  {"id": "手术知情同意", "label": "手术/操作", ...},  // ❌ 重复
  {"id": "麻醉知情同意", "label": "概念/动作", ...},  // ❌ 重复
  {"id": "FEE_0", "label": "费用项目", ...},          // ❌ 重复
  {"id": "FEE_1", "label": "费用项目", ...},          // ❌ 重复
  ...
])
```

**所有节点的label都是类型名称，不是实体名称！**

### 3. 可视化效果

HTML文件**能够正常渲染**，但是：
- ✅ 图谱结构正常显示
- ✅ 节点和边都存在
- ❌ **所有节点显示相同的名称**（如117个"费用项目"）
- ❌ 无法区分不同节点，完全不可读

**这是典型的"label重复"问题**，与你报告的症状完全一致！

---

## 🎯 根本原因

### 时间线分析

1. **2025-12-05**: 使用旧版Notebook生成了HTML（label重复）
2. **2025-12-08**: 我们修复了Notebook中的`add_node()`方法
3. **当前**: HTML文件仍然是旧版本数据

**结论**: HTML文件**没有问题**，只是使用了修复前的旧数据。需要重新运行Notebook生成新版本。

---

## ✅ 解决方案

### 方案1: 重新运行Jupyter Notebook（推荐）⭐

这将生成包含正确label的新HTML文件。

#### 步骤详解

**1. 启动Jupyter Notebook**
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
jupyter notebook
```

浏览器会自动打开Jupyter界面，点击 `Gnosis_KG_Builder.ipynb`

**2. 重启Kernel（重要！）**

在Jupyter菜单栏:
- 点击 **Kernel → Restart & Clear Output**
- 在弹出的确认对话框中点击 **Restart**

等待看到提示: `Kernel restarting...`

**3. 运行全部Cell**

在Jupyter菜单栏:
- 点击 **Cell → Run All**

或者使用快捷键依次运行:
- 按 `Shift + Enter` 逐个运行每个Cell

**4. 等待完成（5-10分钟）**

你会看到进度条和输出信息:
```
📂 目录结构创建完成
✅ 复制最新JSON: JynHepta_Analysis_J66252_20251205_172519.json
✅ 依赖导入成功
✅ KnowledgeGraphBuilder 类定义完成
🔍 开始从临床文书提取三元组...
💰 开始融合费用数据...
✅ 可视化图谱已生成: .../j66252_knowledge_graph.html
```

**5. 验证新生成的HTML**

运行验证脚本:
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
python3 test_label_fix.py
```

**预期输出**:
```
✅ 修复成功！知识图谱label已全部正常化
   - 节点label显示实体名称
   - 唯一性比例 > 90%
   - 无通用label
```

**6. 在浏览器打开新HTML**

- Windows路径:
  ```
  file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph.html
  ```

- 或启动HTTP服务器:
  ```bash
  cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output
  python3 -m http.server 8080
  ```
  然后访问: `http://localhost:8080/j66252_knowledge_graph.html`

---

### 方案2: 快速验证（不调用LLM）

如果MedGemma服务不可用或只想快速测试修复效果，可以生成简化版图谱：

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
python3 << 'EOFPY'
import json
import pandas as pd
import networkx as nx
from pyvis.network import Network
from pathlib import Path

# 使用修复后的add_node方法
class KnowledgeGraphBuilder:
    NODE_TYPES = {
        'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
        'FEE_ITEM': {'color': '#f59e0b', 'shape': 'star', 'label': '费用项目'},
        'CONCEPT': {'color': '#06b6d4', 'shape': 'dot', 'label': '概念/动作'}
    }

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_node(self, node_id: str, node_type: str, properties: dict = None):
        """修复后的add_node方法"""
        if node_id not in self.graph:
            type_config = self.NODE_TYPES.get(node_type, {}).copy()
            props = {
                'type': node_type,
                'type_label': type_config.get('label', node_type),
                'color': type_config.get('color', '#gray'),
                'shape': type_config.get('shape', 'dot')
            }
            if properties:
                props.update(properties)
            if 'label' not in props:
                props['label'] = node_id
            self.graph.add_node(node_id, **props)

# 创建图谱（仅使用费用数据）
builder = KnowledgeGraphBuilder()

# 读取费用数据
fees_df = pd.read_csv('data/fees_core.csv')
print(f"✅ 读取费用数据: {len(fees_df)} 条")

# 添加前20个费用节点（演示）
for idx, row in fees_df.head(20).iterrows():
    fee_name = row.get('项目名称', '')
    if pd.isna(fee_name) or not fee_name:
        continue

    fee_id = f"FEE_{idx}"
    builder.add_node(fee_id, 'FEE_ITEM', {
        'label': fee_name,  # ✅ 使用实际费用名称
        'amount': float(row.get('金额', 0))
    })

# 添加几个手术节点
builder.add_node('甲状腺癌根治术', 'PROCEDURE', {'label': '甲状腺癌根治术'})
builder.add_node('淋巴结切除', 'PROCEDURE', {'label': '淋巴结切除'})

# 添加几个概念节点
builder.add_node('切开', 'CONCEPT', {'label': '切开'})
builder.add_node('止血', 'CONCEPT', {'label': '止血'})

print(f"✅ 图谱构建完成: {builder.graph.number_of_nodes()} 个节点")

# 生成可视化
net = Network(height='800px', width='100%', directed=True, bgcolor='#ffffff')
net.show_buttons(filter_=['physics'])

for node, data in builder.graph.nodes(data=True):
    net.add_node(
        node,
        label=data.get('label', node),  # ✅ 显示实际label
        color=data.get('color', '#gray'),
        shape=data.get('shape', 'dot'),
        title=f"<b>{data.get('label', node)}</b><br>类型: {data.get('type', 'UNKNOWN')}",
        size=20
    )

# 保存HTML
output_path = 'output/test_graph_fixed.html'
net.save_graph(output_path)
print(f"✅ 测试图谱已生成: {output_path}")

# 验证label
labels = [d['label'] for _, d in builder.graph.nodes(data=True)]
unique_labels = len(set(labels))
print(f"\n📊 Label唯一性: {unique_labels}/{len(labels)} ({unique_labels/len(labels)*100:.1f}%)")

# 显示前10个节点的label
print("\n前10个节点的label:")
for i, (node, data) in enumerate(list(builder.graph.nodes(data=True))[:10], 1):
    print(f"  {i}. {data['label']}")

if unique_labels == len(labels):
    print("\n✅✅✅ 修复成功！所有label都是唯一的！")
    print(f"请在浏览器打开: file://{Path(output_path).absolute()}")
else:
    print(f"\n❌ 仍有重复label")
EOFPY
```

**这个脚本会生成一个测试HTML**:
- 只使用费用数据（不调用LLM）
- 验证修复后的add_node方法
- 生成 `output/test_graph_fixed.html`

---

### 方案3: 手动检查修复效果

如果已经重新运行了Notebook，可以手动检查HTML内容：

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output

# 检查HTML中的节点label（第177行附近）
grep -A 5 "nodes = new vis.DataSet" j66252_knowledge_graph.html | head -20
```

**修复前**:
```javascript
"label": "手术/操作"   // ❌ 全部重复
"label": "费用项目"    // ❌ 全部重复
```

**修复后**:
```javascript
"label": "甲状腺癌根治术"        // ✅ 唯一名称
"label": "超声刀头"              // ✅ 唯一名称
"label": "Quill可吸收自封缝合线" // ✅ 唯一名称
```

---

## 📋 验证检查清单

重新生成HTML后，请确认以下几点：

- [ ] Jupyter Notebook运行完成，无报错
- [ ] `output/j66252_knowledge_graph.html` 文件已更新（查看修改时间）
- [ ] 运行 `python3 test_label_fix.py` 显示 "✅ 修复成功"
- [ ] 在浏览器打开HTML，看到不同的节点名称（不是"手术/操作"）
- [ ] 可以拖拽节点、缩放图谱
- [ ] 悬停节点显示详细信息

---

## ❓ 常见问题

### Q1: Notebook运行后HTML仍然重复

**原因**: Kernel没有重启，使用了旧的类定义

**解决**:
1. **强制重启**: Kernel → Restart & Clear Output
2. 确认看到 "Kernel restarting..." 提示
3. 重新运行 Cell → Run All

### Q2: HTML文件打开后完全空白

**可能原因1**: 浏览器安全策略阻止本地文件

**解决**: 使用HTTP服务器
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output
python3 -m http.server 8080
# 访问: http://localhost:8080/j66252_knowledge_graph.html
```

**可能原因2**: JavaScript错误

**解决**: 打开浏览器开发者工具（F12），查看Console中的错误信息

### Q3: MedGemma连接失败

**错误**: `⚠️ LLM调用失败`

**影响**: 无法从文书提取三元组，但费用节点仍然会生成

**解决**:
- 费用节点不需要LLM，可以继续验证修复
- 如果需要提取文书三元组，检查Ollama服务:
  ```bash
  curl http://192.168.31.196:11434/api/tags
  ```

### Q4: 如何确认使用了新版Notebook

**检查方法**:
```bash
# 1. 检查Notebook修改时间
ls -lh Gnosis_KG_Builder.ipynb

# 2. 检查备份是否存在
ls -lh Gnosis_KG_Builder_backup_20251208.ipynb

# 3. 运行单元测试
python3 quick_test_add_node_fix.py
```

---

## 🎯 总结

**问题根源**: HTML文件使用了修复前的旧数据（label重复）

**解决方法**: 重新运行Notebook生成新HTML

**预期结果**:
- 每个节点显示独特的名称
- 117个费用节点显示不同的费用项目名称
- 图谱完全可读，可以区分所有实体

**操作时间**: 5-10分钟（重新运行Notebook）

**成功标志**: 打开HTML后看到 "甲状腺癌根治术"、"超声刀头"、"Quill缝合线" 等独特名称

---

**文档创建**: 2025-12-08
**下一步**: 请按照"方案1"重新运行Jupyter Notebook
