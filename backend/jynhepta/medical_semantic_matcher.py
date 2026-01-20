#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学语义匹配引擎 - 实体与消费项目智能匹配 v3.0

功能:
1. 精确匹配: 实体名称直接在消费项目中查找
2. 两阶段语义匹配:
   - 粗筛 (Bi-Encoder): PubMedBERT 向量检索 (Recall)
   - 精判 (Cross-Encoder): BGE Reranker 逻辑蕴含打分 (Precision)
3. 类别增强: 同类型实体优先匹配
4. 规则兜底: 核心检查关键词强制匹配
5. 知识增强: 同义词/关联词扩充 (v2.1)
6. 块内消歧: 时间戳冲突处理 (v2.1)
7. 时间去重: 高频项目去重匹配 (v2.1)
8. 消费套餐: 结构化手术/检查套餐 (v2.2)
9. 情境召回: 手术室豁免权 + 动作词复活 (v2.2)
10. GraphRAG查询扩展: 知识图谱关系游走 (v3.0) 🆕

更新日志:
- v3.0 (2025-12-03): GraphRAG - 知识图谱驱动的查询扩展 🚀
  • 图游走查询扩展 (Graph Walking Query Expansion)
  • 动作→实物映射 (Action-to-Material via Graph Relations)
  • 多路检索融合 (Multi-path Retrieval Fusion)
  • Neo4j-Ready架构 (NetworkX → 未来迁移Neo4j)
- v2.2 (2025-11-28): 消费套餐 (Bundles) + 情境召回
  • 消费套餐 (Consumption Bundles): 手术套餐/检查套餐聚合
  • 情境宽容 (Contextual Leniency): 手术室豁免权，动作词复活
  • 同义词库扩充: 手术室专用词汇 (超声刀、监护、插管等)
  • 套餐结构化输出: _structure_bundles() 方法
- v2.1 (2025-11-28): 知识增强 + 块匹配混合引擎
  • 临床噪音过滤器 (Significance Filter)
  • 同义词/关联词扩充 (Knowledge Augmentation)
  • 块内消歧 (Block-Internal Disambiguation)
  • 时间去重 (Time-Insensitive Deduplication)
- v1.4 (2025-11-27): 宽进严出策略 - 扩大粗筛(30候选)、降低阈值(-1.5)、规则兜底
- v1.3 (2025-11-26): 引入Cross-Encoder Reranker，解决"语义漂移"问题
- v1.2 (2025-11-25): 黑名单过滤、类别硬约束、动态阈值
- v1.1 (2025-11-21): 初始版本

作者: Claude Code
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict

import pandas as pd
import numpy as np
from scipy.spatial.distance import cosine

logger = logging.getLogger(__name__)


class MedicalSemanticMatcher:
    """
    医学语义匹配引擎 v3.0 - GraphRAG架构

    七层匹配架构 (GraphRAG + 知识增强 + 块匹配 + 消费套餐):
    1. 图谱扩展 (Graph Expansion): 知识图谱关系游走 (v3.0 🆕)
    2. 粗筛 (Bi-Encoder): PubMedBERT 快速召回候选项 (Recall - 30个候选)
    3. 精判 (Cross-Encoder): BGE Reranker 精准打分 (Precision - 阈值-1.5)
    4. 兜底 (Rule-based): 核心检查关键词强制匹配 (Rescue)
    5. 知识增强 (Knowledge Augmentation): 同义词/关联词扩充 (v2.1)
    6. 块内消歧 (Disambiguation): 时间戳冲突处理 (v2.1)
    7. 消费套餐 (Bundles): 手术套餐/检查套餐结构化 (v2.2)
    8. 情境召回 (Contextual Recall): 手术室豁免权 + 动作词复活 (v2.2)
    """

    def __init__(self, embedder, use_reranker: bool = True, graph_manager=None):
        """
        初始化语义匹配引擎

        Args:
            embedder: PubMedBERT Sentence Transformer (Bi-Encoder)
            use_reranker: 是否启用 Cross-Encoder Reranker
            graph_manager: 医学知识图谱管理器 (v3.0新增)
        """
        self.embedder = embedder
        self.use_reranker = use_reranker

        # ========== v3.0 新增: 知识图谱管理器 ==========
        self.graph_manager = graph_manager
        if graph_manager:
            logger.info("✅ GraphRAG模式已启用 - 知识图谱驱动查询扩展")
        else:
            logger.info("⚠️  GraphRAG模式未启用 - 使用传统向量检索")

        # 匹配策略阈值
        self.exact_match_threshold = 0.95  # 精确匹配（完全相同或包含）
        self.semantic_match_threshold = 0.35  # 语义匹配（降低以支持J66252等低匹配度场景）
        self.category_boost = 0.10  # 类别匹配加分

        # ========== v1.3 新增: Cross-Encoder Reranker ==========
        self.reranker = None
        if use_reranker:
            try:
                logger.info("正在加载 Cross-Encoder Reranker (BAAI/bge-reranker-base)...")
                from sentence_transformers import CrossEncoder
                self.reranker = CrossEncoder('BAAI/bge-reranker-base')
                logger.info("✅ Reranker 加载成功")
            except Exception as e:
                logger.warning(f"⚠️  Reranker 加载失败，将只使用 Bi-Encoder: {e}")
                self.use_reranker = False

        # Reranker 配置 (v1.4优化: 宽进严出策略)
        self.reranker_threshold = -1.5  # Cross-Encoder 逻辑蕴含阈值 (v1.4: 0.3→-1.5，允许弱相关链接以提高召回)
        self.recall_top_k = 30  # 粗筛阶段扩大候选数量 (v1.4优化: 15→30，提高召回率)
        
        # ========== 生产级优化配置 ==========

        # ========== 模块 A: 临床噪音过滤器 (Significance Filter v2.1) ==========
        # 1. 黑名单过滤：临床噪音实体（激进策略 - 过滤所有非收费项目实体）
        self.stoplist_patterns = [
            # 0. 原始数值过滤（保留）
            r'℃', r'mmHg', r'次/分',
            r'\d+\s*kg', r'\d+\s*cm', r'\d+\s*ml', r'\d+\s*mg',  # 数字+单位模式

            # 1. 既往史与个人史 (History) - 绝对屏蔽，历史不收费
            r'预防接种', r'足月产', r'流产', r'吸烟', r'饮酒', r'婚育', r'月经',
            r'家族史', r'遗传', r'出生于', r'生长于', r'过敏史', r'病史',

            # 2. 泛化医疗动作 (General Actions) - 没有对应具体收费项目的动作
            r'^体检$', r'^查体$', r'^检查$', r'^治疗$', r'^诊断$', r'^手术$',  # 单独出现的泛词
            r'消毒', r'铺巾', r'洗手', r'穿刺点', r'入路',  # 手术准备动作
            r'仔细', r'游离', r'分离', r'显露', r'保护', r'探查', r'缝合', r'切开',  # 手术操作动词
            r'观察', r'随访', r'出院', r'入院', r'查房', r'主诉', r'现病史',  # 流程词
            r'止血', r'引流', r'置入',  # 容易错配成耗材的动词

            # 3. 行政与法律 (Admin)
            r'法定代理人', r'授权', r'委托书', r'知情同意', r'签字', r'签名',
            r'医保', r'费用', r'支付', r'挂号', r'门诊', r'急诊', r'告知书',

            # 4. 临床状态描述 (Clinical Status)
            r'查体合作', r'神志清醒', r'对答切题', r'皮肤弹性', r'精神可',
            r'营养良好', r'发育正常', r'体型正常', r'步态稳健',
            r'正常范围', r'未见异常', r'无特殊',

            # 5. 容易误判的通用解剖/生理名词（除非有具体的定语）
            r'^气管$', r'^食管$', r'^神经$', r'^血管$', r'^淋巴结$',
            r'呼吸', r'脉搏', r'体温', r'血压', r'神志', r'饮食', r'睡眠',

            # ========== v2.1 新增: 日常生活与护理噪音 ==========
            # 6. 日常生活活动 (ADL - Activities of Daily Living)
            r'饮水', r'喝水', r'进食', r'排尿', r'排便',
            r'睡眠', r'休息', r'翻身', r'起床', r'坐起', r'步入', r'自动体位',

            # 7. 常见症状描述（太泛化，不对应具体收费项目）
            r'^痰$', r'咳嗽', r'疼痛', r'恶心', r'呕吐', r'头晕', r'头痛',
            r'乏力', r'发热', r'畏寒', r'盗汗', r'纳差', r'腹胀',

            # 8. 护理与沟通（不直接收费）
            r'宣教', r'指导', r'沟通', r'告知', r'解释',
            r'家属', r'陪护', r'探视', r'安抚',

            # 9. 生命体征监测（基础护理，通常不单独收费）
            r'生命体征', r'体温', r'脉搏', r'呼吸', r'血压', r'心率',
            r'血氧', r'神志'
        ]

        # 2. 类别硬约束：实体类型→消费类别必需关键词
        self.category_constraints = {
            'MEDICATION': ['药', '输液', '注射液', '口服液', '胶囊', '片剂'],
            'TEST': [
                '检', '查', '测', '病理', '超声', '放射', '化验', '诊断',
                'CT', 'MRI', 'X线',
                '图', '镜', '分析',  # 增强：心电图、内窥镜、血气分析
                '其他'  # v1.4: 允许"其他"类别（避免错误分类的检查项被过滤）
            ],
            'PROCEDURE': []  # 操作类不做硬约束（太宽泛）
        }

        # v1.4: 类别约束白名单 - 即使类别不匹配，也允许通过的特殊情况
        self.category_whitelist_patterns = [
            '病理',  # 病理检查可能被错误分类
            '冰冻',  # 冰冻切片
            '切片',  # 切片检查
        ]

        # 3. 动态阈值：根据实体类型设定不同的匹配阈值
        self.dynamic_thresholds = {
            'MEDICATION': 0.65,  # 药品要求严格匹配
            'TEST': 0.55,        # 检查项目要求中等严格
            'PROCEDURE': 0.40,   # 操作类保持宽松
            'default': 0.30      # 其他类型默认阈值
        }

        # 实体类型到消费类别的映射
        self.entity_to_category_map = {
            'PROCEDURE': ['手术治疗', '治疗'],
            'TEST': ['检查', '化验'],
            'MEDICATION': ['西药', '中成药'],
            'DIAGNOSIS': [],  # 诊断通常不直接对应消费项目
            'ANATOMY': []  # 解剖部位通常不直接对应消费项目
        }

        # ========== 模块 B: 知识增强 - 同义词/关联词扩充 (v2.1/v2.2扩展) ==========
        # 临床俗称/简称 → 标准名称/关联词映射
        self.synonym_map = {
            # 影像检查
            "B超": ["彩色多普勒超声", "彩超", "超声检查", "B超"],
            "彩超": ["彩色多普勒超声", "超声检查", "B超"],
            "CT": ["计算机断层扫描", "CT扫描", "CT检查"],
            "MRI": ["磁共振", "核磁共振", "MRI检查"],
            "核磁": ["磁共振", "核磁共振", "MRI"],
            "拍片": ["X线", "DR", "放射检查", "X光"],
            "X光": ["X线", "DR", "放射检查"],
            "X线": ["X线", "DR", "放射检查"],

            # 手术/麻醉
            "全麻": ["全身麻醉", "气管插管", "全麻"],
            "局麻": ["局部麻醉", "局麻"],
            "切开": ["手术", "切开术"],
            "缝合": ["缝合术", "缝针"],

            # ========== v2.2 新增: 手术室专用词汇 ==========
            # 手术器械/设备
            "超声刀": ["超声高频外科集成系统", "高频电刀", "超声刀"],
            "电刀": ["高频电刀", "超声刀", "电刀"],
            "监护": ["心电监测", "麻醉中监测", "术中监护", "监护"],
            "吸引": ["负压吸引", "术中吸引"],

            # 插管/导管
            "插管": ["气管插管", "导管", "插管"],
            "气管插管": ["神经监护气管插管", "气管插管", "全身麻醉"],
            "导管": ["引流管", "胃管", "尿管", "导管"],

            # 病理检查（细化）
            "病理": ["冰冻切片", "石蜡切片", "免疫组化", "小标本", "病理检查"],
            "冰冻": ["冰冻切片", "术中快速冰冻", "病理"],
            "石蜡": ["石蜡切片", "病理"],
            "免疫组化": ["免疫组化", "病理"],
            "小标本": ["小标本", "病理"],

            # 麻醉（细化）
            "麻醉": ["全身麻醉", "神经阻滞", "局部麻醉", "麻醉"],
            "阻滞": ["神经阻滞", "局部麻醉"],

            # 操作/耗材（动作 → 耗材/药物）
            "止血": ["止血纱布", "血凝酶", "凝血", "止血"],
            "置管": ["胃管", "尿管", "引流管", "导管"],
            "挂水": ["静脉输液", "注射", "输液"],
            "打针": ["注射", "肌肉注射", "皮下注射"],
            "输液": ["静脉输液", "注射液", "输液"],

            # 缝合/拆线
            "拆线": ["换药", "拆线"],
            "换药": ["换药", "拆线"],

            # 检验
            "验血": ["血液检测", "血液分析", "测定"],
            "抽血": ["血液检测", "采血", "静脉采血"],
            "血常规": ["血液分析", "血常规", "血细胞分析"],
            "尿常规": ["尿液分析", "尿常规", "尿液检查"],
            "大便": ["粪便", "大便常规", "粪便检查"],

            # 病理检查（保留原有）
            "切片": ["病理切片", "组织切片", "冰冻切片"],
            "活检": ["活体组织检查", "穿刺活检", "病理"],

            # 内镜/穿刺
            "胃镜": ["胃镜检查", "上消化道内镜", "内镜"],
            "肠镜": ["肠镜检查", "结肠镜", "内镜"],
            "穿刺": ["穿刺术", "穿刺活检"],

            # 心电/超声
            "心电图": ["心电图检查", "ECG", "心电"],
            "超声": ["超声检查", "彩色多普勒", "B超"],
        }

        # ========== v1.4 规则兜底 (Rule-based Rescue) - 保留并合并到同义词映射 ==========
        # 核心检查关键词映射表（实体关键词 → 消费项目关键词）
        # v2.1: 与同义词映射合并，统一管理
        self.rescue_rules = {
            'B超': ['超声', '彩超', 'B超'],
            'CT': ['CT', 'ct'],
            '病理': ['病理', '切片', '活检', '冰冻'],
            '切片': ['病理', '切片', '活检', '冰冻'],
            '冷冻': ['冰冻', '切片', '病理'],
            '穿刺': ['穿刺'],
            'MRI': ['MRI', '磁共振', 'mri'],
            'X光': ['X线', 'X光', 'DR'],
            'X线': ['X线', 'X光', 'DR'],
            '心电图': ['心电图', 'ECG'],
            '内镜': ['内镜', '镜检', '胃镜', '肠镜'],
            '血常规': ['血常规', '血液分析'],
            '尿常规': ['尿常规', '尿液分析'],
            '超声': ['超声', '彩超', 'B超'],
        }

        # ========== 模块 D: 时间去重 - 高频项目白名单 (v2.1) ==========
        # 对于这些高频项目，只链接到第一次出现（避免时间轴重复链接）
        self.time_insensitive_items = [
            '一级护理', '二级护理', '三级护理',
            '护理费', '诊疗费', '床位费',
            '监护费', '吸氧', '雾化'
        ]

        # 预计算的消费项目embeddings缓存
        self.consumption_embeddings = {}

        # v2.1 新增：时间去重追踪器（记录已链接的高频项目）
        self.deduplication_tracker = {}  # {item_name: first_fee_index}

        # ========== v2.2 新增: 消费套餐 (Consumption Bundles) 配置 ==========

        # 1. 套餐类别定义
        self.bundle_categories = {
            'surgery': '手术套餐',
            'lab': '检查套餐',
            'treatment': '治疗套餐'
        }

        # 2. 手术套餐排除项（不应包含在手术套餐中的日常费用）
        self.surgery_bundle_exclusions = [
            '床位费', '护理费', '诊疗费', '饮食',
            '口服', '常规药', '维生素', '补液',
            '雾化', '吸氧', '输血'  # 常规治疗，非手术专属
        ]

        # 3. 手术套餐核心关键词（用于识别手术主体）
        self.surgery_keywords = [
            '手术', '切除', '根治', '修复', '置换', '成形',
            '缝合', '切开', '探查', '术'
        ]

        # 4. 情境宽容 (Contextual Leniency) - 手术室豁免词汇
        # 这些词汇在手术记录/麻醉记录中应被复活（不过滤）
        self.surgical_context_exemptions = [
            '切开', '缝合', '探查', '止血', '分离', '显露',
            '游离', '保护', '置入', '引流', '吸引',
            '消毒', '铺巾', '穿刺点', '入路'
        ]

        # 5. 文书类型识别关键词
        self.note_type_keywords = {
            'surgery': ['手术记录', '手术', '术中'],
            'anesthesia': ['麻醉记录', '麻醉', '麻醉单'],
            'lab': ['检查报告', '化验单', '检验'],
            'pathology': ['病理', '冰冻', '快速']
        }

        # v2.2 新增：套餐追踪器
        self.consumption_bundles = []  # 存储所有生成的套餐
        self.bundle_counter = 0  # 套餐ID计数器

        # ========== v2.5 混合匹配引擎: 静态知识库 ==========

        # A. 噪音过滤 (Significance Filter) - 精简版
        self.STOP_PATTERNS = [
            r'饮水', r'进食', r'睡眠', r'痰', r'咳嗽', r'疼痛', r'恶心',
            r'宣教', r'沟通', r'家属', r'生命体征', r'体温', r'脉搏', r'呼吸', r'血压',
            r'查体合作', r'神志清醒', r'签字', r'签名'
        ]

        # B. 动作→实物 硬映射 (Hard Routing Map) - v2.5核心特性
        self.SURGERY_ACTION_MAP = {
            "切开": ["高频电刀", "手术刀", "刀头"],
            "分离": ["超声高频", "超声刀", "高频电刀"],
            "止血": ["止血纱布", "血凝酶", "超声刀", "凝血"],
            "缝合": ["缝合线", "吻合器", "外科敷料", "可吸收"],
            "探查": ["神经监测", "探针"],
            "监护": ["心电监测", "麻醉中监测"],
            "插管": ["气管插管", "导管"],
            "超声刀": ["超声高频", "超声刀头"]
        }

        # C. 同义词扩充 (Synonym Expansion)
        self.SYNONYM_MAP = {
            "B超": ["彩色多普勒超声", "彩超"],
            "CT": ["计算机断层扫描"],
            "全麻": ["全身麻醉"],
            "挂水": ["静脉输液"]
        }

        logger.info("医学语义匹配引擎初始化完成 (v2.5 - 混合匹配引擎 + Bundle + Graph Routing)")
    
    def precompute_consumption_embeddings(self, consumption_df: pd.DataFrame) -> None:
        """
        预计算所有消费项目的语义向量
        
        Args:
            consumption_df: 消费项目DataFrame（包含'消费项目'列）
        """
        logger.info(f"开始预计算 {len(consumption_df)} 个消费项目的语义向量...")
        
        for idx, row in consumption_df.iterrows():
            # 兼容不同数据源的字段名：'项目名称'(J66252) 或 '消费项目'(K03341)
            item_name = str(row.get('项目名称', row.get('消费项目', '')))
            if item_name and item_name not in self.consumption_embeddings:
                embedding = self.embedder.encode(item_name)
                self.consumption_embeddings[item_name] = embedding
        
        logger.info(f"预计算完成，缓存了 {len(self.consumption_embeddings)} 个消费项目向量")

    def _is_stoplist_entity(
        self,
        entity_text: str,
        entity_type: str = None,
        note_context: Dict[str, Any] = None
    ) -> bool:
        """
        检查实体是否在黑名单中（临床噪音） - v2.2情境宽容增强

        Args:
            entity_text: 实体文本
            entity_type: 实体类型（药物类型豁免）
            note_context: 文书上下文信息 (v2.2新增，包含 note_type, subtitle 等)

        Returns:
            True: 应该过滤掉
            False: 可以匹配
        """
        # v3.0修复: 确保entity_text是字符串类型
        if not isinstance(entity_text, str):
            entity_text = str(entity_text) if entity_text is not None else ''

        # 空字符串直接过滤
        if not entity_text.strip():
            return True

        # v2.1: 药物类型（MEDICATION）豁免某些过滤规则
        if entity_type == 'MEDICATION':
            # 药物允许包含"止血"、"引流"等词（如"止血药"）
            return False

        # ========== v3.0增强: 手术场景PROCEDURE类型完全豁免 ==========
        if note_context:
            subtitle = note_context.get('subtitle', '')
            is_surgical_context = self._detect_surgical_context(subtitle)

            if is_surgical_context and entity_type == 'PROCEDURE':
                # 手术记录中的PROCEDURE类型实体（动作词）完全豁免黑名单检查
                logger.debug(
                    f"✅ [v3.0] 手术场景PROCEDURE豁免: '{entity_text}' (文书: {subtitle})"
                )
                return False

        # ========== v2.2: 情境宽容 (Contextual Leniency) - 手术室豁免权 ==========
        if note_context:
            # 检测文书类型
            subtitle = note_context.get('subtitle', '')
            is_surgical_context = self._detect_surgical_context(subtitle)

            if is_surgical_context:
                # 在手术/麻醉记录中，检查实体是否在豁免列表中
                for exemption_word in self.surgical_context_exemptions:
                    if exemption_word in entity_text:
                        logger.debug(
                            f"✅ 手术室豁免: '{entity_text}' 含'{exemption_word}' "
                            f"(文书: {subtitle})"
                        )
                        return False  # 不过滤，允许匹配

        # v2.5: 优先使用STOP_PATTERNS（更精简），否则回退到stoplist_patterns
        patterns_to_check = self.STOP_PATTERNS if hasattr(self, 'STOP_PATTERNS') else self.stoplist_patterns

        for pattern in patterns_to_check:
            if re.search(pattern, entity_text):
                logger.debug(f"🚫 [v2.5] 黑名单过滤: '{entity_text}' (匹配模式: {pattern})")
                return True
        return False

    def _detect_surgical_context(self, subtitle: str) -> bool:
        """
        检测文书是否为手术/麻醉相关上下文 (v2.2)

        Args:
            subtitle: 文书标题/类型

        Returns:
            True: 手术/麻醉上下文
            False: 其他类型
        """
        surgical_keywords = (
            self.note_type_keywords.get('surgery', []) +
            self.note_type_keywords.get('anesthesia', [])
        )

        for keyword in surgical_keywords:
            if keyword in subtitle:
                return True
        return False

    def _expand_entity_with_synonyms(self, entity_text: str) -> List[str]:
        """
        模块 B: 使用同义词映射扩充实体搜索词 (v2.1)

        Args:
            entity_text: 原始实体文本

        Returns:
            扩充后的搜索词列表（包含原词 + 同义词）
        """
        expanded_terms = [entity_text]  # 始终包含原词

        # 检查同义词映射表
        for key, synonyms in self.synonym_map.items():
            if key in entity_text:
                # 找到匹配的关键词，添加所有同义词
                expanded_terms.extend(synonyms)
                logger.debug(
                    f"🔍 知识增强: 实体'{entity_text}'含'{key}' → 扩充搜索词: {synonyms}"
                )
                break  # 只匹配第一个规则（避免过度扩充）

        # 去重并保持顺序
        seen = set()
        unique_terms = []
        for term in expanded_terms:
            if term not in seen:
                seen.add(term)
                unique_terms.append(term)

        return unique_terms

    def _expand_entity_with_graph(
        self,
        entity_text: str,
        entity_type: str
    ) -> List[Dict[str, Any]]:
        """
        模块 B+ (v3.0新增): 使用知识图谱扩充实体搜索词 - GraphRAG核心方法

        通过图谱关系游走，获取实体的相关概念:
        - CONCEPT (动作) → MATERIAL (器械/耗材) via USUALLY_USES
        - CONCEPT (动作) → DRUG (药物) via USUALLY_USES
        - PROCEDURE (手术) → MATERIAL/DRUG/EXAM via REQUIRES/USUALLY_USES

        Args:
            entity_text: 原始实体文本 (如 "切开", "止血", "甲状腺癌根治术")
            entity_type: 实体类型 (如 "PROCEDURE", "CONCEPT")

        Returns:
            图谱扩展词列表，每项包含:
            {
                'name': str,          # 扩展词名称
                'label': NodeLabel,   # 节点标签
                'distance': int,      # 图谱距离
                'path': List[str],    # 图谱路径
                'rel_type': str,      # 关系类型
                'props': dict         # 节点属性
            }

        Example:
            >>> # 输入: "止血" (CONCEPT)
            >>> # 输出: [
            ...     {'name': '高频电刀', 'label': MATERIAL, 'rel_type': 'USUALLY_USES'},
            ...     {'name': '止血纱布', 'label': MATERIAL, 'rel_type': 'USUALLY_USES'},
            ...     {'name': '血凝酶', 'label': DRUG, 'rel_type': 'USUALLY_USES'}
            ... ]
        """
        if not self.graph_manager:
            return []

        # 导入NodeLabel和RelType
        try:
            from core.knowledge_graph import NodeLabel, RelType
        except ImportError:
            logger.warning("⚠️  无法导入knowledge_graph模块，跳过图谱扩展")
            return []

        # 根据实体类型确定图游走策略
        if entity_type == "PROCEDURE":
            # 手术/操作: 查找所有必需和常用的资源
            relation_types = [RelType.REQUIRES, RelType.USUALLY_USES]
            target_labels = [NodeLabel.MATERIAL, NodeLabel.DRUG, NodeLabel.EXAM, NodeLabel.CONCEPT]
            max_hops = 2  # 允许2-hop (手术 -> 麻醉 -> 药物)
        elif entity_type == "CONCEPT":
            # 抽象概念(如"切开", "止血"): 查找工具和药物
            relation_types = [RelType.USUALLY_USES]
            target_labels = [NodeLabel.MATERIAL, NodeLabel.DRUG]
            max_hops = 1  # 1-hop (概念 -> 工具/药物)
        elif entity_type == "TEST":
            # 检查: 查找同义词和关联检查
            relation_types = [RelType.IS_SYNONYM]
            target_labels = [NodeLabel.EXAM]
            max_hops = 1
        else:
            # 其他类型: 只查找同义词
            relation_types = [RelType.IS_SYNONYM]
            target_labels = None  # 不限制目标类型
            max_hops = 1

        # 调用图谱管理器进行图游走
        related_concepts = self.graph_manager.get_related_concepts(
            entity_text,
            relation_types=relation_types,
            target_labels=target_labels,
            max_hops=max_hops,
            include_synonyms=True
        )

        if related_concepts:
            logger.debug(
                f"🌐 GraphRAG扩展: '{entity_text}' [{entity_type}] → "
                f"{len(related_concepts)} 个相关概念"
            )
            for concept in related_concepts[:5]:  # 只打印前5个
                logger.debug(
                    f"   - {concept['name']} [{concept['label'].value}] "
                    f"via {concept['rel_type']} (距离: {concept['distance']})"
                )

        return related_concepts

    def _check_rescue_rule(self, entity_text: str, consumption_item: str) -> bool:
        """
        检查实体和消费项目是否满足规则兜底条件 (v1.4)

        如果实体包含核心检查关键词，且消费项目也包含对应关键词，
        则强制视为有效匹配（即使Rerank分数较低）

        Args:
            entity_text: 实体文本
            consumption_item: 消费项目名称

        Returns:
            True: 满足规则兜底条件，应该保留
            False: 不满足规则条件
        """
        for entity_keyword, item_keywords in self.rescue_rules.items():
            # 检查实体是否包含关键词
            if entity_keyword in entity_text:
                # 检查消费项目是否包含对应的任一关键词
                for item_keyword in item_keywords:
                    if item_keyword in consumption_item:
                        logger.debug(
                            f"🔧 规则兜底触发: 实体'{entity_text}'含'{entity_keyword}' "
                            f"→ 消费项目'{consumption_item}'含'{item_keyword}'"
                        )
                        return True
        return False

    def _check_category_constraint(self, entity_type: str, item_category: str, item_name: str = "") -> bool:
        """
        检查实体类型和消费类别是否满足硬约束 (v1.4: 增加白名单机制)

        Args:
            entity_type: 实体类型 (MEDICATION, TEST, PROCEDURE)
            item_category: 消费项目类别
            item_name: 消费项目名称 (v1.4新增，用于白名单检查)

        Returns:
            True: 类别兼容，可以匹配
            False: 类别不兼容，应该跳过
        """
        # 如果实体类型没有硬约束，直接通过
        if entity_type not in self.category_constraints:
            return True

        required_keywords = self.category_constraints[entity_type]

        # 如果没有设置关键词（如PROCEDURE），直接通过
        if not required_keywords:
            return True

        # 检查消费类别是否包含任一必需关键词
        for keyword in required_keywords:
            if keyword in item_category:
                return True

        # v1.4: 类别不匹配，但检查白名单（针对错误分类的项目）
        if item_name and hasattr(self, 'category_whitelist_patterns'):
            for pattern in self.category_whitelist_patterns:
                if pattern in item_name:
                    logger.debug(
                        f"✅ 类别白名单通过: 项目'{item_name}'含'{pattern}' "
                        f"(虽然类别'{item_category}'不匹配)"
                    )
                    return True

        # 所有关键词都不匹配，类别不兼容
        logger.debug(
            f"❌ 类别约束失败: {entity_type} 实体不能匹配 '{item_category}' 类别 "
            f"(需要包含: {required_keywords})"
        )
        return False

    def _get_dynamic_threshold(self, entity_type: str) -> float:
        """
        根据实体类型获取动态阈值

        Args:
            entity_type: 实体类型

        Returns:
            该类型的匹配阈值
        """
        return self.dynamic_thresholds.get(entity_type, self.dynamic_thresholds['default'])

    # ========== v2.5 混合匹配引擎: 四级流水线辅助方法 ==========

    def _apply_v2_5_hard_routing(
        self,
        entity_text: str,
        entity_type: str,
        consumption_df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """
        v4.0 Level 3: 图谱驱动硬路由 (Graph-Driven Hard Routing)

        核心逻辑：如果实体是"动作"（如"切开"），查询知识图谱找到对应"实物"（如"电刀"），
        直接在消费列表中锁定该实物，跳过所有向量计算。

        这是解决 "切开!=心电图" 问题的唯一方案。

        Args:
            entity_text: 实体文本（如 "切开", "缝合", "止血"）
            entity_type: 实体类型
            consumption_df: 消费项目DataFrame

        Returns:
            硬路由匹配结果列表
        """
        hard_matches = []

        # ========== v4.0: 基于知识图谱的硬路由 ==========
        if self.graph_manager:
            # 查询图谱: 获取该实体通过 USUALLY_USES 关系连接的所有实物
            try:
                # 导入RelType和NodeLabel (如果还没有)
                from gnosis.knowledge_graph import RelType, NodeLabel

                related_materials = self.graph_manager.get_related_concepts(
                    entity_text,
                    relation_types=[RelType.USUALLY_USES],  # 仅查询"常用工具"关系
                    target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],  # 只要材料和药物
                    max_hops=1,  # 只查1跳邻居
                    include_synonyms=True  # 包含同义词
                )

                if related_materials:
                    logger.info(f"🌐 [v4.0] 图谱硬路由: '{entity_text}' → {len(related_materials)} 个相关实物")

                    # 在消费列表中查找这些实物
                    for material in related_materials:
                        material_name = material['name']
                        material_weight = material.get('props', {}).get('weight', 0.9)

                        for fee_idx, (_, row) in enumerate(consumption_df.iterrows()):
                            item_name = str(row.get('项目名称', row.get('消费项目', '')))

                            if material_name in item_name:
                                hard_matches.append({
                                    'consumption_item': item_name,
                                    'match_score': 0.90 + material_weight * 0.05,  # 图谱权重影响分数
                                    'match_type': 'graph_hard_routing',
                                    'fee_index': fee_idx,
                                    'consumption_data': {
                                        'item_name': item_name,
                                        'amount': float(row.get('金额', row.get('项目金额', 0))),
                                        'category': row.get('类别', row.get('项目类别', ''))
                                    },
                                    'graph_path': material.get('path', []),
                                    'graph_distance': material.get('distance', 1),
                                    'graph_relation': material.get('rel_type', 'USUALLY_USES'),
                                    'hard_mapped_from': entity_text,
                                    'hard_mapped_item': material_name
                                })
                                logger.info(f"✅ [v4.0] 图谱硬路由匹配: {entity_text} → {material_name} → {item_name}")

                    if hard_matches:
                        return hard_matches  # 图谱硬路由成功，直接返回

            except Exception as e:
                logger.warning(f"⚠️ [v4.0] 图谱硬路由失败: {e}，降级到规则硬路由")

        # ========== v2.5: 降级到规则硬路由 (如果图谱不可用或未匹配) ==========
        # 只对PROCEDURE类型实体应用硬路由
        if entity_type != 'PROCEDURE':
            return hard_matches

        # 检查是否在SURGERY_ACTION_MAP中
        if not hasattr(self, 'SURGERY_ACTION_MAP'):
            return hard_matches

        mapped_items = []
        for action, item_list in self.SURGERY_ACTION_MAP.items():
            if action in entity_text:
                mapped_items.extend(item_list)
                logger.info(f"🎯 [v2.5] 规则硬路由: '{entity_text}' 含 '{action}' → {item_list}")
                break  # 只匹配第一个规则

        if not mapped_items:
            return hard_matches

        # 在consumption_df中查找映射项
        for fee_idx, (_, row) in enumerate(consumption_df.iterrows()):
            item_name = str(row.get('项目名称', row.get('消费项目', '')))

            for mapped_item in mapped_items:
                if mapped_item in item_name:
                    hard_matches.append({
                        'consumption_item': item_name,
                        'match_score': 0.95,  # 硬路由高分
                        'match_type': 'rule_hard_routing',  # v4.0: 区分规则硬路由
                        'fee_index': fee_idx,
                        'consumption_data': {
                            'item_name': item_name,
                            'amount': float(row.get('金额', row.get('项目金额', 0))),
                            'category': row.get('类别', row.get('项目类别', ''))
                        },
                        'hard_mapped_from': entity_text,
                        'hard_mapped_item': mapped_item
                    })
                    logger.debug(f"✅ 规则硬路由匹配: {entity_text} → {mapped_item} → {item_name}")

        return hard_matches

    def _expand_query_v2_5(
        self,
        entity_text: str,
        entity_type: str
    ) -> List[str]:
        """
        v2.5 Level 2: 查询扩展 (Query Expansion)

        整合同义词扩展（SYNONYM_MAP）和GraphRAG扩展

        Args:
            entity_text: 原始实体文本
            entity_type: 实体类型

        Returns:
            扩展查询词列表
        """
        expanded_terms = [entity_text]  # 始终包含原词

        # 同义词扩展（SYNONYM_MAP）
        if hasattr(self, 'SYNONYM_MAP'):
            for key, synonyms in self.SYNONYM_MAP.items():
                if key in entity_text:
                    expanded_terms.extend(synonyms)
                    logger.debug(f"🔍 [v2.5] 同义词扩展: '{entity_text}' 含 '{key}' → {synonyms}")
                    break

        # 去重
        return list(dict.fromkeys(expanded_terms))

    def _apply_block_disambiguation(
        self,
        entity_text: str,
        entity_type: str,
        candidates: List[Dict[str, Any]],
        consumption_df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """
        模块 C: 块内消歧 (Block-Internal Disambiguation) - v2.1

        处理相同时间戳的多个候选项，通过类别过滤和相似度排序进行消歧

        Args:
            entity_text: 实体文本
            entity_type: 实体类型
            candidates: 候选匹配项列表
            consumption_df: 消费项目DataFrame

        Returns:
            消歧后的候选项列表
        """
        if not candidates:
            return candidates

        # 按时间戳分组
        time_groups = defaultdict(list)
        for candidate in candidates:
            fee_idx = candidate['fee_index']
            row = consumption_df.iloc[fee_idx]
            # 兼容多种时间字段名
            event_time = row.get('event_time', row.get('费用发生时间', row.get('时间', '')))
            time_groups[event_time].append(candidate)

        disambiguated = []

        for event_time, group in time_groups.items():
            if len(group) == 1:
                # 只有一个候选项，直接保留
                disambiguated.extend(group)
                continue

            # 多个候选项，需要消歧
            logger.debug(
                f"⚖️  块内消歧: 实体'{entity_text}'在时间'{event_time}'有{len(group)}个候选项"
            )

            # 策略1: 类别过滤
            category_filtered = []
            for candidate in group:
                fee_idx = candidate['fee_index']
                row = consumption_df.iloc[fee_idx]
                item_category = str(row.get('项目类别', row.get('类别', '')))

                # 检查类别兼容性
                if self._check_category_constraint(entity_type, item_category):
                    category_filtered.append(candidate)

            # 如果类别过滤后还有多个，选择分数最高的
            if category_filtered:
                best_candidate = max(category_filtered, key=lambda x: x.get('match_score', 0))
                disambiguated.append(best_candidate)
                logger.debug(
                    f"   ✅ 消歧成功: 选择'{best_candidate['consumption_item']}' "
                    f"(分数: {best_candidate.get('match_score', 0):.3f})"
                )
            else:
                # 类别过滤失败，选择原始分数最高的
                best_candidate = max(group, key=lambda x: x.get('match_score', 0))
                disambiguated.append(best_candidate)
                logger.debug(
                    f"   ⚠️  类别过滤无结果，使用分数最高项: '{best_candidate['consumption_item']}'"
                )

        return disambiguated

    def _apply_time_deduplication(
        self,
        candidate: Dict[str, Any],
        consumption_df: pd.DataFrame
    ) -> Optional[Dict[str, Any]]:
        """
        模块 D: 时间去重 (Time-Insensitive Deduplication) - v2.1

        对于高频重复项目（如护理费），只链接到第一次出现

        Args:
            candidate: 单个候选匹配项
            consumption_df: 消费项目DataFrame

        Returns:
            如果应该保留，返回候选项（可能修改fee_index）；否则返回None
        """
        item_name = candidate['consumption_item']

        # 检查是否为高频项目
        is_high_freq = any(pattern in item_name for pattern in self.time_insensitive_items)

        if not is_high_freq:
            # 非高频项目，直接返回
            return candidate

        # 高频项目，检查是否已经链接过
        if item_name in self.deduplication_tracker:
            # 已经链接过，返回第一次出现的索引
            first_index = self.deduplication_tracker[item_name]
            logger.debug(
                f"♻️  时间去重: '{item_name}' 已链接到 #{first_index}，跳过当前候选 #{candidate['fee_index']}"
            )
            # 更新候选项的索引为第一次出现的索引
            candidate['fee_index'] = first_index
            candidate['match_type'] = f"{candidate.get('match_type', 'semantic')}_deduplicated"
            return candidate
        else:
            # 第一次遇到，记录索引
            self.deduplication_tracker[item_name] = candidate['fee_index']
            logger.debug(
                f"♻️  时间去重: '{item_name}' 首次链接到 #{candidate['fee_index']}"
            )
            return candidate

    def match_entity_to_consumption(
        self,
        entity: Dict[str, Any],
        consumption_df: pd.DataFrame,
        top_k: int = 5,
        note_context: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        将单个实体匹配到消费项目 (v2.5 - 四级流水线混合匹配引擎)

        v2.5 四级流水线:
        Level 1: 噪音过滤 (Significance Filter) - 使用STOP_PATTERNS拦截
        Level 2: 查询扩展 (Query Expansion) - SYNONYM_MAP + GraphRAG
        Level 3: 硬路由 (Hard Routing) - SURGERY_ACTION_MAP直接映射
        Level 4: 软匹配 (Soft Matching) - PubMedBERT + BGE Reranker

        Args:
            entity: 医学实体字典，包含'text', 'type', 'embedding'
            consumption_df: 消费项目DataFrame
            top_k: 返回前k个最佳匹配
            note_context: 文书上下文信息 (v2.2新增，包含 subtitle, note_id 等)

        Returns:
            匹配结果列表，每个包含:
            {
                'consumption_item': str,
                'match_score': float,
                'match_type': str,  # 'exact', 'semantic', 'hard_routing', 'graph_expanded', etc.
                'consumption_data': dict,
                'graph_path': list (可选, v3.0新增)
            }
        """
        entity_text = entity['text']
        entity_type = entity['type']
        entity_embedding = entity['embedding']

        # ========== Level 1: 噪音过滤 (Significance Filter) ==========
        if self._is_stoplist_entity(entity_text, entity_type, note_context):
            return []  # 临床噪音实体，直接返回空匹配

        # ========== Level 2: 查询扩展 (Query Expansion) ==========
        # 2A: 同义词扩展 (SYNONYM_MAP)
        expanded_terms = self._expand_query_v2_5(entity_text, entity_type)
        logger.debug(f"🔍 [v2.5-L2] 同义词扩展: {entity_text} → {expanded_terms}")

        # 2B: GraphRAG查询扩展 (v3.0 保留)
        graph_expanded_terms = []
        if self.graph_manager:
            graph_expanded_terms = self._expand_entity_with_graph(entity_text, entity_type)
            if graph_expanded_terms:
                logger.info(f"🌐 [v2.5-L2] 图谱扩展: {entity_text} → {[t['name'] for t in graph_expanded_terms]}")

        matches = []

        # ========== Level 3: 硬路由 (Hard Routing) - v2.5核心创新 ==========
        hard_matches = self._apply_v2_5_hard_routing(entity_text, entity_type, consumption_df)
        if hard_matches:
            matches.extend(hard_matches)
            logger.info(f"🎯 [v2.5-L3] 硬路由匹配成功: {entity_text} → {len(hard_matches)} 个耗材")

        # ========== Level 4: 软匹配 (Soft Matching) ==========
        # 4A: 精确匹配（对所有扩充词进行匹配）
        for search_term in expanded_terms:
            exact_matches = self._exact_match(search_term, consumption_df)
            matches.extend(exact_matches)

        # 4B: 图谱扩展词精确匹配 (v3.0保留)
        for graph_term_info in graph_expanded_terms:
            graph_term = graph_term_info['name']
            graph_exact_matches = self._exact_match(graph_term, consumption_df)
            # 标记为图谱扩展匹配
            for match in graph_exact_matches:
                match['match_type'] = f"graph_exact ({graph_term_info['rel_type']})"
                match['graph_path'] = graph_term_info.get('path', [])
                match['graph_distance'] = graph_term_info.get('distance', 0)
            matches.extend(graph_exact_matches)

        # 4C: 语义匹配（使用原始实体）
        if len(matches) < top_k:
            semantic_matches = self._semantic_match(
                entity_text,
                entity_type,
                entity_embedding,
                consumption_df,
                top_k=top_k * 2  # 多取一些候选
            )
            matches.extend(semantic_matches)

        # 4D: 图谱扩展词语义匹配 (v3.0保留)
        if self.graph_manager and len(matches) < top_k * 2:
            for graph_term_info in graph_expanded_terms:
                graph_term = graph_term_info['name']
                # 对图谱扩展词进行向量化
                graph_embedding = self.embedder.encode([graph_term])[0]
                graph_semantic_matches = self._semantic_match(
                    graph_term,
                    entity_type,
                    graph_embedding,
                    consumption_df,
                    top_k=top_k
                )
                # 标记为图谱扩展语义匹配
                for match in graph_semantic_matches:
                    original_type = match['match_type']
                    match['match_type'] = f"graph_semantic_{original_type} ({graph_term_info['rel_type']})"
                    match['graph_path'] = graph_term_info.get('path', [])
                    match['graph_distance'] = graph_term_info.get('distance', 0)
                    # 图谱扩展匹配略降权（距离越远，权重越低）
                    distance_penalty = 0.05 * graph_term_info.get('distance', 1)
                    match['match_score'] = max(0, match['match_score'] - distance_penalty)
                matches.extend(graph_semantic_matches)

        # 去重并排序
        matches = self._deduplicate_and_rank(matches, top_k)

        # ========== 模块 C: 块内消歧 (v2.1) ==========
        matches = self._apply_block_disambiguation(
            entity_text,
            entity_type,
            matches,
            consumption_df
        )

        # ========== 模块 D: 时间去重 (v2.1) ==========
        deduplicated_matches = []
        for match in matches:
            deduplicated_match = self._apply_time_deduplication(match, consumption_df)
            if deduplicated_match:
                deduplicated_matches.append(deduplicated_match)

        return deduplicated_matches
    
    def _exact_match(
        self,
        entity_text: str,
        consumption_df: pd.DataFrame
    ) -> List[Dict[str, Any]]:
        """
        精确匹配策略 (v2.1支持同义词扩充)

        匹配规则:
        1. 实体名称完全等于消费项目名称
        2. 实体名称包含于消费项目名称
        3. 消费项目名称包含实体名称（部分匹配）
        """
        exact_matches = []

        # 使用enumerate确保fee_index是0-based位置索引，而不是DataFrame的index
        for fee_idx, (_, row) in enumerate(consumption_df.iterrows()):
            # 兼容不同数据源的字段名：'项目名称'(J66252) 或 '消费项目'(K03341)
            item_name = str(row.get('项目名称', row.get('消费项目', '')))

            # 完全匹配
            if entity_text == item_name:
                exact_matches.append({
                    'consumption_item': item_name,
                    'match_score': 1.0,
                    'match_type': 'exact_full',
                    'consumption_data': row.to_dict(),
                    'fee_index': fee_idx  # 使用enumerate的位置索引
                })
            # 实体包含于消费项目
            elif entity_text in item_name:
                score = len(entity_text) / len(item_name)  # 根据占比计算分数
                exact_matches.append({
                    'consumption_item': item_name,
                    'match_score': min(score + 0.5, 0.99),  # 最高0.99
                    'match_type': 'exact_contains',
                    'consumption_data': row.to_dict(),
                    'fee_index': fee_idx  # 使用enumerate的位置索引
                })
            # 消费项目包含于实体（较少见）
            elif item_name in entity_text:
                score = len(item_name) / len(entity_text)
                exact_matches.append({
                    'consumption_item': item_name,
                    'match_score': min(score + 0.4, 0.95),
                    'match_type': 'exact_partial',
                    'consumption_data': row.to_dict(),
                    'fee_index': fee_idx  # 使用enumerate的位置索引
                })

        return exact_matches
    
    def _semantic_match(
        self,
        entity_text: str,
        entity_type: str,
        entity_embedding: np.ndarray,
        consumption_df: pd.DataFrame,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        两阶段语义匹配策略 v1.3

        阶段1 (粗筛 - Recall): PubMedBERT Bi-Encoder 向量检索
        阶段2 (精判 - Precision): BGE Cross-Encoder Reranker 打分
        """

        # ========== 阶段1: 粗筛 (Bi-Encoder) ==========
        recall_candidates = []

        # 使用enumerate确保fee_index是0-based位置索引，而不是DataFrame的index
        for fee_idx, (_, row) in enumerate(consumption_df.iterrows()):
            # 兼容不同数据源的字段名：'项目名称'(J66252) 或 '消费项目'(K03341)
            item_name = str(row.get('项目名称', row.get('消费项目', '')))
            # 兼容不同数据源的字段名：'项目类别'(J66252) 或 '类别'(K03341)
            item_category = str(row.get('项目类别', row.get('类别', '')))

            # ========== 优化2: 类别硬约束检查 (v1.4: 增加白名单) ==========
            if not self._check_category_constraint(entity_type, item_category, item_name):
                continue  # 类别不兼容，跳过此消费项目

            # 获取或计算消费项目的embedding
            if item_name in self.consumption_embeddings:
                item_embedding = self.consumption_embeddings[item_name]
            else:
                item_embedding = self.embedder.encode(item_name)
                self.consumption_embeddings[item_name] = item_embedding

            # 计算余弦相似度
            similarity = 1 - cosine(entity_embedding, item_embedding)

            # 类别增强: 如果实体类型匹配消费类别，加分
            category_match = False
            if entity_type in self.entity_to_category_map:
                expected_categories = self.entity_to_category_map[entity_type]
                if item_category in expected_categories:
                    similarity += self.category_boost
                    category_match = True

            # ========== 优化3: 动态阈值 ==========
            # 根据实体类型获取对应的阈值（MEDICATION更严格，PROCEDURE更宽松）
            threshold = self._get_dynamic_threshold(entity_type)

            # 粗筛阶段: 使用较低的阈值，保留更多候选项
            if similarity >= threshold * 0.7:  # 降低阈值以提高召回率
                match_type = 'semantic_category_enhanced' if category_match else 'semantic'
                recall_candidates.append({
                    'consumption_item': item_name,
                    'bi_encoder_score': similarity,  # Bi-Encoder分数
                    'match_type': match_type,
                    'consumption_data': row.to_dict(),
                    'fee_index': fee_idx,
                    'category_match': category_match
                })

        # 按Bi-Encoder分数排序，取top_k候选
        recall_candidates.sort(key=lambda x: x['bi_encoder_score'], reverse=True)
        recall_candidates = recall_candidates[:self.recall_top_k]

        logger.debug(
            f"粗筛完成: 实体 '{entity_text}' 召回 {len(recall_candidates)} 个候选项"
        )

        # ========== 阶段2: 精判 (Cross-Encoder Reranker) ==========
        if self.use_reranker and self.reranker and len(recall_candidates) > 0:
            precision_matches = self._rerank_candidates(
                entity_text,
                recall_candidates,
                top_k
            )
        else:
            # 如果没有启用Reranker，直接使用Bi-Encoder结果
            precision_matches = []
            for candidate in recall_candidates[:top_k]:
                precision_matches.append({
                    'consumption_item': candidate['consumption_item'],
                    'match_score': min(candidate['bi_encoder_score'], 0.99),
                    'match_type': candidate['match_type'],
                    'consumption_data': candidate['consumption_data'],
                    'fee_index': candidate['fee_index']
                })

        return precision_matches

    def _rerank_candidates(
        self,
        entity_text: str,
        candidates: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        使用 Cross-Encoder Reranker 对候选项进行精准打分

        Args:
            entity_text: 实体文本
            candidates: 粗筛候选项列表
            top_k: 返回前k个最佳匹配

        Returns:
            重排序后的匹配结果
        """
        # 构建 Cross-Encoder 输入对 (query, candidate)
        pairs = [
            (entity_text, candidate['consumption_item'])
            for candidate in candidates
        ]

        # 批量计算 Cross-Encoder 分数
        try:
            reranker_scores = self.reranker.predict(pairs)
        except Exception as e:
            logger.warning(f"⚠️  Reranker 打分失败: {e}，回退到 Bi-Encoder")
            # 回退到Bi-Encoder分数
            reranked_matches = []
            for candidate in candidates[:top_k]:
                reranked_matches.append({
                    'consumption_item': candidate['consumption_item'],
                    'match_score': min(candidate['bi_encoder_score'], 0.99),
                    'match_type': candidate['match_type'],
                    'consumption_data': candidate['consumption_data'],
                    'fee_index': candidate['fee_index']
                })
            return reranked_matches

        # 将Reranker分数附加到候选项
        for candidate, reranker_score in zip(candidates, reranker_scores):
            candidate['reranker_score'] = float(reranker_score)

        # 按Reranker分数排序
        candidates.sort(key=lambda x: x['reranker_score'], reverse=True)

        # 过滤低于阈值的候选项 + v1.4规则兜底
        reranked_matches = []
        rescued_count = 0  # 统计规则兜底救回的匹配数

        for candidate in candidates:
            # 标准阈值过滤
            passes_threshold = candidate['reranker_score'] >= self.reranker_threshold

            # v1.4 规则兜底: 即使分数低，但如果满足关键词规则，也强制保留
            passes_rescue = self._check_rescue_rule(
                entity_text,
                candidate['consumption_item']
            )

            if passes_threshold or passes_rescue:
                # 组合分数: 70% Reranker + 30% Bi-Encoder (保留原有语义信息)
                combined_score = (
                    0.7 * candidate['reranker_score'] +
                    0.3 * candidate['bi_encoder_score']
                )

                match_type = f"{candidate['match_type']}_reranked"
                if passes_rescue and not passes_threshold:
                    match_type = f"{candidate['match_type']}_rescued"  # 标记为规则救回
                    rescued_count += 1

                reranked_matches.append({
                    'consumption_item': candidate['consumption_item'],
                    'match_score': min(combined_score, 0.99),
                    'match_type': match_type,
                    'consumption_data': candidate['consumption_data'],
                    'fee_index': candidate['fee_index'],
                    'bi_encoder_score': candidate['bi_encoder_score'],
                    'reranker_score': candidate['reranker_score']
                })

        logger.debug(
            f"精判完成: '{entity_text}' 从 {len(candidates)} 个候选中筛选出 "
            f"{len(reranked_matches)} 个高质量匹配 (规则兜底救回: {rescued_count})"
        )

        return reranked_matches[:top_k]
    
    def _deduplicate_and_rank(
        self,
        matches: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        去重并排序匹配结果
        
        同一个消费项目只保留得分最高的匹配
        """
        # 按消费项目名称分组
        item_groups = defaultdict(list)
        for match in matches:
            item_name = match['consumption_item']
            item_groups[item_name].append(match)
        
        # 每组只保留得分最高的
        deduplicated = []
        for item_name, group in item_groups.items():
            best_match = max(group, key=lambda x: x['match_score'])
            deduplicated.append(best_match)
        
        # 按得分排序
        deduplicated.sort(key=lambda x: x['match_score'], reverse=True)
        
        return deduplicated[:top_k]
    
    def match_all_entities(
        self,
        entities: List[Dict[str, Any]],
        consumption_df: pd.DataFrame,
        top_k: int = 5
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        批量匹配所有实体到消费项目
        
        Args:
            entities: 实体列表
            consumption_df: 消费项目DataFrame
            top_k: 每个实体返回前k个最佳匹配
            
        Returns:
            实体到匹配结果的映射字典
        """
        logger.info(f"开始匹配 {len(entities)} 个实体到 {len(consumption_df)} 个消费项目...")
        
        # 预计算消费项目embeddings
        self.precompute_consumption_embeddings(consumption_df)
        
        entity_matches = {}
        
        for i, entity in enumerate(entities):
            entity_text = entity['text']
            
            # 跳过诊断和解剖部位（通常不对应消费项目）
            if entity['type'] in ['DIAGNOSIS', 'ANATOMY']:
                logger.debug(f"跳过 {entity['type']} 类型实体: {entity_text}")
                continue
            
            matches = self.match_entity_to_consumption(entity, consumption_df, top_k)
            
            if matches:
                entity_matches[entity_text] = matches
                logger.debug(
                    f"实体 '{entity_text}' 匹配到 {len(matches)} 个消费项目 "
                    f"(最高分: {matches[0]['match_score']:.2f})"
                )
            
            if (i + 1) % 10 == 0:
                logger.info(f"已处理 {i+1}/{len(entities)} 个实体...")
        
        logger.info(f"匹配完成，{len(entity_matches)}/{len(entities)} 个实体找到匹配")
        
        return entity_matches
    
    def build_bidirectional_links(
        self,
        entity_matches: Dict[str, List[Dict[str, Any]]],
        entities: List[Dict[str, Any]],
        consumption_df: pd.DataFrame
    ) -> Tuple[Dict[str, List[int]], Dict[int, List[str]]]:
        """
        构建双向链接索引
        
        Args:
            entity_matches: 实体匹配结果
            entities: 实体列表
            consumption_df: 消费项目DataFrame
            
        Returns:
            (forward_links, backward_links)
            forward_links: {实体文本: [消费项目索引列表]}
            backward_links: {消费项目索引: [实体文本列表]}
        """
        logger.info("构建双向链接索引...")
        
        forward_links = {}  # 实体 → 消费项目
        backward_links = defaultdict(list)  # 消费项目 → 实体
        
        # 创建实体文本→实体类型的映射（用于获取动态阈值）
        entity_type_map = {e['text']: e['type'] for e in entities}

        for entity_text, matches in entity_matches.items():
            # ✅ 修复"索引0黑洞"问题：优先非index 0，但不完全排除
            # 策略：
            # 1. 如果有非index 0的匹配且得分>=阈值，优先选择它们中最好的
            # 2. 如果所有非index 0匹配得分<阈值，但index 0得分>=阈值，则选择index 0
            # 3. 这样避免了"全部过滤导致0个匹配"的问题

            if not matches:
                continue

            # 分离index 0和其他匹配
            index_0_matches = [m for m in matches if m['fee_index'] == 0]
            other_matches = [m for m in matches if m['fee_index'] != 0]

            # ========== 优化3: 动态阈值（应用于双向链接） ==========
            entity_type = entity_type_map.get(entity_text, 'PROCEDURE')  # 默认PROCEDURE
            THRESHOLD = self._get_dynamic_threshold(entity_type)
            best_match = None
            best_index = None

            # 优先从非index 0中选择
            if other_matches:
                best_other = max(other_matches, key=lambda x: x['match_score'])
                if best_other['match_score'] >= THRESHOLD:
                    best_match = best_other
                    best_index = best_other['fee_index']

            # 如果非index 0没有合格的，再考虑index 0
            if best_match is None and index_0_matches:
                best_index_0 = max(index_0_matches, key=lambda x: x['match_score'])
                if best_index_0['match_score'] >= THRESHOLD:
                    best_match = best_index_0
                    best_index = 0

            # 如果找到了合格的匹配
            if best_match is not None:
                # Forward link: 只链接到最佳匹配
                forward_links[entity_text] = [best_index]

                # Backward link: 反向链接
                backward_links[best_index].append(entity_text)

                logger.debug(
                    f"✅ 实体 '{entity_text}' → 消费项目 #{best_index} "
                    f"('{best_match['consumption_item']}', 得分={best_match['match_score']:.3f})"
                )
            else:
                logger.debug(
                    f"❌ 实体 '{entity_text}' 所有匹配得分都过低（< {THRESHOLD}），跳过"
                )
        
        # 统计被过滤的实体数量（用于诊断）
        total_entities = len(entity_matches)
        filtered_by_index0_only = 0
        filtered_by_threshold = 0

        # 重新遍历统计（不影响结果）
        for entity_text, matches in entity_matches.items():
            if not matches:
                continue
            valid_matches = [m for m in matches if m['fee_index'] != 0]
            if not valid_matches:
                filtered_by_index0_only += 1
            elif entity_text not in forward_links:
                filtered_by_threshold += 1

        logger.info(
            f"双向链接构建完成: "
            f"{len(forward_links)} 个实体链接到消费项目, "
            f"{len(backward_links)} 个消费项目被实体引用"
        )
        logger.info(
            f"过滤统计: 总实体{total_entities}个, "
            f"只匹配index 0: {filtered_by_index0_only}个, "
            f"得分过低: {filtered_by_threshold}个, "
            f"成功链接: {len(forward_links)}个"
        )
        
        return forward_links, dict(backward_links)

    def _structure_bundles(
        self,
        forward_links: Dict[str, List[int]],
        consumption_df: pd.DataFrame,
        note_blocks: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        v2.2 消费套餐结构化 (Consumption Bundles)

        将扁平的消费链接转化为结构化套餐视图:
        - 手术套餐 (Surgery Bundle)
        - 检查套餐 (Lab Bundle)
        - 治疗套餐 (Treatment Bundle)

        Args:
            forward_links: 正向链接 {实体文本: [消费索引]}
            consumption_df: 消费项目DataFrame
            note_blocks: 文书块列表 (可选，用于获取文书类型上下文)

        Returns:
            {
                'bundles': [
                    {
                        'bundle_type': 'surgery',
                        'bundle_name': '手术套餐',
                        'total_amount': 9800.0,
                        'items': [
                            {'name': '甲状腺癌根治术', 'amount': 4232, 'category': '手术'},
                            {'name': '超声刀头', 'amount': 3500, 'category': '耗材'},
                            ...
                        ],
                        'excluded_count': 15  # 被智能排除的项目数
                    },
                    ...
                ],
                'excluded_items': [
                    {'name': '床位费', 'reason': '日常费用，非手术专属'},
                    ...
                ]
            }
        """
        logger.info("开始构建消费套餐结构...")

        bundles = {
            'surgery': {'type': 'surgery', 'name': '手术套餐', 'items': [], 'total': 0.0},
            'lab': {'type': 'lab', 'name': '检查套餐', 'items': [], 'total': 0.0},
            'treatment': {'type': 'treatment', 'name': '治疗套餐', 'items': [], 'total': 0.0}
        }

        excluded_items = []

        # 收集所有被链接的消费索引
        all_linked_indices = set()
        for indices in forward_links.values():
            all_linked_indices.update(indices)

        # 遍历所有链接的消费项目
        for fee_idx in all_linked_indices:
            if fee_idx >= len(consumption_df):
                continue

            row = consumption_df.iloc[fee_idx]

            # 兼容不同字段名
            item_name = str(row.get('项目名称', row.get('消费项目', '')))
            item_category = str(row.get('项目类别', row.get('类别', '')))
            item_amount = float(row.get('金额', row.get('项目金额', 0.0)))

            # 检查是否应该被排除 (手术套餐排除规则)
            is_excluded, exclude_reason = self._should_exclude_from_surgery_bundle(
                item_name, item_category
            )

            if is_excluded:
                excluded_items.append({
                    'name': item_name,
                    'category': item_category,
                    'amount': item_amount,
                    'reason': exclude_reason
                })
                continue

            # 分类到对应套餐
            bundle_type = self._classify_to_bundle(item_name, item_category)

            if bundle_type in bundles:
                bundles[bundle_type]['items'].append({
                    'name': item_name,
                    'category': item_category,
                    'amount': item_amount,
                    'fee_index': fee_idx
                })
                bundles[bundle_type]['total'] += item_amount

        # 过滤空套餐
        result_bundles = []
        for bundle_data in bundles.values():
            if bundle_data['items']:
                # 按金额排序（降序）
                bundle_data['items'].sort(key=lambda x: x['amount'], reverse=True)
                result_bundles.append({
                    'bundle_type': bundle_data['type'],
                    'bundle_name': bundle_data['name'],
                    'total_amount': bundle_data['total'],
                    'item_count': len(bundle_data['items']),
                    'items': bundle_data['items']
                })

        logger.info(
            f"套餐构建完成: {len(result_bundles)} 个套餐, "
            f"智能排除 {len(excluded_items)} 个日常费用"
        )

        for bundle in result_bundles:
            logger.info(
                f"  • {bundle['bundle_name']}: {bundle['item_count']} 项, "
                f"总额 ¥{bundle['total_amount']:.2f}"
            )

        return {
            'bundles': result_bundles,
            'excluded_items': excluded_items,
            'summary': {
                'total_bundles': len(result_bundles),
                'total_items': sum(b['item_count'] for b in result_bundles),
                'total_amount': sum(b['total_amount'] for b in result_bundles),
                'excluded_count': len(excluded_items)
            }
        }

    def _should_exclude_from_surgery_bundle(
        self,
        item_name: str,
        item_category: str
    ) -> tuple[bool, str]:
        """
        判断消费项目是否应该从手术套餐中排除

        Args:
            item_name: 项目名称
            item_category: 项目类别

        Returns:
            (是否排除, 排除原因)
        """
        # 检查是否为日常费用
        for exclusion_pattern in self.surgery_bundle_exclusions:
            if exclusion_pattern in item_name:
                return True, f"日常费用: {exclusion_pattern}"

        # 检查类别是否为日常类别
        daily_categories = ['住院', '护理', '餐饮']
        for cat in daily_categories:
            if cat in item_category:
                return True, f"日常类别: {item_category}"

        return False, ""

    def _classify_to_bundle(
        self,
        item_name: str,
        item_category: str
    ) -> str:
        """
        将消费项目分类到对应套餐

        Args:
            item_name: 项目名称
            item_category: 项目类别

        Returns:
            套餐类型: 'surgery', 'lab', 'treatment'
        """
        # 优先根据关键词判断
        for keyword in self.surgery_keywords:
            if keyword in item_name:
                return 'surgery'

        # 根据类别判断
        if '检查' in item_category or '化验' in item_category:
            return 'lab'
        elif '手术' in item_category or '麻醉' in item_category or '耗材' in item_category:
            return 'surgery'
        elif '治疗' in item_category or '药品' in item_category:
            return 'treatment'

        # 默认分类到治疗套餐
        return 'treatment'

    def match_all_entities_with_bundles(
        self,
        entities: List[Dict[str, Any]],
        consumption_df: pd.DataFrame,
        note_blocks: List[Dict[str, Any]] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        v2.2 集成版本: 匹配所有实体并构建套餐

        这是一个集成接口，完成从实体匹配到套餐构建的完整流程

        Args:
            entities: 实体列表
            consumption_df: 消费项目DataFrame
            note_blocks: 文书块列表 (用于上下文感知)
            top_k: 每个实体返回前k个最佳匹配

        Returns:
            {
                'entity_matches': {...},
                'forward_links': {...},
                'backward_links': {...},
                'consumption_bundles': {
                    'bundles': [...],
                    'excluded_items': [...],
                    'summary': {...}
                }
            }
        """
        logger.info(f"\n{'='*80}")
        logger.info("v2.2 完整流程: 实体匹配 → 双向链接 → 消费套餐")
        logger.info(f"{'='*80}\n")

        # 阶段1: 批量匹配实体
        entity_matches = self.match_all_entities(entities, consumption_df, top_k)

        # 阶段2: 构建双向链接
        forward_links, backward_links = self.build_bidirectional_links(
            entity_matches, entities, consumption_df
        )

        # 阶段3: 构建消费套餐
        consumption_bundles = self._structure_bundles(
            forward_links, consumption_df, note_blocks
        )

        logger.info(f"\n{'='*80}")
        logger.info("v2.2 完整流程执行完毕")
        logger.info(f"{'='*80}\n")

        return {
            'entity_matches': entity_matches,
            'forward_links': forward_links,
            'backward_links': backward_links,
            'consumption_bundles': consumption_bundles
        }

    def get_matching_summary(
        self,
        entity_matches: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """
        生成匹配结果摘要
        
        Returns:
            统计信息字典
        """
        total_entities = len(entity_matches)
        
        # 统计匹配类型
        match_type_counts = defaultdict(int)
        total_matches = 0
        
        for entity_text, matches in entity_matches.items():
            total_matches += len(matches)
            for match in matches:
                match_type_counts[match['match_type']] += 1
        
        # 统计匹配分数分布
        all_scores = []
        for matches in entity_matches.values():
            all_scores.extend([m['match_score'] for m in matches])
        
        return {
            'total_entities_matched': total_entities,
            'total_match_pairs': total_matches,
            'avg_matches_per_entity': total_matches / total_entities if total_entities > 0 else 0,
            'match_type_distribution': dict(match_type_counts),
            'score_stats': {
                'mean': np.mean(all_scores) if all_scores else 0,
                'median': np.median(all_scores) if all_scores else 0,
                'min': np.min(all_scores) if all_scores else 0,
                'max': np.max(all_scores) if all_scores else 0
            }
        }


def test_semantic_matcher():
    """测试语义匹配引擎"""
    import sys
    sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
    
    from utils.medgemma_client import MedGemmaClient
    from sentence_transformers import SentenceTransformer
    from medical_ner_engine import MedicalNEREngine
    
    # 初始化
    print("初始化NER引擎和语义匹配引擎...")
    llm = MedGemmaClient()
    embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
    
    ner_engine = MedicalNEREngine(llm, embedder)
    matcher = MedicalSemanticMatcher(embedder)
    
    # 加载J40485数据
    print("\n加载J40485数据...")
    
    # 1. 加载文书，提取实体
    notes_df = pd.read_csv(
        '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J40485/case_notes.csv'
    ).head(10)  # 只取前10条文书做快速测试
    
    print(f"文书数量: {len(notes_df)}")
    
    print("\n提取医学实体...")
    entities = ner_engine.extract_entities(notes_df)
    print(f"提取到 {len(entities)} 个唯一实体")
    
    # 2. 加载消费项目
    consumption_df = pd.read_csv(
        '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J40485/consumption_events_integrated.csv'
    )
    print(f"消费项目数量: {len(consumption_df)}")
    
    # 3. 匹配实体到消费项目
    print("\n开始语义匹配...")
    entity_matches = matcher.match_all_entities(entities, consumption_df, top_k=5)
    
    # 4. 显示匹配结果
    print(f"\n{'='*80}")
    print("语义匹配结果")
    print(f"{'='*80}\n")
    
    summary = matcher.get_matching_summary(entity_matches)
    
    print(f"匹配成功的实体: {summary['total_entities_matched']}")
    print(f"总匹配对数: {summary['total_match_pairs']}")
    print(f"平均每个实体匹配数: {summary['avg_matches_per_entity']:.1f}")
    
    print(f"\n匹配类型分布:")
    for match_type, count in summary['match_type_distribution'].items():
        print(f"  • {match_type}: {count}次")
    
    print(f"\n匹配分数统计:")
    print(f"  平均分: {summary['score_stats']['mean']:.3f}")
    print(f"  中位数: {summary['score_stats']['median']:.3f}")
    print(f"  最高分: {summary['score_stats']['max']:.3f}")
    print(f"  最低分: {summary['score_stats']['min']:.3f}")
    
    # 显示前10个匹配示例
    print(f"\n匹配示例 (前10个):")
    for i, (entity_text, matches) in enumerate(list(entity_matches.items())[:10], 1):
        print(f"\n{i}. 实体: '{entity_text}'")
        for j, match in enumerate(matches[:3], 1):  # 每个实体显示前3个匹配
            print(
                f"   {j}) {match['consumption_item']} "
                f"[{match['match_type']}, 分数: {match['match_score']:.3f}]"
            )
    
    # 5. 构建双向链接
    print(f"\n{'='*80}")
    print("双向链接")
    print(f"{'='*80}\n")
    
    forward_links, backward_links = matcher.build_bidirectional_links(
        entity_matches, entities, consumption_df
    )
    
    print(f"正向链接: {len(forward_links)} 个实体")
    print(f"反向链接: {len(backward_links)} 个消费项目")
    
    # 显示前5个双向链接示例
    print(f"\n正向链接示例 (实体 → 消费项目):")
    for i, (entity_text, indices) in enumerate(list(forward_links.items())[:5], 1):
        print(f"{i}. '{entity_text}' → {len(indices)}个消费项目")
        for idx in indices[:3]:
            item = consumption_df.iloc[idx]['消费项目']
            print(f"     - {item}")
    
    print(f"\n反向链接示例 (消费项目 → 实体):")
    for i, (idx, entity_texts) in enumerate(list(backward_links.items())[:5], 1):
        item = consumption_df.iloc[idx]['消费项目']
        print(f"{i}. '{item}' ← {len(entity_texts)}个实体")
        for text in entity_texts[:3]:
            print(f"     - {text}")
    
    return entity_matches, forward_links, backward_links


if __name__ == '__main__':
    test_semantic_matcher()
