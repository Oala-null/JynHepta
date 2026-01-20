# JynHepta 用户指南

**版本**: 1.0
**更新日期**: 2025-11-14

---

## 项目简介

**JynHepta** 是基于 RAG v6.3 重构的工业级临床事件驱动分析系统。核心理念是将传统的"步骤驱动"分析模式转变为"事件驱动"模式：

- **旧模式**: AI定义步骤 (9节点/13步骤) → 数据被动填充
- **新模式**: 临床文书是"地图" → 临床操作/费用是"地标(Events)" → AI分析是"注释"

---

## 双视图,单数据源

JynHepta 服务两类用户,共享同一个"四源分析地图"数据源:

### 1. 临床医师视图 👨‍⚕️

**核心特性**: 超长文书 + 双链笔记

- **完整文书展示**: 按时间顺序展示所有临床文书(入院记录→病程记录→手术记录→出院小结)
- **Magic Links自动链接**: 文书中的187个标准清单关键词自动转换为可点击链接
- **点击弹出分析**: 点击任何关键词,弹出该事件的完整四源分析

**使用场景**:
- 复习患者完整病历
- 快速定位关键医疗事件
- 查看每个诊疗行为的指南依据

---

### 2. Auditor视图 📊

**核心特性**: 患者消费时间树

- **时间线表格**: 所有费用按时间排序展示
- **事件关联**: 每个费用项关联到具体的医疗事件
- **可追溯性**: 每个费用包含 `fee_index`,可追溯到原始CSV记录
- **交叉链接**: 点击事件名称,同样弹出完整四源分析

**使用场景**:
- 审计患者医疗费用
- 检查费用发生时间合理性
- 验证费用与临床路径的符合性

---

## 四源分析地图

当你在任一视图中点击事件链接,会弹出该事件的完整分析模态框,包含:

### Source 1: 指南要求 📚

- 相关的临床诊疗指南条目
- 包含: 要求ID、内容、必需性、证据等级、来源

### Source 2: 标准清单 📋

- 187项标准清单的匹配状态
- 显示: 项目名称、必要性、类别、状态(已完成/缺失/额外项)

### Source 3: 实际费用 💰

- 患者实际发生的费用记录
- 包含: 项目名称、金额、时间、数量、单价
- **关键**: 每个费用项包含 `fee_index` 可追溯到原始数据

### Source 4: 文书证据 📄

- PubMedBERT智能检索的相关文书片段
- 经过4层过滤 + 全局去重
- 显示: 内容片段、相似度评分、来源文书ID

### AI综合推理 🤖

- MedGemma 27B生成的200-300字医学分析
- 基于四源数据的综合评估
- 包含临床路径符合性、关键发现、改进建议

---

## 快速开始

### 1. 环境准备

```bash
# 激活虚拟环境
source ../../medgemma_linux_env/bin/activate

# 检查MedGemma服务
curl http://192.168.31.196:11434/api/tags

# 检查规范化数据库
ls ../../db_normalized/K03341/
```

### 2. 生成分析结果

```bash
# 方法1: 使用一键测试脚本(推荐)
cd /home/oala/ProjectShi_RAG/JynHepta
./run_jynhepta_test.sh

# 方法2: 手动运行分析器
cd backend/jynhepta
python3 guideline_rag_v6_3_jynhepta.py K03341 --out ../../../../output
```

### 3. 查看分析结果

```bash
# 打开HTML查看器
cd /home/oala/ProjectShi_RAG/JynHepta/frontend
python -m http.server 8000

# 浏览器访问
# http://localhost:8000/JynHepta_Viewer.html

# 点击"加载JSON"按钮,选择生成的分析文件:
# output/JynHepta_Analysis_K03341_*.json
```

---

## 输出文件格式

### JynHepta_Analysis_{PatientID}_{Timestamp}.json

```json
{
  "project_name": "JynHepta",
  "project_version": "1.0 (Based on RAG v6.3)",
  "patient_id": "K03341",
  "generated_at": "2025-11-14T10:30:00",

  "overall_summary": {
    "ai_reasoning_text": "全局综合评估推理..."
  },

  "clinical_notes": {
    "all_notes": [
      {
        "note_id": "N001",
        "subtitle": "入院记录",
        "content": "完整文书内容...",
        "signature_time": "2025-10-20 14:30:00",
        "author": "张医生",
        "department": "甲状腺外科"
      }
    ],
    "total_count": 15
  },

  "event_map": {
    "甲状腺功能测定": {
      "event_name": "甲状腺功能测定",
      "ai_summary": "详细医学推理(200-300字)...",

      "source_1_guideline": [
        {
          "id": "GD001",
          "content": "术前必须进行甲状腺功能测定...",
          "necessity": "必须",
          "evidence_level": "1A",
          "source": "中国甲状腺癌诊疗指南2022"
        }
      ],

      "source_2_standard": {
        "item_name": "甲状腺功能测定",
        "necessity": "【必做项目】",
        "category": "术前检查",
        "status": "已完成"
      },

      "source_3_actual_fees": [
        {
          "fee_index": "FEE_357_20251020_143000",
          "name": "甲状腺功能五项",
          "amount": 280.00,
          "time": "2025-10-20 14:30:00",
          "quantity": 1,
          "unit_price": 280.00
        }
      ],

      "source_4_note_evidence": [
        {
          "content": "完善术前检查,甲状腺功能测定结果...",
          "similarity": 0.87,
          "source": "N002",
          "note_id": "N002"
        }
      ]
    }
  }
}
```

---

## 前端使用详解

### 加载JSON文件

1. 打开 `JynHepta_Viewer.html`
2. 点击顶部 "📂 加载 JynHepta Analysis JSON" 按钮
3. 选择生成的JSON文件
4. 系统自动解析并显示患者信息

### 临床医师视图操作

1. **浏览文书**: 滚动查看所有临床文书,按时间顺序排列
2. **点击关键词**: 文书中的蓝色下划线关键词都是Magic Links
3. **查看分析**: 点击任何关键词,弹出该事件的完整四源分析
4. **关闭分析**: 点击模态框右上角 ×,或点击模态框外部区域

### Auditor视图操作

1. **切换视图**: 点击顶部 "📊 Auditor视图" 标签
2. **浏览时间线**: 所有费用按时间排序展示在表格中
3. **点击事件**: 点击"事件名称"列的蓝色链接
4. **查看分析**: 弹出该事件的完整四源分析模态框

### 四源分析模态框

模态框包含5个核心部分:

1. **🤖 AI综合推理**: 顶部显示200-300字的智能分析
2. **📚 Source 1**: 滚动查看所有相关指南要求
3. **📋 Source 2**: 查看标准清单匹配状态(已完成/缺失)
4. **💰 Source 3**: 浏览所有实际发生的费用项目
5. **📄 Source 4**: 查看智能检索的文书证据片段

---

## 核心技术特性

### Magic Links算法

```javascript
function createMagicLinks(text, eventMap) {
    // 1. 获取所有事件名称
    const eventNames = Object.keys(eventMap);

    // 2. 按长度降序排序(避免短词优先匹配)
    eventNames.sort((a, b) => b.length - a.length);

    // 3. 逐个替换为可点击链接
    eventNames.forEach(eventName => {
        const regex = new RegExp(eventName, 'g');
        text = text.replace(regex, match => {
            return `<span class="magic-link" onclick="showEventAnalysis('${eventName}')">${match}</span>`;
        });
    });

    return text;
}
```

### 数据可追溯性

**每个费用项必须包含 `fee_index` 字段**:

```json
{
  "fee_index": "FEE_357_20251020_143000",
  "name": "甲状腺功能五项",
  "amount": 280.00
}
```

这使得审计人员可以:
- 追溯到原始CSV文件的具体行号
- 验证费用数据的真实性
- 检查费用录入是否准确

---

## 常见问题

### Q1: Magic Links不工作?

**原因**: 事件名称在文书中不存在,或被分词

**解决**:
- 检查 `event_map` 中的事件名称是否完整
- 确保文书内容中包含相同的关键词文本

---

### Q2: 四源分析显示不完整?

**原因**: 某些数据源可能为空

**说明**:
- Source 1 (指南): 可能无相关指南要求
- Source 2 (清单): 始终有标准匹配状态
- Source 3 (费用): 患者可能未发生该费用
- Source 4 (文书): 文书中可能未提及该事件

---

### Q3: 如何扩展到7源?

**未来扩展方向**:
- Source 5: 影像检查结果
- Source 6: 实验室化验数据
- Source 7: 临床路径模板对比

**实施方法**:
- 修改 `jynhepta_assembler.py` 添加新的数据源字段
- 在前端HTML中添加新的source_section
- 更新prompt模板生成对应的AI推理

---

## 技术支持

**项目路径**: `/home/oala/ProjectShi_RAG/JynHepta`

**关键文件**:
- 后端分析器: `backend/jynhepta/guideline_rag_v6_3_jynhepta.py`
- 核心组装器: `backend/jynhepta/jynhepta_assembler.py`
- 前端查看器: `frontend/JynHepta_Viewer.html`
- 测试脚本: `run_jynhepta_test.sh`

**依赖项目**:
- RAG v6.3: 四源匹配核心算法
- ProjectShi: 甲状腺癌临床路径分析系统
- MedGemma 27B: AI推理引擎

---

## 更新日志

### v1.0 (2025-11-14)

**首次发布**:
- ✅ 事件驱动架构 (187事件地图)
- ✅ 双视图系统 (临床医师 + Auditor)
- ✅ Magic Links自动链接
- ✅ 四源分析地图
- ✅ 完整数据可追溯性
- ✅ 工业级模块化设计

**基于**:
- RAG v6.3 (四源匹配+全中文输出)
- 56项指南要求提取
- 187项标准清单匹配
- PubMedBERT智能文书过滤
