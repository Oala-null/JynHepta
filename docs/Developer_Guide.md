# JynHepta 开发者指南

**版本**: 1.0
**更新日期**: 2025-11-14

---

## 项目架构

### 核心理念

JynHepta 从"步骤驱动"转向"事件驱动"的架构革命:

```
传统模式 (RAG v6.3):
AI定义步骤 (9节点/13阶段) → 数据填充 → 9-Node层级JSON

事件驱动模式 (JynHepta):
187标准清单事件 → 四源数据聚合 → Event Map扁平JSON
```

### 模块化设计

```
JynHepta/
├── backend/                      # 后端分析引擎
│   ├── jynhepta/                # 核心Python包
│   │   ├── __init__.py          # 包初始化
│   │   ├── jynhepta_assembler.py      # 🔥 核心组装器
│   │   └── guideline_rag_v6_3_jynhepta.py  # 🔥 v6.3集成版
│   └── tests/                   # 单元测试
├── frontend/                     # 前端可视化
│   ├── JynHepta_Viewer.html     # 🔥 单页应用
│   ├── css/                     # 样式表 (可选)
│   └── js/                      # JS模块 (可选)
├── configs/                      # 配置文件
│   └── jynhepta_config.yaml     # 配置参数
├── output/                       # 输出目录
│   └── JynHepta_Analysis_*.json
└── docs/                         # 文档
    ├── API_Schema.md
    ├── User_Guide.md
    └── Developer_Guide.md
```

---

## 核心模块详解

### 1. jynhepta_assembler.py - 核心组装器

**职责**: 将RAG v6.3的四源数据重组为JynHepta事件驱动格式

#### 核心类: JynHeptaAssembler

```python
class JynHeptaAssembler:
    """JynHepta核心组装器"""

    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.project_name = "JynHepta"
        self.project_version = "1.0 (Based on RAG v6.3)"

    def assemble(
        self,
        patient_data: Dict[str, Any],
        guideline_requirements: List[Dict[str, Any]],
        standard_list_results: Dict[str, Any],
        classified_fees: Dict[str, List[Dict[str, Any]]],
        note_evidence_map: Dict[str, List[Dict[str, Any]]],
        ai_reasoning_by_event: Dict[str, str],
        overall_summary: str
    ) -> Dict[str, Any]:
        """
        主要组装方法

        输入:
            - patient_data: 患者完整数据 (来自 NormalizedCSVDatabaseConnection)
            - guideline_requirements: 56项指南要求 (来自 GuidelineRequirementsExtractor)
            - standard_list_results: 187项标准清单匹配 (来自 StandardListMatcher)
            - classified_fees: 分类后的费用数据 (按事件分组)
            - note_evidence_map: 文书证据映射 (按事件分组)
            - ai_reasoning_by_event: AI推理文本 (按事件索引)
            - overall_summary: 全局综合评估推理

        输出:
            JynHepta格式的完整分析结果
        """
        # ...实现详见源码
```

#### 关键方法

**_assemble_clinical_notes()** - 组装临床文书
```python
def _assemble_clinical_notes(
    self,
    patient_data: Dict[str, Any]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    提取所有临床文书

    关键: subtitle字段用于前端排序
    """
    notes_raw = patient_data.get("case_notes", [])

    all_notes = []
    for idx, note in enumerate(notes_raw):
        note_item = {
            "note_id": f"N{idx+1:03d}",
            "subtitle": note.get("文书名称", "未命名文书"),
            "content": note.get("病历内容", ""),
            "signature_time": note.get("签名时间", ""),
            "author": note.get("医生姓名", ""),
            "department": note.get("科室", "")
        }
        all_notes.append(note_item)

    return {
        "all_notes": all_notes,
        "total_count": len(all_notes)
    }
```

**_assemble_event_map()** - 组装事件地图(核心)
```python
def _assemble_event_map(
    self,
    guideline_requirements: List[Dict[str, Any]],
    standard_list_results: Dict[str, Any],
    classified_fees: Dict[str, List[Dict[str, Any]]],
    note_evidence_map: Dict[str, List[Dict[str, Any]]],
    ai_reasoning_by_event: Dict[str, str]
) -> Dict[str, Dict[str, Any]]:
    """
    构建以187标准清单为索引的事件地图

    架构: 每个标准清单项 = 一个Event
    每个Event包含四源数据:
        - source_1_guideline (指南要求)
        - source_2_standard (标准清单匹配)
        - source_3_actual_fees (实际费用)
        - source_4_note_evidence (文书证据)
    """
    event_map = {}

    # 获取所有标准清单项目
    completed_items = standard_list_results.get("completed_items", [])
    missing_items = standard_list_results.get("missing_items", [])
    extra_items = standard_list_results.get("extra_items", [])

    all_standard_items = completed_items + missing_items + extra_items

    for item in all_standard_items:
        event_name = item.get("item_name", "")
        if not event_name:
            continue

        # 为每个事件构建四源数据
        event_data = {
            "event_name": event_name,
            "ai_summary": ai_reasoning_by_event.get(event_name, "AI推理暂缺"),
            "source_1_guideline": self._get_guideline_for_event(event_name, guideline_requirements),
            "source_2_standard": {...},
            "source_3_actual_fees": classified_fees.get(event_name, []),
            "source_4_note_evidence": note_evidence_map.get(event_name, [])
        }

        event_map[event_name] = event_data

    return event_map
```

#### 辅助函数

**regroup_fees_by_event()** - 费用数据重组
```python
def regroup_fees_by_event(
    classified_data: Dict[str, List[Dict[str, Any]]],
    v6_nodes: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    将RAG v6.3按节点分类的费用数据,重组为按事件名称索引

    输入: v6.3的classify_fees_by_stage结果 (13阶段分类)
    输出: {事件名称: [费用列表]} 的字典

    关键: 每个费用项必须包含 fee_index 字段
    """
    event_fees = {}

    for node in v6_nodes:
        node_id = node.get("node_id", "")
        fees_in_node = classified_data.get(node_id, [])

        for fee in fees_in_node:
            event_name = fee.get("name", "")
            if not event_name:
                continue

            if event_name not in event_fees:
                event_fees[event_name] = []

            fee_item = {
                "fee_index": fee.get("fee_index", f"IDX_{len(event_fees[event_name])}"),
                "name": event_name,
                "amount": fee.get("amount", 0.0),
                "time": fee.get("time", ""),
                "quantity": fee.get("quantity", 1),
                "unit_price": fee.get("unit_price", 0.0)
            }
            event_fees[event_name].append(fee_item)

    return event_fees
```

**regroup_notes_by_event()** - 文书证据重组
```python
def regroup_notes_by_event(
    note_rag_results: Dict[str, List[Dict[str, Any]]],
    standard_items: List[str]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    将文书RAG检索结果重组为按事件名称索引

    输入:
        - note_rag_results: {查询词: [匹配结果]} (来自ClinicalNotesRAGRetriever)
        - standard_items: 187项标准清单名称列表

    输出: {事件名称: [文书证据列表]} 的字典
    """
    event_notes = {}

    for event_name in standard_items:
        evidence_list = note_rag_results.get(event_name, [])

        formatted_evidence = []
        for evidence in evidence_list:
            formatted_evidence.append({
                "content": evidence.get("content", ""),
                "similarity": evidence.get("similarity", 0.0),
                "source": evidence.get("source", ""),
                "note_id": evidence.get("note_id", "")
            })

        if formatted_evidence:
            event_notes[event_name] = formatted_evidence

    return event_notes
```

---

### 2. guideline_rag_v6_3_jynhepta.py - v6.3集成版

**职责**: 修改RAG v6.3主流程,调用JynHeptaAssembler输出新格式

#### 核心类: JynHeptaAnalyzer

```python
class JynHeptaAnalyzer:
    """JynHepta分析器 - 基于RAG v6.3重构"""

    def __init__(self, db_path: Optional[str] = None, model_name: Optional[str] = None):
        # 初始化与v6.3相同的组件
        self.db = NormalizedCSVDatabaseConnection(db_path)
        self.classifier = ClinicalClassifierV6()
        self.rag_retriever = ClinicalNotesRAGRetriever(model_name)
        self.notes_filter = ClinicalNotesFilter()
        self.guideline_extractor = GuidelineRequirementsExtractor()
        self.standard_matcher = StandardListMatcher()
        self.ai = MedGemmaClient()

    def analyze_patient(self, patient_id: str, output_dir: Optional[str] = None) -> str:
        """
        主分析流程

        流程:
        1. 加载患者数据
        2. PubMedBERT构建索引
        3. 分类到13阶段
        4. 提取指南要求 (56项)
        5. 匹配标准清单 (187项)
        6. 文书RAG检索
        7. MedGemma生成AI推理
        8. 🔥 重组为事件驱动格式
        9. 🔥 调用JynHeptaAssembler输出

        返回: 保存的JSON文件路径
        """
```

#### 关键修改点

**修改1: 数据重组**
```python
# v6.3原版: 按13阶段分类
classified = self.classifier.classify_all(patient_data)

# JynHepta: 重组为事件索引
classified_fees_by_event = regroup_fees_by_event(classified, V6_NODES)
note_evidence_by_event = regroup_notes_by_event(note_rag_results, standard_items)
```

**修改2: 输出格式**
```python
# v6.3原版: assemble_v6_1_output() → 9-Node层级JSON
final_json = self.assemble_v6_1_output(ai_list, patient_data)

# JynHepta: JynHeptaAssembler → Event Map扁平JSON
assembler = JynHeptaAssembler(patient_id)
jynhepta_output = assembler.assemble(
    patient_data=patient_data,
    guideline_requirements=guideline_req_list,
    standard_list_results=standard_match_results,
    classified_fees=classified_fees_by_event,
    note_evidence_map=note_evidence_by_event,
    ai_reasoning_by_event=ai_reasoning_map,
    overall_summary=overall_summary
)
output_path = assembler.save_to_file(jynhepta_output, output_dir)
```

---

### 3. JynHepta_Viewer.html - 前端查看器

**职责**: 双视图交互式可视化 + Magic Links

#### 核心功能模块

**文件加载**
```javascript
document.getElementById('fileInput').addEventListener('change', function(e) {
    const file = e.target.files[0];
    const reader = new FileReader();
    reader.onload = function(event) {
        currentData = JSON.parse(event.target.result);
        loadData(currentData);
    };
    reader.readAsText(file);
});
```

**临床医师视图渲染**
```javascript
function renderPhysicianView(data) {
    const notes = data.clinical_notes?.all_notes || [];

    // 排序: 入院记录 → 病程记录 → 手术记录 → 出院小结
    const sortedNotes = notes.sort((a, b) => {
        const order = ['入院记录', '病程记录', '手术记录', '出院小结'];
        const aIndex = order.findIndex(o => a.subtitle.includes(o));
        const bIndex = order.findIndex(o => b.subtitle.includes(o));
        return (aIndex !== -1 ? aIndex : 999) - (bIndex !== -1 ? bIndex : 999);
    });

    // 为每个文书创建Magic Links
    sortedNotes.forEach(note => {
        const content = createMagicLinks(note.content, data.event_map);
        // 渲染到DOM
    });
}
```

**Magic Links核心算法**
```javascript
function createMagicLinks(text, eventMap) {
    if (!text || !eventMap) return text;

    // 获取所有事件名称并按长度降序排序
    const eventNames = Object.keys(eventMap).sort((a, b) => b.length - a.length);

    let result = text;
    eventNames.forEach(eventName => {
        // 转义特殊字符
        const escapedName = eventName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        const regex = new RegExp(escapedName, 'g');

        // 替换为可点击链接
        result = result.replace(regex, match => {
            return `<span class="magic-link" onclick="showEventAnalysis('${eventName.replace(/'/g, "\\'")}')">${match}</span>`;
        });
    });

    return result;
}
```

**Auditor视图渲染**
```javascript
function renderAuditorView(data) {
    const eventMap = data.event_map || {};

    // 收集所有费用
    let allFees = [];
    Object.keys(eventMap).forEach(eventName => {
        const fees = eventMap[eventName].source_3_actual_fees || [];
        fees.forEach(fee => {
            allFees.push({
                event_name: eventName,
                ...fee
            });
        });
    });

    // 按时间排序
    allFees.sort((a, b) => {
        const timeA = a.time || a.fee_time || '';
        const timeB = b.time || b.fee_time || '';
        return timeA.localeCompare(timeB);
    });

    // 渲染表格
    // ...
}
```

**四源分析模态框**
```javascript
function showEventAnalysis(eventName) {
    const event = currentData.event_map[eventName];

    let html = '';

    // AI Summary
    html += `<div class="source-section">
        <div class="source-title">🤖 AI综合推理</div>
        <div class="source-content">${event.ai_summary}</div>
    </div>`;

    // Source 1: 指南要求
    event.source_1_guideline.forEach(g => {
        html += `<div class="guideline-item">...</div>`;
    });

    // Source 2: 标准清单
    // Source 3: 实际费用
    // Source 4: 文书证据

    document.getElementById('modalBody').innerHTML = html;
    document.getElementById('analysisModal').classList.add('show');
}
```

---

## 开发环境搭建

### 1. 依赖安装

```bash
# 激活虚拟环境
source ../../medgemma_linux_env/bin/activate

# 确认依赖已安装
pip list | grep -E "pandas|typer|rich|pydantic"

# 如果缺少,安装:
pip install pandas typer rich pydantic pyyaml
```

### 2. 数据准备

```bash
# 规范化患者数据
cd /home/oala/Medgemma_Again/nightingale/shi
python -m data_service.build_patient_bundle K03341 \
    --db ./db \
    --out ./db_normalized

# 检查数据
ls -la db_normalized/K03341/
# 应显示: basic_info.json, diagnoses.json, surgeries.json, fees.csv, case_notes.csv
```

### 3. 运行测试

```bash
# 进入JynHepta目录
cd /home/oala/ProjectShi_RAG/JynHepta

# 运行测试脚本
./run_jynhepta_test.sh

# 查看输出
ls -lt ../../output/JynHepta_Analysis_*.json
```

---

## 核心技术栈

### 后端

| 组件 | 版本 | 用途 |
|------|------|------|
| Python | 3.9+ | 主语言 |
| pandas | 1.5+ | 数据处理 |
| typer | 0.9+ | CLI框架 |
| pydantic | 2.0+ | 数据验证 |
| sentence-transformers | 2.2+ | PubMedBERT向量 |

### v6.3复用组件

| 组件 | 文件 | 用途 |
|------|------|------|
| GuidelineRequirementsExtractor | `utils/guideline_requirements_v6_3.py` | 56项指南提取 |
| StandardListMatcher | `utils/standard_list_matcher_v6_3.py` | 187项清单匹配 |
| ClinicalNotesRAGRetriever | `utils/clinical_notes_rag_retriever_v6_1.py` | PubMedBERT检索 |
| ClinicalNotesFilter | `utils/clinical_notes_filter_v6_2.py` | 智能过滤 |
| MedGemmaClient | `utils/medgemma_client.py` | AI推理 |

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| HTML5 | - | 结构 |
| CSS3 | - | 样式 |
| JavaScript | ES6+ | 交互逻辑 |
| JSON | - | 数据格式 |

---

## 扩展开发

### 添加新数据源 (七源架构)

**目标**: 扩展到7源分析

#### 步骤1: 修改JynHeptaAssembler

```python
# jynhepta_assembler.py

def assemble(
    self,
    patient_data: Dict[str, Any],
    guideline_requirements: List[Dict[str, Any]],
    standard_list_results: Dict[str, Any],
    classified_fees: Dict[str, List[Dict[str, Any]]],
    note_evidence_map: Dict[str, List[Dict[str, Any]]],
    ai_reasoning_by_event: Dict[str, str],
    overall_summary: str,
    # 🆕 新增数据源参数
    imaging_results: Dict[str, List[Dict[str, Any]]] = None,
    lab_results: Dict[str, List[Dict[str, Any]]] = None
) -> Dict[str, Any]:
    # ...

    event_data = {
        "event_name": event_name,
        "ai_summary": ai_reasoning_by_event.get(event_name, ""),
        "source_1_guideline": [...],
        "source_2_standard": {...},
        "source_3_actual_fees": [...],
        "source_4_note_evidence": [...],
        # 🆕 新增数据源
        "source_5_imaging": imaging_results.get(event_name, []),
        "source_6_lab_results": lab_results.get(event_name, [])
    }
```

#### 步骤2: 定义新数据结构

```python
# models/imaging_result.py

from pydantic import BaseModel
from typing import Optional

class ImagingResult(BaseModel):
    """影像检查结果"""
    exam_type: str  # CT/MRI/超声/X光
    exam_time: str
    finding: str    # 检查所见
    conclusion: str # 检查结论
    image_id: str
    exam_location: Optional[str] = None
```

#### 步骤3: 更新前端渲染

```javascript
// JynHepta_Viewer.html

function showEventAnalysis(eventName) {
    // ... 现有的四源渲染 ...

    // 🆕 Source 5: 影像检查
    html += `
        <div class="source-section">
            <div class="source-title">🔬 Source 5: 影像检查</div>
            <div class="source-content">
    `;
    const imagingResults = event.source_5_imaging || [];
    if (imagingResults.length === 0) {
        html += '<p style="color: #999;">暂无影像检查数据</p>';
    } else {
        imagingResults.forEach(img => {
            html += `
                <div class="imaging-item">
                    <strong>检查类型:</strong> ${img.exam_type}<br>
                    <strong>检查时间:</strong> ${img.exam_time}<br>
                    <strong>检查所见:</strong> ${img.finding}<br>
                    <strong>检查结论:</strong> ${img.conclusion}
                </div>
            `;
        });
    }
    html += '</div></div>';

    // ... 其他源 ...
}
```

---

## 测试策略

### 单元测试

**测试JynHeptaAssembler核心方法**:

```python
# backend/tests/test_assembler.py

import pytest
from jynhepta.jynhepta_assembler import JynHeptaAssembler, regroup_fees_by_event

def test_assemble_clinical_notes():
    assembler = JynHeptaAssembler("TEST001")

    patient_data = {
        "case_notes": [
            {"文书名称": "入院记录", "病历内容": "...", "签名时间": "2025-10-20"}
        ]
    }

    result = assembler._assemble_clinical_notes(patient_data)

    assert result["total_count"] == 1
    assert result["all_notes"][0]["note_id"] == "N001"
    assert result["all_notes"][0]["subtitle"] == "入院记录"

def test_regroup_fees_by_event():
    classified_data = {
        "L0": [{"name": "甲状腺功能测定", "amount": 280.0, "fee_index": "FEE_001"}]
    }
    v6_nodes = [{"id": "L0"}]

    result = regroup_fees_by_event(classified_data, v6_nodes)

    assert "甲状腺功能测定" in result
    assert len(result["甲状腺功能测定"]) == 1
    assert result["甲状腺功能测定"][0]["fee_index"] == "FEE_001"
```

### 集成测试

**测试完整分析流程**:

```bash
# backend/tests/test_integration.sh

#!/bin/bash
set -e

echo "🧪 JynHepta 集成测试"

# 1. 运行分析
python3 guideline_rag_v6_3_jynhepta.py K03341 --out ./test_output

# 2. 验证输出文件存在
if [ ! -f "test_output/JynHepta_Analysis_K03341_*.json" ]; then
    echo "❌ 输出文件不存在"
    exit 1
fi

# 3. 验证JSON格式
python3 << EOF
import json
with open("test_output/JynHepta_Analysis_K03341_*.json") as f:
    data = json.load(f)

assert data["project_name"] == "JynHepta"
assert "event_map" in data
assert len(data["event_map"]) > 0
print("✅ JSON格式验证通过")
EOF

echo "✅ 集成测试通过"
```

### 前端测试

**测试Magic Links生成**:

```javascript
// frontend/tests/test_magic_links.js

describe('Magic Links', () => {
    it('should convert event names to clickable links', () => {
        const text = "完善术前检查,甲状腺功能测定结果正常";
        const eventMap = {
            "甲状腺功能测定": {...}
        };

        const result = createMagicLinks(text, eventMap);

        expect(result).toContain('class="magic-link"');
        expect(result).toContain('甲状腺功能测定');
    });

    it('should sort events by length to avoid short-word priority', () => {
        const text = "甲状腺功能测定和甲状腺";
        const eventMap = {
            "甲状腺": {...},
            "甲状腺功能测定": {...}
        };

        const result = createMagicLinks(text, eventMap);

        // "甲状腺功能测定"应优先匹配,而不是"甲状腺"
        const matches = result.match(/class="magic-link"/g);
        expect(matches.length).toBe(1);
    });
});
```

---

## 性能优化

### 后端优化

**1. 费用数据分组优化**
```python
# 优化前: O(n * m) - 遍历所有节点和费用
for node in v6_nodes:
    for fee in fees:
        if fee matches node:
            add to event_fees

# 优化后: O(n) - 单次遍历 + 字典查找
fee_to_event_map = build_lookup_table()
for fee in fees:
    event_name = fee_to_event_map.get(fee["name"])
    event_fees[event_name].append(fee)
```

**2. 文书RAG检索批处理**
```python
# 优化前: 逐个检索
for event_name in standard_items:
    hits = rag_retriever.retrieve(event_name, top_k=3)

# 优化后: 批量检索
hits_batch = rag_retriever.retrieve_batch(standard_items, top_k=3)
```

### 前端优化

**1. Magic Links虚拟滚动**
```javascript
// 当文书数量 > 20时,使用虚拟滚动
if (notes.length > 20) {
    renderVirtualNotes(notes);
} else {
    renderAllNotes(notes);
}
```

**2. 模态框懒加载**
```javascript
// 只在点击时加载四源数据,而不是预加载
function showEventAnalysis(eventName) {
    // 延迟加载Source 3和Source 4 (数据量大)
    loadSourcesLazy(eventName);
}
```

---

## 调试技巧

### 后端调试

**启用详细日志**:
```python
# guideline_rag_v6_3_jynhepta.py

import logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

**调试单个函数**:
```python
# 测试regroup_fees_by_event
if __name__ == "__main__":
    from models.clinical_architecture_v6_1 import V6_NODES

    classified_data = {...}  # 加载测试数据
    result = regroup_fees_by_event(classified_data, V6_NODES)

    print(json.dumps(result, ensure_ascii=False, indent=2))
```

### 前端调试

**浏览器控制台**:
```javascript
// 查看当前加载的数据
console.log(currentData);

// 查看特定事件数据
console.log(currentData.event_map["甲状腺功能测定"]);

// 测试Magic Links生成
const testText = "甲状腺功能测定结果";
const testResult = createMagicLinks(testText, currentData.event_map);
console.log(testResult);
```

**Chrome DevTools Performance**:
```
1. 打开DevTools → Performance标签
2. 点击Record
3. 加载JynHepta JSON文件
4. 停止记录
5. 分析渲染耗时和瓶颈
```

---

## 常见问题

### Q1: 如何处理缺失的四源数据?

**回答**: 所有源都是可选的,缺失时返回空数组或占位文本

```python
# 优雅处理缺失数据
event_data = {
    "source_1_guideline": guideline_list or [],  # 空数组
    "source_2_standard": standard_item or {"status": "未知"},
    "source_3_actual_fees": fee_list or [],
    "source_4_note_evidence": evidence_list or []
}
```

前端显示:
```javascript
if (guidelines.length === 0) {
    html += '<p style="color: #999;">暂无相关指南要求</p>';
}
```

---

### Q2: Magic Links性能问题?

**问题**: 187个事件名称匹配,单个文书5000字,耗时过长

**解决方案**:

1. **事件名称按长度降序排序** (已实现)
   - 避免短词优先匹配导致的错误

2. **使用正则缓存**:
```javascript
const regexCache = new Map();

function getCachedRegex(eventName) {
    if (!regexCache.has(eventName)) {
        const escaped = eventName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        regexCache.set(eventName, new RegExp(escaped, 'g'));
    }
    return regexCache.get(eventName);
}

function createMagicLinks(text, eventMap) {
    const eventNames = Object.keys(eventMap).sort((a, b) => b.length - a.length);

    let result = text;
    eventNames.forEach(eventName => {
        const regex = getCachedRegex(eventName);
        result = result.replace(regex, match => {
            return `<span class="magic-link" ...>${match}</span>`;
        });
    });
    return result;
}
```

3. **Web Worker并行处理** (高级):
```javascript
// worker.js
self.onmessage = function(e) {
    const {text, eventMap} = e.data;
    const result = createMagicLinks(text, eventMap);
    self.postMessage(result);
};

// main.js
const worker = new Worker('worker.js');
worker.postMessage({text: noteContent, eventMap: data.event_map});
worker.onmessage = function(e) {
    renderNote(e.data);
};
```

---

### Q3: 如何验证输出JSON完整性?

**使用Python脚本验证**:

```python
# tools/validate_jynhepta_json.py

import json
import sys

def validate_jynhepta_json(file_path: str) -> bool:
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 必需字段检查
        required_top = ["project_name", "project_version", "patient_id",
                        "generated_at", "overall_summary", "clinical_notes", "event_map"]
        for field in required_top:
            assert field in data, f"Missing top-level field: {field}"

        assert data["project_name"] == "JynHepta", "project_name must be 'JynHepta'"

        # 事件地图检查
        event_map = data["event_map"]
        assert isinstance(event_map, dict), "event_map must be a dictionary"
        assert len(event_map) > 0, "event_map cannot be empty"

        # 四源数据完整性检查
        for event_name, event_data in event_map.items():
            required_sources = ["source_1_guideline", "source_2_standard",
                               "source_3_actual_fees", "source_4_note_evidence"]
            for source in required_sources:
                assert source in event_data, f"Event {event_name} missing {source}"

        # 费用索引检查
        for event_name, event_data in event_map.items():
            for fee in event_data.get("source_3_actual_fees", []):
                assert "fee_index" in fee, f"Fee in {event_name} missing fee_index"

        print(f"✅ 验证通过: {file_path}")
        return True

    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python validate_jynhepta_json.py <json_file>")
        sys.exit(1)

    file_path = sys.argv[1]
    valid = validate_jynhepta_json(file_path)
    sys.exit(0 if valid else 1)
```

使用:
```bash
python tools/validate_jynhepta_json.py output/JynHepta_Analysis_K03341_*.json
```

---

## 贡献指南

**提交代码前检查清单**:

- [ ] 代码遵循PEP 8规范 (Python)
- [ ] 新增函数包含类型提示和docstring
- [ ] 关键逻辑添加单元测试
- [ ] 测试通过: `pytest backend/tests/`
- [ ] 前端代码通过ESLint检查
- [ ] 更新相关文档
- [ ] 添加CHANGELOG条目

---

## 相关文档

- [API Schema](./API_Schema.md)
- [用户指南](./User_Guide.md)
- [JynHepta README](../README.md)
- [RAG v6.3技术文档](../../v6.3_latest/RAG_v6_3_技术设计文档.md)
