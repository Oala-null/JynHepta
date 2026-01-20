# 🔄 如何重新生成修复后的知识图谱

**目标**: 生成label正确的知识图谱
**预计耗时**: 5-10分钟

---

## 方式一: Jupyter Notebook（推荐）

### 步骤1: 启动Jupyter

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
jupyter notebook Gnosis_KG_Builder.ipynb
```

### 步骤2: 重启Kernel

在Jupyter界面中:
- 点击顶部菜单: **Kernel → Restart & Clear Output**
- 确认重启

### 步骤3: 运行全部Cell

- 点击: **Cell → Run All**
- 或按快捷键: **Ctrl + Shift + Enter** (逐个运行)

### 步骤4: 等待完成

- 观察进度条（处理文书和费用数据）
- 完成后会显示图谱统计信息
- 在Notebook底部看到可视化预览

### 步骤5: 验证结果

```bash
# 在终端运行验证脚本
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

---

## 方式二: 纯Python脚本（无LLM）

如果不想调用LLM或MedGemma服务不可用，可以运行简化版本：

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
python3 << 'EOFPY'
import json
import pandas as pd
import networkx as nx
from pathlib import Path
from typing import Dict

# 使用修复后的add_node方法
class KnowledgeGraphBuilder:
    NODE_TYPES = {
        'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
        'FEE_ITEM': {'color': '#f59e0b', 'shape': 'star', 'label': '费用项目'}
    }

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_node(self, node_id: str, node_type: str, properties: Dict = None):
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

# 创建简化图谱（仅费用数据）
builder = KnowledgeGraphBuilder()

# 读取费用数据
fees_df = pd.read_csv('data/fees_core.csv')
print(f"读取费用数据: {len(fees_df)} 条")

# 添加费用节点
for idx, row in fees_df.iterrows():
    fee_name = row.get('项目名称', '')
    if pd.isna(fee_name) or not fee_name:
        continue

    fee_id = f"FEE_{idx}"
    builder.add_node(fee_id, 'FEE_ITEM', {
        'label': fee_name,
        'amount': float(row.get('金额', 0)),
        'category': row.get('类别', '未知')
    })

print(f"生成图谱: {builder.graph.number_of_nodes()} 个节点")

# 验证label
labels = [data['label'] for _, data in builder.graph.nodes(data=True)]
unique_labels = len(set(labels))
print(f"唯一label: {unique_labels}/{len(labels)} ({unique_labels/len(labels)*100:.1f}%)")

# 检查通用label
generic_labels = ['手术/操作', '费用项目', '概念/动作']
nodes_with_generic = [d for _, d in builder.graph.nodes(data=True) if d['label'] in generic_labels]
if nodes_with_generic:
    print(f"❌ 发现{len(nodes_with_generic)}个通用label")
else:
    print("✅ 无通用label，修复成功！")

# 导出JSON
output = {
    'nodes': [{'id': n, 'label': d['label'], 'type': d['type']}
              for n, d in builder.graph.nodes(data=True)]
}
with open('output/test_graph.json', 'w', encoding='utf-8') as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"导出JSON: output/test_graph.json")
EOFPY
```

---

## 方式三: 查看已有知识图谱

如果已经运行过Notebook，可以直接查看生成的文件：

```bash
# 查看JSON
cat output/knowledge_schema.json | python3 -m json.tool | head -100

# 在浏览器打开HTML可视化
# Linux/WSL:
file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph.html

# 或启动本地服务器
cd output
python3 -m http.server 8080
# 访问: http://localhost:8080/j66252_knowledge_graph.html
```

---

## 🔍 如何验证修复成功

### 检查1: JSON中的label字段

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
python3 -c "
import json
data = json.load(open('output/knowledge_schema.json'))
print('前10个节点的label:')
for i, node in enumerate(data['nodes'][:10], 1):
    print(f'{i}. {node[\"label\"]}')
"
```

**正确输出** (修复后):
```
前10个节点的label:
1. 浅层组织手术
2. 深部组织手术
3. 切口甲级愈合
4. 愈合情况
5. 超声高频外科集成系统超声刀头
6. 一次性使用套件包
...
```

**错误输出** (修复前):
```
前10个节点的label:
1. 手术/操作
2. 手术/操作
3. 概念/动作
4. 概念/动作
5. 费用项目
6. 费用项目
...
```

### 检查2: 可视化HTML

打开 `output/j66252_knowledge_graph.html`，应该看到：
- ✅ 每个节点显示不同的名称（如"甲状腺癌根治术"、"超声刀头"）
- ❌ **不应该**看到重复的"手术/操作"、"费用项目"等通用名称

### 检查3: 运行验证脚本

```bash
python3 test_label_fix.py
```

应该输出:
```
✅ 修复成功！知识图谱label已全部正常化
```

---

## ❗常见问题

### Q1: Jupyter Notebook运行后label仍然重复

**原因**: Notebook没有重启Kernel，使用了旧的类定义

**解决**:
1. **Kernel → Restart & Clear Output**
2. 确认看到 "Kernel restarting..." 提示
3. 再次 **Cell → Run All**

### Q2: MedGemma连接失败

**错误**: `⚠️ LLM调用失败: Connection refused`

**解决**:
- 这不影响修复验证！费用节点不需要LLM
- 如果要提取文书三元组，检查Ollama服务是否启动:
  ```bash
  curl http://192.168.31.196:11434/api/tags
  ```

### Q3: 费用数据未找到

**错误**: `⚠️ 未找到fees_core.csv`

**解决**:
```bash
# 手动复制费用数据
cp /home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/fees_core.csv \
   /home/oala/ProjectShi_RAG/JynHepta/gnosis/data/
```

### Q4: 图谱可视化为空

**原因**: 没有提取到实体（LLM失败）

**解决**:
- 费用节点应该始终存在（117个）
- 如果完全为空，检查Notebook是否报错
- 可以先用方式二生成简化图谱验证修复

---

## 📊 预期最终结果

运行完成后，应该得到：

### 文件输出
```
gnosis/output/
├── j66252_knowledge_graph.html        # ✅ 可视化（节点名称唯一）
├── knowledge_schema.json              # ✅ JSON数据（label正确）
└── graph_export.graphml               # ✅ 图数据库格式
```

### 统计数据
```
总节点数: ~160
总边数: ~50
唯一label比例: >90%
通用label数量: 0
```

### 节点示例
```json
[
  {"id": "甲状腺癌根治术", "label": "甲状腺癌根治术", "type": "PROCEDURE"},
  {"id": "FEE_0", "label": "超声高频外科集成系统超声刀头", "type": "FEE_ITEM"},
  {"id": "切开", "label": "切开", "type": "CONCEPT"}
]
```

---

## 🎯 成功标准

满足以下条件即为修复成功：
- [ ] `test_label_fix.py` 输出 "✅ 修复成功"
- [ ] 可视化HTML中无重复节点名称
- [ ] JSON中label唯一性 > 90%
- [ ] 无"手术/操作"、"费用项目"等通用label

---

**快速验证命令**:
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
python3 quick_test_add_node_fix.py  # 单元测试（1秒）
# 如果上面通过，再运行Notebook重新生成完整图谱
```

---

**文档创建**: 2025-12-08
**用途**: 指导用户重新生成修复后的知识图谱
