#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证双向跳转功能的修复

检查点:
1. 测试JSON包含必要的字段 (magic_links, bundle_refs, entity_refs)
2. 前端HTML使用data属性而非直接传递JSON
3. 所有跳转路径完整性
"""

import json
import re
from pathlib import Path

def verify_test_json():
    """验证测试JSON的数据结构"""
    print("=" * 60)
    print("📋 验证测试JSON数据结构")
    print("=" * 60)

    json_path = Path(__file__).parent / "test_bundle_refs_data_FIXED.json"

    if not json_path.exists():
        print(f"❌ 文件不存在: {json_path}")
        return False

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 检查1: clinical_notes.all_notes[].magic_links
    all_notes = data.get('clinical_notes', {}).get('all_notes', [])
    print(f"\n✅ 文书数量: {len(all_notes)}")

    magic_links_count = 0
    for note in all_notes:
        magic_links = note.get('magic_links', [])
        magic_links_count += len(magic_links)
        if magic_links:
            print(f"   📄 {note.get('title')}: {len(magic_links)} magic links")
            for link in magic_links:
                print(f"      - {link.get('entity_text')} ({link.get('entity_type')}) → 消费索引 {link.get('consumption_indices')}")

    if magic_links_count == 0:
        print("❌ 错误: 所有文书都缺少 magic_links 字段!")
        return False
    else:
        print(f"✅ 总计 {magic_links_count} 个 magic links")

    # 检查2: consumption_timeline.events[].bundle_refs
    events = data.get('consumption_timeline', {}).get('events', [])
    print(f"\n✅ 消费事件数量: {len(events)}")

    bundle_refs_count = 0
    entity_refs_count = 0
    for event in events:
        bundle_refs = event.get('bundle_refs', [])
        entity_refs = event.get('entity_refs', [])
        if bundle_refs:
            bundle_refs_count += 1
            print(f"   💰 {event.get('consumption_item')}: bundle_refs={bundle_refs}")
        if entity_refs:
            entity_refs_count += 1
            print(f"   💰 {event.get('consumption_item')}: entity_refs={entity_refs}")

    print(f"\n✅ {bundle_refs_count}/{len(events)} 个事件有 bundle_refs")
    print(f"✅ {entity_refs_count}/{len(events)} 个事件有 entity_refs")

    # 检查3: context_bundles存在
    context_bundles = data.get('context_bundles', [])
    print(f"\n✅ 上下文块数量: {len(context_bundles)}")
    for bundle in context_bundles:
        print(f"   📦 {bundle.get('context_id')}: {bundle.get('note_title')} ({bundle.get('item_count')} 项消费)")

    if len(context_bundles) == 0:
        print("❌ 错误: 缺少 context_bundles!")
        return False

    return True


def verify_frontend_html():
    """验证前端HTML使用了正确的data属性写法"""
    print("\n" + "=" * 60)
    print("🔍 验证前端HTML修复")
    print("=" * 60)

    html_path = Path(__file__).parent / "frontend" / "JynHepta_Viewer.html"

    if not html_path.exists():
        print(f"❌ 文件不存在: {html_path}")
        return False

    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # 检查1: 是否使用了data-bundle-refs属性
    data_bundle_refs_pattern = r"data-bundle-refs='[^']+'"
    matches = re.findall(data_bundle_refs_pattern, html_content)
    print(f"\n✅ 找到 {len(matches)} 处使用 data-bundle-refs")

    # 检查2: 是否使用了data-entity-refs属性
    data_entity_refs_pattern = r"data-entity-refs='[^']+'"
    matches = re.findall(data_entity_refs_pattern, html_content)
    print(f"✅ 找到 {len(matches)} 处使用 data-entity-refs")

    # 检查3: 是否使用了JSON.parse(this.getAttribute(...))
    json_parse_pattern = r"JSON\.parse\(this\.getAttribute\("
    matches = re.findall(json_parse_pattern, html_content)
    print(f"✅ 找到 {len(matches)} 处使用 JSON.parse(this.getAttribute(...))")

    if len(matches) < 4:
        print("⚠️ 警告: JSON.parse使用次数少于预期 (应该至少4次)")

    # 检查4: 确认没有使用旧的&quot;编码方式 (在onclick中直接传JSON)
    old_pattern = r'onclick="[^"]*\[&quot;'
    old_matches = re.findall(old_pattern, html_content)
    if old_matches:
        print(f"❌ 发现 {len(old_matches)} 处使用旧的&quot;编码方式:")
        for match in old_matches[:3]:  # 只显示前3个
            print(f"   {match[:80]}...")
        return False
    else:
        print("✅ 未发现旧的&quot;编码方式")

    # 检查5: jumpToBundleInView函数存在
    if 'function jumpToBundleInView(' in html_content:
        print("✅ jumpToBundleInView 函数存在")
    else:
        print("❌ jumpToBundleInView 函数缺失")
        return False

    # 检查6: jumpToEntityInNotes函数存在
    if 'function jumpToEntityInNotes(' in html_content:
        print("✅ jumpToEntityInNotes 函数存在")
    else:
        print("❌ jumpToEntityInNotes 函数缺失")
        return False

    return True


def print_test_instructions():
    """打印测试指导"""
    print("\n" + "=" * 60)
    print("🧪 测试步骤")
    print("=" * 60)

    print("""
1. 打开单元测试页面 (验证修复是否生效):
   file:///home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_jump.html

   操作: 点击4个测试链接,应该都显示绿色成功框

2. 打开实际前端页面 (完整功能测试):
   file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html

   操作:
   - 加载 test_bundle_refs_data_FIXED.json
   - 切换到 📊 Auditor视图
   - 点击 "甲状腺癌根治术" → 应跳转到消费套餐视图并高亮
   - 返回Auditor视图
   - 点击 "丙泊酚" → 应跳转到临床医师视图并高亮

3. 打开浏览器开发者工具 (F12):
   - 切换到Console标签
   - 确认无JavaScript错误
   - 查看跳转函数调用日志

4. 检查HTML元素 (右键检查元素):
   - 确认链接有 data-bundle-refs 或 data-entity-refs 属性
   - 确认onclick使用 JSON.parse(this.getAttribute(...))

如遇问题,参考调试指南:
   /home/oala/ProjectShi_RAG/JynHepta/DEBUG_BIDIRECTIONAL_JUMP.md
""")


def main():
    print("🚀 双向跳转功能修复验证\n")

    success = True

    # 验证测试JSON
    if not verify_test_json():
        success = False

    # 验证前端HTML
    if not verify_frontend_html():
        success = False

    # 打印测试指导
    print_test_instructions()

    # 总结
    print("\n" + "=" * 60)
    if success:
        print("✅ 所有验证通过! 请按照上述步骤在浏览器中测试")
    else:
        print("❌ 部分验证失败,请检查上述错误信息")
    print("=" * 60)

    return 0 if success else 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
