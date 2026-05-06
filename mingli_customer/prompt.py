"""Prompt builder for customer Four Pillars mode."""

from __future__ import annotations

import json
from typing import Any, Dict

from .schemas import CustomerInput


OUTPUT_SCHEMA_EXAMPLE = {
    "summary": "string",
    "day_master_assessment": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "structure_assessment": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "career": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "wealth": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "relationship": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "health": {
        "summary": "string",
        "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
        "confidence_0_to_100": 0,
    },
    "timing": [
        {
            "period": "string",
            "signal": "string",
            "evidence": [{"point": "string", "source": "year|month|day|hour|luck_cycle|current_luck_cycle|notes"}],
            "advice": "string",
            "confidence_0_to_100": 0,
        }
    ],
    "risks": [{"risk": "string", "why": "string", "mitigation": "string"}],
    "actions": [{"action": "string", "reason": "string", "time_horizon": "string"}],
    "uncertainty": ["string"],
    "confidence": {"overall_0_to_100": 0, "note": "string"},
}


def _to_dict(model_obj: Any) -> Dict[str, Any]:
    if hasattr(model_obj, "model_dump"):
        return model_obj.model_dump()
    return model_obj.dict()


def build_customer_prompt(customer_input: CustomerInput, question_override: str | None = None) -> str:
    question = question_override or customer_input.question or "请基于四柱八字做全面分析。"
    normalized = _to_dict(customer_input)

    return f"""你是一位谨慎的中国传统命理顾问。

你不是在重新排盘。你只能基于用户提供的四柱八字结构进行分析。
如果信息不足，必须写“信息不足”，不得补造命盘。

请严格遵守：
1. 只能根据已提供的四柱信息分析。
2. 必须体现不确定性，避免绝对化断语。
3. 禁止医疗诊断、疾病确定性结论。
4. 输出必须是严格 JSON，不要 Markdown，不要额外说明。
5. 输出必须完全匹配给定 schema。
6. 每个领域都必须给出 evidence，source 仅可引用 year/month/day/hour/luck_cycle/current_luck_cycle/notes。
7. 不得补造未提供信息。若未提供大运，不得自行推算或补造大运；若已提供大运，只能基于提供的大运列表分析。不得补造流年、流月、藏干、十神。
8. timing 规则：
   - 若提供 current_luck_cycle_index，timing 必须引用 current_luck_cycle 作为证据之一；
   - 若讨论前后运段，必须引用 luck_cycle；
   - 若未提供 luck_cycles，必须明确“信息不足/仅限四柱静态判断”。

客户问题：
{question}

标准化输入 JSON：
{json.dumps(normalized, ensure_ascii=False, indent=2)}

输出 JSON Schema 示例（键名必须一致）：
{json.dumps(OUTPUT_SCHEMA_EXAMPLE, ensure_ascii=False, indent=2)}
"""


def build_repair_prompt(schema_example: Dict[str, Any], invalid_output: str, validation_error: str) -> str:
    return f"""下面的模型输出不是合法 JSON 或不符合 schema。
请只修复格式和字段结构，不要新增命理内容，不要改变含义。
只输出合法 JSON。

目标 schema 示例：
{json.dumps(schema_example, ensure_ascii=False, indent=2)}

原始无效输出：
{invalid_output}

校验错误：
{validation_error}
"""
