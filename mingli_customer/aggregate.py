"""Aggregation for multiple customer readings."""

from __future__ import annotations

from typing import List

from .schemas import CustomerReading


DISAGREEMENT_NOTE = "多次模型运行存在表述差异，已采用第一份合法输出作为主结果；建议后续加入结构化共识聚合。"


def aggregate_readings(readings: List[CustomerReading]) -> CustomerReading:
    if not readings:
        raise ValueError("No valid readings to aggregate")
    if len(readings) == 1:
        return readings[0]

    base = readings[0]
    differing = any(_serialize(r) != _serialize(base) for r in readings[1:])
    if not differing:
        return base

    updated_uncertainty = list(base.uncertainty)
    if DISAGREEMENT_NOTE not in updated_uncertainty:
        updated_uncertainty.append(DISAGREEMENT_NOTE)

    new_conf = dict(base.confidence)
    for key in ["overall_0_to_100", "score_0_to_100"]:
        value = new_conf.get(key)
        if isinstance(value, int):
            new_conf[key] = max(0, value - 10)

    payload = _serialize(base)
    payload["uncertainty"] = updated_uncertainty
    payload["confidence"] = new_conf
    if hasattr(CustomerReading, "model_validate"):
        return CustomerReading.model_validate(payload)
    return CustomerReading.parse_obj(payload)


def _serialize(reading: CustomerReading):
    if hasattr(reading, "model_dump"):
        return reading.model_dump()
    return reading.dict()
