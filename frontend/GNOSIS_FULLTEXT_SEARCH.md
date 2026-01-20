# Gnosis全文搜索 + 智能推荐功能

**版本**: v4.0.2
**更新日期**: 2025-12-16
**状态**: ✅ 全文搜索 + 三选项导航

---

## 🎯 功能概述

在v4.0.1精准跳转的基础上，新增**全文搜索**和**智能推荐相邻Magic Link**功能，实现：

1. **全文搜索** - 支持搜索任意文本（不限于索引关键词）
2. **相邻推荐** - 自动推荐前后最近的Magic Link
3. **三选项导航** - 一键跳转到：当前关键词 / 前一个Magic Link / 后一个Magic Link

---

## 📝 问题场景

### 之前的限制 (v4.0.1)

用户搜索**不在frontend_search_index中的关键词**时：

```
用户输入: "颈白线"  (不在72个关键词索引中)
    ↓
搜索结果: 无结果 或 仅部分匹配
    ↓
❌ 无法跳转到原文位置
❌ 无法高亮显示
❌ 用户需要手动滚动查找
```

### 新增的解决方案 (v4.0.2)

```
用户输入: "颈白线"
    ↓
1. 搜索frontend_search_index → 未找到精确匹配
    ↓
2. 执行全文搜索 → 在"手术记录"中找到 (位置: 234)
    ↓
3. 分析该文书中的所有Magic Link
    ↓
4. 查找"颈白线"前后最近的Magic Link
   - 前一个: "切开" (位置: 180)
   - 后一个: "止血" (位置: 312)
    ↓
5. 渲染三选项导航面板:
   ┌──────────────────────────────────────────┐
   │ 💡 相邻Magic Link推荐                     │
   ├──────────────────────────────────────────┤
   │ [⬅️ 切开]  [🎯 颈白线]  [➡️ 止血]        │
   └──────────────────────────────────────────┘
    ↓
6. 用户点击任意按钮 → 精准跳转 + 高亮
```

---

## 🚀 使用方法

### 场景1: 搜索索引关键词（正常流程）

```
输入: "切开" (在索引中)
    ↓
结果:
┌─────────────────────────────────────────────┐
│ 切开                           (精确匹配)   │
│ 💡 智能关联：已自动包含 [高频电刀, 超声刀] │
│ 📄 1份文书  💰 2项费用  🔗 5个关联词        │
└─────────────────────────────────────────────┘

点击 → 跳转到Magic Link "切开" → 脉冲高亮
```

### 场景2: 搜索非索引关键词（全文搜索）

```
输入: "颈白线" (不在索引中)
    ↓
结果:
┌─────────────────────────────────────────────┐
│ 颈白线                         (全文匹配)   │
│ 全文匹配                                    │
│ 📄 1份文书  📝 全文匹配                     │
├─────────────────────────────────────────────┤
│ 💡 相邻Magic Link推荐                       │
│ [⬅️ 切开]  [🎯 颈白线]  [➡️ 止血]          │
└─────────────────────────────────────────────┘

选项1: 点击 "⬅️ 切开" → 跳转到前一个Magic Link
选项2: 点击 "🎯 颈白线" → 跳转到关键词原文位置
选项3: 点击 "➡️ 止血" → 跳转到后一个Magic Link
```

### 场景3: 仅有单侧Magic Link

```
输入: "手术开始" (文书开头的关键词)
    ↓
结果:
┌─────────────────────────────────────────────┐
│ 手术开始                       (全文匹配)   │
│ 📄 1份文书  📝 全文匹配                     │
├─────────────────────────────────────────────┤
│ 💡 相邻Magic Link推荐                       │
│ [🎯 手术开始]  [➡️ 切开]                   │
└─────────────────────────────────────────────┘

说明: 前一个Magic Link不存在，只显示当前和后一个
```

---

## 🔍 技术实现

### 1. 全文搜索函数

**函数**: `searchFullTextWithRecommendations(query)`

**流程**:

```javascript
function searchFullTextWithRecommendations(query) {
    // 1. 搜索所有文书内容
    for (const note of allNotes) {
        const pos = note.content.toLowerCase().indexOf(query.toLowerCase());
        if (pos !== -1) {
            foundInNote = note;
            foundPosition = pos;
            break;
        }
    }

    // 2. 提取该文书中的所有Magic Link
    const magicLinks = [];
    for (const [entityText, linkData] of Object.entries(forwardLinks)) {
        if (foundInNote.content.includes(entityText)) {
            magicLinks.push({
                text: entityText,
                position: foundInNote.content.indexOf(entityText)
            });
        }
    }

    // 3. 按位置排序
    magicLinks.sort((a, b) => a.position - b.position);

    // 4. 查找前后最近的Magic Link
    let prevLink = null;
    let nextLink = null;
    for (let i = 0; i < magicLinks.length; i++) {
        if (magicLinks[i].position < foundPosition) {
            prevLink = magicLinks[i];  // 不断更新，保留最后一个（最近的）
        } else if (magicLinks[i].position > foundPosition && !nextLink) {
            nextLink = magicLinks[i];  // 第一个大于的就是最近的
            break;
        }
    }

    // 5. 返回结果对象
    return {
        keyword: query,
        indexData: {
            docs: [foundInNote.note_id],
            fullTextMatch: true,
            position: foundPosition,
            recommendations: { prev: prevLink, next: nextLink }
        },
        matchScore: 90,  // 高于部分匹配(60)但低于精确匹配(100)
        matchReason: '全文匹配'
    };
}
```

**关键逻辑**:
- ✅ 遍历所有文书内容（`clinical_notes.all_notes`）
- ✅ 使用 `indexOf()` 查找第一个匹配位置
- ✅ 从 `forward_links` 提取该文书中的所有Magic Link
- ✅ 按位置排序后查找前后最近的Magic Link
- ✅ 返回包含推荐信息的结果对象

### 2. 智能推荐渲染

**位置**: `renderGnosisSearchResults()` 函数

```javascript
// 检查是否有推荐
const hasRecommendations = indexData.recommendations &&
    (indexData.recommendations.prev || indexData.recommendations.next);

// 如果是全文匹配且有推荐，渲染三选项导航
if (hasRecommendations && index === 0) {
    const { prev, next } = indexData.recommendations;
    html += `
        <div class="gnosis-recommendations">
            <div class="gnosis-recommendations-title">💡 相邻Magic Link推荐</div>
            <div class="gnosis-recommendations-buttons">
                ${prev ? `<button onclick="jumpToMagicLink('${prev.text}', '${noteId}')">⬅️ ${prev.text}</button>` : ''}
                <button class="current" onclick="jumpToSearchResult(...)">🎯 ${keyword}</button>
                ${next ? `<button onclick="jumpToMagicLink('${next.text}', '${noteId}')">➡️ ${next.text}</button>` : ''}
            </div>
        </div>
    `;
}
```

**特性**:
- ✅ 只为第一个结果显示推荐（`index === 0`）
- ✅ 根据前后Magic Link存在性动态渲染按钮
- ✅ 使用不同样式区分三种按钮（prev / current / next）

### 3. Magic Link跳转函数

**函数**: `jumpToMagicLink(magicLinkText, noteId)`

```javascript
function jumpToMagicLink(magicLinkText, noteId) {
    // 1. 查找包含该文书的阶段
    for (const stage of allStages) {
        if (stage.innerHTML.includes(noteId)) {
            // 2. 在该阶段内查找指定的magic-link
            const magicLinks = stage.querySelectorAll('.magic-link');
            for (const link of magicLinks) {
                if (link.textContent.trim() === magicLinkText) {
                    targetMagicLink = link;
                    break;
                }
            }
            break;
        }
    }

    // 3. 跳转并高亮
    if (targetMagicLink) {
        targetMagicLink.scrollIntoView({ behavior: 'smooth', block: 'center' });
        highlightMagicLinkPulse(targetMagicLink);
    }
}
```

### 4. 全文匹配跳转增强

**函数**: `highlightFullTextMatch(keyword, scopeElement)`

```javascript
function highlightFullTextMatch(keyword, scopeElement) {
    // 1. 高亮所有匹配的文本
    highlightKeywordInNotes(keyword, scopeElement);

    // 2. 滚动到第一个高亮位置
    setTimeout(() => {
        const firstMark = scopeElement.querySelector('mark[data-temporary-highlight="true"]');
        if (firstMark) {
            firstMark.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }, 100);
}
```

---

## 🎨 UI设计

### 推荐面板样式

```
┌─────────────────────────────────────────────────────┐
│ 💡 相邻Magic Link推荐                                │
├─────────────────────────────────────────────────────┤
│ ┌─────────┐  ┌─────────────┐  ┌─────────┐          │
│ │ ⬅️ 切开 │  │ 🎯 颈白线   │  │ ➡️ 止血 │          │
│ │ (灰色)  │  │ (紫色渐变)  │  │ (灰色)  │          │
│ └─────────┘  └─────────────┘  └─────────┘          │
└─────────────────────────────────────────────────────┘
```

**颜色方案**:
- **推荐面板背景**: 渐变蓝色 (`#f0f9ff` → `#e0f2fe`)
- **标题**: 深蓝色 (`#0369a1`)
- **前/后按钮**: 灰色 (`#f1f5f9`) + 悬停加深
- **当前按钮**: 紫色渐变 (`#667eea` → `#764ba2`) + 阴影

**交互效果**:
- **前按钮悬停**: 向左平移2px (`translateX(-2px)`)
- **后按钮悬停**: 向右平移2px (`translateX(2px)`)
- **当前按钮悬停**: 向上平移2px + 阴影加深

### CSS代码

```css
/* v4.0.1: 相邻Magic Link推荐样式 */
.gnosis-recommendations {
    margin: 12px 0;
    padding: 12px;
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border-radius: 8px;
    border: 1px solid #bae6fd;
}

.gnosis-recommendations-title {
    font-size: 13px;
    font-weight: 600;
    color: #0369a1;
    margin-bottom: 10px;
}

.gnosis-recommendations-buttons {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
}

.gnosis-recommendation-btn {
    flex: 1;
    min-width: 120px;
    padding: 8px 12px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;
}

.gnosis-recommendation-btn.prev {
    background: #f1f5f9;
    color: #475569;
    border: 1px solid #cbd5e1;
}

.gnosis-recommendation-btn.current {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    font-weight: 600;
    box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

.gnosis-recommendation-btn.next {
    background: #f1f5f9;
    color: #475569;
    border: 1px solid #cbd5e1;
}
```

---

## 📊 工作流程对比

### v4.0.1: 仅索引搜索

```
用户输入 "切开"
    ↓
匹配 frontend_search_index
    ↓
找到 "切开" (精确匹配)
    ↓
渲染结果卡片
    ↓
点击 → 跳转到Magic Link "切开"
    ↓
✅ 完成
```

### v4.0.2: 索引搜索 + 全文搜索

```
用户输入 "颈白线"
    ↓
匹配 frontend_search_index
    ↓
未找到精确匹配 (hasExactMatch = false)
    ↓
触发全文搜索: searchFullTextWithRecommendations()
    ↓
在"手术记录"中找到 "颈白线" (位置: 234)
    ↓
分析该文书中的Magic Link:
  - "切开" (位置: 180)
  - "止血" (位置: 312)
  - "缝合" (位置: 450)
    ↓
确定前后最近的Magic Link:
  - prev: "切开" (位置: 180)
  - next: "止血" (位置: 312)
    ↓
构建结果对象:
{
  keyword: "颈白线",
  indexData: {
    docs: ["N010"],
    fullTextMatch: true,
    position: 234,
    recommendations: {
      prev: { text: "切开", position: 180 },
      next: { text: "止血", position: 312 }
    }
  },
  matchScore: 90,
  matchReason: '全文匹配'
}
    ↓
渲染结果卡片 + 三选项导航面板
    ↓
用户选择:
  选项1: 点击 "⬅️ 切开" → jumpToMagicLink("切开", "N010")
  选项2: 点击 "🎯 颈白线" → jumpToSearchResult(...) → highlightFullTextMatch()
  选项3: 点击 "➡️ 止血" → jumpToMagicLink("止血", "N010")
    ↓
✅ 完成
```

---

## 🧪 测试用例

### 测试1: 全文搜索 + 两侧推荐

**输入**: "颈白线"

**预期结果**:
1. ✅ 显示 "颈白线 (全文匹配)" 结果卡片
2. ✅ 显示推荐面板: `[⬅️ 切开] [🎯 颈白线] [➡️ 止血]`
3. ✅ 点击 "🎯 颈白线" → 跳转到原文位置并高亮
4. ✅ 点击 "⬅️ 切开" → 跳转到Magic Link "切开"
5. ✅ 点击 "➡️ 止血" → 跳转到Magic Link "止血"

### 测试2: 全文搜索 + 仅后侧推荐

**输入**: "手术开始" (文书开头)

**预期结果**:
1. ✅ 显示 "手术开始 (全文匹配)" 结果卡片
2. ✅ 显示推荐面板: `[🎯 手术开始] [➡️ 切开]`
3. ✅ 前一个按钮不显示（因为前面没有Magic Link）

### 测试3: 全文搜索 + 仅前侧推荐

**输入**: "手术结束" (文书末尾)

**预期结果**:
1. ✅ 显示 "手术结束 (全文匹配)" 结果卡片
2. ✅ 显示推荐面板: `[⬅️ 缝合] [🎯 手术结束]`
3. ✅ 后一个按钮不显示（因为后面没有Magic Link）

### 测试4: 全文搜索 + 无推荐

**输入**: "患者情况良好" (某个没有Magic Link的文书)

**预期结果**:
1. ✅ 显示 "患者情况良好 (全文匹配)" 结果卡片
2. ✅ 不显示推荐面板（因为该文书中没有Magic Link）
3. ✅ 点击结果 → 跳转到原文并高亮

### 测试5: 索引搜索（正常流程）

**输入**: "切开"

**预期结果**:
1. ✅ 显示 "切开 (精确匹配)" 结果卡片
2. ✅ 不显示推荐面板（因为已经是精确匹配）
3. ✅ 点击结果 → 跳转到Magic Link "切开"

---

## 🐛 故障排查

### 问题1: 全文搜索无结果

**原因**: 关键词确实不在任何文书中

**解决方案**:
1. 检查拼写是否正确
2. 尝试更通用的关键词（如 "手术" 而不是 "甲状腺癌根治术式"）
3. 控制台查看: `console.log(window.currentData.clinical_notes.all_notes)`

### 问题2: 推荐按钮无响应

**原因**: `jumpToMagicLink()` 函数未正确定义或Magic Link不存在

**解决方案**:
1. 打开控制台查看是否有JavaScript错误
2. 检查是否有 "❌ 未找到Magic Link" 警告
3. 验证 `forward_links` 是否包含该实体:
   ```javascript
   console.log(window.currentData.forward_links);
   ```

### 问题3: 推荐的Magic Link位置不正确

**原因**: Magic Link位置计算错误（多个同名实体）

**解决方案**:
1. 检查是否有多个同名实体在同一文书中
2. 当前实现使用 `indexOf()` 只匹配第一个，可能需要改进为匹配所有位置

### 问题4: 全文匹配跳转后没有高亮

**原因**: `highlightFullTextMatch()` 未正确执行

**解决方案**:
1. 检查控制台是否有 "✅ 全文匹配跳转" 日志
2. 验证 `highlightKeywordInNotes()` 是否正常工作
3. 检查是否有 `<mark>` 标签生成:
   ```javascript
   document.querySelectorAll('mark[data-temporary-highlight="true"]');
   ```

---

## 📚 代码结构

### 修改文件

**位置**: `/home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html`

| 行号 | 类型 | 内容 |
|------|------|------|
| 290-371 | CSS | 推荐面板和按钮样式 |
| 1159-1166 | JavaScript | `performGnosisSearch()` 调用全文搜索 |
| 1172-1246 | JavaScript | `searchFullTextWithRecommendations()` 函数 |
| 1278-1308 | JavaScript | 渲染推荐面板 |
| 1362-1368 | JavaScript | `jumpToSearchResult()` 支持全文匹配 |
| 1489-1501 | JavaScript | `highlightFullTextMatch()` 函数 |
| 1503-1537 | JavaScript | `jumpToMagicLink()` 函数 |

### 函数调用关系

```
performGnosisSearch(query)
    ├─→ [无精确匹配] searchFullTextWithRecommendations(query)
    │   ├─→ 遍历所有文书内容
    │   ├─→ 提取Magic Link列表
    │   ├─→ 查找前后最近的Magic Link
    │   └─→ 返回包含推荐的结果对象
    ↓
renderGnosisSearchResults(results, query)
    ├─→ [有推荐] 渲染推荐面板 + 三按钮
    └─→ 渲染结果列表
    ↓
[用户点击]
    ├─→ jumpToSearchResult(result)
    │   ├─→ [Magic Link存在] highlightMagicLinkPulse()
    │   └─→ [全文匹配] highlightFullTextMatch()
    │       └─→ highlightKeywordInNotes()
    └─→ jumpToMagicLink(magicLinkText, noteId)
        └─→ highlightMagicLinkPulse()
```

---

## 🎉 总结

v4.0.2 全文搜索和智能推荐功能成功实现：

- ✅ **全文搜索** - 搜索任意文本，不限于索引关键词
- ✅ **智能推荐** - 自动分析前后最近的Magic Link
- ✅ **三选项导航** - 当前位置 + 前后Magic Link快速跳转
- ✅ **精美UI** - 渐变蓝色推荐面板 + 三色按钮
- ✅ **智能降级** - 无推荐时自动回退到普通高亮

**适用场景**:
- 搜索不在索引中的专业术语
- 快速导航到关键实体周围的上下文
- 探索文书中的实体关系

**立即体验**:
```
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

在搜索框输入任意关键词（如 "颈白线"、"皮下组织"、"甲状腺包膜" 等），体验全文搜索和智能推荐的魅力！

---

**作者**: Claude Code
**版本**: v4.0.2
**日期**: 2025-12-16
