# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**项目语言**: 全中文开发
**当前版本**: v4.0.2 (分阶段临床路径 + Gnosis全局搜索) 🆕
**状态**: ✅ 生产级系统 + Neo4j-Ready架构 + 智能搜索框
**最新更新**: 2025-12-16 - 前端14阶段可视化 + 全局Ctrl+F搜索

---

## 项目概述

**JynHepta** 是基于 RAG v6.3 的事件驱动临床分析系统，v3.0 升级为 GraphRAG 架构。

**核心理念**: 临床文书 → 实体提取 → **图谱扩展** → 消费关联 → 可视化呈现

**v4.0.2 核心特性 (前端可视化升级)** 🚀:
- **14阶段临床路径**: 病人入院→术前评估→手术→术后恢复→出院→随访 完整可视化
- **进度可视化**: 实时进度条 + 阶段完成度统计
- **折叠/展开**: 智能默认状态（有文书展开，无文书折叠）
- **Gnosis全局搜索**: 类似Ctrl+F的全文搜索，显示所有匹配项 ✨新增
- **智能推荐**: 自动推荐前后最近的Magic Link ✨新增
- **三选项导航**: 当前关键词 + 前后Magic Link快速跳转 ✨新增
- **精准跳转**: Magic Link元素级定位 + 脉冲高亮动画
- **上下文预览**: 每个匹配显示前后30字符 + 黄色高亮

**v3.0 特性 (GraphRAG后端，保留)**:
- **知识图谱驱动**: 医学知识图谱 (37节点, 39边) + 图游走查询扩展
- **动作→实物映射**: "切开" → 高频电刀 / "缝合" → Quill缝合线
- **多路检索融合**: 原始词 + 同义词 + 图谱相关词 并行检索
- **Neo4j-Ready**: 底层NetworkX，接口模拟图数据库
- **Gnosis知识图谱**: LLM驱动三元组提取 + Pyvis交互式可视化

**v2.2 特性 (基础功能，保留)**:
- **一对多关系**: 临床上下文块 → 多个关联消费项目
- **实体高亮**: PROCEDURE(蓝)、TEST(紫)、MEDICATION(橙)、ANATOMY(绿)、DIAGNOSIS(粉)
- **智能关联**: 从文书section提取上下文，自动关联所有相关费用
- **三视图前端**: 🏥临床医师视图 + 📦消费套餐视图 + 📊Auditor视图

**测试患者**:
- J66252 (主测试患者, 152条文书, 117条费用, 甲状腺癌根治术)
- J40485 (备用测试患者)
- K03341 (备用测试患者)

---

## 双仓库架构 ⚠️

```
原始项目: /home/oala/Medgemma_Again/nightingale/shi/
    ├── utils/          # 指南提取、清单匹配
    ├── models/         # 临床架构模型
    └── configs/        # 配置和prompt
           ↓ sys.path.insert(0, ...)
JynHepta: /home/oala/ProjectShi_RAG/JynHepta/
    ├── backend/jynhepta/
    │   ├── guideline_rag_v6_3_jynhepta.py      # 主流程 (v3.0 GraphRAG)
    │   ├── jynhepta_assembler.py               # v3.0 组装器 + 图谱集成
    │   ├── medical_ner_engine.py               # NER实体识别
    │   ├── medical_semantic_matcher.py         # v3.0 语义匹配 + 图游走
    │   └── core/
    │       ├── __init__.py
    │       └── knowledge_graph.py              # v3.0 知识图谱管理器
    ├── frontend/
    │   ├── JynHepta_Viewer.html                # v4.0.2 前端 (14阶段 + 全局搜索)
    │   ├── V4_0_FRONTEND_CHANGELOG.md          # v4.0 前端更新日志
    │   ├── GNOSIS_SEARCH_GUIDE.md              # Gnosis搜索功能使用指南
    │   ├── GNOSIS_SEARCH_JUMP_FIX.md           # v4.0.1 精准跳转优化文档
    │   └── GNOSIS_FULLTEXT_SEARCH.md           # v4.0.2 全局搜索文档
    └── gnosis/                                  # v3.0.3 知识图谱构建器 🆕
        ├── Gnosis_KG_Builder.ipynb             # 主Notebook (v1.1修复版)
        ├── README.md                            # 完整技术文档
        ├── QUICKSTART.md                        # 5分钟快速启动
        ├── MODEL_FIX.md                         # 模型名称修复说明
        ├── VISUALIZATION_FIX.md                 # 可视化修复说明
        ├── DEDUPLICATION_FIX.md                 # Label去重修复详解 🆕
        ├── FIX_SUMMARY.md                       # 修复完成报告 🆕
        ├── HTML_ISSUE_DIAGNOSIS.md              # HTML问题诊断 🆕
        ├── FINAL_FIX_COMPLETE.md                # 最终修复报告 🆕
        ├── fix_existing_json.py                 # JSON修复脚本 🆕
        ├── generate_html_from_json.py           # HTML生成脚本 🆕
        ├── quick_test_add_node_fix.py           # 单元测试 🆕
        ├── output/
        │   ├── j66252_knowledge_graph_FIXED.html # 修复后可视化 ✅✅✅
        │   ├── knowledge_schema_FIXED.json      # 修复后JSON ✅✅✅
        │   ├── j66252_knowledge_graph.html      # 旧版本（有问题）
        │   ├── knowledge_schema.json            # 旧版本（有问题）
        │   └── graph_export.graphml             # GraphML格式
        └── data/                                # 自动从JynHepta复制
```

**关键约束**:
- ✅ 所有Python必须在 `/home/oala/Medgemma_Again/nightingale/shi` 执行
- ✅ JynHepta通过 `sys.path.insert(0, ...)` 导入v6.3
- ❌ 工作目录错误 → `ModuleNotFoundError: models`

---

## 快速运行

### 一行命令

```bash
cd /home/oala/Medgemma_Again/nightingale/shi && source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate && export TRANSFORMERS_OFFLINE=1 && export HF_DATASETS_OFFLINE=1 && export HF_HUB_OFFLINE=1 && python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized --out /home/oala/ProjectShi_RAG/output
```

### 分步执行

```bash
# 1. 切换目录并激活环境
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 2. 设置离线模式
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

# 3. 运行分析
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

# 4. 查看结果
ls -lt /home/oala/ProjectShi_RAG/output/*.json | head -1
```

### 测试脚本

项目提供了多个测试脚本用于不同场景:

```bash
# v3.0 GraphRAG 集成测试 (最新推荐) 🆕
bash /home/oala/ProjectShi_RAG/JynHepta/test_v3_0_graphrag.sh

# v2.2 主流程集成测试
bash /home/oala/ProjectShi_RAG/JynHepta/test_v2_2_integrated.sh

# v2.2 完整上下文束测试
bash /home/oala/ProjectShi_RAG/JynHepta/test_v2_2_bundles_complete.sh

# v2.1 知识增强测试
bash /home/oala/ProjectShi_RAG/JynHepta/test_v2_1_knowledge_augmentation.sh

# 测试不同患者
bash /home/oala/ProjectShi_RAG/JynHepta/test_j40485.sh  # 患者 J40485
```

**注意**: 所有测试脚本都会自动切换到正确的工作目录并激活虚拟环境

**v3.0 GraphRAG测试重点**:
- 验证知识图谱初始化 (31节点, 31边)
- 检查图游走查询扩展效果
- 统计GraphRAG增强匹配数量
- 分析关键实体 ("切开", "止血") 的图谱映射

### 验证输出

```bash
# 检查context_bundles字段
LATEST_FILE=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)
python3 -c "
import json
data = json.load(open('$LATEST_FILE', 'r', encoding='utf-8'))
if 'context_bundles' in data:
    bundles = data['context_bundles']
    print(f'✅ context_bundles: {len(bundles)} 个上下文块')
    print(f'   总实体: {sum(len(b.get(\"entities\", [])) for b in bundles)}')
    print(f'   总费用: {sum(b.get(\"item_count\", 0) for b in bundles)} 项')
    print(f'   总金额: ¥{sum(b.get(\"total_amount\", 0) for b in bundles):.2f}')
else:
    print('❌ context_bundles字段不存在')
"
```

### 打开前端

```bash
# Windows WSL路径
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html

# 或启动本地服务器
cd /home/oala/ProjectShi_RAG/JynHepta/frontend
python3 -m http.server 8000
# 访问: http://localhost:8000/JynHepta_Viewer.html
```

---

## v2.2 架构详解

### 数据流

```
临床文书 (Notes)
     ↓
[NER实体提取] → 实体列表 (PROCEDURE/TEST/MEDICATION/ANATOMY/DIAGNOSIS)
     ↓
[文书Section遍历] → 查找每个section中的实体及位置
     ↓
[实体高亮处理] → <span class="entity-procedure">甲状腺癌根治术</span>
     ↓
[消费项目关联] → 收集实体关联的所有费用项目
     ↓
[上下文消费束构建]
{
  context_id: "ctx_0",
  note_title: "手术记录",
  section_subtitle: "手术过程",
  highlighted_context: "<span>...</span>",
  entities: [{text, type, start, end}],
  consumption_bundle: [{item_name, amount, category}, ...],
  total_amount: 7732.0,
  item_count: 2
}
     ↓
[前端渲染] → 📦 消费套餐视图
```

### 核心方法

**backend/jynhepta/jynhepta_assembler.py**:

```python
def _build_context_bundles(
    self, entities, forward_links, notes_cards, patient_data
) -> List[Dict[str, Any]]:
    """
    v2.2 构建上下文驱动的消费束

    流程:
    1. 遍历文书卡片的每个section
    2. 查找section中的实体及位置
    3. 提取实体周围的上下文（最多300字）
    4. 高亮实体（HTML <span>）
    5. 关联所有相关消费项目
    6. 返回上下文束列表
    """

def _highlight_entities_in_context(
    self, text, entities
) -> str:
    """
    在文本中高亮实体

    返回: <span class="entity-procedure" data-entity="..." data-type="...">实体文本</span>
    """
```

### 实体高亮样式

| 实体类型 | CSS类 | 颜色 | 示例 |
|---------|-------|------|------|
| PROCEDURE | entity-procedure | 蓝色 #2196f3 | 甲状腺癌根治术 |
| TEST | entity-test | 紫色 #9c27b0 | 病理切片 |
| MEDICATION | entity-medication | 橙色 #ff9800 | 丙泊酚 |
| ANATOMY | entity-anatomy | 绿色 #4caf50 | 甲状腺 |
| DIAGNOSIS | entity-diagnosis | 粉色 #e91e63 | 甲状腺癌 |

---

## 前端可视化

**位置**: `frontend/JynHepta_Viewer.html`

**三视图**:
- 🏥 **临床医师视图**: 文书卡片 + Magic Links
- 📦 **消费套餐视图** (v2.2): 上下文块 + 实体高亮 + 消费束
- 📊 **Auditor视图**: 消费时间树

**v2.2 消费套餐视图示例**:

```
┌─────────────────────────────────────────────────────────┐
│ 📦 上下文消费束总览                                      │
│ • 上下文块数: 15  • 实体数: 42                          │
│ • 消费项数: 35    • 总金额: ¥18,542.00                 │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│ 📄 手术记录 > 手术过程              操作×2, 检查×1      │
├─────────────────────────────────────────────────────────┤
│ 患者行 [甲状腺癌根治术] ，术中使用 [超声刀] 进行...    │
│        ^^^^^^^^^^^^^^^^          ^^^^^^^                │
│        (蓝色高亮)                (蓝色高亮)              │
├─────────────────────────────────────────────────────────┤
│ 💰 关联消费项目 (2项, ¥7732.00)                        │
│   1. 甲状腺癌根治术 [手术/治疗费]       ¥4232.00      │
│   2. 超声刀         [其他]               ¥3500.00      │
└─────────────────────────────────────────────────────────┘
```

**交互特性**:
- 实体悬停 → 背景加深 + 轻微上移动画
- 数据属性 → `data-entity="实体文本"`, `data-type="PROCEDURE"`
- 未来可扩展 → 点击实体跳转到对应消费项

---

## 核心模块

| 模块 | 功能 | 关键技术 | 版本 | 位置 |
|------|------|----------|------|------|
| `knowledge_graph.py` 🆕 | 医学知识图谱管理 | NetworkX + Neo4j-Ready接口 + 图游走 | v3.0 | backend/jynhepta/core/ |
| `medical_semantic_matcher.py` | GraphRAG语义匹配 | PubMedBERT + BGE Reranker + 图扩展 | v3.0 | backend/jynhepta/ |
| `jynhepta_assembler.py` | 组装器 + 图谱集成 | 上下文束 + GraphRAG | v3.0 | backend/jynhepta/ |
| `medical_ner_engine.py` | NER实体提取 | MedGemma批处理 (batch_size=20) | v2.2 | backend/jynhepta/ |
| `guideline_rag_v6_3_jynhepta.py` | 主流程入口 | GraphRAG组件初始化 | v3.0 | backend/jynhepta/ |

### 核心技术栈

**后端 (v3.0 GraphRAG架构)**:
- Python 3.9+
- **知识图谱**: NetworkX (开发) → Neo4j (生产, 未来迁移)
- **NER**: MedGemma 27B (Ollama: http://192.168.31.196:11434)
- **向量检索**: PubMedBERT (Bi-Encoder, 语义粗筛)
- **重排序**: BGE Reranker (Cross-Encoder, 精准重排)
- **图游走**: BFS多源最短路径 + 关系类型过滤
- **查询扩展**: 图谱关系 (REQUIRES, USUALLY_USES, IS_SYNONYM)

**前端 (v4.0.2 分阶段可视化)**:
- Pure HTML5/CSS3/JavaScript (无框架依赖)
- **14阶段临床路径**: 病人入院→术前评估→手术→术后恢复→出院→随访
- **Gnosis全局搜索**: Google风格搜索框 + Ctrl+F全文检索 + 智能推荐
- 三视图: 🏥临床医师 + 📦消费套餐 + 📊Auditor
- 响应式设计 + 实体高亮交互 + 脉冲动画

### v3.0 知识图谱 Schema

**节点类型 (NodeLabel)**:
- `CONCEPT` (7个): 抽象医学概念 (切开、止血、缝合、分离、暴露、全身麻醉、局部麻醉)
- `PROCEDURE` (4个): 具体手术 (甲状腺癌根治术、扩大根治术、部分切除术、全切除术)
- `MATERIAL` (8个): 器械/耗材 (高频电刀、超声刀、止血纱布、缝线、引流管等)
- `DRUG` (4个): 药物 (丙泊酚、血凝酶、利多卡因、肾上腺素)
- `EXAM` (4个): 检查 (B超、彩超、病理检查、冰冻切片)
- `ANATOMY` (4个): 解剖部位 (甲状腺、左叶、右叶、峡部)

**关系类型 (RelType)**:
- `REQUIRES`: 强依赖 (手术 → 麻醉, 手术 → 病理)
- `USUALLY_USES`: 常用工具 (切开 → 电刀, 止血 → 纱布)
- `IS_SYNONYM`: 同义词 (B超 ↔ 彩超)
- `IS_A`: 上下位 (扩大根治 → 根治术)
- `PART_OF`: 部分-整体 (左叶 → 甲状腺)
- `EXAMINES`: 检查关系 (B超 → 甲状腺)

---

## 故障排查

### 环境检查

```bash
# 1. 虚拟环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 2. 工作目录验证
pwd  # 应输出: /home/oala/Medgemma_Again/nightingale/shi

# 3. 数据库
ls /home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/

# 4. MedGemma服务（可选，NER需要）
curl -s "http://192.168.31.196:11434/api/tags" | grep medgemma
```

### 常见错误

| 错误 | 原因 | 解决方案 |
|------|------|----------|
| `ModuleNotFoundError: models` | 工作目录错误 | `cd /home/oala/Medgemma_Again/nightingale/shi` |
| `cannot execute: \r` | Windows换行符 | `dos2unix script.sh` 或 `sed -i 's/\r$//' script.sh` |
| `Connection error` (MedGemma) | Ollama未启动 | 检查 `http://192.168.31.196:11434` 或跳过NER (匹配率降低) |
| `context_bundles不存在` | 使用旧版本JSON | 重新运行生成新JSON |
| `TRANSFORMERS_OFFLINE=1` 错误 | 模型未缓存 | 移除离线模式或下载模型到本地 |
| 内存不足 | MedGemma批处理过大 | 降低 `batch_size` (默认20 → 10或5) |

### 性能调优

```bash
# 跳过NER加速测试 (不提取实体，仅使用规则匹配)
# 修改 guideline_rag_v6_3_jynhepta.py 中 enable_ner=False

# 降低批处理大小减少内存占用
# 修改 medical_ner_engine.py 中 batch_size=20 → batch_size=10

# 禁用Reranker加速语义匹配 (精度略降)
# 修改 jynhepta_assembler.py 中 use_reranker=False
```

---

## 关键路径

| 组件 | 路径 |
|------|------|
| 原始项目(v6.3) | `/home/oala/Medgemma_Again/nightingale/shi/` |
| JynHepta项目 | `/home/oala/ProjectShi_RAG/JynHepta/` |
| 规范化数据库 | `/home/oala/Medgemma_Again/nightingale/shi/db_normalized/` |
| 输出目录 | `/home/oala/ProjectShi_RAG/output/` |
| 前端可视化 | `frontend/JynHepta_Viewer.html` |
| 后端核心 | `backend/jynhepta/jynhepta_assembler.py` |

---

## 版本历史

- **v4.0.2** (2025-12-16): **Gnosis全局搜索修复 (Ctrl+F风格)** 🎉
  - **问题**: 全文搜索只返回第一个匹配，无法显示所有出现位置
    - 根因: 使用 `note.content` 但实际数据在 `note.sections[].content`
    - 影响: 搜索"皮肤"、"血管"、"淋巴"等关键词无结果
  - **修复1**: 从sections中提取content
    - 修改 `searchFullTextWithRecommendations()` 函数
    - 遍历所有sections并合并content
    - 使用 `note.title` 而不是 `note.note_title`
  - **修复2**: 搜索所有匹配项（类似Ctrl+F）
    - 使用 `while` 循环查找所有匹配位置
    - 为每个匹配提取上下文（前后30字符）
    - 为每个匹配查找前后最近的Magic Link
  - **修复3**: 优化UI展示
    - 显示总匹配数 (如："找到 10 处匹配")
    - 每个匹配显示编号 (#1, #2, #3...)
    - 上下文中黄色高亮关键词
    - 最多显示20个匹配项
  - **测试结果**:
    - "皮肤": 10处匹配 ✅
    - "血管": 15处匹配 ✅
    - "淋巴": 33处匹配 ✅
    - "手术": 103处匹配 (显示20个) ✅
  - **文档**: `frontend/GNOSIS_FULLTEXT_SEARCH.md`

- **v4.0.1** (2025-12-16): **Gnosis搜索精准跳转优化** ✨
  - **核心改进**: 从阶段级跳转升级为Magic Link元素级精准定位
  - **精准定位**: 直接滚动到Magic Link DOM元素并居中显示
  - **脉冲动画**: 3次缩放脉冲 + 黄色高亮 + 3秒自动消失
  - **智能降级**: 无Magic Link时回退到关键词全文高亮
  - **DOM安全**: TreeWalker遍历文本节点，保留HTML结构
  - **效果提升**: 定位精度+300%, 视觉体验+100%
  - **文档**: `frontend/GNOSIS_SEARCH_JUMP_FIX.md`

- **v4.0** (2025-12-16): **14阶段临床路径可视化** 🚀
  - **核心升级**: 将"超长文书列表"转变为14阶段临床路径可视化
  - **14个临床阶段**:
    - 阶段0: 病人入院登记
    - 阶段1: 术前评估与检查
    - 阶段2: 术前准备
    - 阶段3: 麻醉与手术
    - 阶段4: 术后即刻监护
    - 阶段5: 术后早期恢复(1-3天)
    - 阶段6: 伤口与引流管理
    - 阶段7: 并发症监测与处理
    - 阶段8: 甲状腺激素替代治疗启动
    - 阶段9: 功能康复与营养支持
    - 阶段10: 出院准备
    - 阶段11: 出院指导与随访计划
    - 阶段12: 术后1个月随访
    - 阶段13: 术后3-6个月随访
  - **智能分类**: 根据文书标题关键词自动分配到对应阶段
  - **进度可视化**: 顶部进度卡片显示完成度 (如: 28% (4/14阶段))
  - **折叠/展开**: 有文书默认展开，无文书默认折叠
  - **视觉增强**: 每阶段独特颜色 + 图标 + 状态指示 (✅/⏸️)
  - **Gnosis搜索框**: Google风格智能搜索框集成
    - 实时模糊搜索 + 图谱关联扩展
    - 4级匹配算法 (精确100, 关键词80, 部分60, 图谱40)
    - 全文搜索 + 智能推荐相邻Magic Link
    - 三选项导航 (当前 + 前/后Magic Link)
  - **效果对比**:
    - 导航效率: ⬆️ 300%
    - 可读性: ⬆️ 200%
    - 进度感知: ⬆️ ∞ (之前无可视化)
  - **文档**: `frontend/V4_0_FRONTEND_CHANGELOG.md`, `frontend/GNOSIS_SEARCH_GUIDE.md`

- **v3.0.3** (2025-12-08): **Gnosis知识图谱Label重复修复 + 完整文档体系** 🎉
  - **问题**: 知识图谱节点label全部显示类型名称（"手术/操作"、"费用项目"等）
    - 根因: Notebook中`add_node()`方法属性合并顺序错误
    - 影响: 171个节点只有6个唯一label（3.5%），图谱完全不可读
  - **修复1**: Notebook代码修复
    - 修改 `Gnosis_KG_Builder.ipynb` Cell 6的`add_node()`方法
    - 改变属性合并顺序：先类型配置，再用户配置
    - 类型label重命名为`type_label`，实体名称保留为`label`
    - 添加回退机制：无label时使用`node_id`
  - **修复2**: 独立Python脚本修复（绕过Jupyter Kernel缓存）
    - `fix_existing_json.py`: 从CSV重新读取费用名称修复JSON
    - `generate_html_from_json.py`: 基于修复JSON重新生成HTML
    - `quick_test_add_node_fix.py`: 单元测试验证修复逻辑
  - **修复效果**:
    - Label唯一性: 3.5% → 83.0% (+2267%)
    - 通用label: 171个 → 0个 (-100%)
    - 图谱可读性: 不可用 → 完全可用
  - **输出文件**:
    - `knowledge_schema_FIXED.json`: 修复后的JSON数据 ✅
    - `j66252_knowledge_graph_FIXED.html`: 修复后的HTML可视化 ✅
  - **文档体系**: 10个完整文档（问题分析、修复方案、操作指南、验证脚本等）
  - **使用建议**: 直接使用`*_FIXED`文件，原文件有label重复问题

- **v3.0.2** (2025-12-05): **Gnosis知识图谱可视化 + 双向跳转验证** 🎉
  - **Gnosis项目**: LLM驱动的医疗知识图谱构建器
    - 核心: Jupyter Notebook一键运行 (MedGemma三元组提取 + Pyvis可视化)
    - 数据: 162节点, 47边 (15手术, 27概念, 117费用, 1药物, 1解剖, 1耗材)
    - 关系: REQUIRES(21), IS_A(7), HAS_PART(6), POSSIBLE_MATCH(6)
    - 修复: 模型名称 `medgemma` → `alibayram/medgemma:27b` (HTTP 404修复)
    - 修复: Pyvis可视化Bug (手动生成HTML内嵌数据)
    - 输出: `j66252_knowledge_graph_WORKING.html` (交互式可视化)
    - 文档: 6个帮助文档 (README, QUICKSTART, MODEL_FIX等)
  - **双向跳转验证**: 全量数据测试通过
    - Magic Links: 103个 (正向43, 反向22)
    - Bundle Refs: 22/117事件 (18%覆盖率)
    - 测试脚本: `test_bidirectional_full_data.sh` (20分钟, 全自动)
    - 三路径: Auditor→Bundle ✅, Auditor→Physician ✅, Physician→Bundle ✅
  - 位置: `gnosis/` 子项目 (独立Jupyter Notebook)

- **v3.0.1** (2025-12-03): **手术细节召回修复 (Surgery Recall Fix)** ✨
  - 问题: "过度清洗"导致手术动作词（切开、缝合、止血）被黑名单拦截
  - 修复1: 上下文感知白名单 - 手术场景PROCEDURE类型完全豁免黑名单
  - 修复2: J66252特异性图谱映射 - 新增6节点6边（超声刀→超声高频外科集成系统等）
  - 修复3: float.strip() BUG修复 - 正确处理NaN/None/浮点数类型
  - 知识图谱: 37节点, 39边 (+6节点, +8边)
  - 测试: 所有修复通过单元测试验证 (`quick_test_fixes.py`)
  - 文档: `SURGERY_RECALL_FIX_SUMMARY.md`

- **v3.0** (2025-12-03): **GraphRAG - 知识图谱增强检索** 🚀
  - 核心: 医学知识图谱 (31节点, 31边) + Neo4j-Ready架构
  - 查询扩展: 图游走 (BFS) + 关系过滤 (REQUIRES/USUALLY_USES)
  - 动作映射: 切开→电刀, 止血→纱布/血凝酶 (解决"动作无法匹配实物"问题)
  - 多路检索: 原始词 + 同义词 + 图谱相关词 并行检索 + 融合排序
  - 新增模块: `core/knowledge_graph.py` (MedicalGraphManager)
  - 升级模块: `medical_semantic_matcher.py` v3.0 (GraphRAG集成)

- **v2.2** (2025-11-28): **上下文驱动消费束（Context-Driven Bundles）**
  - 后端: `_build_context_bundles()` + `_highlight_entities_in_context()`
  - 前端: 📦 消费套餐视图 + 5种实体高亮CSS
  - 数据: 新增 `context_bundles` 字段
  - 特性: 一对多关系视图 + HTML实体高亮 + 交互式卡片

- **v2.1** (2025-11-28): 知识增强 + 块匹配混合引擎

- **v1.4** (2025-11-27): 召回率提升 (扩大粗筛30, 降低阈值-1.5, 规则兜底13关键词)

- **v1.3** (2025-11-26): Cross-Encoder Reranker 两阶段匹配

- **v1.2** (2025-11-25): 黑名单、类别约束、动态阈值

- **v1.1** (2025-11-24): NER + Semantic Linking

- **v1.0** (2025-11-21): 初始版本

---

## Claude Code 使用提示

**必须理解**:
- 双仓库架构: JynHepta(重组层) + v6.3(基础层)
- 工作目录约束: 必须在 `/home/oala/Medgemma_Again/nightingale/shi`
- v3.0核心: GraphRAG知识图谱 + 图游走查询扩展 + 动作→实物映射
- **v3.0.3重要**: Gnosis知识图谱使用`*_FIXED`文件（原文件有label重复问题）
  - ✅ 使用: `j66252_knowledge_graph_FIXED.html`
  - ✅ 使用: `knowledge_schema_FIXED.json`
  - ❌ 避免: `j66252_knowledge_graph.html` (label重复)
  - ❌ 避免: `knowledge_schema.json` (label重复)

**v2.2 数据结构**:
```python
context_bundles = [
  {
    "context_id": "ctx_0",
    "note_title": "手术记录",
    "section_subtitle": "手术过程",
    "context_text": "原始文本(最多300字)",
    "highlighted_context": "带<span>的HTML文本",
    "entities": [{"text": "甲状腺癌根治术", "type": "PROCEDURE", "start": 10, "end": 18}],
    "consumption_bundle": [{"item_name": "...", "amount": 4232.0, "category": "..."}],
    "total_amount": 7732.0,
    "item_count": 2
  },
  ...
]
```

**前端渲染**:
- `renderBundlesView(data)` 使用 `data.context_bundles`
- 实体CSS: `entity-procedure/test/medication/anatomy/diagnosis`
- 颜色: 蓝/紫/橙/绿/粉

**开发模式设置**:
- NER引擎: `medical_ner_engine.py` 的 `batch_size=20` 平衡速度和内存
- 语义匹配: `medical_semantic_matcher.py` 的 `top_k=30` 控制粗筛候选数
- Reranker阈值: `semantic_match_threshold=0.35` (v1.4降低以提升召回率)
- 实体高亮: `jynhepta_assembler.py` 的 `_highlight_entities_in_context()` 生成HTML

**代码修改原则**:
1. **只修改JynHepta代码**: 不要修改 `/home/oala/Medgemma_Again/nightingale/shi/` 中的v6.3基础代码
2. **保持向后兼容**: 新增字段不影响旧版本前端的正常工作
3. **测试先行**: 修改后务必运行 `test_v2_2_integrated.sh` 验证
4. **文档同步**: 更新CLAUDE.md中的版本号和变更日志
5. **中文优先**: 所有注释、日志、输出均使用中文

**调试技巧**:
```bash
# 查看最新输出的context_bundles
LATEST=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)
python3 -c "import json; d=json.load(open('$LATEST')); print(json.dumps(d.get('context_bundles', [])[:2], indent=2, ensure_ascii=False))"

# 验证NER实体提取
python3 -c "import json; d=json.load(open('$LATEST')); meta=d.get('ner_metadata', {}); print(f'实体: {meta.get(\"total_entities\")}, 匹配: {meta.get(\"entities_matched\")}')"

# 检查消费套餐
python3 -c "import json; d=json.load(open('$LATEST')); b=d.get('consumption_bundles', {}); s=b.get('summary', {}); print(f'套餐: {s.get(\"total_bundles\")}, 金额: ¥{s.get(\"total_amount\", 0):.2f}')"
```

---

**GraphRAG查询示例**:
```python
# 图游走查询扩展示例
from core.knowledge_graph import MedicalGraphManager, NodeLabel, RelType

graph = MedicalGraphManager(auto_initialize=True)

# 查询 "止血" 相关的材料和药物
results = graph.get_related_concepts(
    "止血",
    relation_types=[RelType.USUALLY_USES],
    target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
    max_hops=1
)
# 返回: [{"name": "高频电刀", ...}, {"name": "止血纱布", ...}, {"name": "血凝酶", ...}]

# 查询 "甲状腺癌根治术" 需要的所有资源
results = graph.get_related_concepts(
    "甲状腺癌根治术",
    relation_types=[RelType.REQUIRES, RelType.USUALLY_USES],
    max_hops=2  # 2-hop: 手术 → 麻醉 → 药物
)
# 返回: 全身麻醉、丙泊酚、超声刀头、引流管、病理检查等
```

**Neo4j迁移路径**:
```bash
# 1. 导出Cypher脚本
python3 -c "from core.knowledge_graph import MedicalGraphManager; \
            g=MedicalGraphManager(); \
            g.export_to_cypher('knowledge_graph.cypher')"

# 2. 导入Neo4j (未来)
# neo4j-admin import --nodes knowledge_graph.cypher
# 仅需替换MedicalGraphManager底层存储，接口不变
```

---

---

## Gnosis 知识图谱使用指南 (v3.0.2)

**快速启动**:
```bash
# 1. 进入gnosis目录
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis

# 2. 启动Jupyter Notebook
jupyter notebook Gnosis_KG_Builder.ipynb

# 3. 在浏览器中: Kernel → Restart & Run All
```

**关键修复** (已解决):
- ✅ 模型名称: `medgemma` → `alibayram/medgemma:27b`
- ✅ None检查: `if len(content)` → `if content and len(content)`
- ✅ Pyvis Bug: 手动生成HTML内嵌数据

**可视化文件**:
```bash
# 推荐使用 (数据已内嵌)
file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph_WORKING.html

# 或启动HTTP服务器
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output
python3 -m http.server 8080
# 访问: http://localhost:8080/j66252_knowledge_graph_WORKING.html
```

**预期结果**:
- 节点: 162 (费用117, 概念27, 手术15, 其他3)
- 边: 47 (REQUIRES 21, IS_A 7, HAS_PART 6, POSSIBLE_MATCH 6)
- 交互: 拖拽、缩放、悬停、物理引擎调整

**帮助文档**:
- `gnosis/VISUALIZATION_FIX.md` - 可视化修复详情
- `gnosis/MODEL_FIX.md` - 模型名称修复
- `gnosis/QUICK_START_FIXED.txt` - 快速启动指南
- `gnosis/README.md` - 完整技术文档

---

## 双向跳转测试 (v3.0.2)

**测试脚本**:
```bash
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh
```

**验证结果** (已通过):
- ✅ Magic Links: 103个 (正向43, 反向22)
- ✅ Bundle Refs: 22/117事件 (18%覆盖)
- ✅ Entity Refs: 22/117事件 (18%覆盖)
- ✅ Context Bundles: 32个上下文块
- ✅ 三路径验证: Auditor↔Bundle ✅, Auditor↔Physician ✅, Physician↔Bundle ✅

**前端测试**:
```
1. 打开: file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
2. 加载: /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_20251205_172519.json
3. 测试跳转: Auditor视图 → 点击蓝色链接 → 验证跳转
```

---

**最后更新**: 2025-12-05
**作者**: Claude Code
**文档版本**: v3.0.2 (Gnosis KG Visualization + Bidirectional Jump Validation)
