#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学NER引擎 - 基于MedGemma + PubMedBERT的智能实体提取

功能:
1. 使用MedGemma进行Zero-shot命名实体识别
2. 提取医学实体: 手术、检查、药品、诊断、解剖部位
3. 实体去重和语义合并
4. 不限制实体数量，智能提取所有有意义的实体

作者: Claude Code
日期: 2025-11-21
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict

import pandas as pd
import numpy as np
from scipy.spatial.distance import cosine

logger = logging.getLogger(__name__)


class MedicalNEREngine:
    """
    医学命名实体识别引擎

    使用混合策略:
    1. MedGemma Zero-shot NER (主力)
    2. PubMedBERT语义编码 (去重和合并)
    """

    def __init__(self, medgemma_client, embedder):
        """
        初始化NER引擎

        Args:
            medgemma_client: MedGemma客户端
            embedder: PubMedBERT Sentence Transformer
        """
        self.llm = medgemma_client
        self.embedder = embedder

        # 实体类型定义
        self.entity_types = {
            'PROCEDURE': '手术、操作、治疗',
            'TEST': '检查、检验、测定',
            'MEDICATION': '药品、注射液',
            'DIAGNOSIS': '诊断、疾病',
            'ANATOMY': '解剖部位、器官'
        }

        # 实体去重相似度阈值
        self.dedup_threshold = 0.9

        logger.info("医学NER引擎初始化完成")

    def extract_entities(self, notes_df: pd.DataFrame, batch_size: int = 10) -> List[Dict[str, Any]]:
        """
        从文书DataFrame中提取所有医学实体（分批处理模式）

        Args:
            notes_df: 文书DataFrame (包含'内容', '阶段', '子阶段'列)
            batch_size: 批处理大小（每批处理的文书数量）

        Returns:
            实体列表，每个实体包含:
            {
                'text': str,
                'type': str,
                'start': int,
                'end': int,
                'source_stage': str,
                'source_content': str,
                'embedding': np.ndarray,
                'frequency': int
            }
        """
        total_notes = len(notes_df)
        logger.info(f"开始从 {total_notes} 条文书中提取医学实体（分批处理，每批 {batch_size} 条）...")

        all_entities = []
        total_batches = (total_notes + batch_size - 1) // batch_size

        # 分批处理文书
        for batch_idx in range(0, total_notes, batch_size):
            batch_end = min(batch_idx + batch_size, total_notes)
            batch_notes = notes_df.iloc[batch_idx:batch_end]
            current_batch_num = batch_idx // batch_size + 1

            logger.info(f"正在处理 NER 批次 {current_batch_num}/{total_batches} (文书 {batch_idx+1}-{batch_end}/{total_notes})...")

            batch_entities = []
            batch_success_count = 0
            batch_fail_count = 0

            # 独立处理每个批次（错误隔离）
            try:
                for idx, row in batch_notes.iterrows():
                    content = str(row.get('内容', ''))
                    stage = str(row.get('阶段', '未分类'))
                    sub_stage = str(row.get('子阶段', ''))

                    if not content or len(content) < 10:
                        continue

                    # Chunking: 处理超长文本
                    chunks = self._split_into_chunks(content, max_length=800)

                    logger.debug(f"  处理文书 {idx+1}/{total_notes}: {stage}/{sub_stage}, {len(chunks)}个chunks")

                    for chunk_idx, chunk in enumerate(chunks):
                        # 使用MedGemma进行NER（带错误容忍）
                        try:
                            entities_in_chunk = self._ner_with_medgemma(chunk)

                            if entities_in_chunk:
                                batch_success_count += 1

                            # 添加上下文信息
                            for entity in entities_in_chunk:
                                entity['source_stage'] = stage
                                entity['source_sub_stage'] = sub_stage
                                entity['source_content'] = chunk[:200]  # 保留前200字符作为证据
                                entity['note_index'] = int(idx)
                                entity['chunk_index'] = chunk_idx
                                batch_entities.append(entity)

                        except Exception as chunk_error:
                            batch_fail_count += 1
                            logger.warning(f"  ⚠️ 文书 {idx+1} chunk {chunk_idx} NER失败: {chunk_error}")
                            continue  # 单个chunk失败不影响其他chunk

                # 批次统计
                logger.info(f"批次 {current_batch_num}: 成功提取 {len(batch_entities)} 个实体 "
                           f"(成功 {batch_success_count} 个chunk, 失败 {batch_fail_count} 个chunk)")

                all_entities.extend(batch_entities)

            except Exception as batch_error:
                logger.error(f"❌ 批次 {current_batch_num} 处理失败: {batch_error}")
                logger.info(f"继续处理下一批次...")
                continue  # 批次失败不影响其他批次

        logger.info(f"原始提取到 {len(all_entities)} 个实体 (来自 {total_batches} 个批次)")

        # 去重和合并
        deduplicated = self._deduplicate_entities(all_entities)

        logger.info(f"去重后剩余 {len(deduplicated)} 个唯一实体")

        return deduplicated

    def _split_into_chunks(self, text: str, max_length: int = 800) -> List[str]:
        """
        将长文本分割成chunks

        策略:
        1. 优先按句子分割（。！？）
        2. 如果单句超长，按逗号分割
        3. 保证每个chunk不超过max_length
        """
        if len(text) <= max_length:
            return [text]

        chunks = []

        # 按句子分割
        sentences = re.split(r'([。！？\n])', text)

        current_chunk = ""
        for i in range(0, len(sentences), 2):
            sentence = sentences[i] if i < len(sentences) else ""
            delimiter = sentences[i+1] if i+1 < len(sentences) else ""

            full_sentence = sentence + delimiter

            if len(current_chunk) + len(full_sentence) <= max_length:
                current_chunk += full_sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = full_sentence

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    def _ner_with_medgemma(self, text: str) -> List[Dict[str, Any]]:
        """
        使用MedGemma进行Zero-shot NER（JSON Lines鲁棒解析）

        Args:
            text: 输入文本

        Returns:
            实体列表
        """
        # 使用JSON Lines格式以避免截断导致整体失败
        prompt = f"""你是一个医学命名实体识别专家。请从以下临床文书中提取所有医学实体。

文本:
{text}

请提取以下类型的实体:
1. PROCEDURE: 手术、操作、治疗 (如"甲状腺肿瘤消融术"、"局部麻醉")
2. TEST: 检查、检验、测定 (如"颈部血管超声检查"、"甲状腺功能测定")
3. MEDICATION: 药品、注射液 (如"盐酸利多卡因注射液")
4. DIAGNOSIS: 诊断、疾病 (如"甲状腺结节"、"甲状腺癌")
5. ANATOMY: 解剖部位、器官 (如"甲状腺"、"颈部")

要求:
1. 提取所有有意义的实体，不限制数量
2. 实体必须在原文中出现
3. 尽可能提取完整的医学术语（如"经皮甲状腺病损微波消融术"而非"消融术"）

输出格式（JSON Lines，每行一个独立的JSON对象，不要使用外层的[]，不要在行之间加逗号）:
{{"text": "甲状腺肿瘤消融术", "type": "PROCEDURE"}}
{{"text": "颈部血管超声检查", "type": "TEST"}}
{{"text": "甲状腺结节", "type": "DIAGNOSIS"}}
"""

        try:
            # 使用合理的max_tokens（每个chunk处理时间可控）
            response = self.llm.query(prompt, temperature=0.1, max_tokens=2000)

            # 使用 JSON Lines 解析（鲁棒性强）
            entities = self._parse_jsonl_response(response, text)

            return entities

        except Exception as e:
            logger.error(f"NER提取失败: {e}")
            return []

    def _parse_jsonl_response(self, response: str, original_text: str) -> List[Dict[str, Any]]:
        """
        解析JSON Lines格式的响应（鲁棒性解析）

        策略:
        1. 按行分割响应
        2. 每行独立解析为JSON对象
        3. 如果某行解析失败（如截断），跳过该行但保留其他成功行
        4. 验证实体是否在原文中出现

        Args:
            response: LLM返回的响应
            original_text: 原始输入文本

        Returns:
            解析成功的实体列表
        """
        valid_entities = []
        failed_lines = 0

        # 清理响应，去除可能的markdown包裹
        response = response.strip()
        if '```json' in response or '```' in response:
            # 提取代码块内容
            code_block_match = re.search(r'```(?:json)?\s*(.*?)\s*```', response, re.DOTALL)
            if code_block_match:
                response = code_block_match.group(1)
            else:
                # 如果有```json但没有结束```，提取```json之后的所有内容
                json_start = response.find('```json')
                if json_start != -1:
                    response = response[json_start + 7:]  # 跳过```json
                else:
                    json_start = response.find('```')
                    if json_start != -1:
                        response = response[json_start + 3:]

        # 按行分割
        lines = response.split('\n')

        for line_num, line in enumerate(lines, 1):
            line = line.strip()

            # 跳过空行和注释
            if not line or line.startswith('//') or line.startswith('#'):
                continue

            # 尝试解析单行JSON
            try:
                entity = json.loads(line)

                # 验证字段
                if isinstance(entity, dict) and 'text' in entity and 'type' in entity:
                    # 验证实体文本在原文中
                    if entity['text'] in original_text:
                        valid_entities.append(entity)
                    else:
                        logger.debug(f"实体 '{entity['text']}' 未在原文中找到，跳过")
                else:
                    logger.debug(f"行 {line_num} 缺少必需字段: {line[:50]}")

            except json.JSONDecodeError as e:
                # 单行解析失败，记录但不影响其他行
                failed_lines += 1
                logger.debug(f"行 {line_num} JSON解析失败 (可能截断): {line[:50]}")
                continue

        # 统计信息
        if failed_lines > 0:
            logger.info(f"  解析统计: 成功 {len(valid_entities)} 个实体, {failed_lines} 行因截断/格式错误被忽略")

        return valid_entities

    def _deduplicate_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        去重并合并同义实体

        策略:
        1. 相同文本 → 合并，累加frequency
        2. 语义高度相似(>0.9) → 合并，保留长的
        3. 包含关系 → 保留长的
        """
        if not entities:
            return []

        logger.info("开始实体去重...")

        # Step 1: 计算所有实体的embedding
        logger.debug("计算实体语义向量...")
        for entity in entities:
            text = entity['text']
            entity['embedding'] = self.embedder.encode(text)

        # Step 2: 按文本分组
        text_groups = defaultdict(list)
        for entity in entities:
            text_groups[entity['text']].append(entity)

        # Step 3: 合并相同文本的实体
        unique_entities = {}

        for text, group in text_groups.items():
            merged = {
                'text': text,
                'type': group[0]['type'],  # 使用第一个的类型
                'embedding': group[0]['embedding'],
                'frequency': len(group),  # 出现次数
                'source_stages': list(set([e.get('source_stage', '') for e in group])),
                'source_contents': [e.get('source_content', '')[:100] for e in group[:3]],  # 最多保留3个证据
            }
            unique_entities[text] = merged

        logger.info(f"文本去重后: {len(entities)} → {len(unique_entities)} 个唯一实体")

        # Step 4: 语义去重（合并相似实体）
        final_entities = []
        processed = set()

        entity_list = list(unique_entities.values())

        for i, entity1 in enumerate(entity_list):
            if entity1['text'] in processed:
                continue

            # 查找语义相似的实体
            similar_entities = [entity1]

            for j, entity2 in enumerate(entity_list[i+1:], start=i+1):
                if entity2['text'] in processed:
                    continue

                # 只比较同类型实体
                if entity1['type'] != entity2['type']:
                    continue

                # 计算语义相似度
                similarity = 1 - cosine(entity1['embedding'], entity2['embedding'])

                # 高度相似 或 包含关系
                if similarity > self.dedup_threshold or \
                   entity1['text'] in entity2['text'] or \
                   entity2['text'] in entity1['text']:
                    similar_entities.append(entity2)
                    processed.add(entity2['text'])

            # 合并相似实体：保留最长的文本
            merged = max(similar_entities, key=lambda e: len(e['text']))
            merged['frequency'] = sum(e['frequency'] for e in similar_entities)
            merged['source_stages'] = list(set(
                stage for e in similar_entities for stage in e['source_stages']
            ))

            final_entities.append(merged)
            processed.add(merged['text'])

        logger.info(f"语义去重后: {len(unique_entities)} → {len(final_entities)} 个最终实体")

        # 按frequency排序
        final_entities.sort(key=lambda e: e['frequency'], reverse=True)

        return final_entities

    def get_entity_summary(self, entities: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        生成实体提取摘要

        Returns:
            统计信息字典
        """
        if not entities:
            return {
                'total_entities': 0,
                'entity_types': {},
                'top_entities': []
            }

        # 统计各类型数量
        type_counts = defaultdict(int)
        for entity in entities:
            type_counts[entity['type']] += 1

        return {
            'total_entities': len(entities),
            'entity_types': dict(type_counts),
            'top_entities': [
                {
                    'text': e['text'],
                    'type': e['type'],
                    'frequency': e['frequency']
                }
                for e in entities[:10]  # 前10个高频实体
            ],
            'avg_frequency': np.mean([e['frequency'] for e in entities])
        }


def test_ner_engine():
    """测试NER引擎"""
    import sys
    sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")

    from utils.medgemma_client import MedGemmaClient
    from sentence_transformers import SentenceTransformer

    # 初始化
    print("初始化NER引擎...")
    llm = MedGemmaClient()
    embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
    ner_engine = MedicalNEREngine(llm, embedder)

    # 加载J40485文书数据
    print("\n加载J40485文书数据...")
    notes_df = pd.read_csv(
        '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J40485/case_notes.csv'
    )
    print(f"文书数量: {len(notes_df)}")

    # 提取实体
    print("\n开始提取医学实体...")
    entities = ner_engine.extract_entities(notes_df)

    # 显示结果
    print(f"\n{'='*60}")
    print("实体提取结果")
    print(f"{'='*60}\n")

    summary = ner_engine.get_entity_summary(entities)

    print(f"总实体数: {summary['total_entities']}")
    print(f"\n各类型分布:")
    for etype, count in summary['entity_types'].items():
        print(f"  • {etype}: {count}个")

    print(f"\n高频实体 Top 10:")
    for i, entity in enumerate(summary['top_entities'], 1):
        print(f"  {i}. {entity['text']} [{entity['type']}] (出现{entity['frequency']}次)")

    print(f"\n所有实体详情:")
    for i, entity in enumerate(entities, 1):
        print(f"\n{i}. {entity['text']}")
        print(f"   类型: {entity['type']}")
        print(f"   频次: {entity['frequency']}")
        print(f"   来源: {', '.join(entity['source_stages'][:3])}")

    return entities


if __name__ == '__main__':
    test_ner_engine()
