# JynHepta 临床医师视图重构方案

**版本**: v4.0 Proposal
**日期**: 2025-12-15
**作者**: Claude Code
**状态**: 📝 设计方案（待审核）

---

## 一、项目目标

### 1.1 核心需求

将 JynHepta 的"临床医师视图"升级为**病人旅程样式**，同时保留完整文书内容，新增以下核心功能：

1. **指南动态分块**: 参考 v3.7 项目，按临床阶段（14个预定义阶段）对文书进行结构化展示
2. **智能搜索框**:
   - 支持精确关键词搜索（类似 Ctrl+F，但带自动滚动定位和高亮）
   - 支持模糊查询（"与患者相关的文书"）
   - 支持自然语言查询（"术后恢复期的记录"）
   - 基于 **Gnosis 知识图谱** 的关联查询（"与超声刀相关的文书"）
3. **保持现有功能**: Magic Links、双向跳转、实体高亮等核心特性

### 1.2 设计原则

- ✅ **保留完整文书**: 不删减任何原始内容，仅在呈现方式上优化
- ✅ **渐进式增强**: 分阶段实现功能，每个阶段都可独立使用
- ✅ **向后兼容**: 确保旧版本 JSON 数据仍可正常加载
- ✅ **零依赖**: 纯前端实现，无需后端服务器
- ✅ **响应式设计**: 适配不同屏幕尺寸

---

## 二、参考项目分析

### 2.1 v3.7_stable 项目（病人旅程样式）

**核心特性**:
- **14阶段分块**: 按临床路径预定义（术前评估、手术、术后恢复等）
- **时间线可视化**: 左侧中心线 + 圆点编号 + 右侧卡片
- **四源验证**: 指南要求 + 标准清单 + 实际费用 + 文书证据
- **展开/收起交互**: 点击阶段标题展开详情
- **Nightingale 配色**: 玫瑰红/蓝/绿/金色系统

**关键文件**:
```
/home/oala/Journey/v3.7_stable/
├── guideline_rag_analyzer_v3_7.py      # 主分析器（14阶段分析）
├── generate_rag_v3_7_html_pico.py      # HTML生成器（Pico.css）
└── shared/
    ├── utils/guideline_requirements_v6_3.py  # 指南提取器（14阶段定义）
    └── configs/guideline_rag_v3_7_prompt.py  # 提示词模板（四源验证）
```

**分块策略**:
```python
# 预定义的14个临床阶段
CLINICAL_STAGES = [
    (1, "术前评估与检查"),
    (2, "术前准备"),
    (3, "麻醉与手术"),
    (4, "术后即刻监护"),
    (5, "术后早期恢复(第1-3天)"),
    (6, "伤口与引流管理"),
    (7, "并发症监测与处理"),
    (8, "甲状腺激素替代治疗启动"),
    (9, "功能康复与营养支持"),
    (10, "出院准备"),
    (11, "出院指导与随访计划"),
    (12, "术后1个月随访"),
    (13, "术后3-6个月随访"),
    (14, "长期随访管理")
]
```

**优点**:
- 符合临床逻辑的阶段划分
- 四源对比分析全面且可追溯
- 时间线可视化效果优雅

**局限性**:
- 阶段固定（14个），不适用于所有疾病
- 依赖后端 MedGemma AI 推理（无法纯前端实现）
- 文书证据展示较简略（仅显示类别和相似度）

### 2.2 JynHepta 临床医师视图（当前版本）

**核心特性**:
- **完整文书展示**: 按阶段排序（入院→术前→手术→术后→出院）
- **Magic Links**: 实体高亮 + 点击跳转到关联费用
- **三视图切换**: 医师视图 + 消费套餐视图 + Auditor视图
- **双向跳转**: 文书↔费用双向导航

**数据结构**:
```json
{
  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N008",
        "title": "手术记录",
        "sections": [
          {"subtitle": "手术过程", "content": "..."},
          {"subtitle": "术后情况", "content": "..."}
        ],
        "event_time": "2024-12-19 10:30:00",
        "magic_links": [
          {
            "entity_text": "甲状腺癌根治手术",
            "entity_type": "PROCEDURE",
            "consumption_indices": [98]
          }
        ]
      }
    ]
  }
}
```

**优点**:
- 数据结构完善（19张卡片，103个 Magic Links）
- 纯前端实现，零依赖
- 双向跳转系统成熟

**局限性**:
- 缺乏阶段分析维度
- 文书过长时滚动体验不佳
- 无搜索功能

### 2.3 Gnosis 知识图谱

**核心特性**:
- **171节点, 58边**: 患者特异性知识图谱（LLM自动提取）
- **37节点核心图谱**: 通用医学知识（人工标注）
- **GraphRAG 查询**: BFS 图游走 + 关系过滤
- **动作→实物映射**: "切开" → 高频电刀/超声刀

**查询接口**:
```python
from core.knowledge_graph import MedicalGraphManager, RelType

graph = MedicalGraphManager(auto_initialize=True)

# 查询 "止血" 相关的所有资源
results = graph.get_related_concepts("止血", max_hops=2)

# 返回: [止血纱布, 血凝酶, 高频电刀, 肾上腺素, ...]
```

**优点**:
- 支持同义词扩展（B超 ↔ 彩超）
- 图游走查询（1-hop, 2-hop）
- Neo4j-Ready 架构（未来可迁移）

**局限性**:
- 后端 Python API，无法直接在浏览器中使用
- 需要导出为 JSON 才能在前端调用

---

## 三、技术方案设计

### 3.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                  JynHepta v4.0 前端                      │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ 智能搜索框 (新增)                                    │ │
│ │ ┌────────┬─────────┬──────────┬──────────┐          │ │
│ │ │精确搜索│模糊查询 │阶段过滤  │实体关联  │          │ │
│ │ └────────┴─────────┴──────────┴──────────┘          │ │
│ └─────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ 病人旅程时间线 (新增)                                │ │
│ │ ┌───────────────────────────────────────────────┐   │ │
│ │ │ 阶段1: 术前评估   [展开/收起]                 │   │ │
│ │ │   • 文书: 入院记录 (3个section)               │   │ │
│ │ │   • 实体: 甲状腺结节, B超检查                 │   │ │
│ │ │   • 费用: 5项, ¥320                           │   │ │
│ │ ├───────────────────────────────────────────────┤   │ │
│ │ │ 阶段2: 麻醉与手术 [展开/收起]                 │   │ │
│ │ │   • 文书: 手术记录, 麻醉记录                  │   │ │
│ │ │   • 实体: 甲状腺癌根治术, 超声刀              │   │ │
│ │ │   • 费用: 12项, ¥8500                         │   │ │
│ │ └───────────────────────────────────────────────┘   │ │
│ └─────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ 完整文书展示区 (保留)                                │ │
│ │ • Magic Links (保留)                                │ │
│ │ • 双向跳转 (保留)                                   │ │
│ │ • 实体高亮 (保留)                                   │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘

数据源:
┌─────────────────────────────────────────────────────────┐
│ 后端数据生成 (Python)                                    │
├─────────────────────────────────────────────────────────┤
│ jynhepta_assembler.py → 生成 JSON                       │
│   • clinical_notes.all_notes (文书卡片)                │
│   • clinical_stages (新增: 阶段映射)                   │
│   • knowledge_graph_index (新增: 图谱索引)             │
└─────────────────────────────────────────────────────────┘
```

### 3.2 数据结构设计

#### 3.2.1 新增字段：clinical_stages (阶段映射)

```json
{
  "clinical_stages": {
    "stages": [
      {
        "stage_id": 1,
        "stage_name": "术前评估与检查",
        "note_ids": ["N001", "N002"],         // 关联的文书卡片ID
        "entity_texts": ["甲状腺结节", "B超"],  // 该阶段的核心实体
        "consumption_count": 5,
        "consumption_amount": 320.0,
        "time_range": {
          "start": "2024-12-18 08:00:00",
          "end": "2024-12-19 00:00:00"
        }
      },
      {
        "stage_id": 2,
        "stage_name": "麻醉与手术",
        "note_ids": ["N007", "N008"],
        "entity_texts": ["甲状腺癌根治术", "超声刀", "全身麻醉"],
        "consumption_count": 12,
        "consumption_amount": 8500.0,
        "time_range": {
          "start": "2024-12-19 08:00:00",
          "end": "2024-12-19 12:00:00"
        }
      }
    ],
    "total_stages": 6,
    "stage_mapping_strategy": "AUTO"  // AUTO | MANUAL
  }
}
```

**生成策略**:

1. **自动映射 (AUTO)**:
   - 基于文书标题（`note.title`）自动归类
   - 映射规则（在 `jynhepta_assembler.py` 中定义）:
     ```python
     STAGE_MAPPING = {
         "术前评估与检查": ["入院记录", "首次病程记录", "术前小结"],
         "麻醉与手术": ["手术记录", "麻醉记录", "手术安全核查表"],
         "术后恢复": ["术后首次病程记录", "日常病程记录"],
         "出院与随访": ["出院记录", "病案首页"]
     }
     ```

2. **手动映射 (MANUAL)**:
   - 用户在前端拖拽文书卡片到对应阶段
   - 前端保存映射关系到 `localStorage`

#### 3.2.2 新增字段：knowledge_graph_index (图谱索引)

```json
{
  "knowledge_graph_index": {
    "entities": [
      {
        "entity_text": "超声刀",
        "entity_type": "MATERIAL",
        "related_concepts": [
          {"text": "超声刀头", "relation": "IS_SYNONYM", "distance": 1},
          {"text": "超声高频外科集成系统", "relation": "IS_A", "distance": 1},
          {"text": "切开", "relation": "USED_BY", "distance": 1}
        ],
        "note_ids": ["N008"],           // 出现在哪些文书中
        "consumption_indices": [98, 99]  // 关联的费用项目
      }
    ],
    "graph_version": "v3.0.3",
    "total_entities": 103,
    "total_relations": 47
  }
}
```

**生成方式**:
- 后端在生成 JSON 时，调用 `MedicalGraphManager.export_entity_index()`
- 遍历所有 Magic Links，查询图谱获取相关概念
- 保存为 JSON 字段，供前端快速查询

#### 3.2.3 保留字段：clinical_notes (完整文书)

```json
{
  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N008",
        "title": "手术记录",
        "sections": [...],
        "magic_links": [...],
        "stage_assignment": "麻醉与手术"  // 新增: 所属阶段
      }
    ]
  }
}
```

### 3.3 前端实现方案

#### 3.3.1 病人旅程时间线渲染

**HTML 结构**:
```html
<div id="physicianView" class="view">
  <!-- 顶部搜索框 -->
  <div class="search-container">
    <input type="text"
           id="smartSearch"
           placeholder="搜索文书内容、实体、阶段... (支持自然语言)"/>
    <div class="search-filters">
      <label><input type="checkbox" name="filter" value="exact"/> 精确匹配</label>
      <label><input type="checkbox" name="filter" value="fuzzy" checked/> 模糊查询</label>
      <label><input type="checkbox" name="filter" value="graph"/> 图谱关联</label>
    </div>
    <div id="searchResults" class="search-results"></div>
  </div>

  <!-- 病人旅程时间线 -->
  <div class="timeline-container">
    <article id="stage-1" class="timeline-item" data-stage-number="1">
      <div class="stage-card">
        <div class="stage-header" onclick="toggleStage(this)">
          <h3>1. 术前评估与检查</h3>
          <div class="stage-meta">
            <span class="stage-time">2024-12-18 08:00 ~ 2024-12-19 00:00</span>
            <span class="stage-stats">2文书 | 5实体 | 5费用 | ¥320</span>
          </div>
        </div>

        <!-- 折叠的详细内容 -->
        <div class="stage-details">
          <!-- 文书卡片列表 -->
          <div class="stage-notes">
            <div class="note-card" data-note-id="N001">
              <div class="note-header">
                <span class="note-title">入院记录</span>
                <span class="note-time">2024-12-18 08:00</span>
              </div>
              <div class="note-content">
                <!-- 保留 Magic Links -->
                患者因<span class="magic-link" onclick="jumpToBundle(...)">甲状腺结节</span>...
              </div>
            </div>
          </div>

          <!-- 核心实体标签云 -->
          <div class="entity-cloud">
            <span class="entity-tag entity-diagnosis">甲状腺结节</span>
            <span class="entity-tag entity-test">B超检查</span>
            <span class="entity-tag entity-test">甲状腺功能</span>
          </div>

          <!-- 关联费用统计 -->
          <div class="consumption-summary">
            <h4>💰 关联消费项目 (5项, ¥320.00)</h4>
            <table>
              <tr>
                <td>促甲状腺激素测定</td>
                <td>¥25.00</td>
              </tr>
              <!-- ... -->
            </table>
          </div>
        </div>
      </div>
    </article>

    <!-- 其他阶段... -->
  </div>
</div>
```

**CSS 样式** (参考 v3.7):
```css
/* 时间线容器 */
.timeline-container {
  position: relative;
  padding-left: 60px;
}

/* 时间线中心线 */
.timeline-container::before {
  content: '';
  position: absolute;
  left: 30px;
  top: 0;
  bottom: 0;
  width: 4px;
  background: linear-gradient(180deg,
    #667eea 0%,      /* JynHepta 蓝 */
    #764ba2 50%,     /* JynHepta 紫 */
    #f093fb 100%     /* JynHepta 粉 */
  );
}

/* 阶段圆点（显示编号）*/
.timeline-item::before {
  content: attr(data-stage-number);
  position: absolute;
  left: -45px;
  top: 10px;
  width: 36px;
  height: 36px;
  background: white;
  border: 3px solid #667eea;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  color: #667eea;
  z-index: 2;
}

/* 阶段卡片 */
.stage-card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  margin-bottom: 40px;
  transition: box-shadow 0.3s;
}

.stage-card:hover {
  box-shadow: 0 4px 16px rgba(0,0,0,0.12);
}

/* 阶段头部（可点击展开）*/
.stage-header {
  padding: 20px;
  cursor: pointer;
  position: relative;
}

.stage-header::after {
  content: '▼';
  position: absolute;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  transition: transform 0.3s ease;
}

.stage-header.expanded::after {
  transform: translateY(-50%) rotate(180deg);
}

/* 折叠的详细内容 */
.stage-details {
  max-height: 0;
  overflow: hidden;
  transition: max-height 0.5s ease;
}

.stage-details.active {
  max-height: 3000px;  /* 足够大的值 */
  padding: 20px;
  border-top: 1px solid #e0e0e0;
}

/* 实体标签云 */
.entity-cloud {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin: 20px 0;
}

.entity-tag {
  padding: 6px 12px;
  border-radius: 16px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 0.2s;
}

.entity-tag:hover {
  transform: scale(1.05);
}

/* 实体类型颜色（保持与 JynHepta 一致）*/
.entity-procedure { background: #e3f2fd; color: #2196f3; }
.entity-test { background: #f3e5f5; color: #9c27b0; }
.entity-medication { background: #fff3e0; color: #ff9800; }
.entity-anatomy { background: #e8f5e9; color: #4caf50; }
.entity-diagnosis { background: #fce4ec; color: #e91e63; }
```

**JavaScript 渲染函数**:
```javascript
function renderPhysicianViewV4(data) {
    const container = document.getElementById('physicianView');
    const stages = data.clinical_stages?.stages || [];
    const notes = data.clinical_notes?.all_notes || [];

    let html = '<div class="search-container">...</div>';
    html += '<div class="timeline-container">';

    // 遍历阶段
    stages.forEach((stage, index) => {
        const stageNotes = notes.filter(n =>
            stage.note_ids.includes(n.note_id)
        );

        html += `
        <article id="stage-${stage.stage_id}"
                 class="timeline-item"
                 data-stage-number="${stage.stage_id}">
          <div class="stage-card">
            <div class="stage-header" onclick="toggleStage(this)">
              <h3>${stage.stage_id}. ${stage.stage_name}</h3>
              <div class="stage-meta">
                <span class="stage-time">
                  ${formatTime(stage.time_range.start)} ~
                  ${formatTime(stage.time_range.end)}
                </span>
                <span class="stage-stats">
                  ${stageNotes.length}文书 |
                  ${stage.entity_texts.length}实体 |
                  ${stage.consumption_count}费用 |
                  ¥${stage.consumption_amount.toFixed(2)}
                </span>
              </div>
            </div>

            <div class="stage-details">
              <!-- 文书卡片 -->
              <div class="stage-notes">
                ${stageNotes.map(note => renderNoteCard(note, data)).join('')}
              </div>

              <!-- 实体标签云 -->
              <div class="entity-cloud">
                ${stage.entity_texts.map(entity => {
                    const type = getEntityType(entity, data);
                    return `<span class="entity-tag entity-${type.toLowerCase()}"
                                 onclick="searchEntity('${entity}')">${entity}</span>`;
                }).join('')}
              </div>

              <!-- 费用统计 -->
              ${renderConsumptionSummary(stage, data)}
            </div>
          </div>
        </article>
        `;
    });

    html += '</div>';
    container.innerHTML = html;
}

// 展开/收起阶段
function toggleStage(headerElement) {
    const details = headerElement.nextElementSibling;
    const header = headerElement;

    details.classList.toggle('active');
    header.classList.toggle('expanded');

    // 平滑滚动到激活区域
    if (details.classList.contains('active')) {
        setTimeout(() => {
            headerElement.scrollIntoView({
                behavior: 'smooth',
                block: 'start'
            });
        }, 100);
    }
}

// 渲染单张文书卡片（保留 Magic Links）
function renderNoteCard(note, data) {
    const sectionsHtml = note.sections.map(section => {
        const content = createMagicLinks(
            section.content || '',
            data,
            note.note_id
        );
        return `
        ${section.subtitle ? `<h4 style="color: #667eea;">${section.subtitle}</h4>` : ''}
        <div style="line-height: 1.8; white-space: pre-wrap;">${content}</div>
        `;
    }).join('');

    return `
    <div class="note-card" data-note-id="${note.note_id}">
      <div class="note-header">
        <span class="note-title">${note.title}</span>
        <span class="note-time">${note.event_time || ''}</span>
      </div>
      <div class="note-content">
        ${sectionsHtml}
      </div>
    </div>
    `;
}
```

#### 3.3.2 智能搜索框实现

**功能1: 精确关键词搜索**

```javascript
class SmartSearch {
    constructor(data) {
        this.data = data;
        this.notes = data.clinical_notes?.all_notes || [];
        this.graph_index = data.knowledge_graph_index || {};
        this.stages = data.clinical_stages?.stages || [];
    }

    // 精确搜索
    exactSearch(keyword) {
        const results = [];

        this.notes.forEach(note => {
            note.sections.forEach((section, idx) => {
                const content = section.content || '';
                const regex = new RegExp(keyword, 'gi');
                const matches = [];
                let match;

                while ((match = regex.exec(content)) !== null) {
                    matches.push({
                        index: match.index,
                        length: keyword.length,
                        context: this.extractContext(content, match.index, 100)
                    });
                }

                if (matches.length > 0) {
                    results.push({
                        note_id: note.note_id,
                        note_title: note.title,
                        section_subtitle: section.subtitle,
                        section_index: idx,
                        matches: matches,
                        match_count: matches.length
                    });
                }
            });
        });

        return results;
    }

    // 提取上下文（前后各50字）
    extractContext(text, position, length) {
        const start = Math.max(0, position - length);
        const end = Math.min(text.length, position + length);
        const prefix = start > 0 ? '...' : '';
        const suffix = end < text.length ? '...' : '';
        return prefix + text.substring(start, end) + suffix;
    }

    // 高亮显示搜索结果
    highlightMatch(noteId, sectionIndex, matchIndex) {
        // 1. 定位到对应的阶段和文书
        const stageCard = document.querySelector(`[data-note-id="${noteId}"]`);
        if (!stageCard) return;

        // 2. 展开所属阶段
        const stageHeader = stageCard.closest('.stage-card').querySelector('.stage-header');
        if (!stageHeader.classList.contains('expanded')) {
            toggleStage(stageHeader);
        }

        // 3. 滚动到目标位置
        setTimeout(() => {
            stageCard.scrollIntoView({ behavior: 'smooth', block: 'center' });

            // 4. 高亮匹配文本
            const sectionContent = stageCard.querySelectorAll('.note-content > div')[sectionIndex];
            if (sectionContent) {
                // 临时添加高亮标记
                const originalHTML = sectionContent.innerHTML;
                const highlightedHTML = this.addHighlight(originalHTML, matchIndex);
                sectionContent.innerHTML = highlightedHTML;

                // 3秒后移除高亮
                setTimeout(() => {
                    sectionContent.innerHTML = originalHTML;
                }, 3000);
            }
        }, 500);
    }

    addHighlight(html, position) {
        // 在指定位置添加 <mark class="search-highlight">...</mark>
        // （需要处理HTML标签，避免破坏 Magic Links）
        // 实现省略...
        return html;
    }
}
```

**功能2: 模糊查询（基于向量相似度）**

```javascript
class SmartSearch {
    // ... 上面的代码

    // 模糊查询（前端简化版：基于关键词匹配）
    fuzzySearch(query) {
        // 提取查询中的关键词
        const keywords = this.extractKeywords(query);
        const results = new Map();

        // 对每个关键词进行搜索
        keywords.forEach(keyword => {
            const exactResults = this.exactSearch(keyword);
            exactResults.forEach(result => {
                const key = `${result.note_id}_${result.section_index}`;
                if (!results.has(key)) {
                    results.set(key, result);
                    result.relevance_score = 0;
                }
                // 累计相关性分数
                results.get(key).relevance_score += result.match_count;
            });
        });

        // 按相关性排序
        return Array.from(results.values())
            .sort((a, b) => b.relevance_score - a.relevance_score);
    }

    // 提取关键词（简化版）
    extractKeywords(query) {
        // 移除停用词、标点符号
        const stopwords = ['的', '是', '在', '与', '和', '了', '吗', '呢', '相关'];
        const words = query.split(/\s+/);
        return words.filter(w =>
            w.length > 1 && !stopwords.includes(w)
        );
    }
}
```

**功能3: 自然语言查询（基于规则映射）**

```javascript
class SmartSearch {
    // ... 上面的代码

    // 自然语言查询
    naturalLanguageSearch(query) {
        // 规则1: 识别阶段查询
        const stagePatterns = [
            { pattern: /术前|手术前|入院/i, stage: "术前评估与检查" },
            { pattern: /手术|术中/i, stage: "麻醉与手术" },
            { pattern: /术后|恢复/i, stage: "术后恢复" },
            { pattern: /出院|随访/i, stage: "出院与随访" }
        ];

        for (const {pattern, stage} of stagePatterns) {
            if (pattern.test(query)) {
                return this.searchByStage(stage);
            }
        }

        // 规则2: 识别实体类型查询
        const typePatterns = [
            { pattern: /手术|操作/i, type: "PROCEDURE" },
            { pattern: /检查|检验/i, type: "TEST" },
            { pattern: /药物|用药/i, type: "MEDICATION" },
            { pattern: /诊断|疾病/i, type: "DIAGNOSIS" }
        ];

        for (const {pattern, type} of typePatterns) {
            if (pattern.test(query)) {
                return this.searchByEntityType(type);
            }
        }

        // 规则3: 识别患者相关性查询
        if (/患者.*相关|本患者|该患者/i.test(query)) {
            return this.searchPatientSpecific();
        }

        // 降级到模糊查询
        return this.fuzzySearch(query);
    }

    // 按阶段搜索
    searchByStage(stageName) {
        const stage = this.stages.find(s => s.stage_name === stageName);
        if (!stage) return [];

        const results = [];
        stage.note_ids.forEach(noteId => {
            const note = this.notes.find(n => n.note_id === noteId);
            if (note) {
                note.sections.forEach((section, idx) => {
                    results.push({
                        note_id: noteId,
                        note_title: note.title,
                        section_subtitle: section.subtitle,
                        section_index: idx,
                        relevance_score: 10,  // 阶段匹配最高分
                        match_reason: `属于阶段：${stageName}`
                    });
                });
            }
        });
        return results;
    }

    // 按实体类型搜索
    searchByEntityType(entityType) {
        const results = [];

        this.notes.forEach(note => {
            const relevantLinks = (note.magic_links || [])
                .filter(link => link.entity_type === entityType);

            if (relevantLinks.length > 0) {
                note.sections.forEach((section, idx) => {
                    const entities = relevantLinks
                        .map(link => link.entity_text)
                        .join(', ');

                    results.push({
                        note_id: note.note_id,
                        note_title: note.title,
                        section_subtitle: section.subtitle,
                        section_index: idx,
                        relevance_score: relevantLinks.length,
                        match_reason: `包含${entityType}: ${entities}`
                    });
                });
            }
        });

        return results.sort((a, b) => b.relevance_score - a.relevance_score);
    }

    // 患者特异性查询（排除通用描述）
    searchPatientSpecific() {
        // 过滤掉通用描述性文本（如"患者一般情况"）
        // 保留具体数值、症状、操作记录
        const results = [];

        this.notes.forEach(note => {
            note.sections.forEach((section, idx) => {
                const content = section.content || '';

                // 检查是否包含患者特异性信息
                const specificPatterns = [
                    /\d+\.?\d*\s*(mm|cm|mg|ml|℃|mmHg)/,  // 数值+单位
                    /患者[^。，]{5,}/,  // 患者相关描述（至少5字）
                    /术中|术后|手术/  // 手术相关
                ];

                const hasSpecificInfo = specificPatterns.some(p => p.test(content));

                if (hasSpecificInfo) {
                    results.push({
                        note_id: note.note_id,
                        note_title: note.title,
                        section_subtitle: section.subtitle,
                        section_index: idx,
                        relevance_score: 5,
                        match_reason: '包含患者特异性信息'
                    });
                }
            });
        });

        return results.sort((a, b) => b.relevance_score - a.relevance_score);
    }
}
```

**功能4: 图谱关联搜索**

```javascript
class SmartSearch {
    // ... 上面的代码

    // 图谱关联搜索
    graphSearch(entityText) {
        const entity = this.graph_index.entities.find(
            e => e.entity_text === entityText
        );

        if (!entity) {
            return this.exactSearch(entityText);  // 降级到精确搜索
        }

        // 构建搜索词列表：原始词 + 相关概念
        const searchTerms = [entityText];
        (entity.related_concepts || []).forEach(concept => {
            searchTerms.push(concept.text);
        });

        const results = new Map();

        // 对每个搜索词进行查询
        searchTerms.forEach((term, index) => {
            const exactResults = this.exactSearch(term);
            exactResults.forEach(result => {
                const key = `${result.note_id}_${result.section_index}`;
                if (!results.has(key)) {
                    results.set(key, result);
                    result.relevance_score = 0;
                    result.matched_terms = [];
                }

                // 原始词权重更高
                const weight = index === 0 ? 10 : 5;
                results.get(key).relevance_score += weight * result.match_count;
                results.get(key).matched_terms.push(term);
            });
        });

        // 按相关性排序
        const sortedResults = Array.from(results.values())
            .sort((a, b) => b.relevance_score - a.relevance_score);

        // 添加匹配原因说明
        sortedResults.forEach(result => {
            result.match_reason = `匹配: ${result.matched_terms.join(', ')}`;
        });

        return sortedResults;
    }
}
```

**搜索UI实现**:

```javascript
// 初始化搜索
let searchEngine = null;

function initializeSearch(data) {
    searchEngine = new SmartSearch(data);

    const searchInput = document.getElementById('smartSearch');
    const searchResults = document.getElementById('searchResults');

    // 实时搜索（防抖300ms）
    let debounceTimer;
    searchInput.addEventListener('input', function() {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
            performSearch(this.value);
        }, 300);
    });

    // 回车搜索
    searchInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            clearTimeout(debounceTimer);
            performSearch(this.value);
        }
    });
}

function performSearch(query) {
    if (!query.trim()) {
        document.getElementById('searchResults').innerHTML = '';
        return;
    }

    // 获取搜索模式
    const filters = Array.from(document.querySelectorAll('input[name="filter"]:checked'))
        .map(el => el.value);

    let results = [];

    if (filters.includes('exact')) {
        results = searchEngine.exactSearch(query);
    } else if (filters.includes('graph')) {
        results = searchEngine.graphSearch(query);
    } else if (filters.includes('fuzzy')) {
        // 尝试自然语言查询
        results = searchEngine.naturalLanguageSearch(query);
    }

    renderSearchResults(results, query);
}

function renderSearchResults(results, query) {
    const container = document.getElementById('searchResults');

    if (results.length === 0) {
        container.innerHTML = '<div class="search-empty">未找到匹配结果</div>';
        return;
    }

    let html = `<div class="search-header">找到 ${results.length} 个结果</div>`;
    html += '<div class="search-list">';

    results.slice(0, 10).forEach((result, index) => {  // 最多显示10条
        const context = result.matches ?
            result.matches[0].context :
            (result.match_reason || '');

        html += `
        <div class="search-result-item" onclick="jumpToSearchResult(${index})">
          <div class="result-title">
            ${result.note_title}
            ${result.section_subtitle ? `> ${result.section_subtitle}` : ''}
          </div>
          <div class="result-context">${highlightKeyword(context, query)}</div>
          <div class="result-meta">
            ${result.match_count ? `${result.match_count} 处匹配` : ''}
            ${result.relevance_score ? `相关性: ${result.relevance_score}` : ''}
            ${result.match_reason ? `(${result.match_reason})` : ''}
          </div>
        </div>
        `;
    });

    html += '</div>';

    // 保存结果供跳转使用
    window.currentSearchResults = results;

    container.innerHTML = html;
    container.classList.add('visible');
}

function highlightKeyword(text, keyword) {
    const regex = new RegExp(`(${keyword})`, 'gi');
    return text.replace(regex, '<mark class="keyword-highlight">$1</mark>');
}

function jumpToSearchResult(index) {
    const result = window.currentSearchResults[index];
    searchEngine.highlightMatch(
        result.note_id,
        result.section_index,
        result.matches ? result.matches[0].index : 0
    );
}
```

**搜索框CSS**:

```css
/* 搜索容器 */
.search-container {
    position: sticky;
    top: 0;
    z-index: 100;
    background: white;
    padding: 20px;
    border-bottom: 2px solid #e0e0e0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

#smartSearch {
    width: 100%;
    padding: 12px 20px;
    font-size: 16px;
    border: 2px solid #667eea;
    border-radius: 24px;
    outline: none;
    transition: box-shadow 0.3s;
}

#smartSearch:focus {
    box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.2);
}

/* 搜索过滤器 */
.search-filters {
    display: flex;
    gap: 20px;
    margin-top: 10px;
}

.search-filters label {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 14px;
    cursor: pointer;
}

/* 搜索结果面板 */
.search-results {
    position: absolute;
    top: 100%;
    left: 20px;
    right: 20px;
    background: white;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    max-height: 0;
    overflow: hidden;
    transition: max-height 0.3s ease;
}

.search-results.visible {
    max-height: 500px;
    overflow-y: auto;
}

/* 搜索结果项 */
.search-result-item {
    padding: 12px 16px;
    border-bottom: 1px solid #f0f0f0;
    cursor: pointer;
    transition: background 0.2s;
}

.search-result-item:hover {
    background: #f8f9fa;
}

.result-title {
    font-weight: bold;
    color: #333;
    margin-bottom: 4px;
}

.result-context {
    font-size: 14px;
    color: #666;
    line-height: 1.6;
}

.result-meta {
    font-size: 12px;
    color: #999;
    margin-top: 4px;
}

/* 关键词高亮 */
.keyword-highlight {
    background: #fff3cd;
    padding: 2px 4px;
    border-radius: 2px;
    font-weight: bold;
}

/* 搜索匹配高亮（点击后临时高亮）*/
.search-highlight {
    background: #fef08a !important;
    padding: 4px 6px !important;
    border-radius: 4px !important;
    box-shadow: 0 0 0 3px rgba(250, 204, 21, 0.4) !important;
    animation: highlight-pulse 1s ease-in-out 3;
}

@keyframes highlight-pulse {
    0%, 100% {
        box-shadow: 0 0 0 3px rgba(250, 204, 21, 0.4);
    }
    50% {
        box-shadow: 0 0 0 6px rgba(250, 204, 21, 0.6);
    }
}
```

### 3.4 后端数据生成方案

#### 修改文件: `backend/jynhepta/jynhepta_assembler.py`

**新增方法1: 生成阶段映射**

```python
def _generate_clinical_stages(
    self,
    notes_cards: List[Dict],
    entities: List[Dict],
    consumption_timeline: Dict
) -> Dict:
    """
    生成临床阶段映射

    策略：基于文书标题自动归类到预定义阶段
    """
    # 定义阶段映射规则
    STAGE_MAPPING = {
        "术前评估与检查": {
            "note_titles": ["入院记录", "首次病程记录", "术前小结", "术前讨论"],
            "stage_id": 1
        },
        "麻醉与手术": {
            "note_titles": ["手术记录", "麻醉记录", "手术安全核查表"],
            "stage_id": 2
        },
        "术后恢复": {
            "note_titles": ["术后首次病程记录", "日常病程记录", "上级医师查房记录"],
            "stage_id": 3
        },
        "出院与随访": {
            "note_titles": ["出院记录", "病案首页"],
            "stage_id": 4
        }
    }

    stages = []

    for stage_name, config in STAGE_MAPPING.items():
        # 查找属于该阶段的文书
        stage_notes = [
            note for note in notes_cards
            if any(title in note['title'] for title in config['note_titles'])
        ]

        if not stage_notes:
            continue

        # 收集阶段的核心实体
        note_ids = [n['note_id'] for n in stage_notes]
        stage_entities = set()

        for entity in entities:
            if any(note_id in entity.get('source_notes', []) for note_id in note_ids):
                stage_entities.add(entity['text'])

        # 统计费用
        consumption_count = 0
        consumption_amount = 0.0

        for event in consumption_timeline.get('events', []):
            if event.get('entity_refs'):
                # 检查是否有实体属于该阶段
                if any(e in stage_entities for e in event['entity_refs']):
                    consumption_count += 1
                    consumption_amount += event.get('amount', 0.0)

        # 计算时间范围
        time_range = {
            'start': min(n['event_time'] for n in stage_notes),
            'end': max(n['event_time'] for n in stage_notes)
        }

        stages.append({
            'stage_id': config['stage_id'],
            'stage_name': stage_name,
            'note_ids': note_ids,
            'entity_texts': list(stage_entities)[:10],  # 最多10个核心实体
            'consumption_count': consumption_count,
            'consumption_amount': consumption_amount,
            'time_range': time_range
        })

    # 按 stage_id 排序
    stages.sort(key=lambda s: s['stage_id'])

    return {
        'stages': stages,
        'total_stages': len(stages),
        'stage_mapping_strategy': 'AUTO'
    }
```

**新增方法2: 导出图谱索引**

```python
def _export_knowledge_graph_index(
    self,
    entities: List[Dict],
    graph_manager: 'MedicalGraphManager'
) -> Dict:
    """
    导出知识图谱索引（供前端快速查询）
    """
    if not graph_manager:
        return {
            'entities': [],
            'graph_version': 'none',
            'total_entities': 0,
            'total_relations': 0
        }

    indexed_entities = []

    for entity in entities:
        entity_text = entity['text']
        entity_type = entity['entity_type']

        # 查询图谱获取相关概念（1-hop）
        try:
            related = graph_manager.get_related_concepts(
                entity_text,
                max_hops=1,
                include_synonyms=True
            )

            related_concepts = [
                {
                    'text': r['name'],
                    'relation': r.get('rel_type', 'RELATED'),
                    'distance': r.get('distance', 1)
                }
                for r in related[:5]  # 最多5个相关概念
            ]
        except Exception as e:
            print(f"⚠️ 图谱查询失败: {entity_text} - {e}")
            related_concepts = []

        indexed_entities.append({
            'entity_text': entity_text,
            'entity_type': entity_type,
            'related_concepts': related_concepts,
            'note_ids': entity.get('source_notes', []),
            'consumption_indices': entity.get('consumption_indices', [])
        })

    return {
        'entities': indexed_entities,
        'graph_version': 'v3.0.3',
        'total_entities': len(indexed_entities),
        'total_relations': sum(len(e['related_concepts']) for e in indexed_entities)
    }
```

**修改方法: `assemble()` 主流程**

```python
def assemble(self, patient_data: Dict[str, Any]) -> Dict:
    """
    v4.0: 新增阶段映射和图谱索引
    """
    # ... 原有逻辑

    notes_cards = self._assemble_clinical_notes(patient_data)
    entities = self._extract_and_match_entities(patient_data, consumption_items)
    forward_links = self._build_forward_links(entities, consumption_items)
    notes_cards_with_links = self._add_magic_links_to_notes(notes_cards, entities, forward_links)
    context_bundles = self._build_context_bundles(entities, forward_links, notes_cards, patient_data)
    consumption_timeline = self._build_consumption_timeline(patient_data, entities)

    # 🆕 v4.0 新增：生成临床阶段映射
    clinical_stages = self._generate_clinical_stages(
        notes_cards_with_links,
        entities,
        consumption_timeline
    )

    # 🆕 v4.0 新增：导出图谱索引
    knowledge_graph_index = self._export_knowledge_graph_index(
        entities,
        self.graph_manager
    )

    # 🆕 v4.0 新增：为文书添加阶段标签
    for note in notes_cards_with_links['all_notes']:
        note['stage_assignment'] = self._get_note_stage(note, clinical_stages)

    return {
        # ... 原有字段
        'clinical_notes': notes_cards_with_links,
        'context_bundles': context_bundles,
        'consumption_timeline': consumption_timeline,

        # 🆕 v4.0 新增字段
        'clinical_stages': clinical_stages,
        'knowledge_graph_index': knowledge_graph_index,

        'metadata': {
            'version': 'v4.0',
            'features': ['clinical_stages', 'knowledge_graph_index', 'smart_search']
        }
    }

def _get_note_stage(self, note: Dict, clinical_stages: Dict) -> str:
    """获取文书所属阶段"""
    for stage in clinical_stages['stages']:
        if note['note_id'] in stage['note_ids']:
            return stage['stage_name']
    return '其他'
```

---

## 四、实施计划

### 4.1 分阶段实施（3个里程碑）

#### 阶段1: 病人旅程时间线（2周）

**目标**: 基础时间线可视化

**任务**:
1. 后端生成 `clinical_stages` 字段
2. 前端渲染时间线UI（参考v3.7样式）
3. 实现展开/收起交互
4. 保留所有现有功能（Magic Links、双向跳转）

**验收标准**:
- ✅ 阶段自动映射正确（>=4个阶段）
- ✅ 时间线圆点显示阶段编号
- ✅ 点击展开显示文书详情
- ✅ Magic Links正常工作

#### 阶段2: 精确搜索框（1周）

**目标**: 基础关键词搜索 + 高亮定位

**任务**:
1. 实现 `SmartSearch.exactSearch()`
2. 搜索结果面板UI
3. 点击结果跳转并高亮
4. 防抖优化（300ms）

**验收标准**:
- ✅ 关键词搜索准确（中英文均支持）
- ✅ 点击结果自动展开阶段并滚动定位
- ✅ 高亮显示匹配文本（3秒后消失）
- ✅ 搜索性能<100ms（1000条文书）

#### 阶段3: 智能搜索（2周）

**目标**: 模糊查询 + 自然语言 + 图谱关联

**任务**:
1. 后端导出 `knowledge_graph_index` 字段
2. 实现 `SmartSearch.graphSearch()`
3. 实现自然语言查询规则
4. 搜索模式切换UI（精确/模糊/图谱）

**验收标准**:
- ✅ 图谱关联搜索有效（如"超声刀"→"超声刀头"）
- ✅ 自然语言查询识别阶段（"术后恢复期的记录"）
- ✅ 相关性排序合理（高频匹配优先）
- ✅ 搜索结果显示匹配原因

### 4.2 时间线与成本

| 阶段 | 工作量 | 依赖 | 风险 |
|------|--------|------|------|
| 阶段1 | 后端2天 + 前端8天 | 无 | 低（纯UI改动）|
| 阶段2 | 前端5天 | 阶段1 | 低（标准功能）|
| 阶段3 | 后端3天 + 前端7天 | 阶段1+2 | 中（图谱导出）|

**总计**: 约25个工作日（5周）

**关键风险**:
- 图谱索引导出可能增大JSON文件体积（+10-20%）
- 前端搜索性能取决于文书数量（需测试>1000条场景）
- 自然语言查询规则可能需要多次迭代优化

### 4.3 兼容性策略

**向后兼容**:
- 新增字段（`clinical_stages`, `knowledge_graph_index`）均为可选
- 旧版本JSON自动降级：时间线按原方式显示（无阶段分组）
- 前端检测字段存在性：`if (data.clinical_stages) { ... } else { ... }`

**前向兼容**:
- 保留 `clinical_notes.all_notes` 原始结构
- Magic Links格式不变
- 三视图切换逻辑不变

---

## 五、技术风险与对策

### 5.1 性能风险

**风险1**: 图谱索引导出耗时（>1000个实体）

**对策**:
- 限制每个实体最多导出5个相关概念
- 异步导出（主流程不阻塞）
- 可选参数：`--skip-graph-index`

**风险2**: 前端搜索性能（超长文书）

**对策**:
- 索引预处理（首次加载时构建倒排索引）
- Web Worker 后台搜索
- 结果分页（最多显示10条）

### 5.2 数据一致性

**风险**: 阶段映射不准确（部分文书无法归类）

**对策**:
- 定义"其他"兜底阶段
- 提供手动调整接口（前端拖拽重新分配）
- 日志记录未映射文书

### 5.3 用户体验

**风险**: 时间线过长导致滚动疲劳

**对策**:
- 默认收起所有阶段
- 添加"快速导航"侧边栏（点击阶段名快速跳转）
- "全部展开/收起"按钮

---

## 六、待讨论问题

1. **阶段定义**: 是否使用v3.7的14阶段，还是简化为6阶段？
   - 建议：先用4阶段（术前/手术/术后/出院），后续可配置

2. **图谱索引大小**: 是否限制相关概念数量？
   - 建议：每个实体最多5个相关概念，控制JSON大小

3. **搜索模式默认值**: 精确搜索 vs 模糊查询？
   - 建议：默认模糊查询（用户体验更好），提供精确模式切换

4. **v3.7四源验证**: 是否保留？
   - 建议：暂不实现（需要后端MedGemma推理），仅借鉴UI设计

5. **移动端适配**: 是否需要响应式设计？
   - 建议：阶段1不考虑，阶段3优化移动端体验

---

## 七、参考资料

### 7.1 核心文件路径

**v3.7 项目**:
```
/home/oala/Journey/v3.7_stable/
├── guideline_rag_analyzer_v3_7.py
├── generate_rag_v3_7_html_pico.py
└── shared/
    ├── utils/guideline_requirements_v6_3.py
    └── configs/guideline_rag_v3_7_prompt.py
```

**JynHepta 项目**:
```
/home/oala/ProjectShi_RAG/JynHepta/
├── frontend/JynHepta_Viewer.html
├── backend/jynhepta/
│   ├── jynhepta_assembler.py
│   ├── guideline_rag_v6_3_jynhepta.py
│   └── core/knowledge_graph.py
└── gnosis/
    ├── output/knowledge_schema_FIXED.json
    └── output/j66252_knowledge_graph_FIXED.html
```

### 7.2 关键API

**MedicalGraphManager (后端)**:
```python
from core.knowledge_graph import MedicalGraphManager, RelType

graph = MedicalGraphManager(auto_initialize=True)
results = graph.get_related_concepts(
    "超声刀",
    relation_types=[RelType.IS_SYNONYM, RelType.USUALLY_USES],
    max_hops=1
)
```

**SmartSearch (前端)**:
```javascript
const searchEngine = new SmartSearch(data);
const results = searchEngine.graphSearch("超声刀");
searchEngine.highlightMatch(results[0].note_id, 0, 0);
```

---

## 八、总结

本方案通过以下方式满足需求：

1. **病人旅程样式**: 参考v3.7时间线设计，按临床阶段分组展示
2. **保留完整文书**: 阶段内展示完整文书内容，不删减
3. **指南动态分块**: 基于预定义阶段自动映射（可扩展为动态）
4. **智能搜索框**:
   - 精确搜索：关键词匹配 + 定位高亮
   - 模糊查询：多关键词相关性排序
   - 自然语言：规则识别阶段/实体类型
   - 图谱关联：基于Gnosis知识图谱扩展查询

**核心优势**:
- ✅ 纯前端实现（除图谱索引导出）
- ✅ 向后兼容（旧数据仍可用）
- ✅ 渐进式增强（分阶段交付）
- ✅ 零依赖（无框架依赖）

**建议下一步**:
1. 审核本方案，确认阶段定义和功能优先级
2. 创建测试JSON（患者J66252）验证阶段映射
3. 启动阶段1开发（病人旅程时间线）

---

**方案作者**: Claude Code
**联系方式**: 通过 /help 命令获取支持
**文档版本**: v1.0
**最后更新**: 2025-12-15
