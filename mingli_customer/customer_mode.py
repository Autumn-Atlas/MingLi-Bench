"""CLI for Customer Four Pillars mode."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .aggregate import aggregate_readings
from .json_utils import parse_customer_reading
from .prompt import OUTPUT_SCHEMA_EXAMPLE, build_customer_prompt, build_repair_prompt
from .schemas import CustomerFailureEnvelope, CustomerInput, CustomerSuccessEnvelope


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run customer Four Pillars reading using configured LLM.")
    parser.add_argument("--model", "-m", required=True, help="Model name")
    parser.add_argument("--platform", choices=["openai", "openrouter", "anthropic", "google", "deepseek", "doubao"], help="Optional provider override")
    parser.add_argument("--input", "-i", required=True, help="Path to customer input JSON")
    parser.add_argument("--question", "-q", help="Question override")
    parser.add_argument("--env-file", help="Path to .env file")
    parser.add_argument("--runs", type=int, default=1, help="Number of model runs")
    parser.add_argument("--output", "-o", help="Output path")
    parser.add_argument("--include-raw", action="store_true", help="Include raw model outputs in result envelope")
    parser.add_argument("--redact-pii", action=argparse.BooleanOptionalAction, default=True, help="Redact name in output summary (default: true)")
    return parser.parse_args()


def _read_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _validate_input(data: Dict[str, Any]) -> CustomerInput:
    if hasattr(CustomerInput, "model_validate"):
        return CustomerInput.model_validate(data)
    return CustomerInput.parse_obj(data)


def _dump_model(model_obj: Any) -> Dict[str, Any]:
    if hasattr(model_obj, "model_dump"):
        return model_obj.model_dump()
    return model_obj.dict()


def _build_input_summary(customer_input: CustomerInput, redact_pii: bool) -> Dict[str, Any]:
    summary = {
        "gender": customer_input.birth_info.gender,
        "solar_datetime": customer_input.birth_info.solar_datetime,
        "timezone": customer_input.birth_info.timezone,
        "location": customer_input.birth_info.location,
        "birth_time_precision": customer_input.birth_info.birth_time_precision,
        "day_master": customer_input.bazi.day_master,
        "day_master_stem": customer_input.bazi.day_master_stem,
        "four_pillars": _dump_model(customer_input.bazi.four_pillars),
        "luck_cycles_count": len(customer_input.bazi.luck_cycles or []),
        "current_luck_cycle_index": customer_input.bazi.current_luck_cycle_index,
        "question": customer_input.question,
    }
    if not redact_pii:
        summary["name"] = customer_input.birth_info.name
    return summary


def _call_and_parse(model_client: Any, prompt: str) -> tuple[Optional[Any], str, Optional[str]]:
    raw = model_client.generate(prompt)
    try:
        reading = parse_customer_reading(raw)
        return reading, raw, None
    except ValueError as err:
        return None, raw, str(err)


def main() -> int:
    args = parse_args()
    # Lazy-import model plumbing so --help is less fragile if runtime deps are missing.
    from mingli_bench.models.factory import ModelFactory
    from mingli_bench.utils import get_logger, load_config

    logger = get_logger(__name__)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        customer_input = _validate_input(_read_json(input_path))
    except Exception as err:
        print(f"Input validation failed: {err}", file=sys.stderr)
        return 1

    try:
        config = load_config(args.env_file)
        model_client = ModelFactory.create(args.model, provider=args.platform, config=config)
    except Exception as err:
        print(f"Model client initialization failed: {err}", file=sys.stderr)
        return 1

    if not model_client.validate_api_key():
        print("Invalid API key. Please check your configuration.", file=sys.stderr)
        return 1

    prompt = build_customer_prompt(customer_input, args.question)

    valid_readings = []
    raw_runs: List[str] = []
    parse_errors: List[str] = []

    run_count = max(1, args.runs)
    for i in range(run_count):
        logger.info("Running customer analysis %d/%d with model %s", i + 1, run_count, args.model)
        reading, raw, error = _call_and_parse(model_client, prompt)
        raw_runs.append(raw)
        if reading is not None:
            valid_readings.append(reading)
            continue

        parse_errors.append(error or "unknown parse error")
        repair_prompt = build_repair_prompt(OUTPUT_SCHEMA_EXAMPLE, raw, error or "unknown parse error")
        repaired_reading, repaired_raw, repaired_error = _call_and_parse(model_client, repair_prompt)
        raw_runs.append(repaired_raw)
        if repaired_reading is not None:
            valid_readings.append(repaired_reading)
        else:
            parse_errors.append(repaired_error or "unknown repair parse error")

    if not valid_readings:
        message = "No valid model output after parse+repair attempts."
        print(message, file=sys.stderr)
        if args.output:
            envelope_payload = {
                "meta": {
                    "model": args.model,
                    "platform": args.platform,
                    "runs": run_count,
                    "timestamp": datetime.now().isoformat(),
                    "status": "failed",
                },
                "input_summary": _build_input_summary(customer_input, args.redact_pii),
                "result": None,
                "parse_errors": parse_errors,
            }
            if args.include_raw:
                envelope_payload["raw_runs"] = raw_runs
            if hasattr(CustomerFailureEnvelope, "model_validate"):
                envelope_model = CustomerFailureEnvelope.model_validate(envelope_payload)
                envelope = envelope_model.model_dump(exclude_none=True)
            else:
                envelope_model = CustomerFailureEnvelope.parse_obj(envelope_payload)
                envelope = envelope_model.dict(exclude_none=True)
            Path(args.output).parent.mkdir(parents=True, exist_ok=True)
            Path(args.output).write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")
        return 2

    result = aggregate_readings(valid_readings)
    envelope_payload = {
        "meta": {
            "model": args.model,
            "platform": args.platform,
            "runs": run_count,
            "valid_runs": len(valid_readings),
            "timestamp": datetime.now().isoformat(),
            "status": "ok",
        },
        "input_summary": _build_input_summary(customer_input, args.redact_pii),
        "result": _dump_model(result),
        "parse_errors": parse_errors or None,
    }
    if args.include_raw:
        envelope_payload["raw_runs"] = raw_runs

    try:
        if hasattr(CustomerSuccessEnvelope, "model_validate"):
            envelope_model = CustomerSuccessEnvelope.model_validate(envelope_payload)
            final_payload = envelope_model.model_dump(exclude_none=True)
        else:
            envelope_model = CustomerSuccessEnvelope.parse_obj(envelope_payload)
            final_payload = envelope_model.dict(exclude_none=True)
    except Exception as err:
        print(f"Output envelope validation failed: {err}", file=sys.stderr)
        return 2

    text = json.dumps(final_payload, ensure_ascii=False, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(text, encoding="utf-8")
        print(f"Saved: {output_path}")
    else:
        print(text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
