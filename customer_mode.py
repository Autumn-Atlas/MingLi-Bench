#!/usr/bin/env python3
"""
Customer-facing Bazi/Ziwei analysis runner.

This script reuses MingLi-Bench model/config plumbing but accepts custom
precomputed chart input (instead of benchmark questions).
"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from mingli_bench.models.factory import ModelFactory
from mingli_bench.utils import get_logger, load_config

logger = get_logger(__name__)


OUTPUT_SCHEMA = {
    "summary": "string",
    "career": "string",
    "wealth": "string",
    "relationship": "string",
    "health": "string",
    "timing": [{"period": "string", "signal": "string", "advice": "string"}],
    "risks": ["string"],
    "actions": ["string"],
    "confidence": {"score_0_to_100": 0, "reason": "string"},
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run customer Bazi/Ziwei reading using a configured LLM."
    )
    parser.add_argument("--model", "-m", required=True, help="Model name")
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to customer input JSON with precomputed Bazi/Ziwei data",
    )
    parser.add_argument(
        "--question",
        "-q",
        default="请做全面命理分析，重点在事业、财运、婚姻、健康，并给出可执行建议。",
        help="Customer question/focus",
    )
    parser.add_argument("--platform", choices=["openai", "openrouter", "anthropic", "google", "deepseek", "doubao"])
    parser.add_argument("--env-file", help="Path to .env file")
    parser.add_argument("--runs", type=int, default=1, help="Number of repeated runs for consistency voting")
    parser.add_argument("--output", "-o", help="Output JSON file path")
    return parser.parse_args()


def build_prompt(payload: Dict[str, Any], question: str) -> str:
    birth_info = payload.get("birth_info", {})
    bazi = payload.get("bazi", {})
    ziwei = payload.get("ziwei", {})
    notes = payload.get("notes", "")

    return f"""你是一位谨慎的中国传统命理顾问。请基于给定命盘信息进行分析。

要求：
1) 严禁臆造命盘字段，信息不足时明确写“信息不足”。
2) 不要使用绝对化断语，结论要含不确定性边界。
3) 输出必须是严格 JSON（不要 Markdown，不要额外文本）。
4) 输出键必须严格匹配这个结构：
{json.dumps(OUTPUT_SCHEMA, ensure_ascii=False)}

客户问题：
{question}

命主信息：
{json.dumps(birth_info, ensure_ascii=False, indent=2)}

八字信息（已预先计算）：
{json.dumps(bazi, ensure_ascii=False, indent=2)}

紫微信息（已预先计算）：
{json.dumps(ziwei, ensure_ascii=False, indent=2)}

补充备注：
{notes}
"""


def extract_json(text: str) -> Optional[Dict[str, Any]]:
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    try:
        obj = json.loads(match.group(0))
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def aggregate_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    if len(results) == 1:
        return results[0]

    def pick_text(key: str) -> str:
        vals = [r.get(key, "") for r in results if isinstance(r.get(key), str) and r.get(key)]
        return Counter(vals).most_common(1)[0][0] if vals else "信息不足"

    merged = {
        "summary": pick_text("summary"),
        "career": pick_text("career"),
        "wealth": pick_text("wealth"),
        "relationship": pick_text("relationship"),
        "health": pick_text("health"),
        "timing": results[0].get("timing", []),
        "risks": results[0].get("risks", []),
        "actions": results[0].get("actions", []),
        "confidence": results[0].get("confidence", {"score_0_to_100": 50, "reason": "multi-run fallback"}),
    }
    return merged


def main() -> int:
    args = parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    payload = json.loads(input_path.read_text(encoding="utf-8"))
    config = load_config(args.env_file)
    model_client = ModelFactory.create(args.model, provider=args.platform, config=config)

    if not model_client.validate_api_key():
        print("Invalid API key. Check .env / environment variables.", file=sys.stderr)
        return 1

    prompt = build_prompt(payload, args.question)

    parsed_runs: List[Dict[str, Any]] = []
    raw_runs: List[str] = []
    for i in range(args.runs):
        logger.info(f"Running analysis {i + 1}/{args.runs} with {args.model}")
        raw = model_client.generate(prompt)
        raw_runs.append(raw)
        parsed = extract_json(raw)
        if parsed is not None:
            parsed_runs.append(parsed)

    if not parsed_runs:
        print("Model did not return valid JSON in any run.", file=sys.stderr)
        return 2

    final_result = aggregate_results(parsed_runs)
    envelope = {
        "meta": {
            "model": args.model,
            "platform": args.platform,
            "runs": args.runs,
            "timestamp": datetime.now().isoformat(),
            "input_file": str(input_path),
        },
        "result": final_result,
        "raw_runs": raw_runs,
    }

    output_text = json.dumps(envelope, ensure_ascii=False, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(output_text, encoding="utf-8")
        print(f"Saved: {output_path}")
    else:
        print(output_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())
