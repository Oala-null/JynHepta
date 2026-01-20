# JynHepta J40485 快速开始指南

**5分钟体验双视图+Magic Links**

---

## 🚀 一键运行

```bash
cd /home/oala/ProjectShi_RAG/JynHepta
./test_j40485.sh
```

**输出示例**:
```
✅ 找到分析文件: .../JynHepta_Analysis_J40485_20251117_101927.json
✓ 患者ID: J40485
✓ 临床文书: 16张卡片
✓ 消费时间树: 18个事件, 总金额¥11,369.98
```

---

## 📂 打开前端查看器

### 方法1: 直接打开HTML
```bash
# Linux/WSL
xdg-open /home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html

# 或在浏览器地址栏输入:
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

### 方法2: 启动本地服务器
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/frontend
python3 -m http.server 8000

# 浏览器访问:
# http://localhost:8000/JynHepta_Viewer.html
```

---

## 📥 加载JSON数据

1. **点击**页面上的 `📂 加载 JynHepta Analysis JSON` 按钮
2. **选择文件**: `/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_20251117_101927.json`
3. **等待加载**完成（顶部显示患者信息）

---

## 🎯 功能体验

### 视图1: 临床医师视图 (默认)

**作用**: 超长文书 + 双链笔记

**操作**:
1. 浏览16张文书卡片（入院记录、病程记录等）
2. **查找关键词**:
   - 如果文书中出现event_map里的事件名称
   - 关键词会自动变成蓝色下划线链接
3. **点击Magic Link**:
   - 弹出四源分析模态框
   - 显示: 指南要求 + 标准清单 + 实际费用 + 文书证据

**注意**: J40485的event_map为空，所以Magic Links暂时不可用。建议用K03341测试此功能。

---

### 视图2: Auditor视图 ✨ 新功能

**作用**: 患者消费时间树

**切换**: 点击顶部 `📊 Auditor视图` 标签

**显示内容**:

#### 总览卡片
```
📊 消费时间树总览
总事件数: 18项 | 总金额: ¥11,369.98
```

#### 消费时间树表格
| 序号 | 时间 | 消费项目 | 类别 | 数量 | 单价 | 金额 | 科室 | 医生 |
|------|------|----------|------|------|------|------|------|------|
| 1 | 2024-10-16 | 住院诊疗费 | 其他 | 1.0 | ¥50.00 | ¥50.00 | 甲状腺乳腺科病房 | 张云 |
| 2 | 2024-10-16 | 三级C等床位费 | 其他 | 1.0 | ¥58.00 | ¥58.00 | 甲状腺乳腺科病房 | 张云 |
| 3 | 2024-10-16 | 颈部血管超声检查 | 检验 | 1.0 | ¥240.00 | ¥240.00 | 甲状腺乳腺科病房 | 殷志强 |
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

**特色**:
- ✨ **类别颜色编码**: 检验(蓝)、药品(绿)、操作(橙)、麻醉(红)、其他(灰)
- 🔗 **项目名称可点击**: 点击尝试跳转到四源分析（如果event_map中有匹配）
- ⏱️ **按时间排序**: 从最早到最晚的消费顺序

---

## 🔍 四源分析模态框

**触发方式**:
- 临床医师视图: 点击文书中的Magic Link
- Auditor视图: 点击消费项目名称

**显示内容**:
```
┌─────────────────────────────────────┐
│  事件分析: 超声检查                 │
├─────────────────────────────────────┤
│ 🤖 AI推理摘要                       │
│ [200-300字的详细医学推理]          │
├─────────────────────────────────────┤
│ 📋 Source 1: 指南要求               │
│ [相关临床指南条目]                  │
├─────────────────────────────────────┤
│ 📊 Source 2: 标准清单               │
│ [必要性等级、类别、状态]            │
├─────────────────────────────────────┤
│ 💰 Source 3: 实际费用               │
│ [费用明细、金额、时间、费用索引]    │
├─────────────────────────────────────┤
│ 📄 Source 4: 文书证据               │
│ [PubMedBERT检索的相关文书片段]      │
└─────────────────────────────────────┘
```

---

## 🔧 故障排除

### 问题1: Magic Links不可用
**原因**: J40485的event_map为空（标准清单匹配率0%）
**解决**: 使用K03341测试Magic Links功能

### 问题2: JSON加载失败
**检查**:
```bash
ls -la /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_*.json
```

**重新生成**:
```bash
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J40485 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output
```

### 问题3: Auditor视图显示"无消费数据"
**检查consumption_timeline**:
```bash
python3 << 'EOF'
import json
with open("/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_20251117_101927.json", "r") as f:
    data = json.load(f)
print("consumption_timeline存在:", "consumption_timeline" in data)
if "consumption_timeline" in data:
    print("事件数:", data["consumption_timeline"]["total_count"])
EOF
```

---

## 📊 数据统计

### J40485患者概况
- **文书**: 16张卡片（131行CSV重组）
- **消费**: 18个有效事件
- **总金额**: ¥11,369.98
- **住院科室**: 甲状腺乳腺科病房
- **主要医生**: 殷志强、张云

### 消费明细Top5（按金额降序）
1. 一次性微波消融针 - ¥8,500.00
2. 肿瘤消融治疗技术 - ¥1,000.00
3. 甲状腺穿刺活检术 - ¥552.00
4. 穿刺活检针 - ¥440.00
5. 颈部血管超声检查 - ¥240.00

---

## 🎓 推荐学习路径

### 初级: 理解双视图
1. 打开前端查看器
2. 加载J40485的JSON
3. 切换 临床医师视图 ↔ Auditor视图
4. 体会两种视图的不同用途

### 中级: 体验Magic Links
1. 加载K03341的JSON（event_map非空）
2. 在临床医师视图中寻找蓝色下划线关键词
3. 点击Magic Link查看四源分析
4. 在Auditor视图中点击消费项目名称

### 高级: 理解数据流
1. 阅读 `J40485_IMPLEMENTATION_SUMMARY.md`
2. 查看assembler源码中的 `_assemble_consumption_timeline()`
3. 理解 consumption_events → JSON → 前端渲染 的完整流程
4. 尝试修改前端代码，添加新的可视化组件

---

## 📚 相关文档

- `J40485_IMPLEMENTATION_SUMMARY.md` - 详细实现总结
- `CLAUDE.md` - 项目架构指南
- `PATH_CONFIG.md` - 路径配置说明
- `README.md` - 项目概览

---

**最后更新**: 2025-11-17
**预计阅读时间**: 5分钟
**难度**: ⭐⭐☆☆☆ (简单)
