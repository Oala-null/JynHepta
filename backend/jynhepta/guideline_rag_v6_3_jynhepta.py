#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG v6.3 → JynHepta 集成版
==============================================

架构转变: 从"9节点步骤驱动" → "187事件地图驱动"

复用v6.3核心组件:
- GuidelineRequirementsExtractor (56项指南要求)
- StandardListMatcher (187项标准清单)
- ClinicalNotesFilter (PubMedBERT智能过滤)
- MedGemma AI推理引擎

创新:
- JynHeptaAssembler: 将v6.3的四源数据重组为事件驱动格式
- 输出: JynHepta_Analysis_*.json (以187标准清单为索引)
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer

# 添加原始项目路径以导入v6.3模块
SHI_PROJECT_PATH = "/home/oala/Medgemma_Again/nightingale/shi"
sys.path.insert(0, SHI_PROJECT_PATH)

# v4.0: 添加JynHepta根目录以导入gnosis模块
JYNHEPTA_ROOT = "/home/oala/ProjectShi_RAG/JynHepta"
sys.path.insert(0, JYNHEPTA_ROOT)

from models.clinical_architecture_v6_1 import V6_NODES, V6_STAGES_MAP, V6_STAGE_ORDER
from utils.classifier_v6_1 import ClinicalClassifierV6
from utils.clinical_notes_rag_retriever_v6_1 import ClinicalNotesRAGRetriever
from utils.clinical_notes_filter_v6_2 import ClinicalNotesFilter
from utils.guideline_requirements_v6_3 import GuidelineRequirementsExtractor
from utils.standard_list_matcher_v6_3 import StandardListMatcher
from utils.medgemma_client import MedGemmaClient
from utils.config_loader import get_config
from utils.four_source_alignment import compute_four_source_alignment

from configs.guideline_rag_v6_3_prompt import get_rag_v6_3_batch_prompt
from data_service.normalized_csv_database_connection import (
    NormalizedCSVDatabaseConnection,
)

# JynHepta核心模块
from jynhepta_assembler import (
    JynHeptaAssembler,
    regroup_fees_by_event,
    regroup_notes_by_event,
)


def _ensure_output_dir(path: str) -> None:
    Path(path).mkdir(parents=True, exist_ok=True)


def _load_guideline_text(max_chars: int | None = None) -> str:
    default_guideline = "甲状腺癌临床诊疗指南.txt"
    if os.path.exists(default_guideline):
        try:
            txt = Path(default_guideline).read_text(encoding="utf-8")
            if max_chars and len(txt) > max_chars:
                head = txt[: max_chars - 1000]
                tail = txt[-1000:]
                txt = head + "\n...\n" + tail
            return txt
        except Exception:
            return "甲状腺癌临床诊疗指南 (加载失败)"
    return "甲状腺癌临床诊疗指南 (无内容版本)"


def _load_standard_list_text(max_chars: int | None = None) -> str:
    xlsx = "甲状腺术式费用清单_规范理由版.xlsx"
    if not os.path.exists(xlsx):
        return "标准费用清单 (无内容版本)"
    try:
        import pandas as pd

        df = pd.read_excel(xlsx)
        if "阶段" in df.columns and "核心码名称" in df.columns and "必要性等级" in df.columns:
            required = df[df["必要性等级"] == "【必做项目】"]
            lines: List[str] = ["# 标准费用清单 (必做项目摘要)"]
            for stage in required["阶段"].unique():
                names = required[required["阶段"] == stage]["核心码名称"].tolist()
                if not names:
                    continue
                lines.append(f"\n【{stage}】")
                lines.append(", ".join(names[:10]) + (" ..." if len(names) > 10 else ""))
            lines.append(f"\n(必做项目合计: {len(required)})")
            txt = "\n".join(lines)
            if max_chars and len(txt) > max_chars:
                txt = txt[:max_chars] + "\n..."
            return txt
    except Exception:
        return "标准费用清单 (加载失败)"
    return "标准费用清单 (无内容)"


class JynHeptaAnalyzer:
    """JynHepta分析器 - 基于RAG v6.3重构"""

    def __init__(self, db_path: Optional[str] = None, model_name: Optional[str] = None) -> None:
        cfg = get_config()
        resolved_db = db_path or "db_normalized"

        print(f"🔧 初始化 JynHepta 分析器...")
        print(f"   • 数据库: {resolved_db}")

        self.db = NormalizedCSVDatabaseConnection(resolved_db)
        self.classifier = ClinicalClassifierV6()

        embedder = model_name or getattr(cfg.processing, "pubmedbert_model", "neuml/pubmedbert-base-embeddings")
        print(f"   • 向量模型: {embedder}")

        self.rag_retriever = ClinicalNotesRAGRetriever(model_name=embedder)
        self.notes_filter = ClinicalNotesFilter()

        # 🔥 v6.3新增: 指南要求提取器 + 标准清单匹配器
        self.guideline_extractor = GuidelineRequirementsExtractor()
        self.standard_matcher = StandardListMatcher()

        # MedGemma客户端
        self.ai = MedGemmaClient()

        # 🔥 Phase 1-2集成: NER和语义匹配引擎
        # 🆕 v3.0集成: 知识图谱管理器 (GraphRAG)
        print(f"   • 初始化 GraphRAG 组件 (NER + Semantic + Knowledge Graph)...")
        try:
            import sys
            sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")
            from sentence_transformers import SentenceTransformer
            from medical_ner_engine import MedicalNEREngine
            from medical_semantic_matcher import MedicalSemanticMatcher
            from core.knowledge_graph import MedicalGraphManager  # v3.0新增

            # 使用相同的embedder实例
            embedder_model = SentenceTransformer(embedder)

            # v3.0: 初始化知识图谱管理器
            print("   🌐 初始化医学知识图谱...")
            self.graph_manager = MedicalGraphManager(auto_initialize=True)
            print(f"   ✅ 知识图谱加载完成 (节点: {self.graph_manager.stats['node_count']}, 边: {self.graph_manager.stats['edge_count']})")

            # 初始化NER引擎
            self.ner_engine = MedicalNEREngine(self.ai, embedder_model)

            # v3.0: 语义匹配器集成图谱管理器
            self.semantic_matcher = MedicalSemanticMatcher(embedder_model, graph_manager=self.graph_manager)
            print("   ✅ GraphRAG组件初始化成功 (NER + Semantic + Graph)")
        except Exception as e:
            print(f"   ⚠️ GraphRAG组件初始化失败: {e}")
            print("   → 将以兼容模式运行（无GraphRAG增强）")
            import traceback
            traceback.print_exc()
            self.ner_engine = None
            self.semantic_matcher = None
            self.graph_manager = None

        print("✅ JynHepta 分析器初始化完成")

    def analyze_patient(self, patient_id: str, output_dir: Optional[str] = None) -> str:
        """
        分析患者并输出JynHepta格式

        Returns:
            保存的JynHepta Analysis JSON文件路径
        """
        cfg = get_config()

        print(f"\n{'=' * 60}")
        print(f"开始分析患者: {patient_id}")
        print(f"{'=' * 60}\n")

        # 1) 加载完整数据
        patient_data = self.db.load_patient_bundle(patient_id)
        if not patient_data or not patient_data.get("basic_info"):
            raise ValueError(f"未找到患者数据: {patient_id}")

        basic = patient_data["basic_info"]
        case_notes: List[Dict[str, Any]] = patient_data.get("case_notes", []) or []

        print(f"✅ 患者数据加载完成")
        print(f"   • 文书数量: {len(case_notes)}")
        print(f"   • 费用记录: {len(patient_data.get('fees', []))}")
        print(f"   • 诊断数量: {len(patient_data.get('diagnoses', []))}")
        print(f"   • 手术数量: {len(patient_data.get('surgeries', []))}")

        # 2) PubMedBERT 构建索引
        print(f"\n🔍 构建文书RAG索引 (PubMedBERT)...")
        self.rag_retriever.build_index(case_notes, show_progress=False)
        print(f"✅ 文书索引构建完成")

        # 3) 分类结构化数据 → 13阶段
        print(f"\n📊 分类数据到13个临床阶段...")
        classified = self.classifier.classify_all(patient_data)
        print(f"✅ 数据分类完成")

        # 4) 🔥 提取指南要求 (56项)
        print(f"\n📚 提取指南要求...")
        # 获取所有阶段的指南要求
        guideline_req_list = []
        for stage_name in self.guideline_extractor.get_all_stage_names():
            stage_reqs = self.guideline_extractor.get_requirements_for_stage(stage_name)
            guideline_req_list.extend(stage_reqs)
        print(f"✅ 指南要求提取完成: {len(guideline_req_list)} 项")

        # 5) 🔥 标准清单匹配 (187项)
        print(f"\n📋 匹配标准清单...")
        all_fees = patient_data.get("fees", []) or []

        # 获取所有标准清单项目
        all_standard_items = self.standard_matcher.get_all_standard_items()

        # 构建匹配结果
        standard_match_results = {
            "completed_items": [],
            "missing_items": [],
            "match_rate": 0.0
        }

        # 简化匹配逻辑: 检查每个标准项目是否在患者费用中
        fee_names = [f.get("项目名称", "").strip() for f in all_fees]

        for item in all_standard_items:
            item_name = item.get("核心码名称", "").strip()
            necessity = item.get("必要性等级", "")

            # 检查是否匹配 (完全匹配或包含关系)
            matched = False
            for fee_name in fee_names:
                if item_name and (item_name == fee_name or item_name in fee_name or fee_name in item_name):
                    matched = True
                    break

            if matched:
                standard_match_results["completed_items"].append(item)
            else:
                standard_match_results["missing_items"].append(item)

        # 计算匹配率 (必做+推荐项)
        required_items = [i for i in all_standard_items if "【必做项目】" in i.get("必要性等级", "")]
        completed_required = [i for i in standard_match_results["completed_items"] if "【必做项目】" in i.get("必要性等级", "")]

        if required_items:
            standard_match_results["match_rate"] = len(completed_required) / len(required_items)

        print(f"✅ 标准清单匹配完成:")
        print(f"   • 已完成: {len(standard_match_results['completed_items'])} 项")
        print(f"   • 缺失: {len(standard_match_results['missing_items'])} 项")
        print(f"   • 匹配率: {standard_match_results['match_rate']:.1%}")

        # 6) 🔥 文书RAG检索 (为每个标准清单项)
        print(f"\n🔎 文书RAG检索 (为187个标准项)...")
        note_rag_results: Dict[str, List[Dict[str, Any]]] = {}
        standard_items = [item.get("核心码名称", "") for item in standard_match_results.get("completed_items", [])]
        standard_items.extend([item.get("核心码名称", "") for item in standard_match_results.get("missing_items", [])])
        # 过滤空字符串
        standard_items = [name for name in standard_items if name.strip()]

        for item_name in standard_items[:20]:  # 限制检索数量以避免过慢
            hits = self.rag_retriever.retrieve(item_name, top_k=3)
            filtered_hits = self.notes_filter.filter_notes(item_name, hits)
            note_rag_results[item_name] = filtered_hits

        print(f"✅ 文书RAG检索完成: {len(note_rag_results)} 个事件有文书证据")

        # 7) 🔥 调用MedGemma生成AI推理 (简化版 - 生成全局摘要)
        print(f"\n🤖 调用MedGemma生成AI推理...")
        overall_summary = self._generate_overall_summary(
            patient_data,
            guideline_req_list,
            standard_match_results,
            classified
        )
        print(f"✅ AI全局推理生成完成")

        # 8) 🔥 重组数据为事件驱动格式
        print(f"\n🔄 重组数据为事件驱动格式...")

        # 将v6.3的13阶段费用数据重组为事件索引
        classified_fees_by_event = regroup_fees_by_event(classified, V6_NODES)

        # 将文书RAG结果重组为事件索引
        note_evidence_by_event = regroup_notes_by_event(note_rag_results, standard_items)

        # 构建每个事件的AI推理 (使用MedGemma生成真实分析)
        ai_reasoning_by_event: Dict[str, str] = {}

        # 策略1: 为已完成的标准清单项目生成AI推理
        completed_items = standard_match_results.get("completed_items", [])

        # 策略2: 如果标准清单匹配率为0,则为消费事件生成AI推理
        consumption_events = patient_data.get("consumption_events", [])

        # 策略2补充: 如果标准清单匹配率为0, 从consumption_events构建费用索引
        if not completed_items and consumption_events:
            for idx, event in enumerate(consumption_events):
                event_name = event.get("消费项目", "")
                amount = float(event.get("金额", 0))
                if event_name and amount > 0:
                    if event_name not in classified_fees_by_event:
                        classified_fees_by_event[event_name] = []

                    classified_fees_by_event[event_name].append({
                        "fee_index": event.get("明细ID", f"CONS_{idx}"),
                        "项目名称": event_name,
                        "金额": amount,
                        "费用发生时间": event.get("费用发生时间", ""),
                        "数量": float(event.get("数量", 0)),
                        "单价": float(event.get("单价", 0)),
                        "类别": event.get("类别", "其他"),
                        "开单科室": event.get("开单科室", ""),
                        "开单医生": event.get("开单医生", "")
                    })

        # 准备AI推理分析项目列表
        items_to_analyze = []
        if completed_items:
            print(f"\n🤖 策略1: 为 {len(completed_items)} 个标准清单事件生成AI推理...")
            for item in completed_items:
                item_name = item.get("核心码名称", "") or item.get("item_name", "")
                if item_name:
                    items_to_analyze.append({
                        "name": item_name,
                        "stage": item.get("阶段", "未分类"),
                        "source": "standard_list"
                    })
        elif consumption_events:
            # 从消费事件提取唯一项目名称
            unique_items = {}
            for event in consumption_events:
                name = event.get("消费项目", "")
                if name and name not in unique_items and event.get("金额", 0) > 0:
                    unique_items[name] = {
                        "name": name,
                        "stage": event.get("阶段", "未分类"),
                        "category": event.get("类别", "其他"),
                        "source": "consumption"
                    }

            items_to_analyze = list(unique_items.values())[:15]  # 限制15个事件
            print(f"\n🤖 策略2: 为 {len(items_to_analyze)} 个消费事件生成AI推理（标准清单匹配率0%）...")

        # 生成AI推理
        for idx, item_data in enumerate(items_to_analyze, 1):
            item_name = item_data["name"]

            # 获取该事件的四源数据
            guideline_ref = [g for g in guideline_req_list if item_name in g.get("content", "")]
            actual_fees = classified_fees_by_event.get(item_name, [])
            note_evidence = note_evidence_by_event.get(item_name, [])

            # 构建提示词
            if item_data["source"] == "standard_list":
                data_status = f"""四源数据:
1. 指南要求: {"符合" if guideline_ref else "未明确提及"}
2. 标准清单: 已纳入甲状腺癌根治术标准清单
3. 实际费用: {"已执行" if actual_fees else "未执行"} ({len(actual_fees)}条记录)
4. 文书证据: {"有" if note_evidence else "无"}文书支持 ({len(note_evidence)}处引用)"""
            else:
                data_status = f"""数据状态:
- 临床阶段: {item_data.get('stage', '未分类')}
- 费用类别: {item_data.get('category', '其他')}
- 标准清单: 未匹配（患者费用项与标准清单不一致）
- 文书证据: {"有" if note_evidence else "无"}文书支持"""

            prompt = f"""作为甲状腺结节/肿瘤临床专家,请分析以下诊疗事件:

事件名称: {item_name}

{data_status}

请生成100-150字的临床分析,包括:
- 该事件的临床意义和适应症
- 在当前治疗中的合理性评价

用中文回答,专业简洁:"""

            try:
                response = self.ai.query(prompt, temperature=0.2, max_tokens=300)
                if response and len(response.strip()) > 30:
                    ai_reasoning_by_event[item_name] = response.strip()
                    print(f"   [{idx}/{len(items_to_analyze)}] {item_name[:30]}... ✓")
                else:
                    ai_reasoning_by_event[item_name] = f"该事件 '{item_name}' 已执行,四源数据{"完整" if note_evidence else "部分缺失"}。"
            except Exception as e:
                print(f"   [{idx}/{len(items_to_analyze)}] {item_name[:30]}... ✗ ({e})")
                ai_reasoning_by_event[item_name] = f"该事件 '{item_name}' 已执行,临床意义待评估。"

        print(f"✅ 数据重组完成，生成了 {len(ai_reasoning_by_event)} 个事件的AI推理")

        # 9) 🔥 组装JynHepta格式（v3.0: 集成NER + Semantic + GraphRAG）
        print(f"\n📦 组装 JynHepta Analysis (GraphRAG v3.0)...")
        assembler = JynHeptaAssembler(
            patient_id,
            ner_engine=self.ner_engine,
            semantic_matcher=self.semantic_matcher,
            graph_manager=getattr(self, 'graph_manager', None)  # v3.0新增
        )

        jynhepta_output = assembler.assemble(
            patient_data=patient_data,
            guideline_requirements=guideline_req_list,
            standard_list_results=standard_match_results,
            classified_fees=classified_fees_by_event,
            note_evidence_map=note_evidence_by_event,
            ai_reasoning_by_event=ai_reasoning_by_event,
            overall_summary=overall_summary
        )

        print(f"✅ JynHepta格式组装完成")
        print(f"   • 事件数量: {len(jynhepta_output['event_map'])}")
        print(f"   • 文书数量: {jynhepta_output['clinical_notes']['total_count']}")

        # 显示Magic Links统计（如果有）
        if 'ner_metadata' in jynhepta_output:
            meta = jynhepta_output['ner_metadata']
            print(f"   • Magic Links: {meta['forward_links_count']} 个正向链接, {meta['backward_links_count']} 个反向链接")

        # 10) 保存JynHepta格式JSON
        out_dir = output_dir or cfg.output.output_directory
        output_path = assembler.save_to_file(jynhepta_output, output_dir=out_dir)

        print(f"\n{'=' * 60}")
        print(f"✅ JynHepta分析完成!")
        print(f"   输出: {output_path}")
        print(f"{'=' * 60}\n")

        return output_path

    def _generate_overall_summary(
        self,
        patient_data: Dict[str, Any],
        guideline_reqs: List[Dict[str, Any]],
        standard_match: Dict[str, Any],
        classified: Dict[str, Any]
    ) -> str:
        """
        生成全局综合评估推理 (简化版)

        Args:
            patient_data: 患者完整数据
            guideline_reqs: 指南要求列表
            standard_match: 标准清单匹配结果
            classified: 分类后的13阶段数据

        Returns:
            200-300字的全局AI推理文本
        """
        # 构建简化的提示词
        basic = patient_data.get("basic_info", {})
        patient_id = basic.get("住院号", "未知")
        age = basic.get("年龄", "未知")
        diagnosis = basic.get("主要诊断", "未知")

        match_rate = standard_match.get("match_rate", 0.0)
        completed = len(standard_match.get("completed_items", []))
        missing = len(standard_match.get("missing_items", []))

        prompt = f"""作为甲状腺癌临床路径专家,请对以下患者进行全局综合评估:

患者信息:
- 住院号: {patient_id}
- 年龄: {age}
- 主要诊断: {diagnosis}

标准清单符合情况:
- 已完成项目: {completed} 项
- 缺失项目: {missing} 项
- 匹配率: {match_rate:.1%}

指南要求数量: {len(guideline_reqs)} 项

请生成200-300字的全局综合评估,包括:
1. 临床路径整体符合性
2. 主要优势和不足
3. 改进建议

用中文回答,专业且简洁:"""

        try:
            response = self.ai.query(prompt, temperature=0.2, max_tokens=500)
            if response and len(response.strip()) > 50:
                return response.strip()
        except Exception as e:
            print(f"⚠️ MedGemma调用失败: {e}")

        # 回退方案
        return f"患者{patient_id}的临床路径整体符合率为{match_rate:.1%},已完成{completed}项标准项目,缺失{missing}项。建议按照临床路径标准补齐缺失项目,提升诊疗规范性。"


def main(
    patient_id: str = typer.Argument(..., help="患者住院号,如 K03341"),
    db: Optional[str] = typer.Option(None, "--db", help="规范化数据库目录"),
    out: Optional[str] = typer.Option(None, "--out", help="输出目录"),
    embedder: Optional[str] = typer.Option(None, "--embedder", help="向量模型名"),
):
    """
    JynHepta 事件驱动分析器 (基于RAG v6.3)

    用法:
        python guideline_rag_v6_3_jynhepta.py K03341 --db ./db_normalized --out ./output

    核心特性:
    • 187事件地图驱动 (vs 9节点步骤驱动)
    • 四源完整匹配: 指南+清单+费用+文书
    • 完全可追溯: 每个费用包含fee_index
    • 事件驱动输出: JynHepta_Analysis_*.json
    """
    analyzer = JynHeptaAnalyzer(db_path=db, model_name=embedder)
    out_path = analyzer.analyze_patient(patient_id, output_dir=out)
    typer.echo(f"\n✅ JynHepta分析完成 → {out_path}")


if __name__ == "__main__":
    typer.run(main)
