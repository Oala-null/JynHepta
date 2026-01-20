#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JynHepta Assembler - 核心组装模块 v3.0

功能: 将RAG v6.3的四源分析结果重组为事件驱动的JynHepta格式
架构: 从"9节点步骤驱动" → "187事件地图驱动" → "GraphRAG知识图谱增强" (v3.0)

版本历史:
- v3.0 (2025-12-03): GraphRAG架构集成
- v2.2 (2025-11-28): 上下文驱动消费束
- v2.1 (2025-11-28): 知识增强
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd
import math

logger = logging.getLogger(__name__)


# 临床阶段顺序定义（参考v3.7的13阶段）
CLINICAL_STAGE_ORDER = {
    # 入院阶段 (1-9)
    "入院记录": 1,
    "入院记录（24小时内完成）": 1,
    "患者告知书": 2,  # 入院时签署

    # 术前阶段 (10-29)
    "首次病程记录": 10,
    "术前小结": 11,
    "术前讨论": 12,
    "术前讨论记录": 12,
    "手术风险评估单": 13,
    "麻醉术前访视记录单": 14,
    "麻醉前访视记录": 14,
    "手术知情同意书": 15,  # 手术前签署
    "自费药品使用同意书": 16,
    "高值医用耗材使用告知书": 17,

    # 手术阶段 (30-39)
    "手术安全核查表": 30,
    "手术记录": 31,
    "麻醉记录": 32,

    # 术后阶段 (40-69)
    "术后首次病程记录": 40,
    "术后病程记录": 41,
    "日常病程记录": 42,
    "上级医师查房记录": 43,
    "主治医师查房记录": 44,

    # 出院阶段 (90-99)
    "出院记录": 90,
    "出院小结（手术科室）": 91,
    "出院小结": 91,
    "病案首页": 92  # 归档材料
}


class JynHeptaAssembler:
    """
    JynHepta核心组装器 v3.0 - GraphRAG增强

    输入: RAG v6.3的四源分析数据
    输出: 事件驱动的JynHepta Analysis JSON (GraphRAG增强)
    """

    def __init__(self, patient_id: str, ner_engine=None, semantic_matcher=None, graph_manager=None):
        """
        初始化组装器

        Args:
            patient_id: 患者ID (例如 "K03341")
            ner_engine: 医学NER引擎实例（可选）
            semantic_matcher: 医学语义匹配引擎实例（可选）
            graph_manager: 医学知识图谱管理器 (v3.0新增，可选)
        """
        self.patient_id = patient_id
        self.project_name = "JynHepta"
        self.project_version = "v3.0 (GraphRAG - Knowledge Graph Enhanced)"

        # NER和语义匹配引擎（Phase 1-2集成）
        self.ner_engine = ner_engine
        self.semantic_matcher = semantic_matcher

        # v3.0新增: 知识图谱管理器
        self.graph_manager = graph_manager
        if graph_manager:
            logger.info("✅ JynHeptaAssembler: GraphRAG模式已启用")
        else:
            logger.info("⚠️  JynHeptaAssembler: GraphRAG模式未启用")

        # 缓存提取的实体和匹配结果
        self._entities_cache = None
        self._entity_matches_cache = None
        self._forward_links_cache = None
        self._backward_links_cache = None
        self._consumption_bundles_cache = None  # v2.2 新增：消费套餐缓存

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
        组装完整的JynHepta Analysis JSON

        Args:
            patient_data: 患者基础数据 (来自 NormalizedCSVDatabaseConnection)
            guideline_requirements: 指南要求列表 (来自 GuidelineRequirementsExtractor)
            standard_list_results: 标准清单匹配结果 (来自 StandardListMatcher)
            classified_fees: 分类后的费用数据 (按事件分组)
            note_evidence_map: 文书证据映射 (按事件分组)
            ai_reasoning_by_event: AI推理文本 (按事件索引)
            overall_summary: 全局综合评估推理

        Returns:
            JynHepta格式的完整分析结果
        """
        logger.info(f"开始组装 JynHepta Analysis for {self.patient_id}")

        # Phase 1-2: NER和语义匹配（如果引擎已初始化）
        entities, entity_matches, forward_links, backward_links = self._extract_and_match_entities(patient_data)

        # 组装临床文书
        clinical_notes_data = self._assemble_clinical_notes(patient_data)

        # Phase 3: 为文书卡片添加Magic Links
        if entities and forward_links:
            clinical_notes_data['all_notes'] = self._add_magic_links_to_notes(
                clinical_notes_data['all_notes'],
                entities,
                forward_links
            )

        # 组装消费时间树
        consumption_timeline_data = self._assemble_consumption_timeline(patient_data)

        # Phase 3: 为消费项目添加实体引用
        if backward_links:
            consumption_timeline_data['events'] = self._add_entity_refs_to_consumption(
                consumption_timeline_data['events'],
                backward_links
            )

        output = {
            "project_name": self.project_name,
            "project_version": self.project_version,
            "patient_id": self.patient_id,
            "generated_at": datetime.now().isoformat(),

            # 全局AI推理摘要
            "overall_summary": {
                "ai_reasoning_text": overall_summary
            },

            # 临床文书 (超长文书视图的数据源 + Magic Links)
            "clinical_notes": clinical_notes_data,

            # 消费时间树 (Auditor视图的数据源 + 实体引用)
            "consumption_timeline": consumption_timeline_data,

            # 事件地图 (核心数据结构)
            "event_map": self._assemble_event_map(
                guideline_requirements,
                standard_list_results,
                classified_fees,
                note_evidence_map,
                ai_reasoning_by_event
            )
        }

        # v2.2 新增：消费套餐（结构化视图）
        # v4.0: 改为 consumption_bundles_v2 以避免与v4.0字典格式冲突
        if self._consumption_bundles_cache:
            output['consumption_bundles_v2'] = self._consumption_bundles_cache
            logger.info(
                f"v2.2 消费套餐已添加到输出 (v2格式): "
                f"{self._consumption_bundles_cache['summary']['total_bundles']} 个套餐, "
                f"总金额 ¥{self._consumption_bundles_cache['summary']['total_amount']:.2f}"
            )

        # v2.2 新增：上下文驱动的消费束（一对多关系视图）
        if entities and forward_links and clinical_notes_data:
            context_bundles = self._build_context_bundles(
                entities,
                forward_links,
                clinical_notes_data['all_notes'],
                patient_data
            )
            output['context_bundles'] = context_bundles
            logger.info(
                f"v2.2 上下文消费束已构建: {len(context_bundles)} 个上下文块"
            )

            # v3.0.1 新增：为consumption_timeline添加bundle_refs（反向链接到context_bundles）
            if 'consumption_timeline' in output and 'events' in output['consumption_timeline']:
                output['consumption_timeline']['events'] = self._add_bundle_refs_to_consumption(
                    output['consumption_timeline']['events'],
                    context_bundles
                )
                logger.info("v3.0.1 消费时间树已添加bundle_refs反向链接")

        # 添加NER和语义匹配元数据（用于调试和审计）
        if entities:
            output['ner_metadata'] = {
                'total_entities': len(entities),
                'entities_matched': len(entity_matches),
                'forward_links_count': len(forward_links),
                'backward_links_count': len(backward_links)
            }

        # ========== v2.5 & v4.0: 生成消费套餐 (Consumption Bundles) ==========
        # v2.5: 列表形式 (保留向后兼容)
        consumption_bundles_list = self._generate_bundles(patient_data)

        # v4.0: 字典形式 (按bundle_id索引，用于前端快速查找)
        consumption_bundles_dict = {}
        for bundle in consumption_bundles_list:
            consumption_bundles_dict[bundle['bundle_id']] = bundle

        if consumption_bundles_list:
            # 保留列表形式 (向后兼容)
            output['consumption_bundles_list'] = consumption_bundles_list
            # 新增字典形式 (v4.0推荐)
            output['consumption_bundles'] = consumption_bundles_dict
            logger.info(
                f"v4.0 消费套餐已生成: {len(consumption_bundles_list)} 个套餐, "
                f"总金额: ¥{sum(b['total_amount'] for b in consumption_bundles_list):.2f}"
            )

        # ========== v4.0: 生成图谱投影索引 (Graph-Projected Search Index) ==========
        if self.graph_manager and entities:
            frontend_search_index = self._build_frontend_search_index(
                entities,
                forward_links,
                clinical_notes_data['all_notes']
            )
            if frontend_search_index:
                output['meta'] = output.get('meta', {})
                output['meta']['frontend_search_index'] = frontend_search_index
                logger.info(
                    f"v4.0 前端搜索索引已生成: {len(frontend_search_index)} 个关键词"
                )

        logger.info(f"组装完成: {len(output['event_map'])} 个事件")
        if entities:
            logger.info(
                f"Magic Links集成完成: {len(entities)} 个实体, "
                f"{len(forward_links)} 个正向链接, {len(backward_links)} 个反向链接"
            )

        return output

    def _assemble_clinical_notes(
        self,
        patient_data: Dict[str, Any]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        组装临床文书部分

        CSV结构:
        - 第1列: 住院号
        - 第2列: 事件时间
        - 第3列: 阶段 (文书主标题，如"首次病程记录") → **按此分组生成卡片**
        - 第4列: 子阶段 (文书副标题，如"病例特点"、"现病史")
        - 第5列: 内容 (文书正文)
        - 第6列: 来源文件

        关键: 每个唯一的"阶段"生成一张卡片，包含该阶段下所有子阶段的内容
        """
        notes_raw = patient_data.get("case_notes", [])

        # 按"阶段"分组
        stage_groups: Dict[str, List[Dict[str, Any]]] = {}
        for note in notes_raw:
            stage = note.get("阶段", "未命名文书")
            if stage not in stage_groups:
                stage_groups[stage] = []
            stage_groups[stage].append(note)

        # 为每个阶段生成一张卡片
        all_notes = []
        for idx, (stage, notes_in_stage) in enumerate(sorted(stage_groups.items())):
            # 合并该阶段下所有子阶段的内容
            sections = []
            first_event_time = None

            for note in notes_in_stage:
                subtitle = note.get("子阶段", "")
                content = note.get("内容", "")
                event_time = note.get("事件时间", "")

                if not first_event_time and event_time:
                    first_event_time = event_time

                # 构建章节：副标题 + 内容
                if subtitle and content:
                    sections.append({
                        "subtitle": subtitle,
                        "content": content
                    })
                elif content:
                    sections.append({
                        "subtitle": "",
                        "content": content
                    })

            # 合并为一张卡片
            note_card = {
                "note_id": f"N{idx+1:03d}",
                "title": stage,                        # 卡片标题：阶段名称
                "sections": sections,                  # 卡片内容：多个章节
                "event_time": first_event_time or "",  # 该阶段首次出现时间
                "section_count": len(sections)         # 章节数量
            }
            all_notes.append(note_card)

        # 按临床阶段顺序排序
        all_notes.sort(key=lambda x: self._get_stage_order(x['title']))

        logger.info(f"文书卡片数量: {len(all_notes)} (按阶段分组并排序)")

        return {
            "all_notes": all_notes,
            "total_count": len(all_notes)
        }

    def _get_stage_order(self, stage_name: str) -> int:
        """
        获取阶段排序权重

        Args:
            stage_name: 阶段名称

        Returns:
            排序权重（数字越小越靠前）
        """
        # 精确匹配
        if stage_name in CLINICAL_STAGE_ORDER:
            return CLINICAL_STAGE_ORDER[stage_name]

        # 模糊匹配
        for key, value in CLINICAL_STAGE_ORDER.items():
            if key in stage_name or stage_name in key:
                return value

        # 默认值（未知阶段放在中间）
        return 50

    def _load_fee_department_mapping(self, patient_data: Dict[str, Any]) -> Dict[str, str]:
        """
        从原始fee表加载 medins_list_name -> acord_dept_name 的映射

        Args:
            patient_data: 患者数据包

        Returns:
            字典: {项目名称: 执行科室}
        """
        import csv
        from pathlib import Path

        dept_map = {}

        # 尝试从patient_data中获取患者ID
        patient_id = patient_data.get("basic_info", {}).get("住院号", "")
        if not patient_id:
            logger.warning("无法获取患者ID，无法加载科室映射")
            return dept_map

        # 构建原始fee表路径
        raw_fee_path = Path(f"/home/oala/Medgemma_Again/nightingale/shi/db_normalized/{patient_id}/_fee_raw_subset.csv")

        if not raw_fee_path.exists():
            logger.warning(f"原始fee表不存在: {raw_fee_path}")
            return dept_map

        try:
            with open(raw_fee_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    medins_list_name = row.get('medins_list_name', '').strip()
                    acord_dept_name = row.get('acord_dept_name', '').strip()
                    if medins_list_name and acord_dept_name:
                        # 使用第一次出现的科室（如果有多个，优先第一个）
                        if medins_list_name not in dept_map:
                            dept_map[medins_list_name] = acord_dept_name

            logger.info(f"成功加载 {len(dept_map)} 个项目的科室映射")
        except Exception as e:
            logger.error(f"加载科室映射失败: {e}")

        return dept_map

    def _assemble_consumption_timeline(
        self,
        patient_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        组装消费时间树 (Auditor视图)

        读取 consumption_events_integrated.csv，构建按时间排序的消费事件列表

        ✨ 最新逻辑（2025-11-20）：
        1. 显示所有原始行，包括负数行（退费记录）
        2. 不进行分组合并，保持原始数据完整性
        3. 使用原始fee表的acord_dept_name作为科室列
        4. total_count = 所有行数（包含负数）

        CSV字段:
        - 住院号, 来源, 阶段, 子阶段, 消费项目, 类别, 数量, 单价, 金额
        - 开单科室, 开单医生, 文书时间, 费用发生时间, 整合时间, 证据, 明细ID
        """
        consumption_events = patient_data.get("consumption_events", [])

        # 🔥 加载原始fee表以获取acord_dept_name
        fee_dept_map = self._load_fee_department_mapping(patient_data)

        if not consumption_events:
            logger.warning("未找到consumption_events数据")
            return {
                "events": [],
                "total_count": 0,
                "total_amount": 0.0
            }

        # 🔥 不进行分组，直接展示所有原始行（包括负数）
        timeline_events = []
        total_amount = 0.0

        for idx, event in enumerate(consumption_events):
            event_name = event.get("消费项目", "未命名项目")
            event_time = event.get("费用发生时间", "") or event.get("整合时间", "")
            category = event.get("类别", "其他")
            quantity = float(event.get("数量", 0))
            unit_price = float(event.get("单价", 0))
            amount = float(event.get("金额", 0))

            # 🔥 优先使用原始fee表的acord_dept_name（执行科室）
            department = fee_dept_map.get(event_name, event.get("开单科室", ""))
            doctor = event.get("开单医生", "")
            detail_id = event.get("明细ID", f"DETAIL_{idx+1}")

            # 🔥 保留所有行，包括负数和零金额
            timeline_events.append({
                "event_id": f"E{idx+1:04d}",
                "event_time": str(event_time),
                "event_name": event_name,
                "consumption_item": event_name,  # ✅ 添加consumption_item字段（前端需要）
                "category": category,
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": round(amount, 2),
                "department": department,
                "doctor": doctor,
                "detail_id": str(detail_id),
                "fee_index": idx  # ✅ 添加fee_index以便前后端索引一致
            })

            total_amount += amount

        # 按时间排序
        timeline_events.sort(key=lambda x: x["event_time"])

        logger.info(f"消费时间树构建完成: 所有原始{len(timeline_events)}行（包含负数），总金额: {total_amount:.2f}")

        return {
            "events": timeline_events,
            "total_count": len(timeline_events),  # 所有原始行数
            "total_amount": round(total_amount, 2)
        }

    def _assemble_event_map(
        self,
        guideline_requirements: List[Dict[str, Any]],
        standard_list_results: Dict[str, Any],
        classified_fees: Dict[str, List[Dict[str, Any]]],
        note_evidence_map: Dict[str, List[Dict[str, Any]]],
        ai_reasoning_by_event: Dict[str, str]
    ) -> Dict[str, Dict[str, Any]]:
        """
        组装事件地图 (核心)

        架构: 优先使用187项标准清单,降级使用AI推理的事件列表
        """
        event_map = {}

        # 获取所有标准清单项目
        completed_items = standard_list_results.get("completed_items", [])
        missing_items = standard_list_results.get("missing_items", [])
        extra_items = standard_list_results.get("extra_items", [])

        # 合并所有项目作为事件索引
        all_standard_items = completed_items + missing_items + extra_items

        # 策略1: 使用标准清单项目（但只使用completed_items，不包含missing_items）
        if completed_items:
            logger.info(f"策略1: 使用标准清单项目 ({len(completed_items)}个已完成)")

            for item in completed_items:
                event_name = item.get("核心码名称", "") or item.get("item_name", "")
                if not event_name:
                    continue

                # 为每个事件构建四源数据
                event_data = {
                    "event_name": event_name,

                    # AI推理摘要 (200-300字)
                    "ai_summary": ai_reasoning_by_event.get(
                        event_name,
                        "AI推理暂缺 - 此事件未触发详细分析"
                    ),

                    # Source 1: 指南要求
                    "source_1_guideline": self._get_guideline_for_event(
                        event_name,
                        guideline_requirements
                    ),

                    # Source 2: 标准清单
                    "source_2_standard": {
                        "item_name": event_name,
                        "necessity": item.get("necessity", ""),
                        "category": item.get("category", ""),
                        "status": self._get_item_status(event_name, standard_list_results)
                    },

                    # Source 3: 实际费用 (必须包含fee_index)
                    "source_3_actual_fees": classified_fees.get(event_name, []),

                    # Source 4: 文书证据 (PubMedBERT过滤后)
                    "source_4_note_evidence": note_evidence_map.get(event_name, [])
                }

                event_map[event_name] = event_data

        # 策略2: 降级使用AI推理生成的事件列表（当标准清单匹配率为0时）
        elif ai_reasoning_by_event:
            logger.info(f"策略2: 使用AI推理事件列表 ({len(ai_reasoning_by_event)}个) - 标准清单匹配率0%")

            for event_name, ai_summary in ai_reasoning_by_event.items():
                event_data = {
                    "event_name": event_name,

                    # AI推理摘要
                    "ai_summary": ai_summary,

                    # Source 1: 指南要求
                    "source_1_guideline": self._get_guideline_for_event(
                        event_name,
                        guideline_requirements
                    ),

                    # Source 2: 标准清单 (标注为未匹配)
                    "source_2_standard": {
                        "item_name": event_name,
                        "necessity": "",
                        "category": "",
                        "status": "未匹配（患者实际费用项与标准清单不一致）"
                    },

                    # Source 3: 实际费用
                    "source_3_actual_fees": classified_fees.get(event_name, []),

                    # Source 4: 文书证据
                    "source_4_note_evidence": note_evidence_map.get(event_name, [])
                }

                event_map[event_name] = event_data

        logger.info(f"事件地图构建完成: {len(event_map)} 个事件")
        return event_map

    def _get_guideline_for_event(
        self,
        event_name: str,
        guideline_requirements: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        获取某个事件相关的指南要求

        逻辑: 通过关键词匹配找到相关指南
        """
        related_guidelines = []

        for req in guideline_requirements:
            content = req.get("content", "")
            # 简单的关键词匹配 (可以优化为语义匹配)
            if event_name in content:
                related_guidelines.append({
                    "id": req.get("requirement_id", ""),
                    "content": content,
                    "necessity": req.get("necessity", ""),
                    "evidence_level": req.get("evidence_level", ""),
                    "source": req.get("source", "")
                })

        return related_guidelines

    def _get_item_status(
        self,
        event_name: str,
        standard_list_results: Dict[str, Any]
    ) -> str:
        """
        判断某个项目的完成状态

        Returns:
            "已完成" | "缺失" | "额外项"
        """
        completed = [item.get("核心码名称", "") or item.get("item_name", "") for item in standard_list_results.get("completed_items", [])]
        missing = [item.get("核心码名称", "") or item.get("item_name", "") for item in standard_list_results.get("missing_items", [])]
        extra = [item.get("核心码名称", "") or item.get("item_name", "") for item in standard_list_results.get("extra_items", [])]

        if event_name in completed:
            return "已完成"
        elif event_name in missing:
            return "缺失"
        elif event_name in extra:
            return "额外项"
        else:
            return "未知"

    def save_to_file(
        self,
        data: Dict[str, Any],
        output_dir: str = "./output"
    ) -> str:
        """
        保存JynHepta Analysis到JSON文件

        Args:
            data: JynHepta格式的完整数据
            output_dir: 输出目录

        Returns:
            保存的文件路径
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"JynHepta_Analysis_{self.patient_id}_{timestamp}.json"
        filepath = output_path / filename

        # 清理NaN值 (NaN不是有效的JSON)
        cleaned_data = self._clean_nan_values(data)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(cleaned_data, f, ensure_ascii=False, indent=2)

        logger.info(f"✓ JynHepta Analysis 已保存: {filepath}")
        return str(filepath)

    def _clean_nan_values(self, obj: Any) -> Any:
        """
        递归清理数据中的NaN值

        Args:
            obj: 任意Python对象

        Returns:
            清理后的对象 (NaN → None)
        """
        import math

        if isinstance(obj, dict):
            return {k: self._clean_nan_values(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._clean_nan_values(item) for item in obj]
        elif isinstance(obj, float) and math.isnan(obj):
            return None
        else:
            return obj


    # ========== Phase 1-2 集成: NER和语义匹配 ==========

    def _extract_and_match_entities(
        self,
        patient_data: Dict[str, Any]
    ) -> tuple:
        """
        提取医学实体并匹配到消费项目

        Returns:
            (entities, entity_matches, forward_links, backward_links)
        """
        if self._entities_cache is not None:
            # 使用缓存
            return (
                self._entities_cache,
                self._entity_matches_cache,
                self._forward_links_cache,
                self._backward_links_cache
            )

        # 强制打印调试信息
        print(f"🔍 DEBUG: NER引擎状态: {self.ner_engine is not None}")
        print(f"🔍 DEBUG: 语义匹配引擎状态: {self.semantic_matcher is not None}")

        if not self.ner_engine or not self.semantic_matcher:
            logger.warning("NER引擎或语义匹配引擎未初始化，跳过实体提取和匹配")
            print("❌ DEBUG: NER流程被跳过（引擎未初始化）")
            return [], {}, {}, {}

        print("✅ DEBUG: 开始执行NER实体提取...")
        logger.info("开始NER实体提取和语义匹配...")

        # Step 1: 从文书中提取实体
        import pandas as pd
        notes_raw = patient_data.get("case_notes", [])
        notes_df = pd.DataFrame(notes_raw)

        if notes_df.empty:
            logger.warning("文书数据为空，无法提取实体")
            return [], {}, {}, {}

        entities = self.ner_engine.extract_entities(notes_df)
        logger.info(f"提取到 {len(entities)} 个唯一医学实体")

        # 实体类型统计
        from collections import Counter
        type_counts = Counter([e['type'] for e in entities])
        logger.info(f"实体类型分布: {dict(type_counts)}")

        # 计算可匹配实体数(排除DIAGNOSIS和ANATOMY)
        matchable_types = ['PROCEDURE', 'TEST', 'MEDICATION']
        matchable_count = sum(1 for e in entities if e['type'] in matchable_types)
        filtered_count = len(entities) - matchable_count
        logger.info(f"可匹配实体: {matchable_count} 个 (PROCEDURE/TEST/MEDICATION)")
        logger.info(f"过滤实体: {filtered_count} 个 (DIAGNOSIS/ANATOMY)")

        # Step 2: 加载消费项目 (直接从fees字段,不依赖consumption_events_integrated)
        fees_raw = patient_data.get("fees", [])
        if not fees_raw:
            logger.warning("费用数据为空，无法进行语义匹配")
            return entities, {}, {}, {}

        # 转换为DataFrame并提取必要字段
        consumption_df = pd.DataFrame(fees_raw)

        if consumption_df.empty:
            logger.warning("消费项目数据为空，无法进行语义匹配")
            return entities, {}, {}, {}

        logger.info(f"加载消费数据: {len(consumption_df)} 条费用记录")

        # Step 3: v2.2 完整流程 - 语义匹配 + 消费套餐
        # 使用 v2.2 集成接口：一站式完成匹配、双向链接、套餐构建
        result = self.semantic_matcher.match_all_entities_with_bundles(
            entities,
            consumption_df,
            note_blocks=None,  # 可选：传入文书块列表用于上下文感知
            top_k=5
        )

        # 提取结果
        entity_matches = result['entity_matches']
        forward_links = result['forward_links']
        backward_links = result['backward_links']
        consumption_bundles = result['consumption_bundles']  # v2.2 新增：消费套餐

        # 缓存结果
        self._entities_cache = entities
        self._entity_matches_cache = entity_matches
        self._forward_links_cache = forward_links
        self._backward_links_cache = backward_links
        self._consumption_bundles_cache = consumption_bundles  # v2.2 新增缓存

        logger.info(
            f"v2.2 语义匹配完成: {len(entity_matches)} 个实体匹配成功, "
            f"{len(forward_links)} 个正向链接, {len(backward_links)} 个反向链接"
        )
        logger.info(
            f"v2.2 消费套餐构建完成: {consumption_bundles['summary']['total_bundles']} 个套餐, "
            f"总金额 ¥{consumption_bundles['summary']['total_amount']:.2f}, "
            f"智能排除 {consumption_bundles['summary']['excluded_count']} 项日常费用"
        )

        return entities, entity_matches, forward_links, backward_links

    def _add_magic_links_to_notes(
        self,
        notes_cards: List[Dict[str, Any]],
        entities: List[Dict[str, Any]],
        forward_links: Dict[str, List[int]]
    ) -> List[Dict[str, Any]]:
        """
        为文书卡片添加Magic Links元数据

        Args:
            notes_cards: 文书卡片列表
            entities: 提取的实体列表
            forward_links: 正向链接（实体→消费项目索引）

        Returns:
            添加了magic_links的文书卡片列表
        """
        if not entities or not forward_links:
            return notes_cards

        logger.info("为文书卡片添加Magic Links...")

        # 构建阶段→实体的映射
        stage_to_entities = {}
        for entity in entities:
            source_stages = entity.get('source_stages', [])
            for stage in source_stages:
                if stage not in stage_to_entities:
                    stage_to_entities[stage] = []
                stage_to_entities[stage].append(entity)

        # 为每张卡片添加magic_links
        for card in notes_cards:
            card_title = card.get('title', '')

            # 查找该阶段对应的实体
            entities_in_stage = stage_to_entities.get(card_title, [])

            # 只保留有链接的实体
            magic_links = []
            for entity in entities_in_stage:
                entity_text = entity['text']
                if entity_text in forward_links:
                    magic_links.append({
                        'entity_text': entity_text,
                        'entity_type': entity['type'],
                        'frequency': entity['frequency'],
                        'consumption_indices': forward_links[entity_text]
                    })

            # 按频次排序
            magic_links.sort(key=lambda x: x['frequency'], reverse=True)

            card['magic_links'] = magic_links

        total_links = sum(len(card.get('magic_links', [])) for card in notes_cards)
        logger.info(f"Magic Links添加完成: {total_links} 个链接分布在 {len(notes_cards)} 张卡片中")

        return notes_cards

    def _build_context_bundles(
        self,
        entities: List[Dict[str, Any]],
        forward_links: Dict[str, List[int]],
        notes_cards: List[Dict[str, Any]],
        patient_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        v2.2 构建上下文驱动的消费束（一对多关系视图）

        核心思路：
        1. 遍历文书卡片中的每个section
        2. 查找section中的实体
        3. 提取实体周围的上下文（含高亮）
        4. 关联该实体的所有消费项目（束）

        Args:
            entities: 提取的实体列表
            forward_links: 正向链接（实体→消费项目索引）
            notes_cards: 文书卡片列表
            patient_data: 患者完整数据

        Returns:
            上下文束列表，每个元素包含：
            {
                'context_id': str,  # 唯一ID
                'note_title': str,  # 文书标题
                'section_subtitle': str,  # 节标题
                'context_text': str,  # 原始上下文文本
                'highlighted_context': str,  # 带高亮的HTML文本
                'entities': [  # 此上下文中的实体
                    {
                        'text': str,
                        'type': str,
                        'start': int,  # 在context中的起始位置
                        'end': int
                    }
                ],
                'consumption_bundle': [  # 关联的消费项目束
                    {
                        'item_name': str,
                        'amount': float,
                        'category': str,
                        'fee_index': int
                    }
                ]
            }
        """
        logger.info("构建上下文驱动的消费束...")

        context_bundles = []
        consumption_df = patient_data.get('consumption_events', [])

        # 如果是DataFrame，转换为列表
        import pandas as pd
        if isinstance(consumption_df, pd.DataFrame):
            consumption_df = consumption_df.to_dict('records')

        # 为快速查找，构建实体文本→实体对象的映射
        entity_map = {e['text']: e for e in entities if e['text'] in forward_links}

        context_id = 0

        # 遍历每张文书卡片
        for card in notes_cards:
            note_title = card.get('title', '')
            sections = card.get('sections', [])

            # 遍历每个section
            for section in sections:
                subtitle = section.get('subtitle', '')
                content = section.get('content', '')

                # v3.0修复: 确保content是字符串类型
                # 处理NaN、None和非字符串类型
                if pd.isna(content) or content is None:
                    continue
                if not isinstance(content, str):
                    try:
                        content = str(content)
                    except:
                        continue

                # 检查是否为空或太短
                content = content.strip()
                if not content or len(content) < 10:
                    continue

                # 查找此section中的所有实体
                entities_in_section = []
                for entity_text, entity_obj in entity_map.items():
                    # 检查实体是否在此section中出现
                    if entity_text in content:
                        # 查找所有出现位置
                        start = 0
                        while True:
                            pos = content.find(entity_text, start)
                            if pos == -1:
                                break

                            entities_in_section.append({
                                'text': entity_text,
                                'type': entity_obj['type'],
                                'start': pos,
                                'end': pos + len(entity_text),
                                'frequency': entity_obj.get('frequency', 1)
                            })

                            start = pos + 1

                if not entities_in_section:
                    continue

                # 去重并按位置排序
                entities_in_section = sorted(
                    entities_in_section,
                    key=lambda x: x['start']
                )

                # 收集所有相关的消费项目
                consumption_bundle = []
                seen_indices = set()

                for entity_info in entities_in_section:
                    entity_text = entity_info['text']
                    if entity_text in forward_links:
                        for fee_idx in forward_links[entity_text]:
                            if fee_idx in seen_indices:
                                continue
                            seen_indices.add(fee_idx)

                            # 从consumption_df获取项目详情
                            if fee_idx < len(consumption_df):
                                fee_item = consumption_df[fee_idx]
                                consumption_bundle.append({
                                    'item_name': fee_item.get('项目名称', fee_item.get('消费项目', '')),
                                    'amount': float(fee_item.get('金额', fee_item.get('项目金额', 0))),
                                    'category': fee_item.get('项目类别', fee_item.get('类别', '')),
                                    'fee_index': fee_idx,
                                    'event_time': fee_item.get('费用发生时间', fee_item.get('event_time', ''))
                                })

                if not consumption_bundle:
                    continue

                # 按金额排序
                consumption_bundle.sort(key=lambda x: x['amount'], reverse=True)

                # 生成带高亮的HTML上下文
                highlighted_context = self._highlight_entities_in_context(
                    content,
                    entities_in_section
                )

                # 提取精简的上下文（如果太长，取前300字）
                context_text = content if len(content) <= 300 else content[:300] + '...'

                context_bundles.append({
                    'context_id': f"ctx_{context_id}",
                    'note_title': note_title,
                    'section_subtitle': subtitle,
                    'context_text': context_text,
                    'highlighted_context': highlighted_context,
                    'entities': [{
                        'text': e['text'],
                        'type': e['type'],
                        'start': e['start'],
                        'end': e['end']
                    } for e in entities_in_section],
                    'consumption_bundle': consumption_bundle,
                    'total_amount': sum(item['amount'] for item in consumption_bundle),
                    'item_count': len(consumption_bundle)
                })

                context_id += 1

        logger.info(f"上下文消费束构建完成: {len(context_bundles)} 个上下文块")

        return context_bundles

    def _highlight_entities_in_context(
        self,
        text: str,
        entities: List[Dict[str, Any]]
    ) -> str:
        """
        在文本中高亮实体

        Args:
            text: 原始文本
            entities: 实体列表（已排序）

        Returns:
            带HTML高亮标记的文本
        """
        # 实体类型→样式类名映射
        entity_type_classes = {
            'PROCEDURE': 'entity-procedure',
            'TEST': 'entity-test',
            'MEDICATION': 'entity-medication',
            'ANATOMY': 'entity-anatomy',
            'DIAGNOSIS': 'entity-diagnosis'
        }

        # 从后向前替换，避免位置偏移
        sorted_entities = sorted(entities, key=lambda x: x['start'], reverse=True)

        result = text
        for entity in sorted_entities:
            entity_text = entity['text']
            entity_type = entity['type']
            start = entity['start']
            end = entity['end']

            css_class = entity_type_classes.get(entity_type, 'entity-other')

            # 替换为带标记的HTML
            highlighted = f'<span class="{css_class}" data-entity="{entity_text}" data-type="{entity_type}">{entity_text}</span>'

            result = result[:start] + highlighted + result[end:]

        return result

    def _add_entity_refs_to_consumption(
        self,
        consumption_events: List[Dict[str, Any]],
        backward_links: Dict[int, List[str]]
    ) -> List[Dict[str, Any]]:
        """
        为消费项目添加实体引用元数据

        Args:
            consumption_events: 消费时间树事件列表
            backward_links: 反向链接（消费项目索引→实体列表）

        Returns:
            添加了entity_refs的消费事件列表
        """
        if not backward_links:
            return consumption_events

        logger.info("为消费项目添加实体引用...")

        for event in consumption_events:
            # 使用fee_index而不是列表索引来匹配
            fee_idx = event.get('fee_index')
            if fee_idx in backward_links:
                event['entity_refs'] = backward_links[fee_idx]
            else:
                event['entity_refs'] = []

        total_refs = sum(len(event.get('entity_refs', [])) for event in consumption_events)
        logger.info(f"实体引用添加完成: {total_refs} 个引用分布在 {len(consumption_events)} 个消费项目中")

        return consumption_events

    def _add_bundle_refs_to_consumption(
        self,
        consumption_events: List[Dict[str, Any]],
        context_bundles: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        v3.0.1 为消费项目添加bundle_refs（反向链接到context_bundles）

        用于从Auditor视图反向跳转到消费套餐视图的特定上下文块

        Args:
            consumption_events: 消费时间树事件列表
            context_bundles: 上下文消费束列表

        Returns:
            添加了bundle_refs的消费事件列表
        """
        if not context_bundles:
            return consumption_events

        logger.info("为消费项目添加bundle_refs反向链接...")

        # 构建fee_index → bundle_ids的映射
        fee_to_bundles = {}
        for bundle in context_bundles:
            bundle_id = bundle.get('context_id', '')
            for item in bundle.get('consumption_bundle', []):
                fee_idx = item.get('fee_index')
                if fee_idx is not None:
                    if fee_idx not in fee_to_bundles:
                        fee_to_bundles[fee_idx] = []
                    fee_to_bundles[fee_idx].append(bundle_id)

        # 为每个消费事件添加bundle_refs
        for event in consumption_events:
            fee_idx = event.get('fee_index')
            if fee_idx in fee_to_bundles:
                event['bundle_refs'] = fee_to_bundles[fee_idx]
            else:
                event['bundle_refs'] = []

        total_refs = sum(len(event.get('bundle_refs', [])) for event in consumption_events)
        logger.info(f"bundle_refs添加完成: {total_refs} 个引用分布在 {len(consumption_events)} 个消费项目中")

        return consumption_events

    # ========== v2.5 混合匹配引擎: Bundle Generation ==========

    def _generate_bundles(self, patient_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        v2.5: 生成消费套餐 (Consumption Bundles)

        将离散的费用记录按时间和场景聚类成有意义的套餐，用于：
        1. 手术套餐 (Surgery Bundle): 手术+麻醉+高值耗材+特种药物
        2. 检查套餐 (Lab Bundle): 检验+检查
        3. 其他场景套餐 (未来扩展)

        Args:
            patient_data: 患者数据，包含费用列表

        Returns:
            套餐列表，每个套餐包含：
            {
                "bundle_id": str,
                "bundle_type": str (SURGERY/LAB/...),
                "bundle_date": str,
                "total_amount": float,
                "item_count": int,
                "items": List[Dict],
                "summary": str
            }
        """
        fees = patient_data.get('fees', [])
        if not fees:
            logger.warning("没有费用数据，跳过Bundle生成")
            return []

        # 转换为DataFrame以便处理
        df = pd.DataFrame(fees)

        # v4.0: 支持英文和中文列名（兼容性处理）
        # 列名映射：英文 → 中文
        column_mapping = {
            'event_time': '事件时间',
            'consumption_item': '消费项目',
            'category': '类别',
            'amount': '金额',
            'unit_price': '单价'
        }

        # 检查并转换列名
        for eng_col, cn_col in column_mapping.items():
            if eng_col in df.columns and cn_col not in df.columns:
                df[cn_col] = df[eng_col]
                logger.debug(f"v4.0: 列名转换 {eng_col} → {cn_col}")

        # 确保必要的列存在（转换后的中文列名）
        required_cols = ['事件时间', '消费项目', '类别', '金额', '单价']
        for col in required_cols:
            if col not in df.columns:
                logger.warning(f"费用数据缺少列: {col}，跳过Bundle生成")
                return []

        # 解析日期
        df['date'] = pd.to_datetime(df['事件时间'], errors='coerce').dt.date

        bundles = []

        # ========== 1. 手术套餐 (Surgery Bundle) ==========
        surgery_bundles = self._generate_surgery_bundles(df)
        bundles.extend(surgery_bundles)

        # ========== 2. 检查套餐 (Lab Bundle) ==========
        lab_bundles = self._generate_lab_bundles(df)
        bundles.extend(lab_bundles)

        logger.info(f"v2.5 Bundle生成完成: {len(bundles)} 个套餐 "
                   f"(手术: {len(surgery_bundles)}, 检查: {len(lab_bundles)})")

        return bundles

    def _generate_surgery_bundles(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        生成手术套餐

        识别策略：
        1. 按日期分组
        2. 如果某天包含 category='手术' 且金额>1000 的项目，标记为手术日
        3. 聚合该日期的手术费、麻醉费、高值耗材、特种药物

        Args:
            df: 费用DataFrame

        Returns:
            手术套餐列表
        """
        bundles = []

        # 按日期分组
        for date, date_group in df.groupby('date'):
            if pd.isna(date):
                continue

            # 识别手术日：包含手术类别且单笔金额>1000
            surgery_items = date_group[
                (date_group['类别'] == '手术') &
                (date_group['金额'] > 1000)
            ]

            if surgery_items.empty:
                continue

            # 这是手术日，聚合相关费用
            bundle_items = []

            # 1. 所有手术费
            for _, item in date_group[date_group['类别'] == '手术'].iterrows():
                bundle_items.append(self._fee_row_to_dict(item))

            # 2. 所有麻醉费
            for _, item in date_group[date_group['类别'] == '麻醉'].iterrows():
                bundle_items.append(self._fee_row_to_dict(item))

            # 3. 高值耗材 (单价>200)
            for _, item in date_group[(date_group['单价'] > 200) &
                                      (date_group['类别'].isin(['治疗', '其他']))].iterrows():
                bundle_items.append(self._fee_row_to_dict(item))

            # 4. 特种药物 (根据类别或单价判断，这里简化为单价>100的药品)
            for _, item in date_group[(date_group['类别'] == '西药费') &
                                      (date_group['单价'] > 100)].iterrows():
                bundle_items.append(self._fee_row_to_dict(item))

            if bundle_items:
                bundle_id = f"BUNDLE_SURGERY_{date.strftime('%Y%m%d')}"
                total_amount = sum(item['amount'] for item in bundle_items)

                bundles.append({
                    "bundle_id": bundle_id,
                    "bundle_type": "SURGERY",
                    "bundle_date": str(date),
                    "total_amount": round(total_amount, 2),
                    "item_count": len(bundle_items),
                    "items": bundle_items,
                    "summary": f"手术套餐 ({date}): {len(bundle_items)}项, ¥{total_amount:.2f}"
                })

        return bundles

    def _generate_lab_bundles(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        生成检查套餐

        策略：按日期聚合所有"检验"和"检查"类费用

        Args:
            df: 费用DataFrame

        Returns:
            检查套餐列表
        """
        bundles = []

        # 按日期分组
        for date, date_group in df.groupby('date'):
            if pd.isna(date):
                continue

            # 聚合检验和检查
            lab_items = date_group[date_group['类别'].isin(['检验', '检查'])]

            if lab_items.empty:
                continue

            bundle_items = []
            for _, item in lab_items.iterrows():
                bundle_items.append(self._fee_row_to_dict(item))

            if bundle_items:
                bundle_id = f"BUNDLE_LAB_{date.strftime('%Y%m%d')}"
                total_amount = sum(item['amount'] for item in bundle_items)

                bundles.append({
                    "bundle_id": bundle_id,
                    "bundle_type": "LAB",
                    "bundle_date": str(date),
                    "total_amount": round(total_amount, 2),
                    "item_count": len(bundle_items),
                    "items": bundle_items,
                    "summary": f"检查套餐 ({date}): {len(bundle_items)}项, ¥{total_amount:.2f}"
                })

        return bundles

    def _fee_row_to_dict(self, row: pd.Series) -> Dict[str, Any]:
        """
        将费用DataFrame行转换为字典

        Args:
            row: DataFrame行

        Returns:
            费用项目字典
        """
        return {
            "item_name": row.get('消费项目', ''),
            "category": row.get('类别', ''),
            "amount": float(row.get('金额', 0)),
            "unit_price": float(row.get('单价', 0)),
            "quantity": float(row.get('数量', 0)),
            "datetime": str(row.get('事件时间', '')),
            "department": row.get('开单科室', '')
        }

    def _build_frontend_search_index(
        self,
        entities: List[Dict[str, Any]],
        forward_links: Dict[str, List[int]],
        notes: List[Dict[str, Any]]
    ) -> Dict[str, Dict[str, Any]]:
        """
        v4.0: 构建前端搜索索引 (Graph-Projected Index)

        核心思路：遍历所有关键实体（手术名、动作名），利用知识图谱进行"语义扩散"，
        生成倒排索引，供前端快速查表式搜索。

        Args:
            entities: 提取的实体列表
            forward_links: 实体→消费项目索引的映射
            notes: 文书列表

        Returns:
            搜索索引字典:
            {
                "entity_text": {
                    "docs": ["N010", "N015"],  # 出现在哪些文书中
                    "fees": [100, 46],         # 关联的费用项目索引
                    "hint": "💡 智能关联：已自动包含 [高频电刀, 超声刀] 等结果",
                    "expanded_terms": ["高频电刀", "超声刀"],  # 图谱扩展词
                    "expansion_type": "graph"  # "graph" | "synonym"
                }
            }
        """
        search_index = {}

        if not self.graph_manager:
            logger.warning("知识图谱未初始化，跳过搜索索引生成")
            return search_index

        try:
            from gnosis.knowledge_graph import RelType, NodeLabel
        except ImportError:
            logger.warning("无法导入gnosis模块，跳过搜索索引生成")
            return search_index

        # 遍历所有实体
        for entity in entities:
            entity_text = entity['text']
            entity_type = entity['type']

            # 只为关键实体类型建立索引 (PROCEDURE, CONCEPT)
            if entity_type not in ['PROCEDURE', 'CONCEPT']:
                continue

            # 1. 收集该实体出现在哪些文书中
            docs = []
            for note in notes:
                # 检查文书的sections中是否包含该实体
                for section in note.get('sections', []):
                    content = section.get('content', '')
                    # v4.0: 检查content是否为有效字符串（避免NaN）
                    if not isinstance(content, str):
                        continue
                    if entity_text in content:
                        docs.append(note['note_id'])
                        break  # 一个文书只记录一次

            # 2. 收集该实体关联的费用项目索引
            fees = forward_links.get(entity_text, [])

            # 3. 利用知识图谱进行语义扩散
            expanded_terms = []
            expansion_hint = ""

            try:
                # 查询图谱获取相关概念（1-hop + 2-hop）
                related_concepts = self.graph_manager.get_expanded_concepts(
                    entity_text,
                    hops=2
                )

                if related_concepts:
                    # 提取扩展词（去重）
                    expanded_terms = list(set([c['name'] for c in related_concepts]))

                    # 生成智能提示
                    if len(expanded_terms) > 0:
                        sample_terms = expanded_terms[:3]  # 取前3个作为示例
                        if len(expanded_terms) > 3:
                            expansion_hint = f"💡 智能关联：已自动包含 [{', '.join(sample_terms)}] 等 {len(expanded_terms)} 个相关结果"
                        else:
                            expansion_hint = f"💡 智能关联：已自动包含 [{', '.join(sample_terms)}] 等结果"

                    logger.debug(f"🔍 [SearchIndex] '{entity_text}' → {len(expanded_terms)} 个扩展词")

            except Exception as e:
                logger.warning(f"⚠️ [SearchIndex] 图谱扩展失败: {entity_text} - {e}")

            # 4. 构建索引项
            if docs or fees or expanded_terms:
                search_index[entity_text] = {
                    "docs": list(set(docs)),  # 去重
                    "fees": fees,
                    "hint": expansion_hint,
                    "expanded_terms": expanded_terms,
                    "expansion_type": "graph" if expanded_terms else "none",
                    "entity_type": entity_type
                }

        logger.info(f"v4.0 搜索索引构建完成: {len(search_index)} 个关键词")
        return search_index



# 辅助函数: 从RAG v6.3的classify结果重组为事件索引的费用字典
def regroup_fees_by_event(
    classified_data: Dict[str, List[Dict[str, Any]]],
    v6_nodes: List[Dict[str, Any]]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    将RAG v6.3按节点分类的费用数据,重组为按事件名称索引

    Args:
        classified_data: v6.3的classify_fees_by_stage结果
        v6_nodes: v6.3的9节点数据

    Returns:
        {事件名称: [费用列表]} 的字典
    """
    event_fees = {}

    # 遍历v6.3的所有节点和费用
    for node in v6_nodes:
        node_id = node.get("node_id", "")
        fees_in_node = classified_data.get(node_id, [])

        for fee in fees_in_node:
            # 使用费用名称作为事件名 (或通过StandardListMatcher映射)
            event_name = fee.get("name", "")
            if not event_name:
                continue

            if event_name not in event_fees:
                event_fees[event_name] = []

            # 确保包含fee_index (可追溯性)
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


# 辅助函数: 从文书RAG结果重组为事件索引的证据字典
def regroup_notes_by_event(
    note_rag_results: Dict[str, List[Dict[str, Any]]],
    standard_items: List[str]
) -> Dict[str, List[Dict[str, Any]]]:
    """
    将文书RAG检索结果重组为按事件名称索引

    Args:
        note_rag_results: 文书RAG检索结果 {查询词: [匹配结果]}
        standard_items: 187项标准清单名称列表

    Returns:
        {事件名称: [文书证据列表]} 的字典
    """
    event_notes = {}

    for event_name in standard_items:
        # 尝试用事件名查询文书证据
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
